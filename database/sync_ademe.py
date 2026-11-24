"""Fetch open ADEME offers and upsert them into PostgreSQL."""

from backend.scrapers.ademe import fetch_offers
from database.storage import save_offers


def sync_ademe(url=None):
    """Collect offers and return the number processed by PostgreSQL storage."""
    offers = fetch_offers()
    if not offers:
        # Most likely the source changed or is down.
        raise RuntimeError("No ADEME offer collected; database left unchanged")
    return save_offers(offers, url)


if __name__ == "__main__":
    count = sync_ademe()
    print(f"{count} ADEME offers saved to PostgreSQL")
