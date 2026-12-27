from researchlens.models import AcademicWork
from researchlens.ranking import rank_works


def test_ranker_places_more_relevant_record_first():
    works = [
        AcademicWork(title="A study of ocean currents", abstract="Marine climate patterns."),
        AcademicWork(title="Statistical learning theory", abstract="Learning algorithms and estimation."),
    ]
    ranked, status = rank_works("statistical learning", works)
    assert ranked[0].title == "Statistical learning theory"
    assert "TF-IDF" in status
    assert ranked[0].relevance_score >= ranked[1].relevance_score


def test_ranker_handles_empty_vocabulary():
    works = [AcademicWork(title="!!!")]
    ranked, _ = rank_works("!!!", works)
    assert len(ranked) == 1
