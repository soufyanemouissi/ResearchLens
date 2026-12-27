"""Common source adapter contract and HTTP helpers."""

from __future__ import annotations

from typing import Protocol

import requests

from researchlens.models import AcademicWork


class AcademicSource(Protocol):
    """Contract implemented by each bibliographic data provider."""

    name: str

    def search(self, query: str, limit: int = 25) -> list[AcademicWork]:
        """Search the provider and return normalized works."""


def create_session(user_agent: str) -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": user_agent,
            "Accept": "application/json",
        }
    )
    return session
