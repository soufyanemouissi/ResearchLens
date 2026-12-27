"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime settings. Secrets are read only from environment variables."""

    openalex_api_key: str | None = os.getenv("OPENALEX_API_KEY") or None
    contact_email: str | None = os.getenv("CONTACT_EMAIL") or None
    user_agent: str = os.getenv(
        "RESEARCHLENS_USER_AGENT", "ResearchLens/0.1.0 (academic discovery project)"
    )
    request_timeout_seconds: float = 20.0
    max_results_per_source: int = 50


settings = Settings()
