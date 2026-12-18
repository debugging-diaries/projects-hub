import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY", "").strip().strip('"').strip("'")
client = genai.Client(api_key=api_key) if api_key else None


def _fallback_questions(role):
    return "\n".join([
        f"Tell me about yourself and why you are interested in the {role} role.",
        f"What core skills from your resume make you a strong fit for a {role}?",
        "Walk me through a project you built and the biggest challenge you solved.",
        "How do you debug an unexpected error in your code under tight deadlines?",
        "Describe a time you had to learn a new tool or framework quickly.",
        f"What are the most important best practices for a {role}?",
        "Tell me about a mistake you made on a project and what you learned.",
        "How do you prioritize tasks when working on multiple features?",
        "How do you handle technical feedback or disagreements in a team?",
        f"Where do you see your skills growing as a {role} over the next year?",
    ])


def generate_questions(role, resume_text):
    if not client:
        return _fallback_questions(role)

    prompt = f"""
You are an HR and technical interviewer.

Candidate Resume:
{resume_text}

Job Role:
{role}

Generate 10 interview questions.

Mix:
- HR
- Technical
- Project-based

Return only the questions, one per line.
"""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        text = (response.text or "").strip()
        return text if text else _fallback_questions(role)
    except Exception as e:
        print("GEMINI GENERATE ERROR:", repr(e))
        return _fallback_questions(role)