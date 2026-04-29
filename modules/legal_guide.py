# modules/legal_guide.py
# Pure helpers for the Flask Legal Quick Guide page.

import os
import anthropic

_client = anthropic.Anthropic()
_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-opus-4-5")

LEGAL_TOPICS = {
    "1": "Eviction Rules",
    "2": "Tenant Rights",
    "3": "Discrimination",
    "4": "ID / Documentation",
    "5": "Criminal Background & Housing",
    "6": "Domestic Violence & Housing Rights",
    "7": "Benefits & Public Assistance",
}

LEGAL_PROMPT_TEMPLATE = """
You are a legal information assistant for homelessness case workers in Austin, Texas.
A case worker is asking about the following legal topic or question:

"{topic}"

Provide a clear, practical summary that:
- Is written in plain language a non-lawyer can understand
- Focuses on Texas law and Austin-specific rules where relevant
- Lists key points as short bullet points
- Mentions any deadlines or timeframes that matter
- Suggests what the client should do next
- Ends with a reminder that this is general information, not legal advice,
  and recommends contacting Austin Legal Aid (512-476-7244) for specific cases

Keep the response concise — no more than 300 words.
"""


def get_legal_answer(topic_or_question: str) -> str:
    """Send a legal question to Claude and return the text answer."""
    prompt = LEGAL_PROMPT_TEMPLATE.format(topic=topic_or_question)
    response = _client.messages.create(
        model=os.environ.get("ANTHROPIC_MODEL", _MODEL),
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text