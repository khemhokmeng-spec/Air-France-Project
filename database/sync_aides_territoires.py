"""Fetch Aides-territoires offers and upsert them into PostgreSQL."""

from backend.scrapers.aides_territoires import fetch_offers
from database.storage import save_offers


def sync_aides_territoires(max_pages=None, url=None):
    """Collect offers and return the number processed by PostgreSQL storage."""
    return save_offers(fetch_offers(max_pages=max_pages), url)


if __name__ == "__main__":
    count = sync_aides_territoires()
    print(f"{count} Aides-territoires offers saved to PostgreSQL")
