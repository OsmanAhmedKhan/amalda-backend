import os
import io
import re
import zipfile
import xml.etree.ElementTree as ET
import pytesseract
from PIL import Image, ImageSequence
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.parsers.registry import BaseExtractor, ExtractedDocument, ExtractedNode, registry
from app.parsers.pdf_parser import LegalDocumentParser

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if os.path.exists(TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


class TextExtractor(BaseExtractor):
    def __init__(self):
        self.splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=150)

    def extract(self, file_bytes: bytes, filename: str) -> ExtractedDocument:
        text = file_bytes.decode("utf-8", errors="replace").strip()
        if not text:
            text = "[Empty text document]"
        chunks = self.splitter.split_text(text)
        nodes = [
            ExtractedNode(
                text=chunk,
                metadata={"page_number": 1, "page_label": "1", "source": filename, "format": "text"},
            )
            for chunk in chunks
        ]
        return ExtractedDocument(filename=filename, nodes=nodes)


class PDFExtractor(BaseExtractor):
    def __init__(self):
        self.robust_parser = LegalDocumentParser()

    def extract(self, file_bytes: bytes, filename: str):
        return self.robust_parser.parse_pdf(file_bytes, filename)


class ImageExtractor(BaseExtractor):
    """RAM-safe OCR extractor for PNG, JPG, WEBP, and multi-page TIFF."""

    def __init__(self):
        self.splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=150)

    def extract(self, file_bytes: bytes, filename: str) -> ExtractedDocument:
        Image.MAX_IMAGE_PIXELS = 100_000_000
        nodes: list[ExtractedNode] = []

        with Image.open(io.BytesIO(file_bytes)) as img:
            for page_idx, frame in enumerate(ImageSequence.Iterator(img), start=1):
                # Downscale very large scans to stay comfortably inside Render 512MB RAM
                working = frame.convert("L")
                max_dim = 2200
                if max(working.size) > max_dim:
                    working.thumbnail((max_dim, max_dim))

                page_text = pytesseract.image_to_string(working).strip()
                working.close()

                if page_text:
                    for chunk in self.splitter.split_text(page_text):
                        nodes.append(
                            ExtractedNode(
                                text=chunk,
                                metadata={
                                    "page_number": page_idx,
                                    "page_label": str(page_idx),
                                    "source": filename,
                                    "format": "image",
                                },
                            )
                        )

        if not nodes:
            nodes.append(
                ExtractedNode(
                    text="[No readable text found in image]",
                    metadata={"page_number": 1, "page_label": "1", "source": filename, "format": "image"},
                )
            )
        return ExtractedDocument(filename=filename, nodes=nodes)


class DocxExtractor(BaseExtractor):
    """Zero-dependency, low-RAM OpenXML extractor for Microsoft Word (.docx)."""

    def __init__(self):
        self.splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=150)

    def extract(self, file_bytes: bytes, filename: str) -> ExtractedDocument:
        paragraphs: list[str] = []
        with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
            xml_bytes = zf.read("word/document.xml")
            root = ET.fromstring(xml_bytes)
            ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            for para in root.findall(".//w:p", ns):
                texts = [t.text for t in para.findall(".//w:t", ns) if t.text]
                line = "".join(texts).strip()
                if line:
                    paragraphs.append(line)

        full_text = "\n\n".join(paragraphs).strip() or "[No readable text found in DOCX]"
        chunks = self.splitter.split_text(full_text)
        nodes = [
            ExtractedNode(
                text=chunk,
                metadata={
                    "page_number": idx,
                    "page_label": str(idx),
                    "source": filename,
                    "format": "docx",
                },
            )
            for idx, chunk in enumerate(chunks, start=1)
        ]
        return ExtractedDocument(filename=filename, nodes=nodes)


