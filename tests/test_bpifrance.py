"""Tests for the Bpifrance scraper. Run with: python -m unittest discover tests"""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import requests

from backend.scrapers import bpifrance
from database.storage import load_offers, save_offers

CARD = """
<li><div class="article-card card-our-project md-card"><div class="desc-block">
  <ul class="option-list"><li><span class="rubrique rubrique-project">
      Appels à projets </span></li></ul>
  <span class="card-date">{dates}</span>
  <span class="event-date">J-97</span>
  <div class="desc">
    <h3><a href="/nos-appels-a-projets-concours/{slug}">{title}</a></h3>
    <p><a href="/nos-appels-a-projets-concours/{slug}">Texte de la carte...</a></p>
  </div>
  <div class="bottom-block"><a href="https://example.test/" class="see-more">En savoir plus</a></div>
</div></div></li>
"""


def listing(*cards):
    return '<html><body><ul class="listing-block">' + "".join(cards) + "</ul></body></html>"


LISTING = listing(
    CARD.format(dates="30/10/2026 au 23/02/2027", slug="metaux-critiques-3",
                title="Appel à projets : Métaux critiques 3"),
    CARD.format(dates="01/01/2020 au 01/02/2020", slug="ancien", title="Ancien appel"),
)

DETAIL = """
<html><body><main><div class="article-content-section">
  <div class="title-block"><span class="event-date">30 octobre 2026 au 23 février 2027</span>
    <h1>Appel à projets : Métaux critiques 3</h1></div>
  <div class="info-block"><ul class="option-list">
    <li><span class="rubrique">Appels à projets</span></li>
    <li><a><span class="card-label">Industrie</span></a></li>
    <li><a><span class="card-label">Innovation</span></a></li>
  </ul></div>
  <div class="body-content">
    <div class="lg-col">
      <h2>Projets attendus :</h2>
      <p>Priorité aux projets qui réduisent la dépendance.</p>
      <ul><li>Sécurisation des chaînes de valeur ;</li><li>Réduction de l'empreinte.</li></ul>
      <h2>Critères d’éligibilité&nbsp;:</h2>
      <ol><li>Dossier complet.</li><li>Entreprise immatriculée en France.</li></ol>
      <h2>Contacts :</h2>
      <p>aap@example.test</p>
    </div>
    <div class="sm-col"><div class="article-custom-block">
      <h4>Documents à télécharger</h4>
      <ul class="download-list">
        <li><a href="/download/1"><span class="text">Dossier de candidature</span></a></li>
        <li><a href="/download/2"><span class="text">Cahier des charges</span></a></li>
      </ul></div></div>
  </div>
</div></main></body></html>
"""

ROBOTS = "User-agent: *\nDisallow: /admin/\n"


def response(text):
    reply = Mock()
    reply.text = text
    return reply


