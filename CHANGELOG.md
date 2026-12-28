# Changelog

## Unreleased

## 0.2.0 — 2026-12-28

- Added exact DOI lookup through OpenAlex and Crossref.
- Added strict normalized DOI matching to reject unrelated provider records.
- Added cross-provider enrichment for records with missing author metadata.
- Improved isolation and reporting of provider DOI lookup failures.
- Expanded the automated test suite to 40 tests.
- Reached 99% measured test coverage, including branch coverage.
- Modernized MIT license metadata using SPDX and PEP 639-compatible configuration.
- Updated README, architecture documentation, citation metadata and interface version.
- Successfully built the wheel and source distribution and tested wheel installation.

## 0.1.0 — 2026-12-27

- Initial Streamlit web interface.
- OpenAlex and Crossref metadata adapters.
- Parallel multi-source search and source-failure isolation.
- DOI/title-year deduplication and normalized metadata model.
- TF-IDF relevance ranking with metadata completeness and source corroboration.
- Optional Sentence Transformers semantic reranking.
- Conservative metadata checks and CSV/BibTeX exports.
- Unit tests and GitHub Actions workflow.
