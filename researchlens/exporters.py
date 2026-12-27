"""CSV and BibTeX export helpers."""

from __future__ import annotations

import csv
import io
import re

from researchlens.models import AcademicWork


def works_to_csv(works: list[AcademicWork]) -> str:
    buffer = io.StringIO(newline="")
    fieldnames = [
        "title", "authors", "year", "venue", "publisher", "doi", "url",
        "abstract", "sources", "cited_by_count", "is_open_access", "open_access_url",
    ]
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    for work in works:
        writer.writerow(
            {
                "title": work.title,
                "authors": "; ".join(work.authors),
                "year": work.year,
                "venue": work.venue,
                "publisher": work.publisher,
                "doi": work.doi,
                "url": work.url,
                "abstract": work.abstract,
                "sources": "; ".join(work.sources),
                "cited_by_count": work.cited_by_count,
                "is_open_access": work.is_open_access,
                "open_access_url": work.open_access_url,
            }
        )
    return buffer.getvalue()


def works_to_bibtex(works: list[AcademicWork]) -> str:
    entries: list[str] = []
    for index, work in enumerate(works, start=1):
        surname = (work.authors[0].split()[-1] if work.authors else "unknown").lower()
        year = str(work.year or "nd")
        title_fragment = re.sub(r"[^a-z0-9]+", "", work.title.lower())[:18] or "work"
        key = f"{surname}{year}{title_fragment}{index}"
        entry_type = "article" if work.venue else "misc"
        fields = [f"  title = {{{_bibtex_escape(work.title)}}}"]
        if work.authors:
            fields.append(f"  author = {{{_bibtex_escape(' and '.join(work.authors))}}}")
        if work.year:
            fields.append(f"  year = {{{work.year}}}")
        if work.venue:
            fields.append(f"  journal = {{{_bibtex_escape(work.venue)}}}")
        if work.publisher:
            fields.append(f"  publisher = {{{_bibtex_escape(work.publisher)}}}")
        if work.doi:
            fields.append(f"  doi = {{{_bibtex_escape(work.doi)}}}")
        if work.url:
            fields.append(f"  url = {{{_bibtex_escape(work.url)}}}")
        entries.append(f"@{entry_type}{{{key},\n" + ",\n".join(fields) + "\n}")
    return "\n\n".join(entries)


def _bibtex_escape(value: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
    }
    return "".join(replacements.get(character, character) for character in value)
