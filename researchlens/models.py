"""Shared domain models used by source adapters and the search engine."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class AcademicWork:
    """A normalized scholarly-work record; missing metadata stays empty."""

    title: str
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    venue: str | None = None
    publisher: str | None = None
    doi: str | None = None
    url: str | None = None
    abstract: str | None = None
    source: str = "unknown"
    sources: list[str] = field(default_factory=list)
    cited_by_count: int | None = None
    is_open_access: bool | None = None
    open_access_url: str | None = None
    work_type: str | None = None
    relevance_score: float = 0.0
    semantic_score: float | None = None

    def __post_init__(self) -> None:
        self.title = (self.title or "Untitled record").strip()
        self.authors = [name.strip() for name in self.authors if name and name.strip()]
        self.sources = list(dict.fromkeys(self.sources or [self.source]))
        self.source = self.sources[0] if self.sources else self.source
        if self.doi:
            self.doi = normalize_doi(self.doi)

    @property
    def searchable_text(self) -> str:
        """Text fields used for local relevance ranking."""
        return " ".join(
            part
            for part in [
                self.title,
                self.abstract or "",
                self.venue or "",
                self.publisher or "",
                " ".join(self.authors),
            ]
            if part
        )


def normalize_doi(value: str | None) -> str | None:
    """Return a DOI without resolver prefixes, or None for an empty value."""
    if not value:
        return None
    cleaned = value.strip()
    for prefix in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "doi:"):
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix) :]
            break
    cleaned = cleaned.strip().rstrip(".,; ")
    return cleaned.lower() or None
