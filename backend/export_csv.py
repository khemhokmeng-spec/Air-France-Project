"""Common CSV export: every offer stored in PostgreSQL -> data/funding_offers.csv.

Run it after the sync scripts:

    python -m backend.export_csv

Columns: the common offer format of `database.storage` (including `source`
and `date_maj`), plus `date_ajout`.

`date_ajout` is the day an offer first appeared in the CSV. The database does
not store it, so it is carried over from the previous CSV: an offer already in
the file keeps its date, a new one gets today's date.
"""

import csv
from datetime import date
from pathlib import Path

from database.storage import FIELDS, LIST_FIELDS, load_offers

CSV_PATH = Path(__file__).resolve().parents[1] / "data" / "funding_offers.csv"
COLUMNS = FIELDS + ("date_ajout",)
# An offer is identified the same way as in the database.
IDENTITY = ("source", "titre", "financeur", "lien")


def _key(row):
    return tuple(row.get(field, "") for field in IDENTITY)


def _known_dates(path):
    """Read the date_ajout of the offers already present in the CSV."""
    if not Path(path).exists():
        return {}
    with open(path, newline="", encoding="utf-8") as file:
        return {
            _key(row): row["date_ajout"]
            for row in csv.DictReader(file)
            if row.get("date_ajout")
        }


def export_csv(url=None, csv_path=CSV_PATH, today=None):
    """Write every stored offer to the CSV. Return (offers written, new offers)."""
    offers = load_offers(url)
    if not offers:
        # Never replace the CSV with an empty file.
        raise RuntimeError("No offer in the database; run the sync scripts first")

    today = today or date.today().isoformat()
    known = _known_dates(csv_path)
    new = 0
    rows = []
    for offer in offers:
        row = dict(offer)
        for field in LIST_FIELDS:
            row[field] = ", ".join(offer[field])
        row["date_ajout"] = known.get(_key(row), today)
        new += _key(row) not in known
        rows.append(row)

    Path(csv_path).parent.mkdir(parents=True, exist_ok=True)
    with open(csv_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows), new


if __name__ == "__main__":
    count, new = export_csv()
    print(f"{count} offers exported ({new} new) -> {CSV_PATH.name}")
