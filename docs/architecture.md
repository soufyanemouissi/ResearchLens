# ResearchLens architecture (v0.1.0)

## Request flow

1. Streamlit captures a topic and selected metadata providers.
2. `AcademicSearchEngine` queries provider adapters concurrently.
3. Each adapter maps provider-specific JSON into `AcademicWork`.
4. The engine isolates provider failures and merges duplicate records by DOI, or by normalized title plus year when DOI is absent.
5. `rank_works` combines local TF-IDF relevance, metadata completeness, and multi-source corroboration. An optional Sentence Transformers model adds semantic similarity when installed and enabled.
6. `check_metadata` reports limited bibliographic checks. It does not judge peer review or scientific correctness.
7. Streamlit renders records and offers CSV and BibTeX exports.

## Components

- `sources/openalex.py`: OpenAlex Works API adapter.
- `sources/crossref.py`: Crossref REST Works API adapter.
- `models.py`: normalized record model and DOI normalization.
- `engine.py`: concurrent retrieval, failure isolation and deduplication.
- `ranking.py`: TF-IDF ranking and optional neural semantic similarity.
- `verification.py`: transparent metadata-presence checks.
- `exporters.py`: CSV and BibTeX generation.
- `app.py`: web interface.

## Trust and limitations

- A DOI is an identifier, not a quality certificate.
- A Crossref record confirms that metadata was retrieved from Crossref, not that the article's claims are correct.
- Open-access flags and locations are reported as supplied by OpenAlex; users should check the linked licence and publisher/repository page.
- Citation counts depend on provider coverage and should not be treated as a direct measure of research quality.
- Missing metadata is left blank rather than fabricated.
- This version does not crawl publisher websites, download paywalled papers, or independently detect every retraction/correction notice.

## Extension points

Implement the `AcademicSource` protocol in `sources/` to add further providers. Keep credentials in environment variables and document API terms, rate limits, and attribution requirements before enabling a new provider.
