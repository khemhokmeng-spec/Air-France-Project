"""Aides-territoires collector (work in progress).

Source: Aides Territoires, data under Licence Ouverte v2.0 (Etalab).
Reuse requires crediting Aides Territoires with a link to the site and the
date of the last update of the information (field "date_maj" below).
"""

import html
import json
import re
import time
from datetime import date
from pathlib import Path

import requests

from backend.scrapers.text import shorten

BASE = "https://aides-territoires.beta.gouv.fr/api"
SITE = "https://aides-territoires.beta.gouv.fr"
HEADERS = {"User-Agent": "ESILV-PI2-FundingFinder (projet etudiant)"}


def load_api_key():
    """Read AIDES_TERRITOIRES_API_KEY from the .env file at the project root."""
    env_file = Path(__file__).resolve().parents[2] / ".env"
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("AIDES_TERRITOIRES_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"')
    raise RuntimeError("Cle introuvable dans .env")


def get_token():
    """Exchange the API key for a Bearer token (valid 24 hours)."""
    response = requests.post(
        BASE + "/connexion/",
        headers={**HEADERS, "X-AUTH-TOKEN": load_api_key(),
                 "Content-Type": "application/json"},
        data="{}",
        timeout=20,
    )
    response.raise_for_status()
    return response.json()["token"]


def clean(text):
    """Remove HTML tags and entities, and collapse whitespace."""
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def is_for_companies(aid):
    """Keep only aids that target companies."""
    audiences = " ".join(aid.get("targeted_audiences") or []).lower()
    return "entreprise" in audiences


def is_open(aid):
    """Keep aids with no deadline (permanent) or a deadline not yet passed."""
    deadline = aid.get("submission_deadline")
    return deadline is None or deadline[:10] >= date.today().isoformat()


def convert(aid):
    """Turn one Aides-territoires aid into our common offer format."""
    link = (aid.get("application_url") or aid.get("origin_url")
            or SITE + aid.get("url", ""))
    deadline = aid.get("submission_deadline")
    return {
        "titre": aid.get("name", ""),
        "financeur": ", ".join(aid.get("financers") or []),
        "type_aide": ", ".join(aid.get("aid_types") or []),
        "date_limite": deadline[:10] if deadline else "",
        "resume": shorten(clean(aid.get("description")), 500),
        "eligibilite": clean(aid.get("eligibility")),
        "pieces_requises": [],
        "mots_cles": aid.get("categories") or [],
        "lien": link,
        # Extra fields, needed for the licence (credit the source and date).
        "source": "Aides Territoires",
        "date_maj": (aid.get("date_updated") or "")[:10],
    }


def fetch_offers(max_pages=3):
    """Return offers for companies. max_pages=None downloads every page."""
    token = get_token()
    headers = {**HEADERS, "Authorization": "Bearer " + token}
    url = BASE + "/aids/all/"
    offers = []
    pages = 0
    while url and (max_pages is None or pages < max_pages):
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        for aid in data["results"]:
            if aid.get("is_live") and is_open(aid) and is_for_companies(aid):
                offers.append(convert(aid))
        url = data.get("next")
        pages += 1
        time.sleep(1)  # pause between pages
    return offers


if __name__ == "__main__":
    offers = fetch_offers(max_pages=3)
    print(len(offers), "offres pour entreprises trouvees (3 premieres pages)")
    if offers:
        print(json.dumps(offers[0], indent=2, ensure_ascii=False))