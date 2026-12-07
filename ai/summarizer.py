import pandas as pd

from ai.scoring import rank_funding


def translate(en, fr, language="en"):
    if language not in ("en", "fr"):
        raise ValueError("Supported languages: en, fr")
    return fr if language == "fr" else en


def clean_text(value, language="en"):
    missing = translate(
        "Information unavailable",
        "Information indisponible",
        language
    )

    if pd.isna(value):
        return missing

    return str(value).strip() or missing


def explain_recommendation(offer, language="en"):
    semantic = float(offer["semantic_score"])
    industry = float(offer["industry_score"])
    final = float(offer["score"])

    if language == "fr":
        return (
            f"Similarité sémantique : {semantic:.2f}/100. "
            f"Score sectoriel : {industry:.2f}/100. "
            f"Score final de pertinence : {final:.2f}/100. "
            "L'éligibilité doit être vérifiée manuellement."
        )

    return (
        f"Semantic similarity: {semantic:.2f}/100. "
        f"Industry score: {industry:.2f}/100. "
        f"Final relevance score: {final:.2f}/100. "
        "Eligibility requires manual verification."
    )


def generate_summary(offer, language="en"):
    def tr(en, fr):
        return translate(en, fr, language)

    semantic = float(offer["semantic_score"])
    industry = float(offer["industry_score"])
    terms = offer["matched_terms"]

    strengths = []
    weaknesses = []

    if semantic >= 60:
        strengths.append(tr(
            "Strong semantic similarity.",
            "Forte similarité sémantique."
        ))

    if semantic < 30:
        weaknesses.append(tr(
            "Limited semantic similarity.",
            "Similarité sémantique limitée."
        ))

    if terms:
        strengths.append(tr(
            "Aviation-related terms detected: ",
            "Termes aéronautiques détectés : "
        ) + ", ".join(terms))

    if offer["deadline_status"] == "Not expired":
        strengths.append(tr(
            "Application deadline has not expired.",
            "La date limite de candidature n'est pas dépassée."
        ))
    elif offer["deadline_status"] == "Unknown":
        weaknesses.append(tr(
            "Application deadline must be verified.",
            "La date limite doit être vérifiée."
        ))

    if offer["eligibility_status"] == "Information unavailable":
        weaknesses.append(tr(
            "Eligibility information unavailable.",
            "Informations d'éligibilité indisponibles."
        ))
    else:
        weaknesses.append(tr(
            "Eligibility requires manual verification.",
            "L'éligibilité nécessite une vérification manuelle."
        ))

    return {
        "title": clean_text(offer.get("titre"), language),
        "organization": clean_text(offer.get("financeur"), language),
        "funding_type": clean_text(offer.get("type_aide"), language),
        "description": clean_text(offer.get("resume"), language),
        "eligibility": clean_text(offer.get("eligibilite"), language),
        "deadline": clean_text(offer.get("date_limite"), language),
        "required_documents": clean_text(
            offer.get("pieces_requises"), language
        ),
        "relevance_score": round(float(offer["score"]), 2),
        "semantic_score": round(semantic, 2),
        "industry_score": round(industry, 2),
        "eligibility_status": offer["eligibility_status"],
        "deadline_status": offer["deadline_status"],
        "strengths": strengths,
        "weaknesses": weaknesses,
        "explanation": explain_recommendation(offer, language),
        "official_link": clean_text(offer.get("lien"), language)
    }


def recommend_funding(project_text, offers, top_k=10, language="en"):
    if language not in ("en", "fr"):
        raise ValueError("Supported languages: en, fr")

    if not project_text.strip() or top_k <= 0:
        return []

    results = rank_funding(project_text, offers)

    return [
        generate_summary(offer, language)
        for _, offer in results.head(top_k).iterrows()
    ]
