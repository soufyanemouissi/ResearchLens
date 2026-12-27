"""Crossref REST API adapter."""

from __future__ import annotations

import html
import re
from typing import Any

import requests

from researchlens.config import settings
from researchlens.models import AcademicWork, normalize_doi
from researchlens.sources.base import create_session


class CrossrefSource:
    """Retrieve DOI-registration metadata from the Crossref Works endpoint."""

    name = "Crossref"
    endpoint = "https://api.crossref.org/works"

    def __init__(
        self,
        contact_email: str | None = None,
        timeout: float | None = None,
        session: requests.Session | None = None,
    ) -> None:
        self.contact_email = (
            contact_email
            if contact_email is not None
            else settings.contact_email
        )
        self.timeout = timeout or settings.request_timeout_seconds
        self.session = session or create_session(settings.user_agent)

    def search(
        self,
        query: str,
        limit: int = 25,
    ) -> list[AcademicWork]:
        if not query.strip():
            return []

        params: dict[str, Any] = {
            "query": query.strip(),
            "rows": min(max(limit, 1), 1000),
        }

        if self.contact_email:
            params["mailto"] = self.contact_email

        response = self.session.get(
            self.endpoint,
            params=params,
            timeout=self.timeout,
        )
        response.raise_for_status()

        message = (response.json().get("message") or {})

        return [
            record
            for item in message.get("items", [])
            if (record := self._to_work(item)) is not None
        ]

    def get_by_doi(self, doi: str) -> AcademicWork | None:
        """Retrieve one exact Crossref record by DOI."""
        normalized_doi = normalize_doi(doi)

        if not normalized_doi:
            return None

        url = f"{self.endpoint}/{normalized_doi}"

        params: dict[str, Any] = {}
        if self.contact_email:
            params["mailto"] = self.contact_email

        response = self.session.get(
            url,
            params=params,
            timeout=self.timeout,
        )

        if response.status_code == 404:
            return None

        response.raise_for_status()
        item = response.json().get("message") or {}

        return self._to_work(item)

    @staticmethod
    def _to_work(item: dict[str, Any]) -> AcademicWork | None:
        titles = item.get("title") or []
        title = titles[0] if titles else None

        if not title:
            return None

        authors = []
        for author in item.get("author") or []:
            full_name = " ".join(
                part
                for part in [author.get("given"), author.get("family")]
                if part
            )
            if full_name:
                authors.append(full_name)

        venue_list = item.get("container-title") or []
        year = _extract_year(item)

        return AcademicWork(
            title=title,
            authors=authors,
            year=year,
            venue=venue_list[0] if venue_list else None,
            publisher=item.get("publisher"),
            doi=item.get("DOI"),
            url=item.get("URL"),
            abstract=_clean_abstract(item.get("abstract")),
            source=CrossrefSource.name,
            work_type=item.get("type"),
            relevance_score=0.85,
        )


def _extract_year(item: dict[str, Any]) -> int | None:
    for field_name in (
        "published-print",
        "published-online",
        "issued",
        "created",
    ):
        date_parts = (item.get(field_name) or {}).get("date-parts") or []

        if (
            date_parts
            and date_parts[0]
            and isinstance(date_parts[0][0], int)
        ):
            return date_parts[0][0]

    return None


def _clean_abstract(value: str | None) -> str | None:
    if not value:
        return None

    without_tags = re.sub(r"<[^>]+>", " ", value)
    cleaned = html.unescape(without_tags)

    return re.sub(r"\s+", " ", cleaned).strip() or None
