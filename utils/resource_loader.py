# utils/resource_loader.py

import json
import os
from collections import defaultdict

from utils.tag_mapping import APAT_TO_TAGS, BASELINE_TAGS, REQUIREMENTS

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RESOURCE_FILE = os.path.join(PROJECT_ROOT, "data", "resources.json")

CATEGORY_LABELS = {
    "Food":         "🍽️  FOOD",
    "Housing":      "🏠  HOUSING",
    "Health":       "🏥  HEALTH",
    "Legal":        "⚖️  LEGAL AID",
    "Work":         "💼  JOB SERVICES",
    "Education":    "🎓  EDUCATION",
    "Money":        "💰  FINANCIAL AID",
    "Care":         "🤝  CARE SERVICES",
    "Goods":        "📦  GOODS",
    "Transit":      "🚌  TRANSIT",
    "Food/Health":  "🍽️🏥  FOOD & HEALTH",
    "Housing/Care": "🏠🤝  HOUSING & CARE",
}


def load_resources():
    if not os.path.exists(RESOURCE_FILE):
        return []
    with open(RESOURCE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_resources(resources):
    os.makedirs(os.path.dirname(RESOURCE_FILE), exist_ok=True)
    with open(RESOURCE_FILE, "w", encoding="utf-8") as f:
        json.dump(resources, f, indent=4)


def build_client_needs(apat_answers: dict) -> dict:
    """Turn APAT answers into {tag: weight}."""
    needs = defaultdict(int)
    for tag, weight in BASELINE_TAGS:
        needs[tag] += weight
    for apat_key, tag_weights in APAT_TO_TAGS.items():
        if apat_answers.get(apat_key):
            for tag, weight in tag_weights:
                needs[tag] += weight
    return dict(needs)


def score_resource(resource: dict, client_needs: dict, apat_answers: dict) -> int:
    resource_tags = set(resource.get("tags", []))
    score = sum(weight for tag, weight in client_needs.items() if tag in resource_tags)
    for req_tag, required_key, penalty in REQUIREMENTS:
        if req_tag in resource_tags and not apat_answers.get(required_key):
            score -= penalty
    return score


def match_resources(apat_answers: dict,
                    client_zip: str | None = None,
                    min_score: int = 1,
                    top_n_per_category: int = 5) -> dict:
    """Return {category: [resources sorted by score]}."""
    # ... existing code ...
    return dict(grouped)


def match_resources_ranked(apat_answers: dict,
                           client_zip: str | None = None,
                           min_score: int = 1,
                           top_n: int | None = None) -> list:
    """Return a flat list of resources sorted by match_score (descending),
    ignoring category groupings.
    """
    resources = load_resources()

    if client_zip:
        zipped = [r for r in resources if str(r.get("zip_code", "")) == str(client_zip)]
        if zipped:
            resources = zipped

    client_needs = build_client_needs(apat_answers)

    scored = []
    for r in resources:
        s = score_resource(r, client_needs, apat_answers)
        if not r.get("tags"):
            s = max(s, 0)
        if s >= min_score or not r.get("tags"):
            r_copy = dict(r)
            r_copy["match_score"] = s
            r_copy["matched_tags"] = sorted(
                set(r.get("tags", [])) & set(client_needs.keys())
            )
            scored.append(r_copy)

    scored.sort(key=lambda r: r["match_score"], reverse=True)
    return scored[:top_n] if top_n else scored