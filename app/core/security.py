import hmac
import os
import logging
import jwt
from jwt import PyJWKClient
from fastapi import Security, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.security.api_key import APIKeyHeader
from app.core.config import settings

logger = logging.getLogger("AMALDA_API")

IS_PRODUCTION = (
    os.getenv("ENVIRONMENT", "production").strip().lower() == "production"
    or bool(os.getenv("RENDER"))
)

ROOT_ADMIN_EMAIL = os.getenv("ROOT_ADMIN_EMAIL", "gdtotremux@gmail.com").strip().lower()

# 1. API Key Auth (Server-to-Server — zero hardcoded fallback in production: Audit 1.3)
API_KEY = (
    os.getenv("API_KEY")
    or os.getenv("AMALDA_BACKEND_API_KEY")
    or getattr(settings, "API_KEY", None)
    or ("" if IS_PRODUCTION else "dev_local_api_key")
)
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

# 2. Supabase JWT Auth (Next.js Frontend Users)
bearer_scheme = HTTPBearer(auto_error=False)
jwks_client = PyJWKClient(settings.SUPABASE_JWKS_URL)

_SUPABASE_URL = (
    os.getenv("SUPABASE_URL")
    or getattr(settings, "SUPABASE_URL", "")
    or ""
).strip().rstrip("/")
_EXPECTED_ISSUER = f"{_SUPABASE_URL}/auth/v1" if _SUPABASE_URL else None


def verify_api_key(api_key: str = Security(api_key_header)):
    if not API_KEY:
        logger.error("🚨 SERVER MISCONFIGURATION: API_KEY environment variable is not set.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Server authentication configuration error.",
        )

    if not api_key or not hmac.compare_digest(api_key, API_KEY):
        logger.warning("🚨 SECURITY ALERT: Unauthorized API key attempt.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header. Access Denied.",
        )
    return api_key


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(bearer_scheme),
) -> dict:
    """
    Verifies the Supabase JWT (ES256/RS256) sent by the Next.js frontend.
    Enforces signature, expiration, audience, and issuer (Audit 2.5).
    Returns {"user_id": "<uuid>", "email": "<email>"}.
    """
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization Bearer token.",
        )

    token = credentials.credentials
    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        decode_kwargs: dict = {
            "algorithms": ["ES256", "RS256"],
            "audience": "authenticated",
            "options": {"require": ["exp", "sub"]},
        }
        if _EXPECTED_ISSUER:
            decode_kwargs["issuer"] = _EXPECTED_ISSUER

        payload = jwt.decode(token, signing_key.key, **decode_kwargs)
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload: missing user ID.",
            )
        return {"user_id": user_id, "email": payload.get("email")}
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please sign in again.",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"🚨 JWT verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or untrusted authentication token.",
        )


def require_root_admin(current_user: dict = Depends(get_current_user)) -> dict:
    """Strictly restricts root admin endpoints to the single authorized root email."""
    email = (current_user.get("email") or "").strip().lower()
    if not ROOT_ADMIN_EMAIL or not hmac.compare_digest(email, ROOT_ADMIN_EMAIL):
        logger.warning(f"🚨 ROOT ADMIN ACCESS DENIED for email: {email or 'unknown'}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Root administrator privileges required.",
        )
    return current_user
