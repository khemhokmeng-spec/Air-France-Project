import unittest
from unittest.mock import patch

import pandas as pd

from ai.scoring import rank_funding, find_aviation_terms
from ai.summarizer import (
    recommend_funding,
    generate_summary,
    clean_text
)


class TestAdvancedScoring(unittest.TestCase):

    def setUp(self):
        self.offers = pd.DataFrame({
            "titre": [
                "Sustainable aviation",
                "Agriculture",
                "Expired aviation funding"
            ],
            "resume": [
                "Reducing aircraft emissions",
                "Supporting farming",
                "Supporting aviation research"
            ],
            "mots_cles": [
                "aviation",
                "agriculture",
                "aviation"
            ],
            "financeur": [
                "European Commission",
                "Regional Council",
                "European Commission"
            ],
            "date_limite": [
                "2030-12-31",
                None,
                "2020-12-31"
            ],
            "eligibilite": [
                "Industrial companies",
                None,
                "Companies"
            ]
        })

        self.project = "Sustainable aviation fuels"

    def test_aviation_detection(self):
        self.assertIn(
            "aeronautique",
            find_aviation_terms("Industrie aéronautique")
        )

    def test_expired_funding_removed(self):
        results = rank_funding(
            self.project,
            self.offers,
            today="2026-11-29"
        )

        self.assertEqual(len(results), 2)

        self.assertNotIn(
            "Expired aviation funding",
            results["titre"].tolist()
        )

    def test_unknown_deadline_retained(self):
        results = rank_funding(
            self.project,
            self.offers,
            today="2026-11-29"
        )

        self.assertIn(
            "Unknown",
            results["deadline_status"].tolist()
        )

    def test_hybrid_scoring(self):
        results = rank_funding(
            self.project,
            self.offers,
            today="2026-11-29"
        )

        self.assertEqual(
            results.iloc[0]["titre"],
            "Sustainable aviation"
        )

        self.assertTrue(
            results["score"].between(0, 100).all()
        )

    def test_hybrid_formula(self):
        results = rank_funding(
            self.project,
            self.offers,
            today="2026-11-29"
        )

        expected = (
            0.8 * results["semantic_score"] +
            0.2 * results["industry_score"]
        )

        pd.testing.assert_series_equal(
            results["score"],
            expected,
            check_names=False
        )

    def test_invalid_weight(self):
        with self.assertRaises(ValueError):
            rank_funding(
                self.project,
                self.offers,
                semantic_weight=1.5
            )

    def test_missing_information(self):
        self.assertEqual(
            clean_text(None),
            "Information unavailable"
        )

    def test_summary_generation(self):
        results = rank_funding(
            self.project,
            self.offers,
            today="2026-11-29"
        )

        summary = generate_summary(results.iloc[0])

        self.assertIn("title", summary)
        self.assertIn("explanation", summary)
        self.assertIn("relevance_score", summary)
        self.assertIn("eligibility", summary)

    def test_empty_project(self):
        results = recommend_funding("", self.offers)

        self.assertEqual(results, [])

    def test_top_k(self):
        results = recommend_funding(
            self.project,
            self.offers,
            top_k=1
        )

        self.assertEqual(len(results), 1)


if __name__ == "__main__":
    unittest.main()
