from unittest.mock import Mock

from researchlens.sources.crossref import CrossrefSource
from researchlens.sources.openalex import OpenAlexSource


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_openalex_adapter_normalizes_record():
    session = Mock()
    session.get.return_value = FakeResponse(
        {
            "results": [
                {
                    "title": "A paper on probability",
                    "publication_year": 2024,
                    "doi": "https://doi.org/10.1000/abc",
                    "authorships": [{"author": {"display_name": "Ada Lovelace"}}],
                    "primary_location": {"source": {"display_name": "Example Journal"}},
                    "abstract_inverted_index": {"Probability": [0], "matters.": [1]},
                    "open_access": {"is_oa": True, "oa_url": "https://example.org/paper"},
                    "cited_by_count": 8,
                }
            ]
        }
    )
    works = OpenAlexSource(session=session).search("probability", limit=5)
    assert len(works) == 1
    assert works[0].doi == "10.1000/abc"
    assert works[0].authors == ["Ada Lovelace"]
    assert works[0].abstract == "Probability matters."
    assert works[0].is_open_access is True


def test_crossref_adapter_normalizes_record_and_html_abstract():
    session = Mock()
    session.get.return_value = FakeResponse(
        {
            "message": {
                "items": [
                    {
                        "title": ["A <test> paper"],
                        "author": [{"given": "Ada", "family": "Lovelace"}],
                        "published-print": {"date-parts": [[2021, 5, 1]]},
                        "container-title": ["Journal of Tests"],
                        "publisher": "Example Publisher",
                        "DOI": "10.1000/xyz",
                        "URL": "https://api.crossref.org/works/10.1000/xyz",
                        "abstract": "<jats:p>First &amp; second.</jats:p>",
                    }
                ]
            }
        }
    )
    works = CrossrefSource(session=session).search("test", limit=5)
    assert len(works) == 1
    assert works[0].year == 2021
    assert works[0].abstract == "First & second."
    assert works[0].authors == ["Ada Lovelace"]
