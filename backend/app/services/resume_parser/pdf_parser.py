"""In-memory PDF resume parser using pdfplumber.

Never writes raw PDF bytes to disk -- all parsing happens in memory.
"""

from io import BytesIO

import pdfplumber

from app.services.resume_parser.base import ParsedResume, ResumeParser


class PdfParser(ResumeParser):
    """Parse PDF resumes entirely in memory."""

    def parse(self, file_bytes: bytes, filename: str) -> ParsedResume:
        """Extract text and structure from a PDF resume in memory."""
        text_parts = []
        structured: dict = {}

        with pdfplumber.open(BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                text_parts.append(page_text)

        full_text = "\n".join(text_parts).strip()

        # Simple heuristics for structured fields
        if text_parts:
            first_page = text_parts[0].split("\n")
            # First non-empty line is often the name/title
            for line in first_page:
                stripped = line.strip()
                if stripped:
                    structured["candidate_name"] = stripped
                    break

        return ParsedResume(
            title=None,
            parsed_text=full_text or None,
            structured_json=structured or None,
            work_mode_preference=None,
            preferred_locations=None,
        )