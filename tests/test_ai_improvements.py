import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from ai.semantic_matching import (
    load_model,
    chunk_text,
    embed_documents
)
from ai.scoring import rank_funding
from ai.summarizer import (
    clean_text,
    generate_summary,
    recommend_funding
)


class TestAIImprovements(unittest.TestCase):

    def setUp(self):
        self.offer = {
            "titre": "Aviation durable",
            "semantic_score": 80.0,
            "industry_score": 40.0,
            "score": 72.0,
            "matched_terms": ["aviation", "aircraft"],
            "deadline_status": "Not expired",
            "eligibility_status": "Manual review required"
        }

    def test_french_output(self):
        summary = generate_summary(self.offer, language="fr")

        self.assertIn(
            "Similarité sémantique",
            summary["explanation"]
        )

    def test_english_backward_compatibility(self):
        summary = generate_summary(self.offer)

        self.assertIn(
            "Semantic similarity",
            summary["explanation"]
        )

    def test_structured_recommendations(self):
        summary = generate_summary(self.offer)

        self.assertIsInstance(summary["strengths"], list)
        self.assertIsInstance(summary["weaknesses"], list)

        self.assertEqual(summary["semantic_score"], 80.0)
        self.assertEqual(summary["industry_score"], 40.0)
        self.assertEqual(summary["relevance_score"], 72.0)

    def test_french_missing_information(self):
        self.assertEqual(
            clean_text(None, language="fr"),
            "Information indisponible"
        )

    def test_invalid_language(self):
        with self.assertRaises(ValueError):
            generate_summary(self.offer, language="invalid")

    def test_french_recommendation_integration(self):
        ranked = pd.DataFrame([self.offer])

        with patch(
            "ai.summarizer.rank_funding",
            return_value=ranked
        ):
            results = recommend_funding(
                "Aviation durable",
                pd.DataFrame(),
                language="fr"
            )

        self.assertIn(
            "Similarité sémantique",
            results[0]["explanation"]
        )

    def test_progressive_aviation_score(self):
        offers = pd.DataFrame({
            "titre": [
                "Agriculture",
                "aviation aviation aviation",
                "aviation aircraft",
                "aviation aircraft airport avion aerospace"
            ],
            "resume": [""] * 4,
            "mots_cles": [""] * 4,
            "date_limite": [None] * 4,
            "eligibilite": [None] * 4
        })

        def fake_semantic(project, data):
            result = data.copy()
            result["score"] = 60.0
            return result

        with patch(
            "ai.scoring.semantic_match",
            side_effect=fake_semantic
        ):
            results = rank_funding(
                "Sustainable aviation", offers
            )

        self.assertEqual(
            sorted(results["industry_score"].tolist()),
            [0.0, 20.0, 40.0, 100.0]
        )

    def test_short_document(self):
        model = load_model()
        text = "Sustainable aviation"

        self.assertEqual(chunk_text(text, model), [text])

    def test_empty_document(self):
        model = load_model()

        self.assertEqual(chunk_text("", model), [])

    def test_long_document_chunking(self):
        model = load_model()

        text = (
            "Air France develops sustainable "
            "aviation technologies. "
        ) * 200

        chunks = chunk_text(text, model)

        self.assertGreater(len(chunks), 1)

        for chunk in chunks:
            tokens = model.tokenizer.encode(
                chunk,
                add_special_tokens=True,
                truncation=False,
                verbose=False
            )

            self.assertLessEqual(
                len(tokens),
                model.max_seq_length
            )

    def test_document_embeddings(self):
        model = load_model()

        texts = [
            "Sustainable aviation",
            "Reducing aircraft emissions. " * 200
        ]

        embeddings = embed_documents(texts, model)

        self.assertEqual(embeddings.shape[0], 2)

        np.testing.assert_allclose(
            np.linalg.norm(embeddings, axis=1),
            [1.0, 1.0],
            atol=1e-5
        )


if __name__ == "__main__":
    unittest.main()
