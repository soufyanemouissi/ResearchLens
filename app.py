"""Streamlit web interface for ResearchLens."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from researchlens.engine import AcademicSearchEngine
from researchlens.exporters import works_to_bibtex, works_to_csv
from researchlens.verification import check_metadata


def _publication_type_label(work_type: str | None) -> str:
    normalized = (work_type or "").strip().lower().replace("_", "-")
    labels = {
        "book-chapter": "Book chapter",
        "journal-article": "Journal article",
        "proceedings-article": "Conference paper",
        "book": "Book",
        "posted-content": "Preprint / posted content",
        "report": "Report",
        "dissertation": "Dissertation",
        "dataset": "Dataset",
    }
    return labels.get(
        normalized,
        normalized.replace("-", " ").title() if normalized else "Not specified",
    )


def _container_label(work_type: str | None) -> str:
    normalized = (work_type or "").strip().lower().replace("_", "-")
    if normalized in {"book-chapter", "book"}:
        return "Book title"
    if normalized == "journal-article":
        return "Journal"
    if normalized == "proceedings-article":
        return "Proceedings"
    return "Container / source"

st.set_page_config(
    page_title="ResearchLens | Academic Search",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1250px;}
      .rl-muted {color: #64748b; font-size: 0.92rem;}
      .rl-card {padding: 0.8rem 1rem; border: 1px solid rgba(128,128,128,.25);
                border-radius: 12px; margin-bottom: .7rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🔎 ResearchLens")
st.caption("Academic discovery across trusted scholarly metadata sources")
st.write(
    "Search scholarly records, compare metadata from multiple providers, and export "
    "references. ResearchLens reports source evidence; it does not certify scientific truth."
)

with st.sidebar:
    st.header("Search settings")
    selected_sources = st.multiselect(
        "Metadata sources",
        options=["OpenAlex", "Crossref"],
        default=["OpenAlex", "Crossref"],
    )
    result_limit = st.slider("Maximum results", min_value=5, max_value=50, value=20, step=5)
    use_semantic = st.checkbox(
        "Enable neural semantic reranking (optional)",
        value=False,
        help=(
            "Requires the optional sentence-transformers package and downloads "
            "a model the first time it is used. Without it, ResearchLens uses TF-IDF ranking."
        ),
    )
    st.divider()
    st.caption("Version 0.2.0 · OpenAlex + Crossref")
    st.caption("Search results depend on provider coverage and API availability.")

with st.form("research_search_form"):
    query = st.text_input(
        "Research topic or keywords",
        placeholder="e.g. statistical learning for partial differential equations",
    )
    submitted = st.form_submit_button("Search academic literature", type="primary", use_container_width=True)

if submitted:
    if not query.strip():
        st.warning("Enter a topic or keywords before searching.")
    elif not selected_sources:
        st.warning("Select at least one metadata source in the sidebar.")
    else:
        from researchlens.sources import CrossrefSource, OpenAlexSource

        source_map = {
            "OpenAlex": OpenAlexSource,
            "Crossref": CrossrefSource,
        }
        engine = AcademicSearchEngine([source_map[name]() for name in selected_sources])
        with st.spinner("Searching scholarly metadata providers..."):
            result = engine.search(query, limit=result_limit, use_semantic=use_semantic)
        st.session_state["last_result"] = result
        st.session_state["last_query"] = query.strip()

result = st.session_state.get("last_result")
if result:
    st.divider()
    st.subheader(f"Results for: {st.session_state.get('last_query', result.query)}")
    metric_cols = st.columns(3)
    metric_cols[0].metric("Unique records", len(result.works))
    metric_cols[1].metric("Sources responding", sum(count > 0 for count in result.source_counts.values()))
    metric_cols[2].metric("Providers queried", len(result.source_counts))
    st.caption(result.ranking_status)

    with st.expander("Provider diagnostics", expanded=bool(result.source_errors)):
        for source_name, count in result.source_counts.items():
            st.write(f"**{source_name}:** {count} records")
        for source_name, error in result.source_errors.items():
            st.warning(f"{source_name} could not be queried: {error}")

    if not result.works:
        st.info("No records were returned. Try broader keywords or search again later.")
    else:
        table_rows = []
        for index, work in enumerate(result.works, start=1):
            table_rows.append(
                {
                    "#": index,
                    "Title": work.title,
                    "Authors": ", ".join(work.authors[:4]),
                    "Year": work.year or "—",
                    "Publication type": _publication_type_label(work.work_type),
                    "Container / source": work.venue or "—",
                    "Sources": ", ".join(work.sources),
                    "Citations (provider count)": work.cited_by_count if work.cited_by_count is not None else "—",
                    "Open access": (
                        "Yes" if work.is_open_access is True else
                        "No" if work.is_open_access is False else "Unknown"
                    ),
                }
            )
        st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

        st.subheader("Record details")
        for index, work in enumerate(result.works, start=1):
            label = f"{index}. {work.title} ({work.year or 'year unknown'})"
            with st.expander(label):
                if work.authors:
                    st.write("**Authors:** " + "; ".join(work.authors))
                st.write("**Publication type:** " + _publication_type_label(work.work_type))
                if work.venue:
                    st.write(f"**{_container_label(work.work_type)}:** " + work.venue)
                if work.publisher:
                    st.write("**Publisher:** " + work.publisher)
                st.write("**Metadata sources:** " + ", ".join(work.sources))
                st.write(f"**Relevance score:** {work.relevance_score:.3f}")
                if work.semantic_score is not None:
                    st.write(f"**Semantic similarity:** {work.semantic_score:.3f}")
                if work.cited_by_count is not None:
                    st.write(f"**Cited-by count reported by OpenAlex:** {work.cited_by_count}")
                if work.is_open_access is not None:
                    st.write(f"**Open access flag reported by OpenAlex:** {work.is_open_access}")
                if work.doi:
                    st.write(f"**DOI:** [{work.doi}](https://doi.org/{work.doi})")
                if work.url:
                    st.write(f"**Record / landing page:** {work.url}")
                if work.open_access_url:
                    st.write(f"**Open-access location reported by OpenAlex:** {work.open_access_url}")
                if work.abstract:
                    st.write("**Abstract:**")
                    st.write(work.abstract)
                check = check_metadata(work)
                st.write(
                    f"**Metadata completeness:** {check.fields_present}/{check.fields_checked} fields"
                )
                st.caption(check.note)

        export_cols = st.columns(2)
        export_cols[0].download_button(
            "Download CSV",
            data=works_to_csv(result.works).encode("utf-8-sig"),
            file_name="researchlens-results.csv",
            mime="text/csv",
            use_container_width=True,
        )
        bibtex = works_to_bibtex(result.works)
        export_cols[1].download_button(
            "Download BibTeX",
            data=bibtex.encode("utf-8"),
            file_name="researchlens-references.bib",
            mime="application/x-bibtex",
            use_container_width=True,
        )

st.divider()
st.caption(
    "ResearchLens is a research discovery aid. A DOI or database record confirms metadata registration "
    "or presence only; it does not establish correctness, peer-review quality, journal reputation, "
    "or absence of retraction. Always inspect the publisher's version and relevant notices."
)
