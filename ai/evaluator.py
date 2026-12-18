import os
import re
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY", "").strip()
client = genai.Client(api_key=api_key)


def _is_gibberish_or_empty(answer: str) -> bool:
    cleaned = (answer or "").strip()
    if len(cleaned) < 4:
        return True

    words = re.findall(r"[A-Za-z]+", cleaned)
    if not words:
        return True

    # Single giant mashed string without spaces (e.g., "asdfghjklqwertyuiop")
    if len(words) == 1 and len(words[0]) > 14:
        return True

    # Check individual words for keyboard mash / missing vowels
    for w in words:
        w_low = w.lower()
        if len(w_low) >= 6:
            vowels = sum(1 for ch in w_low if ch in "aeiou")
            if vowels == 0 or (vowels / len(w_low)) < 0.15:
                return True

    # Overall vowel-to-letter ratio across all alphabetic characters
    letters = re.findall(r"[A-Za-z]", cleaned.lower())
    if len(letters) >= 6:
        vowels = sum(1 for ch in letters if ch in "aeiou")
        if (vowels / len(letters)) < 0.18:
            return True

    return False


def evaluate_answer(question, answer):
    if _is_gibberish_or_empty(answer):
        feedback = """Score: 0/10

Strengths:
- None provided.

Weaknesses:
- Answer is empty, too short, or consists of random/unintelligible text.

Suggestions:
- Provide a clear, relevant answer addressing the interview question."""
        return 0, feedback

    prompt = f"""
You are a strict, honest technical interviewer. Grade the candidate's answer accurately using this rubric:
- 0-1/10: Gibberish, random keystrokes, completely off-topic, or factually wrong nonsense
- 2-4/10: Very weak or vague answer missing core concepts
- 5-7/10: Partial or decent answer with noticeable gaps
- 8-10/10: Strong, accurate, and well-explained answer

If the answer is unrelated to the question, contains random/meaningless words, or does not actually answer what was asked, give 0/10 or 1/10.
Do NOT default to 8/10 for weak or incomplete answers.

Question:
{question}

Candidate Answer:
{answer}

Return in this exact format:

Score: X/10

Strengths:
- ...

Weaknesses:
- ...

Suggestions:
- ...
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )

    feedback = (response.text or "").strip()
    match = re.search(r"Score:\s*(\d+)\s*/\s*10", feedback, re.IGNORECASE)
    score = int(match.group(1)) if match else 2
    score = max(0, min(10, score))

    return score, feedback