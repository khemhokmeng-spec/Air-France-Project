import numpy as np
from functools import lru_cache
from sentence_transformers import SentenceTransformer


@lru_cache(maxsize=1)
def load_model():
    # Load the multilingual embedding model.
    return SentenceTransformer(
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    )


def semantic_match(project_text, offers):
    # Rank funding opportunities using semantic similarity.

    results = offers.copy()

    if results.empty or not project_text.strip():
        results["score"] = 0.0
        return results

    descriptions = (
        results["titre"].fillna("").astype(str) + " " +
        results["resume"].fillna("").astype(str) + " " +
        results["mots_cles"].fillna("").astype(str)
    )

    model = load_model()

    project_embedding = model.encode(
        [project_text],
        normalize_embeddings=True
    )

    funding_embeddings = model.encode(
        descriptions.tolist(),
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    scores = funding_embeddings @ project_embedding[0]

    results["score"] = np.clip(scores, 0, 1) * 100

    return results.sort_values(
        "score",
        ascending=False,
        kind="stable"
    )
