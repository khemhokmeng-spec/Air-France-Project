"""Fetch open Bpifrance calls and upsert them into PostgreSQL."""

from backend.scrapers.bpifrance import fetch_offers
from database.storage import save_offers


def sync_bpifrance(url=None):
    """Collect offers and return the number processed by PostgreSQL storage."""
    offers = fetch_offers()
    if not offers:
        # Most likely the site changed or is down.
        raise RuntimeError("No Bpifrance offer collected; database left unchanged")
    return save_offers(offers, url)


if __name__ == "__main__":
    count = sync_bpifrance()
    print(f"{count} Bpifrance offers saved to PostgreSQL")
