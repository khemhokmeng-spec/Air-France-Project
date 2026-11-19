"""Fetch Île-de-France offers and save them to the shared SQLite database."""

from backend.scrapers.ile_de_france import fetch_offers
from database.storage import DB_PATH, save_offers


def sync_ile_de_france(db_path=DB_PATH):
    return save_offers(fetch_offers(), db_path)


if __name__ == "__main__":
    count = sync_ile_de_france()
    print(f"{count} Région Île-de-France offers processed (including offers without a published deadline)")