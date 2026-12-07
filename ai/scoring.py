import re
import unicodedata
import pandas as pd

from ai.semantic_matching import semantic_match


AVIATION_TERMS = (
    "aviation",
    "aeronautique",
    "aerospace",
    "aeronautics",
    "aero",
    "avion",
    "avions",
    "aircraft",
    "airport",
    "aeroport",
    "aeroports",
    "transport aerien",
    "air transport",
    "sustainable aviation fuel",
    "carburants aviation durables"
)


def normalize_text(text):
    # Normalize text for multilingual keyword matching.

    text = unicodedata.normalize("NFKD", str(text))

    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )

    return text.lower()


def find_aviation_terms(text):
    # Identify aviation-related terms.

    text = normalize_text(text)

    return [
        term for term in AVIATION_TERMS
        if re.search(
            r"\b" + re.escape(term) + r"\b",
            text
        )
    ]


def rank_funding(project_text, offers, today=None,
                 semantic_weight=0.8):
    # Rank funding opportunities using hybrid scoring.

    if not 0 <= semantic_weight <= 1:
        raise ValueError("Invalid semantic weight")

    results = offers.copy()

    if today is None:
        today = pd.Timestamp.today().normalize()
    else:
        today = pd.Timestamp(today).normalize()

    # Check application deadlines
    deadlines = pd.to_datetime(
        results["date_limite"],
        format="%Y-%m-%d",
        errors="coerce"
    )

    results["deadline_status"] = "Not expired"

    results.loc[
        deadlines.isna(), "deadline_status"
    ] = "Unknown"

    results.loc[
        deadlines < today, "deadline_status"
    ] = "Expired"

    # Remove expired opportunities
    results = results[
        results["deadline_status"] != "Expired"
    ].copy()

    # Flag eligibility information
    eligibility = results["eligibilite"].fillna("").astype(str)

    results["eligibility_status"] = "Manual review required"

    results.loc[
        eligibility.str.strip().eq(""),
        "eligibility_status"
    ] = "Information unavailable"

    # Find semantic similarity
    results = semantic_match(project_text, results)

    results["semantic_score"] = results["score"]

    # Combine funding text
    descriptions = (
        results["titre"].fillna("").astype(str) + " " +
        results["resume"].fillna("").astype(str) + " " +
        results["mots_cles"].fillna("").astype(str)
    )

    # Identify aviation-related funding
    results["matched_terms"] = descriptions.apply(
        find_aviation_terms
    )

    results["industry_score"] = (
        results["matched_terms"].apply(
            lambda terms: min(len(set(terms)) * 20.0, 100.0)
        )
    )

    # Activate aviation weighting only for aviation projects
    if find_aviation_terms(project_text):
        results["score"] = (
            semantic_weight * results["semantic_score"] +
            (1 - semantic_weight) * results["industry_score"]
        )
    else:
        results["score"] = results["semantic_score"]

    # Rank funding opportunities
    return results.sort_values(
        "score",
        ascending=False,
        kind="stable"
    )
