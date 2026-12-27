from researchlens.exporters import works_to_bibtex, works_to_csv
from researchlens.models import AcademicWork
from researchlens.verification import check_metadata


def test_csv_and_bibtex_exports():
    work = AcademicWork(
        title="Probability & Statistics",
        authors=["Ada Lovelace"],
        year=2024,
        venue="Journal of Tests",
        doi="10.1000/abc",
    )
    csv_text = works_to_csv([work])
    bibtex = works_to_bibtex([work])
    assert "Probability & Statistics" in csv_text
    assert "@article" in bibtex
    assert r"Probability \& Statistics" in bibtex


def test_metadata_check_does_not_call_a_record_scientifically_valid():
    work = AcademicWork(
        title="A paper", doi="10.1000/example", source="Crossref", sources=["Crossref"]
    )
    result = check_metadata(work)
    assert result.doi_format_plausible is True
    assert result.crossref_source_present is True
    assert "not a peer-review" in result.note
