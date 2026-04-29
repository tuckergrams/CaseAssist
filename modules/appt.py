# modules/appt.py
# Assessment Participation Pathway Tool
# Pure helpers used by the Flask intake wizard.

# Conditions that can affect participation today.
APPT_CONDITIONS = {
    "acute_emotional_distress": "Acute emotional distress",
    "severe_confusion":         "Severe confusion or disorientation",
    "psychiatric_instability":  "Active psychiatric instability",
    "immediate_safety_crisis":  "Immediate safety crisis",
    "intoxication":             "Intoxication or altered state",
}

APPT_ENGAGEMENT_QUESTIONS = {
    "understand_questions":     "Understand assessment questions?",
    "communicate_consistently": "Communicate responses consistently?",
    "engage_in_process":        "Engage in the assessment process at this time?",
}


def suggest_pathway(appt: dict) -> tuple[str, str]:
    """
    Given an appt dict with engagement answers ('yes' / 'with_assistance' / 'no')
    and boolean condition flags, return (pathway, reason).
    """
    engagement_values = [
        appt.get("understand_questions"),
        appt.get("communicate_consistently"),
        appt.get("engage_in_process"),
    ]
    any_no = any(v == "no" for v in engagement_values)
    any_assisted = any(v == "with_assistance" for v in engagement_values)
    flagged = [label for key, label in APPT_CONDITIONS.items() if appt.get(key)]

    if any_no or flagged:
        return "3", "client engagement barriers or immediate conditions observed"
    if any_assisted:
        return "2", "client may benefit from assistance"
    return "1", "client appears able to self-assess independently"


def build_appt_from_form(form) -> dict:
    """Build an appt dict from a Flask form-style mapping."""
    appt = {}
    for key in APPT_ENGAGEMENT_QUESTIONS:
        appt[key] = (form.get(key) or "").strip() or "no"
    flagged = []
    for key, label in APPT_CONDITIONS.items():
        appt[key] = bool(form.get(key))
        if appt[key]:
            flagged.append(label)
    appt["no_immediate_conditions"] = len(flagged) == 0
    return appt