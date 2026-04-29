# modules/cmaa.py
# Case Manager Assessment Addendum — pure helpers for the Flask intake wizard.

CMAA_CONFIDENCE = {
    "1": "High Confidence",
    "2": "Moderate Confidence",
    "3": "Low Confidence",
}
CMAA_TRAJECTORIES = {
    "1": "Improving",
    "2": "Stable",
    "3": "Fluctuating",
    "4": "Deteriorating",
}
CMAA_UNDERREPRESENTED = {
    "1": "Health Needs",
    "2": "Behavioral Health Needs",
    "3": "Safety Risk",
    "4": "Functional Impairment",
    "5": "Housing Barriers",
}
CMAA_RISK_FLAGS = {
    "1": "Immediate safety concern",
    "2": "Severe behavioral health instability",
    "3": "Cannot safely remain unsheltered",
    "4": "Rapid deterioration",
    "5": "High risk of service disengagement",
}
CMAA_PRIORITY_OVERRIDES = {
    "1": "IMMEDIATE 🔴",
    "2": "HIGH 🟠",
    "3": "MODERATE 🟡",
}


def build_cmaa_from_form(form, apat_priority: str) -> tuple[dict, str]:
    """
    Given a CMAA form submission and the client's baseline APAT priority,
    return (cmaa_dict, final_priority).
    """
    cmaa = {
        "data_confidence": CMAA_CONFIDENCE.get(
            (form.get("data_confidence") or "").strip(), "Moderate Confidence"
        ),
        "client_trajectory": CMAA_TRAJECTORIES.get(
            (form.get("client_trajectory") or "").strip(), "Stable"
        ),
        "underrepresented_needs": [
            CMAA_UNDERREPRESENTED[k]
            for k in form.getlist("underrepresented_needs")
            if k in CMAA_UNDERREPRESENTED
        ] if hasattr(form, "getlist") else [],
        "risk_flags": [
            CMAA_RISK_FLAGS[k]
            for k in form.getlist("risk_flags")
            if k in CMAA_RISK_FLAGS
        ] if hasattr(form, "getlist") else [],
        "override_recommended": (form.get("override_recommended") == "1"),
        "override_priority": None,
        "justification": None,
    }

    final_priority = apat_priority
    if cmaa["override_recommended"]:
        ov = (form.get("override_priority") or "").strip()
        cmaa["override_priority"] = CMAA_PRIORITY_OVERRIDES.get(ov)
        cmaa["justification"] = (form.get("justification") or "").strip() or None
        if cmaa["override_priority"]:
            final_priority = cmaa["override_priority"]

    return cmaa, final_priority