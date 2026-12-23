import base64
import json
from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address


def _extract_unverified_sub(auth_header: str | None) -> str | None:
    """
    Extracts the JWT 'sub' claim solely for rate-limit bucketing (never for auth).
    Allows per-account rate limiting even before route dependencies run.
    """
    if not auth_header or not auth_header.lower().startswith("bearer "):
        return None
    token = auth_header.split(" ", 1)[1].strip()
    parts = token.split(".")
    if len(parts) != 3:
        return None
    try:
        payload_b64 = parts[1] + "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_b64))
        sub = payload.get("sub")
        if isinstance(sub, str) and 8 <= len(sub) <= 128:
            return sub
    except Exception:
        pass
    return None


def get_rate_limit_key(request: Request) -> str:
    """
    Enterprise rate-limit key (Audit 6.1 & 8.1):
    1. Prefer per-account bucketing when an authenticated Bearer token is present.
    2. Otherwise use Cloudflare's trusted CF-Connecting-IP header, falling back to
       the direct socket address (never blindly trusting client-spoofable X-Forwarded-For[0]).
    """
    user_sub = _extract_unverified_sub(request.headers.get("Authorization"))
    if user_sub:
        return f"user:{user_sub}"

    cf_ip = (request.headers.get("CF-Connecting-IP") or "").strip()
    if cf_ip:
        return f"ip:{cf_ip}"

    return f"ip:{get_remote_address(request)}"


limiter = Limiter(key_func=get_rate_limit_key)
