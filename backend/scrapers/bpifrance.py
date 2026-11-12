"""Bpifrance scraper (skeleton).

Goal: collect funding offers from Bpifrance and return them in the common
format shared by all scrapers (same fields as the frontend prototype).

Before filling this in:
1. Check whether Bpifrance offers an API or open data for its offers.
2. Check the website's terms of use and robots.txt.
3. Agree on the field names with the team (see database/README.md).
"""

import json

# Fields every scraper must return for each offer.
FIELDS = [
    "titre",            # title of the offer
    "financeur",        # funding organization (here: "Bpifrance")
    "type_aide",        # type of aid (grant, loan, ...)
    "date_limite",      # deadline, format YYYY-MM-DD
    "resume",           # short summary
    "eligibilite",      # eligibility criteria
    "pieces_requises",  # required documents (list of strings)
    "mots_cles",        # keywords (list of strings)
    "lien",             # link to the official page
]


def fetch_offers() -> list[dict]:
    """Return the list of Bpifrance offers, one dict per offer.

    TODO: replace the sample below with real collection
    (API call or page parsing), then fill each field.
    """
    sample_offer = {
        "titre": "Example offer (to be replaced)",
        "financeur": "Bpifrance",
        "type_aide": "TODO",
        "date_limite": "2026-12-31",
        "resume": "TODO",
        "eligibilite": "TODO",
        "pieces_requises": [],
        "mots_cles": [],
        "lien": "https://www.bpifrance.fr/",
    }
    return [sample_offer]


def validate(offer: dict) -> bool:
    """Check that an offer contains all the expected fields."""
    return all(field in offer for field in FIELDS)


if __name__ == "__main__":
    offers = fetch_offers()
    for offer in offers:
        assert validate(offer), f"Missing fields in: {offer}"
    print(json.dumps(offers, indent=2, ensure_ascii=False))
