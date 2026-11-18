"""SQLite storage for normalized funding offers."""

from contextlib import closing
from datetime import date
import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "funding.db"
FIELDS = (
    "titre", "financeur", "type_aide", "date_limite", "resume",
    "eligibilite", "pieces_requises", "mots_cles", "lien", "source", "date_maj",
)
TEXT_FIELDS = (
    "titre", "financeur", "type_aide", "date_limite", "resume",
    "eligibilite", "lien", "source", "date_maj",
)
LIST_FIELDS = ("pieces_requises", "mots_cles")

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS offers (
    id INTEGER PRIMARY KEY,
    titre TEXT NOT NULL,
    financeur TEXT NOT NULL,
    type_aide TEXT NOT NULL,
    date_limite TEXT NOT NULL,
    resume TEXT NOT NULL,
    eligibilite TEXT NOT NULL,
    pieces_requises TEXT NOT NULL,
    mots_cles TEXT NOT NULL,
    lien TEXT NOT NULL,
    source TEXT NOT NULL,
    date_maj TEXT NOT NULL,
    UNIQUE (source, titre, financeur, lien)
)
"""

INSERT_OFFER = """
INSERT INTO offers (titre, financeur, type_aide, date_limite, resume,
                    eligibilite, pieces_requises, mots_cles, lien, source, date_maj)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT (source, titre, financeur, lien) DO UPDATE SET
    type_aide = excluded.type_aide,
    date_limite = excluded.date_limite,
    resume = excluded.resume,
    eligibilite = excluded.eligibilite,
    pieces_requises = excluded.pieces_requises,
    mots_cles = excluded.mots_cles,
    date_maj = excluded.date_maj
"""


def _row_for_offer(offer):
    if not isinstance(offer, dict):
        raise TypeError("Each offer must be a dictionary")
    missing = set(FIELDS) - offer.keys()
    if missing:
        raise ValueError(f"Offer is missing fields: {', '.join(sorted(missing))}")
    for field in TEXT_FIELDS:
        if not isinstance(offer[field], str):
            raise TypeError(f"Offer field {field!r} must be a string")
    for field in LIST_FIELDS:
        if not isinstance(offer[field], list) or not all(isinstance(item, str) for item in offer[field]):
            raise TypeError(f"Offer field {field!r} must be a list of strings")
    if not all(offer[field].strip() for field in ("titre", "lien", "source")):
        raise ValueError("Offer title, link, and source must not be empty")
    for field in ("date_limite", "date_maj"):
        if offer[field]:
            try:
                if date.fromisoformat(offer[field]).isoformat() != offer[field]:
                    raise ValueError
            except ValueError as error:
                raise ValueError(f"Offer field {field!r} must use YYYY-MM-DD") from error
    return tuple(
        json.dumps(offer[field], ensure_ascii=False) if field in LIST_FIELDS else offer[field]
        for field in FIELDS
    )


def save_offers(offers, db_path=DB_PATH):
    """Insert offers or update the same source/title/funder/link record."""
    rows = [_row_for_offer(offer) for offer in offers]
    if not rows:
        return 0
    with closing(sqlite3.connect(db_path)) as connection:
        with connection:
            connection.execute(CREATE_TABLE)
            connection.executemany(INSERT_OFFER, rows)
    return len(rows)


def load_offers(db_path=DB_PATH):
    """Load all offers, with dated deadlines first and undated offers last."""
    if not Path(db_path).exists():
        return []
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "SELECT * FROM offers ORDER BY CASE WHEN date_limite = '' THEN 1 ELSE 0 END, date_limite, titre"
        ).fetchall()
    offers = []
    for row in rows:
        offer = dict(row)
        offer.pop("id")
        for field in LIST_FIELDS:
            offer[field] = json.loads(offer[field])
        offers.append(offer)
    return offers
