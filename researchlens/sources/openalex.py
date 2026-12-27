"""OpenAlex works API adapter."""

from __future__ import annotations

from typing import Any

import requests

from researchlens.config import settings
from researchlens.models import AcademicWork, normalize_doi
from researchlens.sources.base import create_session


class OpenAlexSource:
    """Retrieve scholarly-work metadata from the OpenAlex Works endpoint."""

    name = "OpenAlex"
    endpoint = "https://api.openalex.org/works"

    def __init__(
        self,
        api_key: str | None = None,
        timeout: float | None = None,
        session: requests.Session | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else settings.openalex_api_key
        self.timeout = timeout or settings.request_timeout_seconds
        self.session = session or create_session(settings.user_agent)

    def search(self, query: str, limit: int = 25) -> list[AcademicWork]:
        if not query.strip():
            return []
        params: dict[str, Any] = {"search": query.strip(), "per_page": min(max(limit, 1), 100)}
        if self.api_key:
            params["api_key"] = self.api_key
        response = self.session.get(self.endpoint, params=params, timeout=self.timeout)
        response.raise_for_status()
        payload = response.json()
        return [
            record
            for item in payload.get("results", [])
            if (record := self._to_work(item)) is not None
        ]

    def get_by_doi(self, doi: str) -> AcademicWork | None:
        """Retrieve one OpenAlex record using its DOI."""
        normalized_doi = normalize_doi(doi)
        if not normalized_doi:
            return None

        params: dict[str, Any] = {
            "filter": f"doi:{normalized_doi}",
            "per_page": 1,
        }

        if self.api_key:
            params["api_key"] = self.api_key

        response = self.session.get(
            self.endpoint,
            params=params,
            timeout=self.timeout,
        )
        response.raise_for_status()

        results = response.json().get("results") or []
        if not results:
            return None

        return self._to_work(results[0])

    @staticmethod
    def _to_work(item: dict[str, Any]) -> AcademicWork | None:
        title = item.get("title")
        if not title:
            return None

        authors = []
        for authorship in item.get("authorships") or []:
            author = (authorship.get("author") or {}).get("display_name")
            if author:
                authors.append(author)

        primary_source = (
            ((item.get("primary_location") or {}).get("source")) or {}
        )
        open_access = item.get("open_access") or {}
        return AcademicWork(
            title=title,
            authors=authors,
            year=item.get("publication_year"),
            venue=primary_source.get("display_name"),
            publisher=primary_source.get("host_organization_name"),
            doi=item.get("doi"),
            url=(item.get("primary_location") or {}).get("landing_page_url")
            or item.get("id"),
            abstract=_reconstruct_abstract(item.get("abstract_inverted_index")),
            source=OpenAlexSource.name,
            cited_by_count=item.get("cited_by_count"),
            is_open_access=open_access.get("is_oa"),
            open_access_url=open_access.get("oa_url"),
            work_type=item.get("type"),
            relevance_score=1.0,
        )


def _reconstruct_abstract(index: dict[str, list[int]] | None) -> str | None:
    """Reconstruct OpenAlex's abstract inverted index, when it is available."""
    if not index:
        return None
    positions: dict[int, str] = {}
    for word, offsets in index.items():
        for offset in offsets:
            positions[offset] = word
    return " ".join(positions[position] for position in sorted(positions)) or None
