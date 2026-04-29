# modules/resource_manager.py
# Pure helpers for the Manage Resources web page.

from utils.resource_loader import load_resources, save_resources

CATEGORIES = [
    "Food", "Housing", "Health", "Legal", "Work", "Education",
    "Money", "Care", "Goods", "Transit", "Food/Health", "Housing/Care",
]


def _split_tags(raw: str) -> list:
    if not raw:
        return []
    return [t.strip().lower().replace(" ", "_") for t in raw.split(",") if t.strip()]


def _joined_tags(resource: dict) -> str:
    """Render a resource's tags as a comma-separated string for editing."""
    return ", ".join(resource.get("tags", []) or [])


def find_resource(name: str) -> dict | None:
    for r in load_resources():
        if r.get("name") == name:
            return r
    return None


def group_by_category(resources: list | None = None) -> dict:
    """Return {category: [resources]} sorted alphabetically by category."""
    if resources is None:
        resources = load_resources()
    grouped = {}
    for r in resources:
        cat = r.get("category", "Uncategorized")
        grouped.setdefault(cat, []).append(r)
    return dict(sorted(grouped.items()))


def _resource_from_form(form) -> dict:
    return {
        "name":          (form.get("name") or "").strip(),
        "category":      (form.get("category") or "Uncategorized").strip(),
        "phone":         (form.get("phone") or "N/A").strip(),
        "website":       (form.get("website") or "N/A").strip(),
        "address":       (form.get("address") or "N/A").strip(),
        "zip_code":      (form.get("zip_code") or "N/A").strip(),
        "eligibility":   (form.get("eligibility") or "Open to all").strip(),
        "intake_method": (form.get("intake_method") or "N/A").strip(),
        "notes":         (form.get("notes") or "").strip(),
        "tags":          _split_tags(form.get("tags") or ""),
    }


def add_resource_from_form(form) -> tuple[bool, str]:
    """Add a new resource from a web form. Returns (success, message)."""
    new_resource = _resource_from_form(form)
    if not new_resource["name"]:
        return False, "Resource name is required."

    resources = load_resources()
    if any(r.get("name") == new_resource["name"] for r in resources):
        return False, f"A resource named '{new_resource['name']}' already exists."

    resources.append(new_resource)
    save_resources(resources)
    return True, f"Added '{new_resource['name']}'."


def update_resource_from_form(original_name: str, form) -> tuple[bool, str]:
    """Edit an existing resource. Returns (success, message)."""
    updates = _resource_from_form(form)
    new_name = updates["name"]
    if not new_name:
        return False, "Resource name is required."

    resources = load_resources()

    # Rename collision check
    if new_name != original_name and any(
        r.get("name") == new_name for r in resources
    ):
        return False, f"A resource named '{new_name}' already exists."

    hit = False
    for r in resources:
        if r.get("name") == original_name:
            r.update(updates)
            hit = True
    if not hit:
        return False, f"No resource named '{original_name}' found."

    save_resources(resources)
    return True, f"Updated '{new_name}'."


def remove_resource(name: str) -> tuple[bool, str]:
    """Remove a resource by name. Returns (success, message)."""
    resources = load_resources()
    new_list = [r for r in resources if r.get("name") != name]
    if len(new_list) == len(resources):
        return False, f"No resource named '{name}' found."
    save_resources(new_list)
    return True, f"Removed '{name}'."