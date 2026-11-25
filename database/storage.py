"""PostgreSQL storage for normalized collector offers."""

from datetime import date

from sqlalchemy import create_engine, select, case
from sqlalchemy.dialects.postgresql import insert

from database.connection import database_url
from database.models import CollectedOffer

FIELDS = (
    "titre", "financeur", "type_aide", "date_limite", "resume",
    "eligibilite", "pieces_requises", "mots_cles", "lien", "source", "date_maj",
)
TEXT_FIELDS = (
    "titre", "financeur", "type_aide", "date_limite", "resume",
    "eligibilite", "lien", "source", "date_maj",
)
LIST_FIELDS = ("pieces_requises", "mots_cles")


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
    return {field: offer[field] for field in FIELDS}


def _engine(url=None):
    engine = create_engine(url or database_url())
    if engine.dialect.name != "postgresql":
        engine.dispose()
        raise ValueError("Collector storage requires PostgreSQL")
    return engine


def save_offers(offers, url=None):
    """Upsert by source/title/funder/link in one transaction."""
    rows = [_row_for_offer(offer) for offer in offers]
    if not rows:
        return 0
    engine = _engine(url)
    table = CollectedOffer.__table__
    statement = insert(table)
    statement = statement.on_conflict_do_update(
        constraint="uq_collected_offer",
        set_={field: statement.excluded[field] for field in FIELDS
              if field not in ("source", "titre", "financeur", "lien")},
    )
    try:
        with engine.begin() as connection:
            connection.execute(statement, rows)
    finally:
        engine.dispose()
    return len(rows)


def load_offers(url=None, *, include_date_added=False):
    """Return dated offers first, followed by undated offers."""
    engine = _engine(url)
    table = CollectedOffer.__table__
    fields = FIELDS + ("date_ajout",) if include_date_added else FIELDS
    statement = select(*(table.c[field] for field in fields)).order_by(
        case((table.c.date_limite == "", 1), else_=0),
        table.c.date_limite, table.c.titre, table.c.id,
    )
    try:
        with engine.connect() as connection:
            return [dict(row) for row in connection.execute(statement).mappings()]
    finally:
        engine.dispose()
