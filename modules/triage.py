# modules/triage.py
# Pure helpers for the Flask Urgency Triage page.

import os
import anthropic
from utils.helpers import export_to_text

_client = anthropic.Anthropic()
_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-opus-4-5")

def _build_prompt(client: dict) -> str:
    apat = client.get("apat_answers", {})
    cmaa = client.get("cmaa", {})
    return f"""
You are an urgency triage assistant for homelessness case workers in Austin, Texas.
Analyze the following client data and identify any immediate risks or urgent needs
that require action TODAY or within the next 48 hours.

CLIENT PROFILE:
- Name:            {client.get('name', 'Unknown')}
- Age:             {client.get('age', 'N/A')}
- APAT Score:      {client.get('apat_score', 'N/A')}/21
- APAT Priority:   {client.get('apat_priority', 'N/A')}
- Final Priority:  {client.get('final_priority', 'N/A')}
- Assessment Type: {client.get('assessment_type', 'N/A')}

KEY RISK INDICATORS:
- Sleeps outdoors:        {apat.get('sleeps_outdoors', False)}
- Has minor children:     {apat.get('has_children', False)}
- Pregnant:               {apat.get('pregnant', False)}
- End-stage disease:      {apat.get('end_stage_disease', False)}
- ADL impairment:         {apat.get('adl_issues', False)}
- Violence/safety issues: {apat.get('violence', False)}
- Self-harm ideation:     {apat.get('self_harm_ideation', False)}
- Mental health barriers: {apat.get('mental_health', False)}
- Substance use:          {apat.get('substance_use', False)}
- Senior (50+):           {apat.get('senior', False)}

CASE MANAGER OBSERVATIONS (CMAA):
- Data Confidence:        {cmaa.get('data_confidence', 'N/A')}
- Client Trajectory:      {cmaa.get('client_trajectory', 'N/A')}
- Risk Flags:             {', '.join(cmaa.get('risk_flags', [])) or 'None'}
- Underrepresented Needs: {', '.join(cmaa.get('underrepresented_needs', [])) or 'None'}
- Priority Override:      {cmaa.get('override_recommended', False)}
- Override Reason:        {cmaa.get('justification', 'N/A')}

WORKER NOTES:
{client.get('worker_notes', 'None provided')}

Based on this data, provide a triage report with the following sections:

URGENCY LEVEL:
[Immediate Action Required / High Urgency / Monitor Closely / Routine Follow-Up]

IMMEDIATE RISKS:
- [List any risks requiring action within 24-48 hours]

RECOMMENDED IMMEDIATE ACTIONS:
1. [First action]
2. [Second action]
3. [Third action]

WATCH LIST:
- [Any factors to monitor closely over the next 1-2 weeks]

TRIAGE NOTES:
[2-3 sentences of clinical context explaining the urgency determination]

Be direct and specific. Focus only on what needs action NOW.
"""


def generate_triage(client: dict) -> str:
    """Return an urgency-triage report for a given client."""
    response = _client.messages.create(
        model=os.environ.get("ANTHROPIC_MODEL", _MODEL),
        max_tokens=600,
        messages=[{"role": "user", "content": _build_prompt(client)}],
    )
    return response.content[0].text


def save_triage_file(client: dict, report: str) -> str:
    name = client.get("name", "unknown").replace(" ", "_")
    date = client.get("date", "undated").replace("/", "-")
    filename = f"triage_{name}_{date}.txt"
    content = (
        f"URGENCY TRIAGE REPORT\n{'='*40}\n"
        f"Client: {client.get('name', 'N/A')}\n"
        f"Date: {client.get('date', 'N/A')}\n{'='*40}\n\n{report}"
    )
    return export_to_text(filename, content)