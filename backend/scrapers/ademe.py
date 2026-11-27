"""ADEME funding-offer collector.

Source: "Transition écologique des entreprises" (Mission Transition
Écologique), the public service run by ADEME and the French State that lists
the aids available to companies:
https://mission-transition-ecologique.beta.gouv.fr/aides-entreprise

Its public JSON feed needs no API key. We keep the programs operated or
co-operated by ADEME that are still open, and convert them to the common offer
format used by `database.storage`.

ADEME's own website (agirpourlatransition.ademe.fr) blocks automated requests,
so it is not scraped; each offer still links to its official ADEME page.
"""

import re
from datetime import date, datetime

import requests

from backend.scrapers.text import shorten

SITE = "https://mission-transition-ecologique.beta.gouv.fr"
API_URL = SITE + "/api/programs"
HEADERS = {"User-Agent": "ESILV-PI2-FundingFinder (projet etudiant)"}
SOURCE = "Mission Transition Écologique des Entreprises"
RESUME_MAX = 500
PLACEHOLDER_YEAR = 2090

# "nature de l'aide" in the feed -> type shown in the app.
AID_TYPES = {
    "financement": "Subvention",
    "prêt": "Prêt",
    "étude": "Étude",
    "formation": "Formation",
    "avantage fiscal": "Avantage fiscal",
}

# Theme codes of the feed -> French keywords.
THEMES = {
    "energy": "énergie",
    "environmental": "stratégie environnementale",
    "mobility": "mobilité",
    "building": "bâtiment",
    "waste": "déchets",
    "eco-design": "écoconception",
    "water": "eau",
    "rh": "ressources humaines",
    "biodiversite": "biodiversité",
}

# Field holding the amount, depending on the nature of the aid.
AMOUNT_FIELDS = (
    "montant du financement",
    "montant du prêt",
    "montant de l'avantage fiscal",
    "coût de l'accompagnement",
)

ELIGIBILITY_LABELS = {
    "taille de l'entreprise": "Taille de l'entreprise",
    "secteur géographique": "Secteur géographique",
    "secteur d'activité": "Secteur d'activité",
    "nombre d'années d'activité": "Ancienneté",
    "autres critères d'éligibilité": "Autres critères",
}


def clean(text):
    """Remove Markdown/HTML markup and collapse whitespace."""
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", str(text))
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # [label](url) -> label
    text = re.sub(r"[*`\\]|^#+\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*-\s+", "", text, flags=re.MULTILINE)  # list bullets
    return re.sub(r"\s+", " ", text).strip()


def parse_date(value):
    """Convert the feed's DD/MM/YYYY dates to YYYY-MM-DD ('' if absent)."""
    if not value:
        return ""
    try:
        parsed = datetime.strptime(value.strip(), "%d/%m/%Y").date()
    except ValueError:
        return ""
    # The feed uses dates such as 31/12/2099 to mean "no end date".
    return "" if parsed.year >= PLACEHOLDER_YEAR else parsed.isoformat()


def operators(program):
    """Contact operator first, then the other operators, without duplicates."""
    names = [program.get("opérateur de contact") or ""]
    names += program.get("autres opérateurs") or []
    return list(dict.fromkeys(name.strip() for name in names if name and name.strip()))


def is_ademe_program(program):
    """Keep programs operated or co-operated by ADEME."""
    return any(re.search(r"\bademe\b", name, re.IGNORECASE) for name in operators(program))


def is_open(program, today=None):
    """Keep available programs with no end date or an end date not yet passed."""
    if program.get("aide temporairement indisponible") == "oui":
        return False
    deadline = parse_date(program.get("fin de validité"))
    today = today or date.today().isoformat()
    return not deadline or deadline >= today


def amount(program):
    for field in AMOUNT_FIELDS:
        if program.get(field):
            return clean(program[field])
    return ""


def summary(program):
    """Short summary, ending with the amount when the source gives one."""
    text = clean(program.get("description")) or clean(program.get("promesse"))
    suffix = amount(program)
    suffix = f" Montant : {suffix}." if suffix else ""
    room = RESUME_MAX - len(suffix)
    if len(text) > room:
        text = shorten(text, room)
    return (text + suffix).strip()


def eligibility(program):
    conditions = program.get("conditions d'éligibilité") or {}
    parts = []
    for key, values in conditions.items():
        if isinstance(values, str):
            values = [values]
        values = [clean(value) for value in values or [] if clean(value)]
        if values:
            label = ELIGIBILITY_LABELS.get(key, key.capitalize())
            parts.append(f"{label} : {' ; '.join(values)}")
    return " | ".join(parts)


def keywords(program):
    themes = (program.get("filters") or {}).get("theme") or []
    words = [THEMES.get(theme, theme) for theme in themes]
    nature = (program.get("nature de l'aide") or "").strip().lower()
    if nature:
        words.append(nature)
    return list(dict.fromkeys(words))


def convert(program):
    """Turn one program of the feed into our common offer format."""
    nature = (program.get("nature de l'aide") or "").strip()
    link = program.get("url") or f"{SITE}/aides-entreprise/{program.get('id', '')}"
    return {
        "titre": clean(program.get("titre")),
        "financeur": ", ".join(operators(program)),
        "type_aide": AID_TYPES.get(nature.lower(), nature.capitalize()),
        "date_limite": parse_date(program.get("fin de validité")),
        "resume": summary(program),
        "eligibilite": eligibility(program),
        # The source does not list the documents to provide: never invent them.
        "pieces_requises": [],
        "mots_cles": keywords(program),
        "lien": link,
        "source": SOURCE,
        # The feed gives no per-offer update date.
        "date_maj": "",
    }


def fetch_programs():
    """Download every program of the feed (a single request, no pagination)."""
    response = requests.get(API_URL, headers=HEADERS, timeout=60)
    response.raise_for_status()
    programs = response.json()
    if not isinstance(programs, list):
        raise ValueError("Unexpected response: the programs feed is not a list")
    return programs


def fetch_offers():
    """Return the open ADEME offers in the common offer format."""
    today = date.today().isoformat()
    offers = []
    for program in fetch_programs():
        if is_ademe_program(program) and is_open(program, today):
            offer = convert(program)
            if offer["titre"] and offer["lien"]:
                offers.append(offer)
    return offers


if __name__ == "__main__":
    import json

    offers = fetch_offers()
    print(len(offers), "open ADEME offers found")
    if offers:
        print(json.dumps(offers[0], indent=2, ensure_ascii=False))
