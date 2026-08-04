"""
The AI prompt used to instruct the LLM (OpenAI or Gemini) how to review code.

WHAT THIS FILE DOES:
Keeping the prompt in its own file (instead of hard-coding it inside the
service that calls the API) makes it easy to tweak the AI's behaviour
without touching any networking code. This is basically "prompt
engineering as configuration".

The prompt forces the model to always answer using the exact same 14
markdown headings, in the exact same order, so that:
  - the frontend can reliably render each section
  - we can programmatically extract the "Overall Rating" score
  - we can extract the "Refactored Code" block for the compare view
"""

SYSTEM_INSTRUCTION = (
    "You are a Senior Software Engineer and meticulous code reviewer with "
    "10+ years of experience across multiple programming languages, "
    "security auditing, and technical interviewing. You give precise, "
    "actionable, honest feedback. You never invent facts about the code. "
    "You always respond using GitHub-flavoured Markdown."
)


def build_review_prompt(language: str, code: str) -> str:
    """Returns the full user-facing prompt sent to the AI for a given code submission."""
    return f"""
Review the following {language} code as a senior software engineer performing
a professional, in-depth code review.

Respond ONLY in Markdown, using EXACTLY these 14 headings, in this exact
order, each starting with "## ". Do not skip any heading -- if a section does
not apply (e.g. PEP8 for non-Python code), write "Not applicable" under it.

## 1. Code Summary
A short, plain-English explanation of what this code does.

## 2. Bugs
List concrete bugs found in the code (or "No bugs found" if none).

## 3. Logic Errors
Any flaws in the logic/algorithm, even if the code technically runs.

## 4. Security Issues
Vulnerabilities such as injection risks, unsafe deserialization, secrets in
code, missing input validation, etc.

## 5. Time Complexity
Big-O time complexity of the core algorithm(s), with a short justification.

## 6. Space Complexity
Big-O space complexity, with a short justification.

## 7. Performance Improvements
Concrete suggestions to make the code faster or more efficient.

## 8. Code Smells
Anti-patterns, duplication, overly complex functions, poor naming, etc.

## 9. Best Practices
Language-idiomatic conventions the code should follow.

## 10. Readability
How easy the code is to read/maintain, with suggestions to improve it.

## 11. PEP8 Violations
If the language is Python, list PEP8 style violations. If not Python, write
"Not applicable - this language does not use PEP8."

## 12. Refactored Code
Provide a complete, improved version of the code in a fenced code block
using the correct language tag, e.g. ```{language}. Keep behavior identical
unless fixing a bug.

## 13. Interview Feedback
Feedback as if this code were submitted in a technical interview: what a
hiring panel would think, and how the candidate could improve.

## 14. Overall Rating
Give a single overall quality rating out of 10 using EXACTLY this format on
its own line (this is machine-parsed, follow it precisely):
`RATING: X/10`
Then a 1-2 sentence justification for the score.

Here is the {language} code to review:

```{language}
{code}
```
""".strip()
