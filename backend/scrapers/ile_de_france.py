"""Région Île-de-France open-data offer collector.

Source: https://data.iledefrance.fr/explore/dataset/aides-appels-a-projets/
Licence Ouverte Etalab v2.0.
"""

import html
import re
import time
from datetime import date, datetime
from zoneinfo import ZoneInfo

import requests

from backend.scrapers.text import shorten

API_URL = (
    "https://data.iledefrance.fr/api/explore/v2.1/catalog/"
    "datasets/aides-appels-a-projets/records"
)
PAGE_SIZE = 100
SOURCE = "Région Île-de-France"


def clean(value):
    if not value:
        return ""
    value = re.sub(r"<[^>]+>", " ", str(value))
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def deadline_date(value):
    if not value:
        return ""
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed.astimezone(ZoneInfo("Europe/Paris")).date().isoformat()


def is_for_companies(record):
    audiences = record.get("qui_peut_en_beneficier") or []
    return any(
        "entreprise" in audience.lower() or "professionnel" in audience.lower()
        for audience in audiences
    )


def convert(record, deadline):
    title = (
        record.get("nom_de_l_aide_de_la_demarche")
        or record.get("libelle")
        or record.get("titre_alternatif_de_l_aide")
        or ""
    )
    tags = (record.get("theme") or []) + (record.get("mots_cles") or [])
    description = (
        record.get("chapo_txt")
        or record.get("entete")
        or record.get("objectif_txt")
        or ""
    )
    audience = record.get("qui_peut_en_beneficier") or []
    precision = clean(record.get("publicsbeneficiaireprecision"))

    return {
        "titre": clean(title),
        "financeur": record.get("porteur_aide") or SOURCE,
        "type_aide": "Aide régionale",
        "date_limite": deadline,
        "resume": shorten(clean(description), 500),
        "eligibilite": "; ".join(audience) + (". " + precision if precision else ""),
        "pieces_requises": [],
        "mots_cles": list(dict.fromkeys(clean(tag) for tag in tags if tag)),
        "lien": record.get("url_descriptif") or "",
        "source": SOURCE,
        "date_maj": (record.get("date") or "")[:10],
    }


def fetch_offers(max_pages=None):
    offers = []
    offset = 0
    pages = 0
    today = date.today().isoformat()

    while max_pages is None or pages < max_pages:
        response = requests.get(
            API_URL,
            params={"limit": PAGE_SIZE, "offset": offset},
            timeout=30,
            headers={"User-Agent": "ESILV-PI2-FundingFinder"},
        )
        response.raise_for_status()
        data = response.json()
        records = data.get("results", [])

        for record in records:
            if not is_for_companies(record):
                continue

            deadline = deadline_date(record.get("date_cloture"))
            if deadline and deadline < today:
                continue

            offer = convert(record, deadline)
            if offer["titre"] and offer["lien"]:
                offers.append(offer)

        offset += len(records)
        pages += 1
        if not records or offset >= data["total_count"]:
            break
        time.sleep(0.2)

    return offers


if __name__ == "__main__":
    offers = fetch_offers()
    print(f"{len(offers)} offres Région Île-de-France ouvertes pour les entreprises")
    if offers:
        print(offers[0])