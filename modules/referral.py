# modules/referral.py
# Pure helpers for the Flask Generate Referral Letter page.

import os
from datetime import datetime

import anthropic
from utils.helpers import export_to_text

_client = anthropic.Anthropic()
_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-opus-4-5")

def _summarize_client_needs(client: dict) -> str:
    apat = client.get("apat_answers", {})
    needs = []
    if apat.get("has_children"):      needs.append("family with minor children")
    if apat.get("pregnant"):          needs.append("pregnant or breastfeeding household member")
    if apat.get("mental_health"):     needs.append("mental health barriers")
    if apat.get("substance_use"):     needs.append("substance use history")
    if apat.get("no_hs_diploma"):     needs.append("no high school diploma")
    if apat.get("criminal_history"):  needs.append("criminal background barriers")
    if apat.get("end_stage_disease"): needs.append("end-stage medical condition")
    if apat.get("adl_issues"):        needs.append("daily living impairments")
    if apat.get("senior"):            needs.append("senior household member (50+)")
    if apat.get("violence"):          needs.append("safety concerns / history of violence")
    return ", ".join(needs) if needs else "general housing instability"


def _build_prompt(client, resource, worker, agency, worker_phone):
    cmaa = client.get("cmaa", {})
    today = datetime.today().strftime("%B %d, %Y")
    return f"""
You are a professional letter writing assistant for homelessness case workers in Austin, Texas.
Write a formal referral letter from a case worker to a service provider on behalf of a client.

CASE WORKER INFORMATION:
- Name:   {worker}
- Agency: {agency}
- Phone:  {worker_phone}
- Date:   {today}

CLIENT INFORMATION:
- Name:          {client.get('name', 'N/A')}
- Age:           {client.get('age', 'N/A')}
- APAT Score:    {client.get('apat_score', 'N/A')}/21
- Priority:      {client.get('final_priority', client.get('apat_priority', 'N/A'))}
- Key Needs:     {_summarize_client_needs(client)}
- Worker Notes:  {client.get('worker_notes', 'None provided')}
- CMAA Trajectory: {cmaa.get('client_trajectory', 'N/A')}

REFERRAL DESTINATION:
- Organization: {resource.get('name', 'N/A')}
- Category:     {resource.get('category', 'N/A')}
- Address:      {resource.get('address', 'N/A')}
- Phone:        {resource.get('phone', 'N/A')}
- Eligibility:  {resource.get('eligibility', 'N/A')}
- Intake:       {resource.get('intake_method', 'N/A')}

Write a professional referral letter that:
- Opens with a formal greeting to the receiving organization
- Introduces the case worker and their agency
- Introduces the client by first name only (for privacy)
- Briefly explains why this referral is being made
- Highlights the client's most relevant needs without oversharing sensitive details
- Notes the client's APAT priority level and urgency
- Requests specific assistance from the receiving organization
- Provides the case worker's contact information for follow-up
- Closes professionally
- Is 3-4 paragraphs, formal but warm in tone
- Ends with a signature block

Use only the client's first name throughout the letter for privacy.
"""


def generate_referral(client: dict, resource: dict,
                      worker: str, agency: str, worker_phone: str) -> str:
    """Return a professional referral letter."""
    prompt = _build_prompt(client, resource, worker, agency, worker_phone)
    response = _client.messages.create(
        model=os.environ.get("ANTHROPIC_MODEL", _MODEL),
        max_tokens=700,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


def save_referral_file(client: dict, resource: dict, letter: str) -> str:
    client_name = client.get("name", "unknown").replace(" ", "_")
    resource_name = resource.get("name", "resource").replace(" ", "_")
    filename = f"referral_{client_name}_to_{resource_name}.txt"
    return export_to_text(filename, letter)