# modules/note_drafter.py
# Pure helpers for the Flask Draft a Case Note page.

import os
import anthropic
from utils.helpers import export_to_text

_client = anthropic.Anthropic()
_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-opus-4-5")

CONTACT_TYPES = [
    "In-person meeting",
    "Phone call",
    "Home/field visit",
    "Email/text communication",
    "No contact / attempted contact",
    "Other",
]


def _build_prompt(client, worker, date, contact_type, description):
    client_context = ""
    if client:
        client_context = f"""
Known client information:
- Name:          {client.get('name', 'N/A')}
- Age:           {client.get('age', 'N/A')}
- APAT Score:    {client.get('apat_score', 'N/A')}/21
- Priority:      {client.get('final_priority', client.get('apat_priority', 'N/A'))}
- Worker Notes:  {client.get('worker_notes', 'None')}
"""

    client_name = client.get("name") if client else "[Client Name]"

    return f"""
You are a professional case note writing assistant for homelessness services in Austin, Texas.
A case worker has described a client interaction in plain language.
Rewrite it as a formal, professional case note suitable for an official client file.

Date:         {date}
Case Worker:  {worker}
Contact Type: {contact_type}
{client_context}

Case Worker's Description:
\"\"\"{description}\"\"\"

Write a formal case note with this structure:

DATE: {date}
CASE WORKER: {worker}
CONTACT TYPE: {contact_type}
CLIENT: {client_name}

CONTACT SUMMARY:
[2-3 sentences describing what occurred during this contact]

CLIENT STATUS:
[Current status, presentation, and any observable changes]

SERVICES PROVIDED / ACTIONS TAKEN:
- [List each action or service provided]

CLIENT RESPONSE:
[How the client responded, engaged, or reacted]

NEXT STEPS:
- [Planned follow-up actions]

Follow-up Date: [Suggest a reasonable follow-up date based on context]

Keep the tone professional, objective, and factual.
Use third-person language (e.g. "The client stated..." not "You said...").
Do not include any information not present in the description.
"""


def draft_case_note(client, worker: str, date: str,
                    contact_type: str, description: str) -> str:
    """Return a formally written case note for the given interaction."""
    prompt = _build_prompt(client, worker, date, contact_type, description)
    response = _client.messages.create(
        model=os.environ.get("ANTHROPIC_MODEL", _MODEL),
        max_tokens=700,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


def save_case_note_file(client, date: str, note: str) -> str:
    client_name = (client.get("name") if client else "unknown").replace(" ", "_")
    safe_date = (date or "undated").replace("/", "-")
    filename = f"casenote_{client_name}_{safe_date}.txt"
    return export_to_text(filename, note)