"""
Matching engine.

Scores each job against each profile and records *why* it matched, so the
output is auditable — you can see exactly which keywords surfaced a job
rather than trusting a black-box number.

Scoring model (all weights are simple + tunable):

    strong keyword in TITLE        +5
    strong keyword in DESCRIPTION  +2
    support keyword anywhere       +1  (capped)
    freelance / contract signal    +2
    remote / anywhere signal       +1
    exclude keyword in TITLE       -> profile score forced to 0 (disqualified)

A job is "kept" if its best profile score >= settings.min_score.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Signals that apply to every profile — these bias toward freelance/remote.
_FREELANCE_SIGNALS = ("freelance", "contract", "part-time", "part time",
                      "hourly", "consultant", "project-based")
_REMOTE_SIGNALS = ("remote", "anywhere", "work from home", "distributed")

W_STRONG_TITLE = 5
W_STRONG_DESC = 2
W_SUPPORT = 1
SUPPORT_CAP = 4
W_FREELANCE = 2
W_REMOTE = 1


@dataclass
class ProfileScore:
    profile: str
    label: str
    score: int = 0
    reasons: list[str] = field(default_factory=list)
    disqualified: bool = False


def _contains(needle: str, haystack: str) -> bool:
    return needle.lower() in haystack


def score_job_for_profile(job: dict, name: str, profile: dict) -> ProfileScore:
    title = job.get("title", "").lower()
    desc = job.get("description", "").lower()
    tags = " ".join(job.get("tags", [])).lower()
    jtype = job.get("job_type", "").lower()
    location = job.get("location", "").lower()
    blob = " ".join((title, desc, tags, jtype, location))

    result = ProfileScore(profile=name, label=profile.get("label", name))

    # Hard disqualification on excluded terms in the title.
    for kw in profile.get("exclude_keywords", []):
        if _contains(kw, title):
            result.disqualified = True
            result.reasons.append(f"excluded by title term '{kw}'")
            return result

    # Strong keywords.
    for kw in profile.get("strong_keywords", []):
        if _contains(kw, title):
            result.score += W_STRONG_TITLE
            result.reasons.append(f"title match: '{kw}' (+{W_STRONG_TITLE})")
        elif _contains(kw, desc) or _contains(kw, tags):
            result.score += W_STRONG_DESC
            result.reasons.append(f"body match: '{kw}' (+{W_STRONG_DESC})")

    # Support keywords (capped so a keyword-stuffed post can't run away).
    support_hits = 0
    for kw in profile.get("support_keywords", []):
        if support_hits >= SUPPORT_CAP:
            break
        if _contains(kw, blob):
            result.score += W_SUPPORT
            support_hits += 1
            result.reasons.append(f"support: '{kw}' (+{W_SUPPORT})")

    # Global freelance / remote bias.
    if any(_contains(s, blob) for s in _FREELANCE_SIGNALS):
        result.score += W_FREELANCE
        result.reasons.append(f"freelance/contract signal (+{W_FREELANCE})")
    if any(_contains(s, blob) for s in _REMOTE_SIGNALS):
        result.score += W_REMOTE
        result.reasons.append(f"remote signal (+{W_REMOTE})")

    return result


def score_job(job: dict, profiles: dict) -> dict[str, ProfileScore]:
    """Return {profile_name: ProfileScore} for every configured profile."""
    return {name: score_job_for_profile(job, name, prof)
            for name, prof in profiles.items()}
