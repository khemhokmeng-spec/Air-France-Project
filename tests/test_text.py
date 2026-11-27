"""Tests for the shared text helpers. Run with: python -m unittest discover tests"""

from unittest import TestCase

from backend.scrapers.text import shorten


class TestShorten(TestCase):
    def test_short_text_is_unchanged(self):
        self.assertEqual(shorten("Aide à la décarbonation", 500), "Aide à la décarbonation")
        self.assertEqual(shorten("", 500), "")

    def test_cut_never_splits_a_word(self):
        text = "Le programme finance des projets industriels innovants"

        self.assertEqual(shorten(text, 30), "Le programme finance des…")
        self.assertEqual(shorten(text, 25), "Le programme finance des…")

    def test_trailing_punctuation_is_removed_before_the_ellipsis(self):
        self.assertEqual(shorten("Subvention, prêt et garantie", 13), "Subvention…")
        self.assertEqual(shorten("Montant : 5 millions d'euros", 10), "Montant…")

    def test_result_never_exceeds_the_limit(self):
        text = "mot " * 400
        for limit in (50, 499, 500, 501):
            self.assertLessEqual(len(shorten(text, limit)), limit)
            self.assertTrue(shorten(text, limit).endswith("…"))

    def test_text_without_spaces_is_cut_at_the_limit(self):
        self.assertEqual(shorten("a" * 20, 10), "a" * 9 + "…")
