"""
Country normalization.

Turns messy location strings ("Remote (EU)", "Anywhere", "London, UK",
"Bengaluru, India", "Dubai") into a canonical country name so applications
can be tracked and scraped country-wise.
"""
from __future__ import annotations

# ISO alpha-2 -> canonical country name (the ones we care about + common)
ISO = {
    "in": "India", "gb": "United Kingdom", "uk": "United Kingdom",
    "us": "United States", "usa": "United States", "ae": "United Arab Emirates",
    "au": "Australia", "ca": "Canada", "de": "Germany", "sg": "Singapore",
    "nl": "Netherlands", "fr": "France", "es": "Spain", "it": "Italy",
    "ie": "Ireland", "nz": "New Zealand", "za": "South Africa", "ch": "Switzerland",
    "se": "Sweden", "pl": "Poland", "br": "Brazil", "mx": "Mexico", "jp": "Japan",
    "qa": "Qatar", "sa": "Saudi Arabia",
}

# Words / phrases that mean "not country-specific"
WORLDWIDE = {"worldwide", "anywhere", "global", "remote", "fully remote",
             "100% remote", "distributed", "work from home", "wfh", "any"}

# Region words -> country (best-effort)
REGION = {
    "usa": "United States", "u.s.": "United States", "u.s.a": "United States",
    "united states": "United States", "america": "United States",
    "uk": "United Kingdom", "u.k.": "United Kingdom",
    "united kingdom": "United Kingdom", "britain": "United Kingdom",
    "england": "United Kingdom", "scotland": "United Kingdom",
    "uae": "United Arab Emirates", "u.a.e": "United Arab Emirates",
    "emirates": "United Arab Emirates", "united arab emirates": "United Arab Emirates",
    "india": "India", "bharat": "India",
    "singapore": "Singapore", "australia": "Australia", "canada": "Canada",
    "germany": "Germany", "deutschland": "Germany",
    "netherlands": "Netherlands", "france": "France", "spain": "Spain",
    "ireland": "Ireland", "new zealand": "New Zealand", "qatar": "Qatar",
    "saudi": "Saudi Arabia", "saudi arabia": "Saudi Arabia",
}

# Major-city hints -> country (kept small and unambiguous)
CITY = {
    "london": "United Kingdom", "manchester": "United Kingdom",
    "dubai": "United Arab Emirates", "abu dhabi": "United Arab Emirates",
    "bengaluru": "India", "bangalore": "India", "mumbai": "India",
    "delhi": "India", "new delhi": "India", "hyderabad": "India",
    "pune": "India", "chennai": "India", "ahmedabad": "India", "gandhinagar": "India",
    "gurgaon": "India", "gurugram": "India", "noida": "India", "kolkata": "India",
    "new york": "United States", "san francisco": "United States",
    "seattle": "United States", "austin": "United States", "boston": "United States",
    "sydney": "Australia", "melbourne": "Australia",
    "toronto": "Canada", "vancouver": "Canada",
    "berlin": "Germany", "munich": "Germany",
    "doha": "Qatar", "riyadh": "Saudi Arabia",
}

EU_HINT = {"eu", "europe", "european", "emea"}


def normalize_country(location: str) -> str:
    """Return a canonical country name, 'Worldwide', or 'Unknown'."""
    if not location:
        return "Unknown"
    s = location.strip().lower()

    # exact worldwide markers
    if s in WORLDWIDE:
        return "Worldwide"

    # Region words (substring, longest first for specificity)
    for key in sorted(REGION, key=len, reverse=True):
        if key in s:
            return REGION[key]

    # ISO codes as standalone tokens
    tokens = [t.strip("()[],.") for t in s.replace("/", " ").split()]
    for t in tokens:
        if t in ISO:
            return ISO[t]

    # City hints
    for city, country in CITY.items():
        if city in s:
            return country

    # EU / worldwide-ish
    if any(h in tokens for h in EU_HINT):
        return "Europe (region)"
    if any(w in s for w in WORLDWIDE):
        return "Worldwide"

    return "Unknown"


def country_code_name(code: str) -> str:
    return ISO.get(code.lower(), code.upper())
