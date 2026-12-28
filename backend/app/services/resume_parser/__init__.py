"""In-memory resume parser package.

Parses PDF and DOCX resumes entirely in memory -- raw files are never
written to disk.
"""
from app.services.resume_parser.base import ResumeParser, ParsedResume
from app.services.resume_parser.pdf_parser import PdfParser
from app.services.resume_parser.docx_parser import DocxParser

__all__ = [
    "ResumeParser",
    "ParsedResume",
    "PdfParser",
    "DocxParser",
    "get_parser_for_filename",
]


def get_parser_for_filename(filename: str) -> ResumeParser | None:
    """Return the appropriate parser for a given filename, or None if unsupported."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return PdfParser()
    if lower.endswith(".docx"):
        return DocxParser()
    return None