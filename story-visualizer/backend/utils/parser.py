from __future__ import annotations

from io import BytesIO
from pathlib import Path


def parse_file_bytes(filename: str, data: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        text = _parse_pdf_bytes(data)
    elif suffix in {".txt", ".md"}:
        text = data.decode("utf-8", errors="ignore")
    else:
        raise ValueError("Unsupported file type. Upload a PDF or plain text file.")

    return text.strip()


def _parse_pdf_bytes(data: bytes) -> str:
    errors: list[str] = []

    try:
        import fitz  # type: ignore

        doc = fitz.open(stream=data, filetype="pdf")
        pages = [page.get_text("text") for page in doc]
        doc.close()
        text = "\n".join(pages).strip()
        if text:
            return text
    except Exception as exc:  # noqa: BLE001
        errors.append(f"PyMuPDF failed: {exc}")

    try:
        import pdfplumber  # type: ignore

        with pdfplumber.open(BytesIO(data)) as pdf:
            pages = [(page.extract_text() or "") for page in pdf.pages]
        text = "\n".join(pages).strip()
        if text:
            return text
    except Exception as exc:  # noqa: BLE001
        errors.append(f"pdfplumber failed: {exc}")

    if errors:
        raise ValueError(f"Could not parse PDF content. {' | '.join(errors)}")
    raise ValueError("Could not parse PDF content.")
