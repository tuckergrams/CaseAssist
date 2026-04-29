# modules/intake.py
# Pure APAT-scoring helpers for the Flask intake wizard.

APAT_KEYS = [
    "sleeps_outdoors", "long_term_homeless", "repeat_homeless",
    "senior", "has_children", "pregnant",
    "avoids_healthcare", "hiv_aids", "high_blood_pressure",
    "end_stage_disease", "adl_issues", "violence",
    "mental_health", "substance_use",
    "no_hs_diploma", "foster_care", "juvenile_justice",
    "criminal_history", "multi_generational", "austin_native", "gentrification",
]


def calculate_apat(apat_answers: dict) -> tuple[int, str]:
    """Given APAT yes/no answers, return (score, priority)."""
    score = sum(1 for k in APAT_KEYS if apat_answers.get(k))
    if score >= 15:
        priority = "CRITICAL 🔴"
    elif score >= 10:
        priority = "HIGH 🟠"
    elif score >= 5:
        priority = "MEDIUM 🟡"
    else:
        priority = "LOW 🟢"
    return score, priority


def build_apat_from_form(form) -> tuple[dict, int, str]:
    """Build an APAT answers dict from a standard APAT web form."""
    apat = {k: bool(form.get(k)) for k in APAT_KEYS}

    # Q1 — sleep location is a radio button; derive the scoring flag from it.
    sleep_location = (form.get("sleep_location") or "").strip()
    if sleep_location:
        apat["sleep_location"] = sleep_location
        apat["sleeps_outdoors"] = (sleep_location == "Outdoors")

    score, priority = calculate_apat(apat)
    return apat, score, priority