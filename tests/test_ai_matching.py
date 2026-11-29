import unittest
import pandas as pd

from ai.matching import match_funding
from ai.semantic_matching import semantic_match


class TestAIMatching(unittest.TestCase):

    def setUp(self):
        self.offers = pd.DataFrame({
            "titre": [
                "Sustainable aviation",
                "Agricultural development",
                "Digital innovation"
            ],
            "resume": [
                "Reducing aircraft carbon emissions",
                "Supporting agricultural production",
                "Developing digital technologies"
            ],
            "mots_cles": [
                "aviation, carbon, sustainability",
                "agriculture, farming",
                "digital, innovation"
            ]
        })

        self.project = (
            "Sustainable aviation and carbon emissions"
        )

    def test_tfidf_ranking(self):
        results = match_funding(
            self.project, self.offers
        )

        self.assertEqual(
            results.iloc[0]["titre"],
            "Sustainable aviation"
        )

    def test_semantic_ranking(self):
        results = semantic_match(
            self.project, self.offers
        )

        self.assertEqual(
            results.iloc[0]["titre"],
            "Sustainable aviation"
        )

    def test_score_range(self):
        for matcher in (match_funding, semantic_match):
            results = matcher(
                self.project, self.offers
            )

            self.assertTrue(
                results["score"].between(0, 100).all()
            )

    def test_empty_project(self):
        for matcher in (match_funding, semantic_match):
            results = matcher("", self.offers)
            self.assertTrue(
                (results["score"] == 0).all()
            )

    def test_empty_dataset(self):
        empty = self.offers.iloc[:0]

        for matcher in (match_funding, semantic_match):
            results = matcher(self.project, empty)
            self.assertTrue(results.empty)

    def test_original_dataset(self):
        original = self.offers.copy(deep=True)

        for matcher in (match_funding, semantic_match):
            matcher(self.project, self.offers)

            pd.testing.assert_frame_equal(
                self.offers, original
            )

    def test_multilingual_matching(self):
        offers = pd.DataFrame({
            "titre": [
                "Agriculture biologique",
                "Carburants aviation durables"
            ],
            "resume": [
                "Production agricole et cultures",
                "Réduction des émissions des avions"
            ],
            "mots_cles": [
                "agriculture",
                "aviation, décarbonation"
            ]
        })

        results = semantic_match(
            "Sustainable aviation fuels",
            offers
        )

        self.assertEqual(
            results.iloc[0]["titre"],
            "Carburants aviation durables"
        )


if __name__ == "__main__":
    unittest.main()
