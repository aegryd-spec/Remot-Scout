"""
Work-arrangement + benefit enrichment.

Every source above returns "remote/freelance boards" mixed with "ordinary
job search engines" (EURES, The Muse, Adzuna, Jooble) that also carry
on-site and hybrid roles. This module classifies each job's work
arrangement and flags two commonly-searched-for benefits — visa
sponsorship and relocation support — from the title/description text, so
they become filterable instead of being buried in free text.

None of this is exact (it's keyword-based, like the persona scorer), but
it's auditable: the signal that triggered a flag is the same text you'd
search for by hand.
"""
from __future__ import annotations

# Boards that are remote-only by construction — if nothing in the text says
# otherwise, a job from one of these is remote.
REMOTE_FIRST_SOURCES = {
    "remotive", "remoteok", "weworkremotely", "himalayas", "jobicy",
    "workingnomads",
}

HYBRID_SIGNALS = ("hybrid", "flexible remote", "remote-friendly", "part remote")

ONSITE_SIGNALS = (
    "on-site", "onsite", "on site", "in-office", "in office",
    "office-based", "must be based in", "must be located in",
    "no remote work", "not a remote", "relocation required",
    "candidates must live", "in-person",
)

REMOTE_SIGNALS = ("remote", "anywhere", "work from home", "distributed",
                  "telecommute", "telework", "wfh")

VISA_SIGNALS = (
    "visa sponsorship", "visa sponsor", "sponsor visa", "sponsorship available",
    "will sponsor", "work permit sponsorship", "h-1b sponsorship",
    "h1b sponsorship", "sponsors visas", "able to sponsor",
    "immigration sponsorship",
)

RELOCATION_SIGNALS = (
    "relocation bonus", "relocation package", "relocation assistance",
    "relocation allowance", "relocation support", "relocation provided",
    "help you relocate", "help with relocation", "we will relocate",
    "relocation expenses",
)


def _blob(job: dict) -> str:
    return " ".join((
        job.get("title", ""), job.get("description", ""),
        job.get("job_type", ""), job.get("location", ""),
    )).lower()


def classify_work_mode(job: dict, blob: str | None = None) -> str:
    """Return 'remote', 'hybrid', or 'onsite'."""
    blob = blob if blob is not None else _blob(job)
    if any(s in blob for s in HYBRID_SIGNALS):
        return "hybrid"
    if any(s in blob for s in ONSITE_SIGNALS):
        return "onsite"
    if any(s in blob for s in REMOTE_SIGNALS):
        return "remote"
    if job.get("source") in REMOTE_FIRST_SOURCES:
        return "remote"
    return "onsite"


def detect_visa_sponsorship(blob: str) -> bool:
    return any(s in blob for s in VISA_SIGNALS)


def detect_relocation_bonus(blob: str) -> bool:
    return any(s in blob for s in RELOCATION_SIGNALS)


def enrich(job: dict) -> None:
    """Mutates `job` in place: adds work_mode, visa_sponsorship, relocation_bonus."""
    blob = _blob(job)
    job["work_mode"] = classify_work_mode(job, blob)
    job["visa_sponsorship"] = detect_visa_sponsorship(blob)
    job["relocation_bonus"] = detect_relocation_bonus(blob)
