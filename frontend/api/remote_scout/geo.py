"""
Country normalization.

Turns messy location strings ("Remote (EU)", "Anywhere", "London, UK",
"Bengaluru, India", "Dubai", "Luxembourg-Ville", "Tokyo, Japan") into a
canonical country name so applications can be tracked and scraped
country-wise. Covers the original core countries plus the broader set now
reachable via Jobicy (40+ country geo-slugs) and EURES (EU/EEA).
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
    # newly added — Europe (EURES) + broader Jobicy country coverage
    "lu": "Luxembourg", "at": "Austria", "be": "Belgium", "bg": "Bulgaria",
    "hr": "Croatia", "cy": "Cyprus", "cz": "Czechia", "dk": "Denmark",
    "ee": "Estonia", "fi": "Finland", "gr": "Greece", "hu": "Hungary",
    "lv": "Latvia", "lt": "Lithuania", "mt": "Malta", "pt": "Portugal",
    "ro": "Romania", "sk": "Slovakia", "si": "Slovenia", "is": "Iceland",
    "li": "Liechtenstein", "no": "Norway", "ua": "Ukraine", "rs": "Serbia",
    "tr": "Turkiye", "il": "Israel", "kr": "South Korea", "cn": "China",
    "hk": "Hong Kong", "my": "Malaysia", "th": "Thailand", "ph": "Philippines",
    "vn": "Vietnam", "ar": "Argentina", "cr": "Costa Rica",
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
    # newly added
    "luxembourg": "Luxembourg", "luxemburg": "Luxembourg",
    "austria": "Austria", "belgium": "Belgium", "bulgaria": "Bulgaria",
    "croatia": "Croatia", "cyprus": "Cyprus", "czechia": "Czechia",
    "czech republic": "Czechia", "denmark": "Denmark", "estonia": "Estonia",
    "finland": "Finland", "greece": "Greece", "hungary": "Hungary",
    "latvia": "Latvia", "lithuania": "Lithuania", "malta": "Malta",
    "portugal": "Portugal", "romania": "Romania", "slovakia": "Slovakia",
    "slovenia": "Slovenia", "iceland": "Iceland", "liechtenstein": "Liechtenstein",
    "norway": "Norway", "ukraine": "Ukraine", "serbia": "Serbia",
    "turkiye": "Turkiye", "turkey": "Turkiye", "israel": "Israel",
    "japan": "Japan", "south korea": "South Korea", "korea": "South Korea",
    "china": "China", "hong kong": "Hong Kong", "malaysia": "Malaysia",
    "thailand": "Thailand", "philippines": "Philippines", "vietnam": "Vietnam",
    "argentina": "Argentina", "costa rica": "Costa Rica",
    "italy": "Italy", "italia": "Italy", "poland": "Poland", "polska": "Poland",
    "sweden": "Sweden", "switzerland": "Switzerland", "brazil": "Brazil",
    "mexico": "Mexico", "south africa": "South Africa",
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
    # newly added
    "luxembourg-ville": "Luxembourg", "esch-sur-alzette": "Luxembourg",
    "tokyo": "Japan", "osaka": "Japan", "yokohama": "Japan",
    "vienna": "Austria", "brussels": "Belgium", "antwerp": "Belgium",
    "sofia": "Bulgaria", "zagreb": "Croatia", "prague": "Czechia",
    "copenhagen": "Denmark", "tallinn": "Estonia", "helsinki": "Finland",
    "athens": "Greece", "budapest": "Hungary", "riga": "Latvia",
    "vilnius": "Lithuania", "valletta": "Malta", "lisbon": "Portugal",
    "porto": "Portugal", "bucharest": "Romania", "bratislava": "Slovakia",
    "ljubljana": "Slovenia", "reykjavik": "Iceland", "oslo": "Norway",
    "kyiv": "Ukraine", "kiev": "Ukraine", "belgrade": "Serbia",
    "istanbul": "Turkiye", "ankara": "Turkiye", "tel aviv": "Israel",
    "seoul": "South Korea", "busan": "South Korea", "beijing": "China",
    "shanghai": "China", "shenzhen": "China", "kuala lumpur": "Malaysia",
    "bangkok": "Thailand", "manila": "Philippines", "hanoi": "Vietnam",
    "ho chi minh": "Vietnam", "buenos aires": "Argentina",
    "milan": "Italy", "rome": "Italy", "madrid": "Spain", "barcelona": "Spain",
    "amsterdam": "Netherlands", "paris": "France", "stockholm": "Sweden",
    "zurich": "Switzerland", "geneva": "Switzerland", "warsaw": "Poland",
    "sao paulo": "Brazil", "rio de janeiro": "Brazil", "mexico city": "Mexico",
}

EU_HINT = {"eu", "europe", "european", "emea"}

# EU/EEA members EURES actually indexes — used to bound which target
# countries get an EURES query (querying an unsupported code just wastes
# a request).
EURES_COUNTRIES = {
    "at", "be", "bg", "hr", "cy", "cz", "dk", "ee", "fi", "fr", "de", "gr",
    "hu", "ie", "it", "lv", "lt", "lu", "mt", "nl", "pl", "pt", "ro", "sk",
    "si", "es", "se", "is", "li", "no",
}

# ISO code -> Jobicy geoSlug, for the subset of our countries Jobicy indexes
# directly (confirmed against GET /api/v2/remote-jobs?get=locations).
JOBICY_SLUGS = {
    "au": "australia", "at": "austria", "be": "belgium", "br": "brazil",
    "bg": "bulgaria", "ca": "canada", "cn": "china", "cr": "costa-rica",
    "hr": "croatia", "cy": "cyprus", "cz": "czechia", "dk": "denmark",
    "ee": "estonia", "fi": "finland", "fr": "france", "de": "germany",
    "gr": "greece", "hk": "hong-kong", "hu": "hungary", "ie": "ireland",
    "il": "israel", "it": "italy", "jp": "japan", "lv": "latvia",
    "lt": "lithuania", "my": "malaysia", "mx": "mexico", "nl": "netherlands",
    "nz": "new-zealand", "no": "norway", "ph": "philippines", "pl": "poland",
    "pt": "portugal", "ro": "romania", "rs": "serbia", "sg": "singapore",
    "sk": "slovakia", "si": "slovenia", "kr": "south-korea", "es": "spain",
    "se": "sweden", "ch": "switzerland", "th": "thailand", "tr": "turkiye",
    "ae": "united-arab-emirates", "gb": "uk", "uk": "uk", "ua": "ukraine",
    "us": "usa", "usa": "usa", "vn": "vietnam", "ar": "argentina",
}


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
