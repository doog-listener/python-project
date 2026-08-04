"""
AI integration service.

WHAT THIS FILE DOES:
This is the ONLY file in the project that talks to an external AI provider
(OpenAI or Google Gemini). Keeping it isolated here (instead of inside the
view) means:
  - views.py stays clean and only handles HTTP concerns
  - swapping providers, adding retries, or mocking AI calls in tests is easy
  - API keys are only ever touched in one place

HOW IT WORKS:
1. `get_ai_review(language, code)` picks the provider based on the
   AI_PROVIDER setting ("openai" or "gemini").
2. It builds the prompt using review/prompts/code_review_prompt.py.
3. It calls the provider's API.
4. It parses the raw markdown response to also extract:
      - a numeric "score" (0-10) from the "RATING: X/10" line
      - the refactored code block (for the compare-code feature)
5. It returns a dict that the view can save straight into the Review model.
"""

import logging
import re
import time

from django.conf import settings

from review.prompts.code_review_prompt import SYSTEM_INSTRUCTION, build_review_prompt

logger = logging.getLogger(__name__)


class AIServiceError(Exception):
    """Raised when the AI provider fails or returns something unusable."""


def get_ai_review(language: str, code: str) -> dict:
    """
    Main entrypoint used by the view. Returns:
        {
            "ai_response": "<full markdown>",
            "score": 8.5,
            "refactored_code": "...",
            "ai_confidence": 92.0,
            "provider": "gemini",
            "duration_seconds": 3.2,
        }
    """
    provider = settings.AI_PROVIDER.lower()
    start = time.monotonic()

    if provider == "openai":
        raw_text = _call_openai(language, code)
    elif provider == "gemini":
        raw_text = _call_gemini(language, code)
    else:
        raise AIServiceError(f"Unknown AI_PROVIDER '{provider}'. Use 'openai' or 'gemini'.")

    duration = round(time.monotonic() - start, 2)
    score = _extract_score(raw_text)
    refactored_code = _extract_refactored_code(raw_text)

    logger.info(
        "AI review completed | provider=%s | language=%s | score=%s | took=%ss",
        provider, language, score, duration,
    )

    return {
        "ai_response": raw_text,
        "score": score,
        "refactored_code": refactored_code,
        "ai_confidence": _estimate_confidence(raw_text),
        "provider": provider,
        "duration_seconds": duration,
    }


# ---------------------------------------------------------------------------
# PROVIDER: OpenAI
# ---------------------------------------------------------------------------

def _call_openai(language: str, code: str) -> str:
    if not settings.OPENAI_API_KEY:
        raise AIServiceError("OPENAI_API_KEY is not set in your .env file.")

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise AIServiceError("The 'openai' package is not installed. Run: pip install openai") from exc

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    prompt = build_review_prompt(language, code)

    try:
        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_INSTRUCTION},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=3000,
        )
        return response.choices[0].message.content
    except Exception as exc:  # noqa: BLE001 - we want to catch ANY provider failure
        logger.exception("OpenAI API call failed")
        raise AIServiceError(f"OpenAI request failed: {exc}") from exc


# ---------------------------------------------------------------------------
# PROVIDER: Google Gemini
# ---------------------------------------------------------------------------

def _call_gemini(language: str, code: str) -> str:
    if not settings.GEMINI_API_KEY:
        raise AIServiceError("GEMINI_API_KEY is not set in your .env file.")

    try:
        import google.generativeai as genai
    except ImportError as exc:
        raise AIServiceError(
            "The 'google-generativeai' package is not installed. "
            "Run: pip install google-generativeai"
        ) from exc

    genai.configure(api_key=settings.GEMINI_API_KEY)
    prompt = build_review_prompt(language, code)

    try:
        model = genai.GenerativeModel(
            model_name=settings.GEMINI_MODEL,
            system_instruction=SYSTEM_INSTRUCTION,
        )
        response = model.generate_content(
            prompt,
            generation_config={"temperature": 0.3, "max_output_tokens": 3000},
        )
        return response.text
    except Exception as exc:  # noqa: BLE001
        logger.exception("Gemini API call failed")
        raise AIServiceError(f"Gemini request failed: {exc}") from exc


# ---------------------------------------------------------------------------
# RESPONSE PARSING HELPERS
# ---------------------------------------------------------------------------

def _extract_score(text: str) -> float:
    """Finds a line like `RATING: 8/10` or `RATING: 8.5/10` and returns 8.5."""
    match = re.search(r"RATING:\s*([\d.]+)\s*/\s*10", text, re.IGNORECASE)
    if match:
        try:
            return min(10.0, max(0.0, float(match.group(1))))
        except ValueError:
            pass
    # Fallback: look for any "X/10" pattern near the word "rating" or "overall"
    fallback = re.search(r"(\d(?:\.\d)?)\s*/\s*10", text)
    return float(fallback.group(1)) if fallback else 0.0


def _extract_refactored_code(text: str) -> str:
    """
    Pulls the fenced code block that appears under the "## 12. Refactored Code"
    heading so the frontend can show a clean side-by-side diff/compare view.
    """
    section_match = re.search(
        r"##\s*12\.\s*Refactored Code(.*?)(?:##\s*13\.|\Z)", text, re.IGNORECASE | re.DOTALL
    )
    section = section_match.group(1) if section_match else text
    code_match = re.search(r"```[a-zA-Z0-9]*\n(.*?)```", section, re.DOTALL)
    return code_match.group(1).strip() if code_match else ""


def _estimate_confidence(text: str) -> float:
    """
    Very lightweight heuristic "AI confidence score" (0-100) based on how
    complete/structured the response looks. This is NOT a real probability
    from the model (most chat APIs don't expose log-probabilities by
    default) -- it's a transparency signal for the UI's confidence meter.
    """
    required_headings = [
        "Code Summary", "Bugs", "Logic Errors", "Security Issues",
        "Time Complexity", "Space Complexity", "Performance Improvements",
        "Code Smells", "Best Practices", "Readability", "PEP8",
        "Refactored Code", "Interview Feedback", "RATING",
    ]
    found = sum(1 for heading in required_headings if heading.lower() in text.lower())
    return round((found / len(required_headings)) * 100, 1)
