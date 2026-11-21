"""Fetch open Bpifrance calls, save them to SQLite and export them to CSV."""

from backend.export_csv import write_offers_csv
from backend.scrapers.bpifrance import fetch_offers
from database.storage import DB_PATH, save_offers

CSV_PATH = DB_PATH.parent / "bpifrance_offers.csv"


def sync_bpifrance(db_path=DB_PATH, csv_path=CSV_PATH):
    """Return (number of offers processed, number of offers new in the CSV)."""
    offers = fetch_offers()
    if not offers:
        # Most likely the site changed or is down: keep the previous data.
        raise RuntimeError("No Bpifrance offer collected; CSV and database left unchanged")
    count = save_offers(offers, db_path)
    new = write_offers_csv(offers, csv_path)
    return count, new


if __name__ == "__main__":
    count, new = sync_bpifrance()
    print(f"{count} Bpifrance offers processed ({new} new) -> {CSV_PATH.name}")