class XlsxExtractor(BaseExtractor):
    """Zero-dependency, low-RAM OpenXML extractor for Microsoft Excel (.xlsx)."""

    def __init__(self):
        self.splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=150)

    def extract(self, file_bytes: bytes, filename: str) -> ExtractedDocument:
        nodes: list[ExtractedNode] = []
        with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
            shared_strings: list[str] = []
            if "xl/sharedStrings.xml" in zf.namelist():
                ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
                for si in ss_root.iter():
                    if si.tag.endswith("}si") or si.tag == "si":
                        val = "".join(
                            t.text for t in si.iter() if (t.tag.endswith("}t") or t.tag == "t") and t.text
                        )
                        shared_strings.append(val)

            sheet_files = sorted(
                [n for n in zf.namelist() if re.match(r"^xl/worksheets/sheet\d+\.xml$", n)],
                key=lambda s: int(re.search(r"sheet(\d+)\.xml$", s).group(1)),
            )

            for sheet_idx, sheet_path in enumerate(sheet_files, start=1):
                root = ET.fromstring(zf.read(sheet_path))
                rows_text: list[str] = [f"--- Sheet {sheet_idx} ---"]
                for row in root.iter():
                    if not (row.tag.endswith("}row") or row.tag == "row"):
                        continue
                    cell_values: list[str] = []
                    for cell in row:
                        if not (cell.tag.endswith("}c") or cell.tag == "c"):
                            continue
                        cell_type = cell.attrib.get("t", "")
                        val_text = ""
                        for child in cell:
                            if child.tag.endswith("}v") or child.tag == "v":
                                raw = (child.text or "").strip()
                                if cell_type == "s" and raw.isdigit():
                                    idx = int(raw)
                                    val_text = shared_strings[idx] if idx < len(shared_strings) else raw
                                else:
                                    val_text = raw
                            elif child.tag.endswith("}is") or child.tag == "is":
                                val_text = "".join(
                                    t.text
                                    for t in child.iter()
                                    if (t.tag.endswith("}t") or t.tag == "t") and t.text
                                )
                        if val_text:
                            cell_values.append(val_text)
                    if cell_values:
                        rows_text.append(" | ".join(cell_values))

                sheet_body = "\n".join(rows_text).strip()
                if len(rows_text) > 1:
                    for chunk in self.splitter.split_text(sheet_body):
                        nodes.append(
                            ExtractedNode(
                                text=chunk,
                                metadata={
                                    "page_number": sheet_idx,
                                    "page_label": f"Sheet {sheet_idx}",
                                    "source": filename,
                                    "format": "xlsx",
                                },
                            )
                        )

        if not nodes:
            nodes.append(
                ExtractedNode(
                    text="[No readable spreadsheet cells found in XLSX]",
                    metadata={"page_number": 1, "page_label": "Sheet 1", "source": filename, "format": "xlsx"},
                )
            )
        return ExtractedDocument(filename=filename, nodes=nodes)


class PptxExtractor(BaseExtractor):
    """Zero-dependency, low-RAM OpenXML extractor for Microsoft PowerPoint (.pptx)."""

    def __init__(self):
        self.splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=150)

    def extract(self, file_bytes: bytes, filename: str) -> ExtractedDocument:
        nodes: list[ExtractedNode] = []
        with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
            slide_files = sorted(
                [n for n in zf.namelist() if re.match(r"^ppt/slides/slide\d+\.xml$", n)],
                key=lambda s: int(re.search(r"slide(\d+)\.xml$", s).group(1)),
            )

            for slide_idx, slide_path in enumerate(slide_files, start=1):
                root = ET.fromstring(zf.read(slide_path))
                texts = [
                    elem.text.strip()
                    for elem in root.iter()
                    if (elem.tag.endswith("}t") or elem.tag == "t") and elem.text and elem.text.strip()
                ]
                if texts:
                    slide_text = f"Slide {slide_idx}:\n" + "\n".join(texts)
                    for chunk in self.splitter.split_text(slide_text):
                        nodes.append(
                            ExtractedNode(
                                text=chunk,
                                metadata={
                                    "page_number": slide_idx,
                                    "page_label": f"Slide {slide_idx}",
                                    "source": filename,
                                    "format": "pptx",
                                },
                            )
                        )

        if not nodes:
            nodes.append(
                ExtractedNode(
                    text="[No readable slide text found in PPTX]",
                    metadata={"page_number": 1, "page_label": "Slide 1", "source": filename, "format": "pptx"},
                )
            )
        return ExtractedDocument(filename=filename, nodes=nodes)


# Register all 9 supported formats
registry.register("application/pdf", PDFExtractor)
registry.register("text/plain", TextExtractor)
registry.register("image/jpeg", ImageExtractor)
registry.register("image/png", ImageExtractor)
registry.register("image/tiff", ImageExtractor)
registry.register("image/webp", ImageExtractor)
registry.register(
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    DocxExtractor,
)
registry.register(
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    XlsxExtractor,
)
registry.register(
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    PptxExtractor,
)