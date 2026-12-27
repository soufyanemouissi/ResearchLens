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

def test_ranker_handles_empty_records():
    ranked, status = rank_works("probability", [])

    assert ranked == []
    assert status == "No records to rank."

def test_ranker_uses_semantic_scores(monkeypatch):
    import sys
    from types import SimpleNamespace

    class FakeSentenceTransformer:
        def __init__(self, model_name):
            self.model_name = model_name

        def encode(self, texts, normalize_embeddings=True):
            assert len(texts) == 3
            assert normalize_embeddings is True
            return [
                [1.0, 0.0],
                [1.0, 0.0],
                [0.0, 1.0],
            ]

    fake_module = SimpleNamespace(
        SentenceTransformer=FakeSentenceTransformer
    )

    monkeypatch.setitem(
        sys.modules,
        "sentence_transformers",
        fake_module,
    )

    works = [
        AcademicWork(title="Probability theory"),
        AcademicWork(title="Ocean currents"),
    ]

    ranked, status = rank_works(
        "probability theory",
        works,
        use_semantic=True,
    )

    assert "neural semantic similarity" in status
    assert ranked[0].semantic_score == 1.0
    assert ranked[1].semantic_score == 0.0

def test_ranker_falls_back_when_semantic_ranking_fails(monkeypatch):
    import researchlens.ranking as ranking_module

    def unavailable_model(query, corpus):
        raise RuntimeError("Simulated model failure")

    monkeypatch.setattr(
        ranking_module,
        "_semantic_scores",
        unavailable_model,
    )

    works = [
        AcademicWork(title="Probability theory"),
    ]

    ranked, status = rank_works(
        "probability",
        works,
        use_semantic=True,
    )

    assert len(ranked) == 1
    assert "TF-IDF fallback" in status
    assert "Simulated model failure" in status
    assert ranked[0].semantic_score is None

def test_semantic_ranking_reports_missing_optional_dependency(monkeypatch):
    import builtins
    import pytest

    from researchlens.ranking import _semantic_scores

    original_import = builtins.__import__

    def import_without_transformers(name, *args, **kwargs):
        if name == "sentence_transformers":
            raise ImportError("Optional package not installed")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(
        builtins,
        "__import__",
        import_without_transformers,
    )

    with pytest.raises(RuntimeError, match="Install the optional extra"):
        _semantic_scores("probability", ["probability theory"])
