# ResearchLens

## 🌐 Live Demo

🚀 **Try ResearchLens online:**

https://researchlens-soufyanemouissi.streamlit.app/

📦 **Latest Release:** [v0.2.0](https://github.com/soufyanemouissi/ResearchLens/releases/tag/v0.2.0)

💻 **Source Code:** https://github.com/soufyanemouissi/ResearchLens

---

**A Python-based academic discovery engine that searches scholarly metadata across multiple providers, merges duplicate records, ranks results, and makes metadata provenance visible.**

> ResearchLens is a discovery and organisation tool. It does not certify scientific correctness, peer-review quality, journal reputation, or the absence of corrections/retractions.

## Features

- Search across **OpenAlex** and **Crossref**.
- Normalize article titles, authors, publication years, venues, publishers, DOI values, URLs, abstracts and selected provider metadata.
- Merge duplicate records by DOI; use normalized title and year when DOI is unavailable.
- Perform exact DOI lookup through OpenAlex and Crossref, rather than treating DOI input as a keyword query.
- Verify returned DOI identifiers before accepting and merging records.
- Enrich records with missing author metadata through complementary provider DOI lookups.
- Query providers concurrently and continue if one provider is temporarily unavailable.
- Rank results with TF-IDF relevance, metadata completeness and corroboration across providers.
- Optional neural semantic reranking using Sentence Transformers.
- Display the provenance of each result and conservative metadata checks.
- Export results as CSV and BibTeX.
- Automated tests and GitHub Actions CI.


## Exact DOI lookup

Enter a DOI directly in the search field. Supported input forms include:

- `10.1016/b978-0-12-465750-2.50008-2`
- `doi:10.1016/b978-0-12-465750-2.50008-2`
- `https://doi.org/10.1016/b978-0-12-465750-2.50008-2`

When the input is recognised as a DOI, ResearchLens performs direct DOI
lookups through the available providers instead of running a keyword search.

Each returned record is checked against the normalized requested DOI.
Records with a different DOI are rejected. Matching records are merged
while preserving their provider provenance.

Provider lookup failures are recorded in the source diagnostics. An empty
result does not necessarily mean that a DOI does not exist; a provider may
be temporarily unavailable or may not contain the record.

Exact DOI matching verifies identifier correspondence only. It does not
certify the scientific correctness or quality of a publication.

## 1. Requirements

- Python **3.11 or newer** (Python 3.13 is supported by current Streamlit documentation).
- Internet connection for live academic searches.
- Git is recommended for version control.

## 2. Run locally

### Windows PowerShell

```powershell
cd ResearchLens
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

If PowerShell does not recognise `py -3.13`, use the Python version installed on your computer:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### macOS / Linux

```bash
cd ResearchLens
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

Streamlit will print a local address, usually `http://localhost:8501`. Open it in your browser.

## 3. API configuration

The basic OpenAlex API can be used without a key, subject to the provider's current usage limits. If you obtain an OpenAlex API key, place it in `.env`:

```dotenv
OPENALEX_API_KEY=your_key_here
```

For Crossref, an optional contact email may be supplied:

```dotenv
CONTACT_EMAIL=you@example.org
```

Never commit `.env` or paste API secrets into source code. The repository ignores `.env` by default. Check the providers' current documentation and terms before large-scale use.

## 4. Optional neural semantic reranking

The standard installation uses source fusion and TF-IDF ranking, which is lightweight and reproducible. To enable a neural semantic model:

```bash
pip install -e ".[semantic]"
```

Then select **Enable neural semantic reranking** in the sidebar. The first use downloads the model `sentence-transformers/all-MiniLM-L6-v2`; model download size and runtime depend on your device and connection. If the optional package or model is unavailable, the app falls back to TF-IDF and explains that fallback.

## 5. Run tests

```bash
pytest
```

Tests use mocked API responses and do not require live API access or API credentials.

## 6. Project structure

```text
ResearchLens/
├── app.py
├── requirements.txt
├── pyproject.toml
├── researchlens/
│   ├── config.py
│   ├── models.py
│   ├── engine.py
│   ├── ranking.py
│   ├── verification.py
│   ├── exporters.py
│   └── sources/
│       ├── base.py
│       ├── openalex.py
│       └── crossref.py
├── tests/
├── docs/architecture.md
└── .github/workflows/tests.yml
```

## 7. Current scope and limitations

- All broad scholarly subject areas can be searched, but provider coverage differs by discipline.
- OpenAlex and Crossref are metadata providers, not universal full-text repositories.
- The search interface does not guarantee full-text access. It links to provider/publisher/repository locations where metadata supplies them.
- Citation counts are provider-reported and may differ between databases.
- `Crossref metadata was returned` is not equivalent to `scientifically verified`.
- The initial deduplication is intentionally conservative; records without DOI can still be duplicated when titles or years differ across providers.
- Retraction and correction screening is not implemented in this release.

## 8. Roadmap

1. Add source adapters after documenting their APIs and usage requirements.
2. Improve deduplication using title similarity, author identifiers and publication dates.
3. Add filters for date, field, author, institution and open-access status.
4. Add transparent retraction/correction notices from suitable authoritative sources.
5. Add persistent user collections and citation-network exploration.
6. Add deployment, observability, accessibility and multilingual interface support.

## 9. Publish to GitHub

Create an empty public repository named `ResearchLens` on GitHub. Do not add a README, licence or `.gitignore` there because this project already contains them.

Then run these commands from inside the extracted project folder (replace the URL with your own repository URL):

```bash
git init
git add .
git commit -m "Initial ResearchLens academic search engine"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/ResearchLens.git
git push -u origin main
```

If Git asks you to authenticate, complete the sign-in flow in your browser or use GitHub's documented authentication method. Never place a password or token inside the command or repository files.

## 10. Version 0.2.0 release information

- Target tag: `v0.2.0`
- Release title: `ResearchLens 0.2.0 — Exact DOI search and reliability improvements`
- Highlights: exact DOI lookup through OpenAlex and Crossref, strict DOI matching, cross-provider author metadata enrichment, expanded automated tests, and updated package metadata.
- Validation: 40 automated tests and 99% measured test coverage. Wheel and source distribution builds were successful, and the wheel installation was smoke-tested.

## 11. Academic and public presentation

When presenting results or writing a research paper, distinguish clearly between the software's engineering contribution and any scientific claims. Report the datasets/providers, query dates, ranking method, evaluation protocol, limitations and reproducible test results. Do not claim that a search result is reliable merely because it appears in ResearchLens.

## Data providers and documentation

- OpenAlex API: <https://help.openalex.org/api/>
- OpenAlex search: <https://help.openalex.org/api/searching/>
- Crossref REST API: <https://www.crossref.org/documentation/retrieve-metadata/rest-api/>
- Streamlit installation: <https://docs.streamlit.io/get-started/installation/command-line>
