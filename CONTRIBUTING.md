# Contributing to ResearchLens

Thank you for considering a contribution.

## Development setup

1. Create and activate a Python 3.11+ virtual environment.
2. Install dependencies with `pip install -r requirements.txt`.
3. Run tests with `pytest`.
4. Keep provider credentials in environment variables; never commit `.env` files or tokens.

## Code expectations

- Keep provider-specific response parsing inside `researchlens/sources/`.
- Normalize provider records into `AcademicWork`.
- Preserve source provenance and missing values.
- Add mocked tests for new parsing or ranking behaviour.
- Never label a paper scientifically verified based only on metadata presence, DOI registration or citation counts.
- Document provider API terms, rate limits, data licences and attribution requirements.

## Pull requests

Describe the purpose, tests performed, limitations and any API/provider changes. Do not include personal access tokens, copyrighted full-text content or private user data.
