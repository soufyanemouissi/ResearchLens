"""Conservative, transparent metadata checks (not peer-review validation)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from researchlens.models import AcademicWork

DOI_PATTERN = re.compile(r"^10\.\d{4,9}/\S+$", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class MetadataCheck:
    doi_present: bool
    doi_format_plausible: bool
    crossref_source_present: bool
    fields_present: int
    fields_checked: int
    note: str


def check_metadata(work: AcademicWork) -> MetadataCheck:
    """Check basic metadata presence without asserting that a paper is valid."""
    doi_present = bool(work.doi)
    doi_plausible = bool(work.doi and DOI_PATTERN.match(work.doi))
    crossref_seen = any(source.lower() == "crossref" for source in work.sources)
    checks = [work.title, work.authors, work.year, work.venue, work.publisher, work.doi, work.url]
    present = sum(bool(value) for value in checks)

    if crossref_seen and doi_plausible:
        note = "Crossref metadata was returned for this record; this is not a peer-review or quality verdict."
    elif doi_plausible:
        note = "DOI format looks plausible; a Crossref registry match was not established in this search."
    elif doi_present:
        note = "A DOI-like value is present, but its format did not pass the basic pattern check."
    else:
        note = "No DOI was supplied by the retrieved metadata."

    return MetadataCheck(
        doi_present=doi_present,
        doi_format_plausible=doi_plausible,
        crossref_source_present=crossref_seen,
        fields_present=present,
        fields_checked=len(checks),
        note=note,
    )
