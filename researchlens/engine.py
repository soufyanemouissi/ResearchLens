"""Multi-source search orchestration, error isolation and deduplication."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
import re

from researchlens.models import AcademicWork, normalize_doi
from researchlens.ranking import rank_works
from researchlens.sources import CrossrefSource, OpenAlexSource
from researchlens.sources.base import AcademicSource


@dataclass(slots=True)
class SearchResponse:
    query: str
    works: list[AcademicWork] = field(default_factory=list)
    source_counts: dict[str, int] = field(default_factory=dict)
    source_errors: dict[str, str] = field(default_factory=dict)
    ranking_status: str = ""


class AcademicSearchEngine:
    """Search selected academic providers in parallel and merge normalized data."""

    def __init__(self, sources: list[AcademicSource] | None = None) -> None:
        self.sources = sources or [OpenAlexSource(), CrossrefSource()]

    def search(
        self,
        query: str,
        limit: int = 20,
        use_semantic: bool = False,
    ) -> SearchResponse:
        query = query.strip()
        if not query:
            raise ValueError("Search query cannot be empty.")

        limit = min(max(int(limit), 1), 100)
        response = SearchResponse(query=query)

        normalized_query = normalize_doi(query)
        is_doi = bool(
            normalized_query
            and re.fullmatch(r"10\.\d{4,9}/\S+", normalized_query)
        )

        if is_doi:
            gathered: list[AcademicWork] = []

            with ThreadPoolExecutor(
                max_workers=max(1, len(self.sources))
            ) as executor:
                futures = {}

                for source in self.sources:
                    lookup = getattr(source, "get_by_doi", None)

                    if not callable(lookup):
                        response.source_counts[source.name] = 0
                        response.source_errors[
                            f"{source.name} DOI lookup"
                        ] = "Exact DOI lookup is not supported."
                        continue

                    futures[executor.submit(
                        lookup, normalized_query
                    )] = source

                for future in as_completed(futures):
                    source = futures[future]
                    try:
                        candidate = future.result()

                        if (
                            candidate is not None
                            and candidate.doi
                            and normalize_doi(candidate.doi) == normalized_query
                        ):
                            gathered.append(candidate)
                            response.source_counts[source.name] = 1
                        else:
                            response.source_counts[source.name] = 0

                    except Exception as exc:
                        response.source_counts[source.name] = 0
                        response.source_errors[
                            f"{source.name} DOI lookup"
                        ] = f"{type(exc).__name__}: {exc}"

            response.works = deduplicate_works(gathered)[:limit]
            response.ranking_status = "Exact DOI lookup"
            return response

        gathered: list[AcademicWork] = []

        with ThreadPoolExecutor(max_workers=max(1, len(self.sources))) as executor:
            futures = {
                executor.submit(source.search, query, limit): source
                for source in self.sources
            }

            for future in as_completed(futures):
                source = futures[future]
                try:
                    items = future.result()
                    response.source_counts[source.name] = len(items)
                    gathered.extend(items)
                except Exception as exc:
                    response.source_counts[source.name] = 0
                    response.source_errors[source.name] = (
                        f"{type(exc).__name__}: {exc}"
                    )

        merged = deduplicate_works(gathered)

        # DOI-based metadata enrichment for records with missing authors.
        enrichment_records: list[AcademicWork] = []
        checked_dois: set[str] = set()

        for work in merged:
            normalized_doi = normalize_doi(work.doi) if work.doi else ""

            if work.authors or not normalized_doi:
                continue

            if normalized_doi in checked_dois:
                continue

            checked_dois.add(normalized_doi)

            known_sources = set(work.sources or [])
            if work.source:
                known_sources.add(work.source)

            for source in self.sources:
                if source.name in known_sources:
                    continue

                lookup = getattr(source, "get_by_doi", None)
                if not callable(lookup):
                    continue

                try:
                    candidate = lookup(work.doi)

                    if candidate is None or not candidate.doi:
                        continue

                    candidate_doi = normalize_doi(candidate.doi)

                    if candidate_doi != normalized_doi:
                        continue

                    enrichment_records.append(candidate)
                    break

                except Exception as exc:
                    response.source_errors[
                        f"{source.name} DOI lookup"
                    ] = f"{type(exc).__name__}: {exc}"

        if enrichment_records:
            merged = deduplicate_works(merged + enrichment_records)

        # Always rank and return results, even when no enrichment was needed.
        ranked, status = rank_works(
            query,
            merged,
            use_semantic=use_semantic,
        )
        response.works = ranked[:limit]
        response.ranking_status = status

        return response


def deduplicate_works(works: list[AcademicWork]) -> list[AcademicWork]:
    """Merge duplicates by normalized DOI, then conservative title/year key."""
    unique: dict[str, AcademicWork] = {}
    for work in works:
        key = _dedupe_key(work)
        if key not in unique:
            unique[key] = work
            continue
        unique[key] = _merge_records(unique[key], work)
    return list(unique.values())


def _dedupe_key(work: AcademicWork) -> str:
    if work.doi:
        return f"doi:{normalize_doi(work.doi)}"
    title = re.sub(r"[^a-z0-9]+", " ", work.title.lower()).strip()
    year = str(work.year) if work.year else "unknown-year"
    return f"title:{title}:{year}"


def _merge_records(first: AcademicWork, second: AcademicWork) -> AcademicWork:
    """Keep non-empty metadata while preserving the origins of both records."""
    merged = AcademicWork(
        title=_prefer(first.title, second.title),
        authors=first.authors or second.authors,
        year=first.year or second.year,
        venue=first.venue or second.venue,
        publisher=first.publisher or second.publisher,
        doi=first.doi or second.doi,
        url=first.url or second.url,
        abstract=first.abstract or second.abstract,
        source=first.source,
        sources=list(dict.fromkeys(first.sources + second.sources)),
        cited_by_count=max(
            [value for value in [first.cited_by_count, second.cited_by_count] if value is not None],
            default=None,
        ),
        is_open_access=(
            first.is_open_access
            if first.is_open_access is not None
            else second.is_open_access
        ),
        open_access_url=first.open_access_url or second.open_access_url,
        work_type=first.work_type or second.work_type,
        relevance_score=max(first.relevance_score, second.relevance_score),
    )
    return merged


def _prefer(first: str | None, second: str | None) -> str:
    return first if first and first != "Untitled record" else (second or "Untitled record")
