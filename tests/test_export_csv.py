"""Tests for the common CSV export. Run with: python -m unittest discover tests"""

import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from backend.export_csv import COLUMNS, export_csv
from database.storage import FIELDS, save_offers


def offer(**changes):
    base = {
        "titre": "Aide A", "financeur": "ADEME", "type_aide": "Subvention",
        "date_limite": "2027-01-31", "resume": "Résumé", "eligibilite": "PME",
        "pieces_requises": ["Dossier", "Devis"], "mots_cles": ["énergie", "bâtiment"],
        "lien": "https://example.test/a", "source": "Source A", "date_maj": "2026-11-01",
    }
    return {**base, **changes}


def read(path):
    with open(path, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


class TestExportCsv(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = Path(directory.name) / "funding.db"
        self.csv = Path(directory.name) / "funding_offers.csv"

    def test_exports_every_source_with_the_common_columns(self):
        other = offer(titre="Appel B", financeur="Bpifrance", source="Bpifrance",
                      lien="https://example.test/b", date_limite="", date_maj="")
        save_offers([offer(), other], self.db)

        self.assertEqual(export_csv(self.db, self.csv, today="2026-11-24"), (2, 2))
        rows = read(self.csv)

        self.assertEqual(tuple(rows[0].keys()), COLUMNS)
        self.assertEqual(COLUMNS, FIELDS + ("date_ajout",))
        self.assertEqual([row["source"] for row in rows], ["Source A", "Bpifrance"])
        self.assertEqual(rows[0]["date_maj"], "2026-11-01")
        self.assertEqual(rows[0]["pieces_requises"], "Dossier, Devis")
        self.assertEqual(rows[0]["mots_cles"], "énergie, bâtiment")

    def test_date_ajout_is_kept_from_the_previous_csv(self):
        save_offers([offer()], self.db)
        export_csv(self.db, self.csv, today="2026-11-20")
        save_offers([offer(resume="Résumé modifié"), offer(titre="Aide C")], self.db)

        self.assertEqual(export_csv(self.db, self.csv, today="2026-11-24"), (2, 1))

        dates = {row["titre"]: row["date_ajout"] for row in read(self.csv)}
        self.assertEqual(dates, {"Aide A": "2026-11-20", "Aide C": "2026-11-24"})

    def test_same_title_and_link_from_two_sources_are_two_offers(self):
        save_offers([offer()], self.db)
        export_csv(self.db, self.csv, today="2026-11-20")
        save_offers([offer(source="Source B")], self.db)

        self.assertEqual(export_csv(self.db, self.csv, today="2026-11-24"), (2, 1))

    def test_empty_database_does_not_overwrite_the_csv(self):
        self.csv.write_text("previous content", encoding="utf-8")

        with self.assertRaises(RuntimeError):
            export_csv(self.db, self.csv)

        self.assertEqual(self.csv.read_text(encoding="utf-8"), "previous content")
