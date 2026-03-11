import os
from typing import List, Dict, Any, Tuple


def _read_file_bytes(file_storage) -> bytes:
    """
    Safely read uploaded file bytes without assuming a specific format.
    """
    file_storage.stream.seek(0)
    data = file_storage.read()
    file_storage.stream.seek(0)
    return data


def _extract_text_naive(file_storage) -> str:
    """
    Very lightweight text extraction that works for .txt and falls back
    to binary decoding for other types. This avoids heavy dependencies
    and keeps the project easy to run.
    """
    filename = file_storage.filename or ""
    ext = os.path.splitext(filename)[1].lower()

    if ext == ".txt":
        # Trust text encoding for plain text CVs
        file_storage.stream.seek(0)
        text = file_storage.read().decode("utf-8", errors="ignore")
        file_storage.stream.seek(0)
        return text

    # Fallback: best-effort decode as UTF-8
    data = _read_file_bytes(file_storage)
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1", errors="ignore")


def parse_cv(file_storage) -> Dict[str, Any]:
    """
    Parse an uploaded CV into structured sections:
    - skills: List[str]
    - experience: List[Dict]
    - education: List[Dict]
    - projects: List[Dict]

    NOTE: This is a heuristic parser using very simple rules so it works
    without external AI services or heavy libraries. It is intentionally
    designed so that you can later replace the internals with a more
    advanced AI-based parser without changing the callers.
    """
    raw_text = _extract_text_naive(file_storage)
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

    skills: List[str] = []
    experience: List[Dict[str, Any]] = []
    education: List[Dict[str, Any]] = []
    projects: List[Dict[str, Any]] = []

    current_section = None
    buffer: List[str] = []

    def flush_buffer_to_section(section_name: str, buf: List[str]):
        text = " ".join(buf).strip()
        if not text:
            return

        if section_name == "skills":
            # Split by commas or semicolons into individual skills
            for part in text.replace("Skills", "").replace("SKILLS", "").split(","):
                skill = part.strip(" -•:\t")
                if skill:
                    skills.append(skill)

        elif section_name == "experience":
            experience.append(
                {
                    "job_title": text[:100],
                    "company_name": "",
                    "description": text,
                }
            )

        elif section_name == "education":
            education.append(
                {
                    "institution_name": text[:100],
                    "degree": "",
                    "field_of_study": "",
                    "description": text,
                }
            )

        elif section_name == "projects":
            projects.append(
                {
                    "title": text[:80],
                    "description": text,
                    "technologies": "",
                }
            )

    for line in lines:
        lower = line.lower()

        if any(kw in lower for kw in ["skill", "skills:"]):
            flush_buffer_to_section(current_section, buffer)
            buffer = []
            current_section = "skills"
            continue

        if any(kw in lower for kw in ["experience", "work history", "employment"]):
            flush_buffer_to_section(current_section, buffer)
            buffer = []
            current_section = "experience"
            continue

        if any(kw in lower for kw in ["education", "academic background"]):
            flush_buffer_to_section(current_section, buffer)
            buffer = []
            current_section = "education"
            continue

        if any(kw in lower for kw in ["project", "projects"]):
            flush_buffer_to_section(current_section, buffer)
            buffer = []
            current_section = "projects"
            continue

        # Accumulate lines into the current section if any
        if current_section:
            buffer.append(line)

    # Flush remaining buffer
    flush_buffer_to_section(current_section, buffer)

    return {
        "skills": skills,
        "experience": experience,
        "education": education,
        "projects": projects,
        "raw_text": raw_text,
    }

