"""Fetch Île-de-France offers and save them to the shared PostgreSQL database."""

from backend.scrapers.ile_de_france import fetch_offers
from database.storage import save_offers


def sync_ile_de_france(url=None):
    return save_offers(fetch_offers(), url)


if __name__ == "__main__":
    count = sync_ile_de_france()
    print(f"{count} Région Île-de-France offers processed (including offers without a published deadline)")
