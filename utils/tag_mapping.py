# utils/tag_mapping.py
# Maps APAT intake answers to resource tags.

APAT_TO_TAGS = {
    "sleeps_outdoors":     [("emergency_shelter", 3), ("low_barrier", 2)],
    "long_term_homeless":  [("permanent_supportive_housing", 3), ("chronic_homeless", 2)],
    "repeat_homeless":     [("permanent_supportive_housing", 2), ("case_management", 1)],
    "senior":              [("senior_services", 3), ("medical", 1)],
    "has_children":        [("family_friendly", 3), ("childcare", 1)],
    "pregnant":            [("prenatal_care", 3), ("family_friendly", 2), ("medical", 1)],
    "avoids_healthcare":   [("no_id_required", 2), ("low_barrier", 2), ("medical", 2)],
    "hiv_aids":            [("hiv_aids", 3), ("medical", 1)],
    "high_blood_pressure": [("medical", 2)],
    "end_stage_disease":   [("hospice", 3), ("medical", 3)],
    "adl_issues":          [("accessible", 3), ("care_services", 2), ("medical", 1)],
    "violence":            [("domestic_violence", 3), ("safe_haven", 2), ("mental_health", 1)],
    "mental_health":       [("mental_health", 3), ("case_management", 1)],
    "substance_use":       [("substance_use", 3), ("harm_reduction", 2)],
    "no_hs_diploma":       [("education", 2), ("ged", 2), ("job_training", 1)],
    "foster_care":         [("youth_services", 2), ("case_management", 1)],
    "juvenile_justice":    [("reentry", 2), ("youth_services", 1)],
    "criminal_history":    [("criminal_history", 3), ("reentry", 2), ("legal", 1)],
    "multi_generational":  [("family_friendly", 1)],
    "austin_native":       [("austin_priority", 1)],
    "gentrification":      [("austin_priority", 1), ("housing_assistance", 1)],
}

BASELINE_TAGS = [("housing", 1), ("food", 1)]

# (tag_on_resource, apat_key_that_must_be_true, penalty_if_missing)
REQUIREMENTS = [
    ("id_required", "has_id", 5),
]