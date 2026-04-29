# modules/pl_apat.py
# Plain Language APAT — pure helpers for the Flask intake wizard.

CRISIS_LINE = "If you are in crisis, please tell a staff member or call 988."


def calculate_priority(score: int) -> str:
    """Shared score → priority mapping used by both APAT and PL-APAT."""
    if score >= 15:
        return "CRITICAL 🔴"
    if score >= 10:
        return "HIGH 🟠"
    if score >= 5:
        return "MEDIUM 🟡"
    return "LOW 🟢"


# (form_field, risky_option_value, apat_flag_set_true_when_risky)
PL_APAT_YES_SCORING = [
    ("sleeping_situation",   "1", "sleeps_outdoors"),
    ("homeless_duration",    "2", "long_term_homeless"),
    ("homeless_episodes",    "2", "repeat_homeless"),
    ("senior",               "1", "senior"),
    ("has_children",         "1", "has_children"),
    ("pregnant",             "1", "pregnant"),
    ("avoids_healthcare",    "1", "avoids_healthcare"),
    ("hiv_aids",             "1", "hiv_aids"),
    ("high_blood_pressure",  "1", "high_blood_pressure"),
    ("end_stage_disease",    "1", "end_stage_disease"),
    ("adl_difficulty",       "3", "adl_issues"),
    ("felt_unsafe",          "1", "violence"),
    ("self_harm_ideation",   "1", "self_harm_ideation"),
    ("mental_health",        "1", "mental_health"),
    ("substance_use",        "1", "substance_use"),
    ("hs_diploma",           "2", "no_hs_diploma"),  # "No" scores
    ("foster_care",          "1", "foster_care"),
    ("juvenile_justice",     "1", "juvenile_justice"),
    ("criminal_history",     "1", "criminal_history"),
    ("multi_generational",   "1", "multi_generational"),
    ("austin_native",        "1", "austin_native"),
    ("gentrification",       "1", "gentrification"),
]


def build_plapat_from_form(form) -> tuple[dict, int, str, bool]:
    """Convert a PL-APAT web form to (apat_answers, score, priority, self_harm_flag)."""
    apat = {}
    score = 0
    self_harm_flag = False

    for field, risky_value, flag_key in PL_APAT_YES_SCORING:
        raw = (form.get(field) or "").strip()
        apat[field] = raw
        if raw == risky_value:
            score += 1
            apat[flag_key] = True
            if flag_key == "self_harm_ideation":
                self_harm_flag = True
        elif flag_key not in apat:
            apat[flag_key] = False

    extra = (form.get("additional_notes") or "").strip()
    apat["additional_notes"] = extra if extra else None

    return apat, score, calculate_priority(score), self_harm_flag