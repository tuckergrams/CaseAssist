# modules/resource_matcher.py
# Pure helpers for the Flask Find Resources page.

from utils.helpers import export_to_text
from utils.resource_loader import match_resources


def format_resource_list_text(client_name, apat_score, apat_priority, matches) -> str:
    """Build the .txt content for a matched resource list."""
    lines = [
        f"Resource List for: {client_name}",
        f"APAT Score: {apat_score}/21   Priority: {apat_priority}",
        "=" * 50,
        "",
    ]
    for category, items in matches.items():
        lines.append(category.upper())
        lines.append("-" * 50)
        for r in items[:5]:
            lines.append(f"  • {r.get('name', '')}")
            lines.append(f"      Phone:   {r.get('phone', 'N/A')}")
            lines.append(f"      Website: {r.get('website', 'N/A')}")
            lines.append(f"      Address: {r.get('address', 'N/A')}")
            if r.get("matched_tags"):
                lines.append(f"      Matched on: {', '.join(r['matched_tags'])}")
            lines.append("")
    return "\n".join(lines)


def save_resource_list_file(client_name, apat_score, apat_priority, matches) -> str:
    """Write the resource list to outputs/ and return the absolute file path."""
    content = format_resource_list_text(client_name, apat_score, apat_priority, matches)
    filename = f"resources_{client_name.replace(' ', '_')}.txt"
    return export_to_text(filename, content)