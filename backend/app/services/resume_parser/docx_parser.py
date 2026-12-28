"""In-memory DOCX resume parser using python-docx.

Never writes raw DOCX bytes to disk -- all parsing happens in memory.
"""

from io import BytesIO

from docx import Document

from app.services.resume_parser.base import ParsedResume, ResumeParser


class DocxParser(ResumeParser):
    """Parse DOCX resumes entirely in memory."""

    def parse(self, file_bytes: bytes, filename: str) -> ParsedResume:
        """Extract text and structure from a DOCX resume in memory."""
        doc = Document(BytesIO(file_bytes))

        text_parts = []
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text)

        full_text = "\n".join(text_parts).strip()

        # Simple heuristics for structured fields
        structured: dict = {}
        if text_parts:
            # First paragraph is often the name/title
            structured["candidate_name"] = text_parts[0]

        return ParsedResume(
            title=None,
            parsed_text=full_text or None,
            structured_json=structured or None,
            work_mode_preference=None,
            preferred_locations=None,
        )