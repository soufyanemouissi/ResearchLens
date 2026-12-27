from researchlens.engine import AcademicSearchEngine, deduplicate_works
from researchlens.models import AcademicWork


class FakeSource:
    def __init__(self, name, records=None, error=None):
        self.name = name
        self.records = records or []
        self.error = error

    def search(self, query, limit=25):
        if self.error:
            raise RuntimeError(self.error)
        return self.records[:limit]


def test_deduplication_merges_source_evidence_by_doi():
    first = AcademicWork(title="An article", doi="10.1000/abc", source="OpenAlex")
    second = AcademicWork(
        title="An article", doi="https://doi.org/10.1000/ABC", source="Crossref", year=2025
    )
    unique = deduplicate_works([first, second])
    assert len(unique) == 1
    assert set(unique[0].sources) == {"OpenAlex", "Crossref"}
    assert unique[0].year == 2025


def test_one_source_failure_does_not_block_other_source():
    valid = AcademicWork(title="Bayesian inference", source="OpenAlex")
    engine = AcademicSearchEngine(
        [FakeSource("OpenAlex", [valid]), FakeSource("Crossref", error="temporary outage")]
    )
    response = engine.search("Bayesian inference")
    assert len(response.works) == 1
    assert "Crossref" in response.source_errors


def test_empty_query_is_rejected():
    engine = AcademicSearchEngine([FakeSource("OpenAlex")])
    try:
        engine.search("   ")
    except ValueError as exc:
        assert "cannot be empty" in str(exc)
    else:
        raise AssertionError("Expected a ValueError for an empty query")


def test_doi_enrichment_fills_missing_authors_and_preserves_sources():
    doi = "10.1017/cbo9780511790423.017"

    incomplete = AcademicWork(
        title="Paradoxes of probability theory",
        authors=[],
        year=2003,
        venue="Probability Theory",
        publisher="Cambridge University Press",
        doi=doi,
        source="Crossref",
        sources=["Crossref"],
        work_type="book-chapter",
    )

    enriched = AcademicWork(
        title="Paradoxes of probability theory",
        authors=["Edwin T. Jaynes"],
        year=2003,
        doi=doi,
        source="OpenAlex",
        sources=["OpenAlex"],
        work_type="book-chapter",
    )

    class OpenAlexLookupSource(FakeSource):
        def __init__(self):
            super().__init__("OpenAlex")

        def get_by_doi(self, requested_doi):
            assert requested_doi == doi
            return enriched

    engine = AcademicSearchEngine([
        FakeSource("Crossref", [incomplete]),
        OpenAlexLookupSource(),
    ])

    response = engine.search("Paradoxes of probability theory", limit=10)

    matches = [
        work for work in response.works
        if work.doi == doi
    ]

    assert len(matches) == 1

    result = matches[0]

    assert result.authors == ["Edwin T. Jaynes"]
    assert set(result.sources) == {"Crossref", "OpenAlex"}
    assert result.work_type == "book-chapter"
    assert result.doi == doi

def test_exact_doi_search_uses_lookup_and_skips_keyword_search():
    doi = "10.1016/b978-0-12-465750-2.50008-2"

    class LookupOnlySource:
        name = "OpenAlex"

        def search(self, query, limit=20):
            raise AssertionError("Keyword search must not run for a DOI.")

        def get_by_doi(self, requested_doi):
            assert requested_doi == doi
            return AcademicWork(
                title="Prehistory of Probability Theory",
                doi=doi,
                source="OpenAlex",
                sources=["OpenAlex"],
            )

    response = AcademicSearchEngine([LookupOnlySource()]).search(
        f"https://doi.org/{doi}"
    )

    assert len(response.works) == 1
    assert response.works[0].doi == doi
    assert response.ranking_status == "Exact DOI lookup"
    assert response.source_counts == {"OpenAlex": 1}
    assert response.source_errors == {}


def test_exact_doi_search_rejects_a_different_doi():
    requested_doi = "10.1016/b978-0-12-465750-2.50008-2"
    returned_doi = "10.1000/different"

    class IncorrectLookupSource:
        name = "Crossref"

        def search(self, query, limit=20):
            raise AssertionError("Keyword search must not run for a DOI.")

        def get_by_doi(self, doi):
            return AcademicWork(
                title="Unrelated record",
                doi=returned_doi,
                source="Crossref",
                sources=["Crossref"],
            )

    response = AcademicSearchEngine([IncorrectLookupSource()]).search(
        requested_doi
    )

    assert response.works == []
    assert response.source_counts == {"Crossref": 0}
    assert response.source_errors == {}


def test_exact_doi_search_isolates_provider_lookup_failure():
    doi = "10.1000/example"

    valid_work = AcademicWork(
        title="A successfully retrieved record",
        doi=doi,
        source="OpenAlex",
        sources=["OpenAlex"],
    )

    class FailedLookupSource(FakeSource):
        def __init__(self):
            super().__init__("Crossref")

        def search(self, query, limit=20):
            raise AssertionError("Keyword search must not run.")

        def get_by_doi(self, requested_doi):
            raise RuntimeError("Temporary provider outage")

    class SuccessfulLookupSource(FakeSource):
        def __init__(self):
            super().__init__("OpenAlex")

        def search(self, query, limit=20):
            raise AssertionError("Keyword search must not run.")

        def get_by_doi(self, requested_doi):
            assert requested_doi == doi
            return valid_work

    engine = AcademicSearchEngine([
        FailedLookupSource(),
        SuccessfulLookupSource(),
    ])

    response = engine.search(doi)

    assert len(response.works) == 1
    assert response.works[0].title == "A successfully retrieved record"
    assert response.source_counts["Crossref"] == 0
    assert response.source_counts["OpenAlex"] == 1
    assert response.source_errors["Crossref DOI lookup"] == (
        "RuntimeError: Temporary provider outage"
    )
