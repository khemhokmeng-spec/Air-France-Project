"""Fetch open ADEME offers and upsert them into SQLite."""

from backend.scrapers.ademe import fetch_offers
from database.storage import DB_PATH, save_offers


def sync_ademe(db_path=DB_PATH):
    """Collect offers and return the number processed by SQLite storage."""
    offers = fetch_offers()
    if not offers:
        # Most likely the source changed or is down.
        raise RuntimeError("No ADEME offer collected; database left unchanged")
    return save_offers(offers, db_path)


if __name__ == "__main__":
    count = sync_ademe()
    print(f"{count} ADEME offers saved to SQLite")
