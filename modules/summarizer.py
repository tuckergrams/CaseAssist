# modules/summarizer.py
# Pure helpers for the Flask summarize page.

import os
import anthropic
from utils.helpers import export_to_text, format_client_header

_client = anthropic.Anthropic()
_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-opus-4-5")

def _build_prompt(client_data, notes: str) -> str:
    intake_context = ""
    if client_data:
        apat = client_data.get("apat_answers", {})
        intake_context = f"""
The following intake information was already collected:

Client Name:    {client_data.get('name', 'Unknown')}
Age:            {client_data.get('age', 'N/A')}
Gender:         {client_data.get('gender', 'N/A')}
APAT Score:     {client_data.get('apat_score', 'N/A')}/21
Priority:       {client_data.get('final_priority', client_data.get('apat_priority', 'N/A'))}

Key APAT Flags:
- Has minor children:     {apat.get('has_children', False)}
- Long-term homeless:     {apat.get('long_term_homeless', False)}
- Mental health concerns: {apat.get('mental_health', False)}
- Substance use history:  {apat.get('substance_use', False)}
- Criminal history:       {apat.get('criminal_history', False)}
- Domestic violence:      {apat.get('violence', False)}
- Medical needs:          {apat.get('end_stage_disease', False) or apat.get('adl_issues', False)}
"""
    return f"""
You are an assistant for homelessness case workers in Austin, Texas.
Analyze the following case notes and produce a structured summary.

{intake_context}

Case Worker Notes:
\"\"\"{notes}\"\"\"

Produce a summary in this exact format:

CLIENT TYPE:
IMMEDIATE NEEDS:
BARRIERS TO HOUSING:
STRENGTHS & SUPPORTS:
RISK FLAGS:
RECOMMENDED NEXT STEPS:
PRIORITY LEVEL:

Keep the summary concise, factual, and professional.
"""


def summarize_notes(client_data, notes: str) -> str:
    """Return a structured summary of the given worker notes."""
    prompt = _build_prompt(client_data, notes)
    response = _client.messages.create(
        model=os.environ.get("ANTHROPIC_MODEL", _MODEL),
        max_tokens=700,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


def save_summary_file(client_data, summary: str) -> str:
    """Write summary to outputs/ and return the absolute path."""
    if client_data:
        name = client_data.get("name", "unknown").replace(" ", "_")
        date = client_data.get("date", "undated").replace("/", "-")
        filename = f"summary_{name}_{date}.txt"
        content = (
            f"CASE SUMMARY\n{'='*40}\n"
            f"{format_client_header(client_data)}\n{'='*40}\n\n{summary}"
        )
    else:
        filename = "summary_manual_entry.txt"
        content = f"CASE SUMMARY\n{'='*40}\n\n{summary}"
    return export_to_text(filename, content)