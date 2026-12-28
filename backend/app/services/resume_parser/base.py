"""Base parser interface and result model for resume parsing."""

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class ParsedResume:
    """Result of parsing a resume file in memory."""

    title: str | None = None
    parsed_text: str | None = None
    structured_json: dict | None = field(default_factory=dict)
    work_mode_preference: str | None = None
    preferred_locations: list[str] | None = None


class ResumeParser(Protocol):
    """Protocol for resume parsers that operate entirely in memory."""

    def parse(self, file_bytes: bytes, filename: str) -> ParsedResume:
        """Parse raw file bytes into a ParsedResume. Never writes to disk."""
        ...