from typing import Dict, Any, Type, List
from abc import ABC, abstractmethod
from dataclasses import dataclass
import zipfile
import io
import os


@dataclass
class ExtractedNode:
    text: str
    metadata: Dict[str, Any]


@dataclass
class ExtractedDocument:
    filename: str
    nodes: List[ExtractedNode]


class BaseExtractor(ABC):
    @abstractmethod
    def extract(self, file_bytes: bytes, filename: str) -> ExtractedDocument:
        pass


class FormatRegistry:
    def __init__(self):
        self._extractors: Dict[str, Type[BaseExtractor]] = {}

    def register(self, mime_type: str, extractor_class: Type[BaseExtractor]):
        self._extractors[mime_type] = extractor_class

    def get_extractor(self, mime_type: str) -> BaseExtractor:
        extractor_class = self._extractors.get(mime_type)
        if not extractor_class:
            return self._extractors.get("text/plain")()
        return extractor_class()

    def sniff_mime(self, file_bytes: bytes, filename: str = "") -> str:
        header = file_bytes[:12]

        if header.startswith(b"%PDF"):
            return "application/pdf"
        if header.startswith(b"\x89PNG"):
            return "image/png"
        if header.startswith(b"\xff\xd8"):
            return "image/jpeg"
        if header.startswith(b"II*\x00") or header.startswith(b"MM\x00*"):
            return "image/tiff"
        if header.startswith(b"RIFF") and len(header) >= 12 and header[8:12] == b"WEBP":
            return "image/webp"
        if header.startswith(b"PK\x03\x04"):
            try:
                with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
                    namelist = zf.namelist()
                    if "word/document.xml" in namelist:
                        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                    if "xl/workbook.xml" in namelist:
                        return "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    if "ppt/presentation.xml" in namelist:
                        return "application/vnd.openxmlformats-officedocument.presentationml.presentation"
            except zipfile.BadZipFile:
                pass
            return "application/zip"

        ext = os.path.splitext(filename.lower())[1]
        ext_map = {
            ".pdf": "application/pdf",
            ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".tif": "image/tiff",
            ".tiff": "image/tiff",
            ".webp": "image/webp",
            ".txt": "text/plain",
            ".csv": "text/plain",
        }
        return ext_map.get(ext, "text/plain")

    def extract(self, file_bytes: bytes, filename: str) -> ExtractedDocument:
        mime_type = self.sniff_mime(file_bytes, filename)
        extractor = self.get_extractor(mime_type)
        return extractor.extract(file_bytes, filename)


registry = FormatRegistry()