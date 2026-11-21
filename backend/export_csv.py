"""Export collected offers to the CSV format agreed with the frontend team.

Columns: titre, financeur, type_aide, date_limite, date_ajout, resume,
eligibilite, pieces_requises, mots_cles, lien.

`date_ajout` is the day we first collected an offer. It is kept from the
previous CSV when the offer was already there, so the app can show what is new.
"""

import csv
from datetime import date
from pathlib import Path

COLUMNS = (
    "titre", "financeur", "type_aide", "date_limite", "date_ajout", "resume",
    "eligibilite", "pieces_requises", "mots_cles", "lien",
)


def _key(row):
    return (row["titre"], row["lien"])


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


def write_offers_csv(offers, path, today=None):
    """Write the offers to `path` and return how many of them are new."""
    today = today or date.today().isoformat()
    known = _known_dates(path)
    new = 0
    rows = []
    for offer in offers:
        row = {column: offer.get(column, "") for column in COLUMNS}
        row["pieces_requises"] = ", ".join(offer["pieces_requises"])
        row["mots_cles"] = ", ".join(offer["mots_cles"])
        row["date_ajout"] = known.get(_key(row), today)
        new += _key(row) not in known
        rows.append(row)

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return new
