"""Fetch open Bpifrance calls and upsert them into SQLite."""

from backend.scrapers.bpifrance import fetch_offers
from database.storage import DB_PATH, save_offers


def sync_bpifrance(db_path=DB_PATH):
    """Collect offers and return the number processed by SQLite storage."""
    offers = fetch_offers()
    if not offers:
        # Most likely the site changed or is down.
        raise RuntimeError("No Bpifrance offer collected; database left unchanged")
    return save_offers(offers, db_path)


if __name__ == "__main__":
    count = sync_bpifrance()
    print(f"{count} Bpifrance offers saved to SQLite")
