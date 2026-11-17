"""Bpifrance scraper (work in progress).

Collects funding offers from individual Bpifrance offer pages and returns them
in the common format shared by all scrapers.

Rules followed here: only pages allowed by robots.txt, a pause between
requests, an explicit User-Agent, and no attempt to bypass any blocking.
"""

import json
import time
from urllib.robotparser import RobotFileParser

import requests

BASE = "https://www.bpifrance.fr"
HEADERS = {"User-Agent": "ESILV-PI2-FundingFinder (projet etudiant)"}

# Offer pages to collect: copy 5 to 10 addresses from your browser.
OFFER_URLS = [
    "https://www.bpifrance.fr/catalogue-offres/eq-30-accelerateur-creation-developpement"
]

# Fields every scraper must return for each offer.
FIELDS = [
    "titre", "financeur", "type_aide", "date_limite", "resume",
    "eligibilite", "pieces_requises", "mots_cles", "lien",
]

robots = RobotFileParser(BASE + "/robots.txt")
robots.read()


def fetch_page(url):
    """Download one page politely. Return the HTML text, or None."""
    if not robots.can_fetch("*", url):
        print("Interdit par robots.txt :", url)
        return None
    time.sleep(2)  # pause between two requests
    response = requests.get(url, headers=HEADERS, timeout=20)
    if response.status_code != 200:
        print("Erreur", response.status_code, url)
        return None
    return response.text


def parse_offer(html, url):
    """Turn the HTML of an offer page into a dict with the common fields.

    TODO: fill with BeautifulSoup once we have seen the real page structure.
    """
    return {
        "titre": "TODO",
        "financeur": "Bpifrance",
        "type_aide": "TODO",
        "date_limite": "",
        "resume": "TODO",
        "eligibilite": "TODO",
        "pieces_requises": [],
        "mots_cles": [],
        "lien": url,
    }


def fetch_offers():
    """Return the list of offers, one dict per offer page."""
    offers = []
    for url in OFFER_URLS:
        html = fetch_page(url)
        if html is not None:
            offers.append(parse_offer(html, url))
    return offers


def validate(offer):
    """Check that an offer contains all the expected fields."""
    return all(field in offer for field in FIELDS)


if __name__ == "__main__":
    if not OFFER_URLS:
        print("Ajoute des adresses dans OFFER_URLS en haut du fichier.")
    else:
        # Step 1: check that a single page can be downloaded.
        html = fetch_page(OFFER_URLS[0])
        print(html[:500] if html else "Rien recupere")
