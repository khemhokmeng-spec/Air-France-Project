"""Fetch Aides-territoires offers and upsert them into SQLite."""

from backend.scrapers.aides_territoires import fetch_offers
from database.storage import DB_PATH, save_offers


def sync_aides_territoires(max_pages=None, db_path=DB_PATH):
    """Collect offers and return the number processed by SQLite storage."""
    return save_offers(fetch_offers(max_pages=max_pages), db_path)


if __name__ == "__main__":
    count = sync_aides_territoires()
    print(f"{count} Aides-territoires offers saved to SQLite")