class TestParsing(TestCase):
    def test_parse_listing_reads_each_card(self):
        cards = bpifrance.parse_listing(LISTING)

        self.assertEqual(len(cards), 2)
        self.assertEqual(cards[0], {
            "titre": "Appel à projets : Métaux critiques 3",
            "lien": "https://www.bpifrance.fr/nos-appels-a-projets-concours/metaux-critiques-3",
            "categorie": "Appels à projets",
            "date_limite": "2027-02-23",
            "extrait": "Texte de la carte...",
        })

    def test_parse_detail_reads_labels_sections_and_documents(self):
        detail = bpifrance.parse_detail(DETAIL)

        self.assertEqual(detail["labels"], ["Industrie", "Innovation"])
        self.assertEqual(detail["documents"], ["Dossier de candidature", "Cahier des charges"])
        self.assertEqual(detail["intro"], "")
        self.assertEqual([title for title, _ in detail["sections"]],
                         ["Projets attendus", "Critères d’éligibilité", "Contacts"])

    def test_convert_matches_shared_offer_schema(self):
        card = bpifrance.parse_listing(LISTING)[0]
        offer = bpifrance.convert(card, bpifrance.parse_detail(DETAIL))

        self.assertEqual(offer["titre"], "Appel à projets : Métaux critiques 3")
        self.assertEqual(offer["financeur"], "Bpifrance")
        self.assertEqual(offer["type_aide"], "Appel à projets")
        self.assertEqual(offer["date_limite"], "2027-02-23")
        self.assertEqual(
            offer["resume"],
            "Projets attendus : Priorité aux projets qui réduisent la dépendance. "
            "Sécurisation des chaînes de valeur ; Réduction de l'empreinte.",
        )
        self.assertEqual(offer["eligibilite"],
                         "Dossier complet. Entreprise immatriculée en France.")
        self.assertEqual(offer["pieces_requises"],
                         ["Dossier de candidature", "Cahier des charges"])
        self.assertEqual(offer["mots_cles"], ["Industrie", "Innovation"])
        self.assertEqual(offer["lien"], card["lien"])

        with TemporaryDirectory() as directory:
            db_path = Path(directory) / "funding.db"
            self.assertEqual(save_offers([offer], db_path), 1)
            self.assertEqual(load_offers(db_path), [offer])

    def test_convert_without_detail_uses_the_card(self):
        card = bpifrance.parse_listing(LISTING)[0]
        offer = bpifrance.convert(card)

        self.assertEqual(offer["resume"], "Texte de la carte...")
        self.assertEqual(offer["eligibilite"], "")
        self.assertEqual(offer["pieces_requises"], [])

    def test_eligibility_recognises_other_section_titles(self):
        for title in ("Porteurs de projet", "Quelle est la cible visée ?", "Bénéficiaires"):
            detail = {"sections": [("Projets attendus", "A"), (title, "Les PME")]}
            self.assertEqual(bpifrance.eligibility(detail), "Les PME", title)
        detail = {"sections": [("Critères de sélection", "Qualité du projet")]}
        self.assertEqual(bpifrance.eligibility(detail), "")

    def test_long_texts_are_shortened(self):
        card = bpifrance.parse_listing(LISTING)[0]
        detail = {"labels": [], "documents": [], "intro": "mot " * 400,
                  "sections": [("Éligibilité", "mot " * 1000)]}
        offer = bpifrance.convert(card, detail)

        self.assertEqual(len(offer["resume"]), bpifrance.RESUME_MAX)
        self.assertEqual(len(offer["eligibilite"]), bpifrance.ELIGIBILITY_MAX)


@patch("backend.scrapers.bpifrance.time.sleep")
class TestFetch(TestCase):
    def test_fetch_offers_follows_pages_and_skips_closed_calls(self, sleep):
        second_page = listing(CARD.format(dates="01/01/2026 au 31/12/2099",
                                          slug="autre", title="Autre appel"))
        replies = [response(ROBOTS), response(LISTING), response(second_page),
                   response(listing()), response(DETAIL), response(DETAIL)]

        with patch("backend.scrapers.bpifrance.requests.get", side_effect=replies) as get:
            offers = bpifrance.fetch_offers()

        self.assertEqual([offer["titre"] for offer in offers],
                         ["Appel à projets : Métaux critiques 3", "Autre appel"])
        self.assertEqual([call.kwargs.get("params") for call in get.call_args_list[1:4]],
                         [{"page": 0}, {"page": 1}, {"page": 2}])
        self.assertEqual(get.call_args_list[4].args[0],
                         "https://www.bpifrance.fr/nos-appels-a-projets-concours/metaux-critiques-3")
        self.assertEqual(sleep.call_count, 5)  # one pause before every page

    def test_fetch_offers_keeps_listing_data_when_a_call_page_fails(self, sleep):
        replies = [response(ROBOTS), response(LISTING), response(listing()),
                   requests.ConnectionError("down")]

        with patch("backend.scrapers.bpifrance.requests.get", side_effect=replies), \
                patch("builtins.print"):
            offers = bpifrance.fetch_offers()

        self.assertEqual(len(offers), 1)
        self.assertEqual(offers[0]["resume"], "Texte de la carte...")

    def test_pages_forbidden_by_robots_are_not_fetched(self, sleep):
        robots = "User-agent: *\nDisallow: /nos-appels-a-projets-concours\n"

        with patch("backend.scrapers.bpifrance.requests.get",
                   side_effect=[response(robots)]) as get:
            with self.assertRaises(PermissionError):
                bpifrance.fetch_offers()

        get.assert_called_once()
