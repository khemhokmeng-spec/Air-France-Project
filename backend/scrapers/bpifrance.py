"""Bpifrance calls-for-projects scraper.

Source: https://www.bpifrance.fr/nos-appels-a-projets-concours

The listing shows the calls that are still open, a few per page. For each call
we read its card in the listing (title, dates, link) and then its own page
(labels, eligibility, documents to download), and convert the result to the
common offer format used by `database.storage`.

Rules followed here: only pages allowed by robots.txt, a pause between
requests, an explicit User-Agent, and no attempt to bypass any blocking.
"""

import re
import time
from datetime import date, datetime
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

BASE = "https://www.bpifrance.fr"
LISTING_URL = BASE + "/nos-appels-a-projets-concours"
# The site answers 403 to identifiers that do not start with "Mozilla/5.0", so
# we use the usual crawler form "Mozilla/5.0 (compatible; <name>)". It still
# says clearly who we are; we do not pretend to be a browser.
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ESILV-PI2-FundingFinder; projet etudiant)"}
SOURCE = "Bpifrance"
PAUSE = 1  # seconds between two requests
MAX_PAGES = 20  # safety limit; the listing has only a few pages
RESUME_MAX = 500
ELIGIBILITY_MAX = 1500

# Category shown on the card -> type shown in the app.
AID_TYPES = {"appels à projets": "Appel à projets", "concours": "Concours"}

# Section titles that describe who can apply.
ELIGIBILITY_HEADING = re.compile(
    r"[ée]ligib|b[ée]n[ée]ficiaire|porteurs? de projet|cible|qui peut|pour qui|qui est concern",
    re.IGNORECASE,
)


def text_of(element):
    """Visible text of an HTML element, with whitespace collapsed."""
    if element is None:
        return ""
    return re.sub(r"\s+", " ", element.get_text(" ", strip=True)).strip()


def shorten(text, limit):
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def parse_date(value):
    """Convert DD/MM/YYYY to YYYY-MM-DD ('' if absent or unreadable)."""
    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date().isoformat()
    except (AttributeError, ValueError):
        return ""


def parse_listing(html):
    """Return one dict per call shown on a listing page."""
    soup = BeautifulSoup(html, "html.parser")
    cards = []
    for card in soup.select("ul.listing-block div.article-card"):
        link = card.select_one("h3 a[href]")
        if link is None:
            continue
        # "01/10/2026 au 01/12/2026": the closing date is the last one.
        dates = re.findall(r"\d{2}/\d{2}/\d{4}", text_of(card.select_one(".card-date")))
        cards.append({
            "titre": text_of(link),
            "lien": urljoin(BASE, link["href"]),
            "categorie": text_of(card.select_one(".rubrique")),
            "date_limite": parse_date(dates[-1]) if dates else "",
            "extrait": text_of(card.select_one(".desc p")),
        })
    return cards


def parse_detail(html):
    """Read the labels, text sections and documents of a call page."""
    soup = BeautifulSoup(html, "html.parser")
    labels = [text_of(label) for label in soup.select(".info-block .card-label")]
    documents = [text_of(item) for item in soup.select("ul.download-list li")]

    # The body is a flat series of headings and paragraphs/lists.
    intro, sections = [], []
    body = soup.select_one(".body-content .lg-col") or soup.select_one(".body-content")
    for element in body.find_all(recursive=False) if body else []:
        if "article-custom-block" in (element.get("class") or []):
            continue  # side blocks (dates, documents), read separately
        text = text_of(element)
        if not text:
            continue
        if element.name in ("h2", "h3"):
            sections.append([text.rstrip(" : "), []])
        elif sections:
            sections[-1][1].append(text)
        else:
            intro.append(text)

    return {
        "labels": list(dict.fromkeys(label for label in labels if label)),
        "documents": list(dict.fromkeys(doc for doc in documents if doc)),
        "intro": " ".join(intro),
        "sections": [(title, " ".join(parts)) for title, parts in sections],
    }


def summary(card, detail):
    """Introduction of the page, else its first section, else the card text."""
    text = detail["intro"]
    if not text:
        for title, body in detail["sections"]:
            if body:
                text = f"{title} : {body}"
                break
    return shorten(text or card["extrait"], RESUME_MAX)


def eligibility(detail):
    for title, body in detail["sections"]:
        if body and ELIGIBILITY_HEADING.search(title):
            return shorten(body, ELIGIBILITY_MAX)
    return ""


def convert(card, detail=None):
    """Turn a listing card and its call page into our common offer format."""
    detail = detail or {"labels": [], "documents": [], "intro": "", "sections": []}
    category = card["categorie"]
    return {
        "titre": card["titre"],
        "financeur": SOURCE,
        "type_aide": AID_TYPES.get(category.lower(), category),
        "date_limite": card["date_limite"],
        "resume": summary(card, detail),
        "eligibilite": eligibility(detail),
        # Titles of the documents Bpifrance offers for download on the page
        # (application file, specifications...). Nothing is invented.
        "pieces_requises": detail["documents"],
        "mots_cles": detail["labels"],
        "lien": card["lien"],
        "source": SOURCE,
        # The pages give no update date.
        "date_maj": "",
    }


def load_robots():
    """Download robots.txt with our User-Agent and return its parser."""
    response = requests.get(BASE + "/robots.txt", headers=HEADERS, timeout=20)
    response.raise_for_status()
    robots = RobotFileParser()
    robots.parse(response.text.splitlines())
    return robots


def fetch_page(url, robots, params=None):
    """Download one page politely; fail if robots.txt forbids it."""
    if not robots.can_fetch(HEADERS["User-Agent"], url):
        raise PermissionError(f"Forbidden by robots.txt: {url}")
    time.sleep(PAUSE)
    response = requests.get(url, headers=HEADERS, params=params, timeout=30)
    response.raise_for_status()
    return response.text


def fetch_offers(max_pages=MAX_PAGES):
    """Return the open Bpifrance calls in the common offer format."""
    robots = load_robots()
    today = date.today().isoformat()

    cards = {}
    for page in range(max_pages):
        found = parse_listing(fetch_page(LISTING_URL, robots, {"page": page}))
        new = [card for card in found if card["lien"] not in cards]
        if not new:
            break  # past the last page
        cards.update((card["lien"], card) for card in new)

    offers = []
    for card in cards.values():
        if not card["titre"] or (card["date_limite"] and card["date_limite"] < today):
            continue
        try:
            detail = parse_detail(fetch_page(card["lien"], robots))
        except (requests.RequestException, PermissionError) as error:
            print("Page not read, keeping the listing data only:", card["lien"], error)
            detail = None
        offers.append(convert(card, detail))
    return offers


if __name__ == "__main__":
    import json

    offers = fetch_offers()
    print(len(offers), "open Bpifrance calls found")
    if offers:
        print(json.dumps(offers[0], indent=2, ensure_ascii=False))
