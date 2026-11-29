import pandas as pd

from ai.scoring import rank_funding


def clean_text(value):
    # Handle missing information.
    if pd.isna(value):
        return "Information unavailable"

    return str(value).strip() or "Information unavailable"


def explain_recommendation(offer):
    # Explain the relevance score using available evidence.

    semantic = float(offer["semantic_score"])
    final_score = float(offer["score"])
    terms = offer["matched_terms"]

    explanation = [
        f"Semantic similarity: {semantic:.2f}/100.",
        f"Final relevance score: {final_score:.2f}/100."
    ]

    if terms:
        explanation.append(
            "Aviation-related terms detected: "
            + ", ".join(terms) + "."
        )
    else:
        explanation.append(
            "No explicit aviation-related terms detected."
        )

    explanation.append(
        f"Deadline status: {offer['deadline_status']}."
    )

    explanation.append(
        f"Eligibility: {offer['eligibility_status']}."
    )

    return " ".join(explanation)


def generate_summary(offer):
    # Create a decision-oriented funding summary.

    return {
        "title": clean_text(offer.get("titre")),
        "organization": clean_text(offer.get("financeur")),
        "funding_type": clean_text(offer.get("type_aide")),
        "description": clean_text(offer.get("resume")),
        "eligibility": clean_text(offer.get("eligibilite")),
        "deadline": clean_text(offer.get("date_limite")),
        "required_documents": clean_text(
            offer.get("pieces_requises")
        ),
        "relevance_score": round(float(offer["score"]), 2),
        "explanation": explain_recommendation(offer),
        "official_link": clean_text(offer.get("lien"))
    }


def recommend_funding(project_text, offers, top_k=10):
    # Generate ranked funding recommendations.

    if not project_text.strip():
        return []

    if top_k <= 0:
        return []

    results = rank_funding(project_text, offers)

    return [
        generate_summary(offer)
        for _, offer in results.head(top_k).iterrows()
    ]
