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
