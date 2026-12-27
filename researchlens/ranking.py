"""Local relevance ranking with an optional neural semantic component."""

from __future__ import annotations

from collections.abc import Sequence

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from researchlens.models import AcademicWork


SEMANTIC_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def rank_works(
    query: str,
    works: Sequence[AcademicWork],
    use_semantic: bool = False,
) -> tuple[list[AcademicWork], str]:
    """Rank works by TF-IDF relevance, metadata coverage and source corroboration.

    When requested and installed, Sentence Transformers contributes a semantic
    similarity score. If unavailable, ranking safely falls back to lexical mode
    and returns an explanatory status string.
    """
    if not works:
        return [], "No records to rank."

    corpus = [work.searchable_text or work.title for work in works]
    lexical_scores = _lexical_scores(query, corpus)
    semantic_scores: list[float] | None = None
    status = "Hybrid ranking: source fusion + TF-IDF + metadata completeness."

    if use_semantic:
        try:
            semantic_scores = _semantic_scores(query, corpus)
            status = f"Hybrid ranking: TF-IDF + neural semantic similarity ({SEMANTIC_MODEL_NAME})."
        except Exception as exc:  # Optional feature must never break ordinary search.
            status = (
                "Neural semantic ranking unavailable; used TF-IDF fallback. "
                f"Details: {type(exc).__name__}: {exc}"
            )

    for index, work in enumerate(works):
        work.relevance_score = lexical_scores[index]
        if semantic_scores is not None:
            work.semantic_score = semantic_scores[index]
            score = (
                0.48 * lexical_scores[index]
                + 0.32 * semantic_scores[index]
                + 0.12 * _metadata_completeness(work)
                + 0.08 * _source_corroboration(work)
            )
        else:
            work.semantic_score = None
            score = (
                0.72 * lexical_scores[index]
                + 0.18 * _metadata_completeness(work)
                + 0.10 * _source_corroboration(work)
            )
        work.relevance_score = round(float(score), 6)

    ordered = sorted(works, key=lambda item: item.relevance_score, reverse=True)
    return ordered, status


def _lexical_scores(query: str, corpus: list[str]) -> list[float]:
    try:
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        matrix = vectorizer.fit_transform([query, *corpus])
        raw = cosine_similarity(matrix[0:1], matrix[1:]).ravel().tolist()
        return [float(value) for value in raw]
    except ValueError:
        return [0.0] * len(corpus)


def _semantic_scores(query: str, corpus: list[str]) -> list[float]:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise RuntimeError(
            "Install the optional extra with `pip install -e '.[semantic]'` "
            "to enable neural semantic ranking."
        ) from exc

    model = SentenceTransformer(SEMANTIC_MODEL_NAME)
    embeddings = model.encode([query, *corpus], normalize_embeddings=True)
    similarities = cosine_similarity(embeddings[0:1], embeddings[1:]).ravel()
    return [max(0.0, float(value)) for value in similarities]


def _metadata_completeness(work: AcademicWork) -> float:
    fields = [work.authors, work.year, work.venue, work.publisher, work.doi, work.url]
    present = sum(bool(value) for value in fields)
    return present / len(fields)


def _source_corroboration(work: AcademicWork) -> float:
    """Score source overlap, not scientific validity."""
    return min(len(set(work.sources)) / 2.0, 1.0)
