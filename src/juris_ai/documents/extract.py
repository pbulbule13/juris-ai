"""
Local document text extraction.

Supports PDF, DOCX, and plain text. For PDFs we read the **text layer first**
(most attorney letters are born-digital) and only flag pages with no extractable
text as needing OCR — OCR itself is intentionally deferred in v1 (see plan §11).

Everything here is local and offline.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ExtractionResult:
    text: str
    doc_type: str
    page_count: int = 0
    pages_without_text: list[int] = field(default_factory=list)
    needs_ocr: bool = False
    warnings: list[str] = field(default_factory=list)


def extract_text(data: bytes, filename: str) -> ExtractionResult:
    """Extract text from an uploaded document by extension.

    Raises ``ValueError`` for unsupported types.
    """
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return _extract_pdf(data)
    if lower.endswith(".docx"):
        return _extract_docx(data)
    if lower.endswith((".txt", ".md")):
        return ExtractionResult(text=data.decode("utf-8", errors="replace"), doc_type="txt")
    raise ValueError(
        f"Unsupported file type: {filename!r}. Supported: PDF, DOCX, TXT "
        "(or paste the letter text directly)."
    )


def extract_from_paste(text: str) -> ExtractionResult:
    """Wrap pasted letter text as an extraction result."""
    return ExtractionResult(text=text, doc_type="paste")


def _extract_pdf(data: bytes) -> ExtractionResult:
    import fitz  # PyMuPDF

    parts: list[str] = []
    empty_pages: list[int] = []
    with fitz.open(stream=data, filetype="pdf") as doc:
        for i, page in enumerate(doc, start=1):
            page_text = page.get_text("text").strip()
            if page_text:
                parts.append(page_text)
            else:
                empty_pages.append(i)
        page_count = doc.page_count

    warnings: list[str] = []
    needs_ocr = bool(empty_pages)
    if needs_ocr:
        warnings.append(
            f"{len(empty_pages)} page(s) have no text layer and appear to be scanned. "
            "OCR is not enabled in this version — paste the text of those pages manually."
        )
    return ExtractionResult(
        text="\n\n".join(parts),
        doc_type="pdf",
        page_count=page_count,
        pages_without_text=empty_pages,
        needs_ocr=needs_ocr,
        warnings=warnings,
    )


def _extract_docx(data: bytes) -> ExtractionResult:
    import io

    import docx  # python-docx

    document = docx.Document(io.BytesIO(data))
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
    # Include table cell text (schedules, exhibits) so nothing is silently dropped.
    for table in document.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                paragraphs.append(" | ".join(cells))
    return ExtractionResult(text="\n".join(paragraphs), doc_type="docx")
