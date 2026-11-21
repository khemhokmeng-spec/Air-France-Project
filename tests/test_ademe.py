"""Tests for the ADEME collector. Run with: python -m unittest discover tests"""

import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from backend.export_csv import COLUMNS, write_offers_csv
from backend.scrapers import ademe
from database.storage import load_offers, save_offers

PROGRAM = {
    "id": "etude-test",
    "titre": 'Étude "Chaleur fatale"',
    "promesse": "Valorisez votre chaleur",
    "description": "L’ADEME finance **votre étude**.\\\nVoir le [guide](https://example.test/guide).",
    "opérateur de contact": "ADEME",
    "autres opérateurs": ["Région Bretagne", "ADEME"],
    "url": "https://agirpourlatransition.ademe.fr/entreprises/aides-financieres/test",
    "nature de l'aide": "étude",
    "montant du financement": "Jusqu'à 70% du coût de l'étude",
    "début de validité": "01/01/2023",
    "fin de validité": "31/12/2026",
    "conditions d'éligibilité": {
        "taille de l'entreprise": ["Toutes tailles"],
        "secteur géographique": ["France et territoires d'outre-mer"],
        "autres critères d'éligibilité": ["Avoir réalisé un **bilan GES**.", "Projet non commencé"],
    },
    "filters": {"theme": ["energy", "building"]},
}


def program(**changes):
    return {**PROGRAM, **changes}


class TestConvert(TestCase):
    def test_convert_matches_shared_offer_schema(self):
        offer = ademe.convert(PROGRAM)

        self.assertEqual(offer["titre"], 'Étude "Chaleur fatale"')
        self.assertEqual(offer["financeur"], "ADEME, Région Bretagne")
        self.assertEqual(offer["type_aide"], "Étude")
        self.assertEqual(offer["date_limite"], "2026-12-31")
        self.assertEqual(
            offer["resume"],
            "L’ADEME finance votre étude. Voir le guide. "
            "Montant : Jusqu'à 70% du coût de l'étude.",
        )
        self.assertEqual(
            offer["eligibilite"],
            "Taille de l'entreprise : Toutes tailles | "
            "Secteur géographique : France et territoires d'outre-mer | "
            "Autres critères : Avoir réalisé un bilan GES. ; Projet non commencé",
        )
        self.assertEqual(offer["pieces_requises"], [])
        self.assertEqual(offer["mots_cles"], ["énergie", "bâtiment", "étude"])
        self.assertEqual(offer["lien"], PROGRAM["url"])
        self.assertEqual(offer["source"], ademe.SOURCE)

    def test_convert_handles_missing_optional_fields(self):
        offer = ademe.convert(
            {"id": "pret-test", "titre": "Prêt test", "opérateur de contact": "ADEME",
             "nature de l'aide": "prêt", "montant du prêt": "De 10 000 € à 100 000 €"}
        )

        self.assertEqual(offer["type_aide"], "Prêt")
        self.assertEqual(offer["date_limite"], "")
        self.assertEqual(offer["resume"], "Montant : De 10 000 € à 100 000 €.")
        self.assertEqual(offer["eligibilite"], "")
        self.assertEqual(
            offer["lien"],
            "https://mission-transition-ecologique.beta.gouv.fr/aides-entreprise/pret-test",
        )

    def test_placeholder_end_date_is_not_a_deadline(self):
        offer = ademe.convert(program(**{"fin de validité": "31/12/2099"}))

        self.assertEqual(offer["date_limite"], "")

    def test_summary_never_exceeds_limit_and_keeps_amount(self):
        offer = ademe.convert(program(description="mot " * 400))

        self.assertLessEqual(len(offer["resume"]), ademe.RESUME_MAX)
        self.assertTrue(offer["resume"].endswith("Montant : Jusqu'à 70% du coût de l'étude."))

    def test_converted_offer_is_accepted_by_storage(self):
        offer = ademe.convert(PROGRAM)
        with TemporaryDirectory() as directory:
            db_path = Path(directory) / "funding.db"
            self.assertEqual(save_offers([offer], db_path), 1)
            self.assertEqual(save_offers([offer], db_path), 1)  # no duplicate
            self.assertEqual(load_offers(db_path), [offer])


class TestFilters(TestCase):
    def test_is_ademe_program_checks_all_operators(self):
        self.assertTrue(ademe.is_ademe_program(PROGRAM))
        self.assertTrue(ademe.is_ademe_program(
            {"opérateur de contact": "Bpifrance", "autres opérateurs": ["ADEME"]}))
        self.assertFalse(ademe.is_ademe_program(
            {"opérateur de contact": "Bpifrance", "autres opérateurs": None}))
        self.assertFalse(ademe.is_ademe_program({"opérateur de contact": "Academe"}))

    def test_is_open(self):
        today = "2026-11-22"
        self.assertTrue(ademe.is_open(program(**{"fin de validité": "22/11/2026"}), today))
        self.assertTrue(ademe.is_open(program(**{"fin de validité": None}), today))
        self.assertFalse(ademe.is_open(program(**{"fin de validité": "21/11/2026"}), today))
        self.assertFalse(ademe.is_open(
            program(**{"aide temporairement indisponible": "oui"}), today))

    def test_fetch_offers_keeps_only_open_ademe_programs(self):
        response = Mock()
        response.json.return_value = [
            program(titre="Open"),
            program(titre="No deadline", **{"fin de validité": None}),
            program(titre="Expired", **{"fin de validité": "01/01/2020"}),
            program(titre="Other funder",
                    **{"opérateur de contact": "Bpifrance", "autres opérateurs": None}),
        ]

        with patch("backend.scrapers.ademe.requests.get", return_value=response) as get:
            offers = ademe.fetch_offers()

        self.assertEqual([offer["titre"] for offer in offers], ["Open", "No deadline"])
        get.assert_called_once()
        self.assertEqual(get.call_args.args[0], ademe.API_URL)
        response.raise_for_status.assert_called_once()

    def test_fetch_programs_rejects_unexpected_payload(self):
        response = Mock()
        response.json.return_value = {"error": True}
        with patch("backend.scrapers.ademe.requests.get", return_value=response):
            with self.assertRaises(ValueError):
                ademe.fetch_programs()


class TestCsvExport(TestCase):
    def test_csv_has_agreed_columns_and_keeps_first_collection_date(self):
        first = ademe.convert(PROGRAM)
        second = ademe.convert(program(titre="Nouvelle aide"))

        with TemporaryDirectory() as directory:
            path = Path(directory) / "offers.csv"
            self.assertEqual(write_offers_csv([first], path, today="2026-11-20"), 1)
            self.assertEqual(write_offers_csv([first, second], path, today="2026-11-22"), 1)
            with open(path, newline="", encoding="utf-8") as file:
                rows = list(csv.DictReader(file))

        self.assertEqual(tuple(rows[0].keys()), COLUMNS)
        self.assertEqual([row["date_ajout"] for row in rows], ["2026-11-20", "2026-11-22"])
        self.assertEqual(rows[0]["mots_cles"], "énergie, bâtiment, étude")
        self.assertEqual(rows[0]["pieces_requises"], "")
