"""Aides-territoires collector (work in progress).

Source: Aides Territoires, data under Licence Ouverte v2.0 (Etalab).
Reuse requires crediting Aides Territoires with a link to the site and the
date of the last update of the information.
"""

import json
from pathlib import Path

import requests

BASE = "https://aides-territoires.beta.gouv.fr/api"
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


def fetch_raw(token):
    """Call the API and return the raw JSON answer."""
    response = requests.get(
        BASE + "/aids/all/",
        headers={**HEADERS, "Authorization": "Bearer " + token},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


if __name__ == "__main__":
    data = fetch_raw(get_token())
    print(json.dumps(data, indent=2, ensure_ascii=False)[:1500])