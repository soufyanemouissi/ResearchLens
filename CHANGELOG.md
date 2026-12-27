# Changelog

## Unreleased

- Added exact DOI lookup through OpenAlex and Crossref.
- Added strict normalized DOI matching to reject unrelated records.
- Added cross-provider enrichment for records with missing author metadata.
- Added automated tests for exact DOI lookup and DOI mismatch rejection.


## 0.1.0 — 2026-12-27

- Initial Streamlit web interface.
- OpenAlex and Crossref metadata adapters.
- Parallel multi-source search and source-failure isolation.
- DOI/title-year deduplication and normalized metadata model.
- TF-IDF relevance ranking with metadata completeness and source corroboration.
- Optional Sentence Transformers semantic reranking.
- Conservative metadata checks and CSV/BibTeX exports.
- Unit tests and GitHub Actions workflow.
