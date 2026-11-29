import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def match_funding(project_text, offers):
    """Rank funding opportunities by textual relevance."""

    # Create a copy to protect the original dataset
    results = offers.copy()

    # Handle an empty dataset
    if results.empty:
        results["score"] = []
        return results

    # Combine relevant funding information
    descriptions = (
        results["titre"].fillna("").astype(str) + " " +
        results["resume"].fillna("").astype(str) + " " +
        results["mots_cles"].fillna("").astype(str)
    )

    # Handle an empty project description
    if not project_text.strip():
        results["score"] = 0.0
        return results

    # Combine the project and funding descriptions
    documents = [project_text] + descriptions.tolist()

    # Initialize the TF-IDF vectorizer
    vectorizer = TfidfVectorizer(
        lowercase=True,
        strip_accents="unicode",
        ngram_range=(1, 2)
    )

    try:
        # Convert text into numerical vectors
        vectors = vectorizer.fit_transform(documents)

        # Calculate similarity scores
        scores = cosine_similarity(
            vectors[0:1],
            vectors[1:]
        ).flatten()

        # Convert similarity scores to a scale of 0 to 100
        results["score"] = scores * 100

    except ValueError as error:
        if "empty vocabulary" not in str(error):
            raise
        results["score"] = 0.0

    # Rank funding opportunities from highest to lowest
    return results.sort_values(
        "score", ascending=False, kind="stable"
    )
