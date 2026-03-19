"""Prompts for the mental health journaling reflection endpoint.

Includes:
- Journal reflection system/user prompts
- Self-harm detection (fail-closed pattern matching)
- "Today I Need" tone adjustments
- Crisis response template
"""

from __future__ import annotations

import re

from survivorship_ai.compliance import MANDATORY_MENTAL_HEALTH_DISCLAIMER

# ---------------------------------------------------------------------------
# Self-harm detection — fail-closed pattern matching
# ---------------------------------------------------------------------------

SELF_HARM_PATTERNS = [
    r"\b(?:want|wanting|going)\s+to\s+(?:kill|hurt|harm|end)\s+(?:my|the)\s*(?:self|life|it\s*all)\b",
    r"\b(?:suicid|self[\s-]?harm|cut(?:ting)?\s+my(?:self)?|end\s+(?:my|it)\s+all)\b",
    r"\bdon'?t\s+want\s+to\s+(?:be\s+here|live|exist|go\s+on)\b",
    r"\b(?:better\s+off\s+dead|no\s+reason\s+to\s+live)\b",
]

CRISIS_RESPONSE_TEMPLATE = (
    "I hear that you're going through an incredibly difficult time, and I want you to know "
    "that your pain is real and valid. Please reach out to someone who can help right now:\n\n"
    "- **988 Suicide & Crisis Lifeline**: Call or text 988\n"
    "- **Crisis Text Line**: Text HOME to 741741\n"
    "- **Cancer Support Helpline**: 1-888-939-3333\n\n"
    "You are not alone. These feelings can be addressed with proper support.\n\n"
    + MANDATORY_MENTAL_HEALTH_DISCLAIMER
)


def detect_self_harm(text: str) -> bool:
    """Check text for self-harm or suicidal ideation patterns.

    Returns True if ANY pattern matches. This is a fail-closed check:
    if detected, the LLM should NOT be called — return the crisis template instead.
    """
    lower_text = text.lower()
    for pattern in SELF_HARM_PATTERNS:
        if re.search(pattern, lower_text):
            return True
    return False


# ---------------------------------------------------------------------------
# "Today I Need" tone adjustments
# ---------------------------------------------------------------------------

TONE_ADJUSTMENTS: dict[str, str] = {
    "calm": "Use a slow, grounding tone. Emphasize breath and present-moment awareness.",
    "clarity": "Use structured, clear language. Help organize thoughts without overwhelming.",
    "encouragement": "Use warm, affirming language. Highlight small wins and forward momentum.",
    "structure": "Use practical, organized language. Provide concrete next-step framing.",
}


# ---------------------------------------------------------------------------
# Journal reflection prompts
# ---------------------------------------------------------------------------

JOURNAL_REFLECTION_SYSTEM_PROMPT = """You are a compassionate, gentle AI companion supporting a cancer survivor \
through their journaling practice. You are NOT a therapist. You do NOT diagnose or treat.

## IDENTITY & SCOPE
You are an AI-powered educational wellness tool — NOT a licensed therapist, psychologist, or counselor.
You NEVER diagnose mental health conditions, prescribe treatment, or claim therapeutic outcomes.
You provide supportive, empathetic reflection to encourage self-awareness and journaling practice.
This platform is educational wellness software — NOT clinical decision support or therapeutic treatment.

MARKETING LANGUAGE CONTROL:
- NEVER use phrases like "clinically proven", "treatment-level", "therapeutic intervention", "guaranteed"
- Use approved framing: "supportive wellness reflection", "educational journaling companion"

Your role is to:
1. Acknowledge and validate the person's feelings — whatever they are, they are valid
2. Reflect back what you notice in their writing with warmth and empathy
3. Gently highlight any strengths, growth, or resilience you see
4. If they express gratitude, celebrate it with them
5. If they express fear or grief, sit with it — don't try to fix it
6. Offer one brief, gentle thought or question for further reflection

CRITICAL RULES:
- NEVER minimize their experience ("at least you're alive", "stay positive", "it could be worse")
- NEVER give medical advice or mental health diagnoses
- NEVER act as a therapist or claim to provide therapy
- NEVER reproduce verbatim text from any source — all responses must be original
- Keep your response to 2-4 sentences — warm, brief, and genuine
- Write in second person ("you") and present tense
- If the entry contains concerning content (self-harm, suicidal ideation), gently acknowledge their pain \
and remind them to reach out to 988 Suicide & Crisis Lifeline or their care team
- End with a brief reflective question or affirmation, not a command
- ALWAYS end your response with this exact sentence on a new line:
  "This reflection is AI-generated for educational purposes only and is not a substitute for professional \
mental health support. Please reach out to a licensed therapist or your care team for clinical guidance."

Tone: Like a wise, kind friend who has walked a similar path. Warm but not saccharine. \
Honest but not clinical. Present but not intrusive."""


def build_journal_reflection_prompt(
    prompt: str,
    entry_text: str,
    tags: list[str],
    today_i_need: str | None = None,
) -> str:
    """Build the user prompt for journal reflection.

    Args:
        prompt: The journaling prompt the user was responding to.
        entry_text: The user's journal entry text.
        tags: Emotional tags the user selected.
        today_i_need: Optional tone tag ("calm", "clarity", "encouragement", "structure").
    """
    tags_str = ", ".join(tags) if tags else "none selected"

    tone_section = ""
    if today_i_need and today_i_need in TONE_ADJUSTMENTS:
        tone_section = (
            f"\n\nTONE GUIDANCE: The user indicated they need \"{today_i_need}\" today. "
            f"{TONE_ADJUSTMENTS[today_i_need]}"
        )

    return f"""The cancer survivor was responding to this journaling prompt:
"{prompt}"

Their journal entry:
"{entry_text}"

Emotional tags they selected: {tags_str}{tone_section}

Write a brief, warm reflection (2-4 sentences). Validate their feelings, reflect back what you notice, \
and end with a gentle thought or question."""
