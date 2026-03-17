# app/services/cv_parser.py
from huggingface_hub import InferenceClient
import os, json, re

HF_TOKEN = os.getenv("HF_TOKEN")
client = InferenceClient(HF_TOKEN)

def parse_cv(cv_text: str):
    """
    Parse CV text and return structured info: education, experience, projects, skills.
    If AI fails, try to extract info with simple regex/fallback.
    """
    prompt = f"""
Extract structured information from this CV text. Return a JSON with the following keys:
- education: list of education entries with degree, institution, year
- experience: list of work/volunteer experience with role, company, duration
- projects: list of projects with name, description, technologies
- skills: list of skills
- raw_text: the full original text

CV text:
{cv_text}

Return only JSON, nothing else.
"""

    try:
        # ✅ Correct HF call
        result = client.text_generation(
            model="mistralai/Mistral-7B-Instruct-v0.2",
            prompt=prompt,
            max_new_tokens=1500
        )
        # Extract the text returned by the model
        text_output = result[0]["generated_text"]
        print("=== RAW AI OUTPUT ===")
        print(text_output)

        # Try to parse JSON
        parsed = json.loads(text_output)
        
    except Exception as e:
        print("AI parsing error:", e)
        # Fallback: extract basic info using simple regex
        education = re.findall(r"(?:Bachelor|Master|BACC).*?[\n]", cv_text, re.IGNORECASE)
        skills = re.findall(r"•\s*(?:Proficient|Knowledgeable|Familiar).*?[\n]", cv_text)
        projects = re.findall(r"\d+\.\s*.*?\n• Description: .*?\n", cv_text, re.DOTALL)
        experience = re.findall(r"(?:Volunteer|Intern|Work).*?[\n]", cv_text, re.IGNORECASE)

        parsed = {
            "education": [e.strip() for e in education],
            "experience": [e.strip() for e in experience],
            "projects": [p.strip() for p in projects],
            "skills": [s.strip() for s in skills],
            "raw_text": cv_text
        }

    return parsed