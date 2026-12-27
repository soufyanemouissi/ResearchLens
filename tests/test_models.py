from researchlens.models import AcademicWork, normalize_doi


def test_normalize_doi_removes_resolver_prefix_and_lowercases():
    assert normalize_doi("https://doi.org/10.1000/ABC.DEF") == "10.1000/abc.def"


def test_work_defaults_and_searchable_text():
    work = AcademicWork(title="  A Statistical Model  ", authors=[" Ada Lovelace "])
    assert work.title == "A Statistical Model"
    assert work.sources == ["unknown"]
    assert "Ada Lovelace" in work.searchable_text
