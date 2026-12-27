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

def test_metadata_check_with_doi_without_crossref():
    work = AcademicWork(
        title="A paper",
        doi="10.1000/example",
        sources=["OpenAlex"],
    )

    result = check_metadata(work)

    assert result.doi_present is True
    assert result.doi_format_plausible is True
    assert result.crossref_source_present is False
    assert "registry match was not established" in result.note

def test_metadata_check_rejects_implausible_doi_format():
    work = AcademicWork(
        title="A paper",
        doi="not-a-valid-doi",
    )

    result = check_metadata(work)

    assert result.doi_present is True
    assert result.doi_format_plausible is False
    assert "format did not pass" in result.note

def test_metadata_check_without_doi():
    work = AcademicWork(
        title="A paper without a DOI",
    )

    result = check_metadata(work)

    assert result.doi_present is False
    assert result.doi_format_plausible is False
    assert "No DOI was supplied" in result.note

def test_bibtex_exports_publisher_url_and_special_characters():
    work = AcademicWork(
        title=r"Research & Analysis 50% $5 #1 _ {draft} \ appendix",
        authors=["Ada Lovelace"],
        year=2025,
        venue="Journal & Review",
        publisher="Example Publisher",
        doi="10.1000/example",
        url="https://example.org/paper",
    )

    output = works_to_bibtex([work])

    assert r"Research \& Analysis 50\% \$5 \#1 \_ \{draft\} \textbackslash{} appendix" in output
    assert "publisher = {Example Publisher}" in output
    assert "url = {https://example.org/paper}" in output

def test_bibtex_exports_minimal_record_without_optional_fields():
    work = AcademicWork(
        title="!!!",
        authors=[],
        year=None,
        venue=None,
        publisher=None,
        doi=None,
        url=None,
    )

    output = works_to_bibtex([work])

    assert output.startswith("@misc{unknownndwork1,")
    assert "title = {!!!}" in output
    assert "author =" not in output
    assert "year =" not in output
    assert "journal =" not in output
    assert "publisher =" not in output
    assert "doi =" not in output
    assert "url =" not in output
