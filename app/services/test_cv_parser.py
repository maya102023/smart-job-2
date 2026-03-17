# app/services/test_cv_parser.py
from app.services.cv_parser import parse_cv

cv_file_path = r"C:\Users\Lenovo\Downloads\smart-job-platform2\app\uploads\0c6e9e86-0d40-436c-88bb-66cf00df8913.pdf"

def read_cv_text(file_path):
    if file_path.lower().endswith(".pdf"):
        import pdfplumber
        with pdfplumber.open(file_path) as pdf:
            return "\n".join(page.extract_text() for page in pdf.pages if page.extract_text())
    elif file_path.lower().endswith((".doc", ".docx")):
        import docx
        doc = docx.Document(file_path)
        return "\n".join([p.text for p in doc.paragraphs])
    else:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

cv_text = read_cv_text(cv_file_path)
parsed = parse_cv(cv_text)

print("\n=== Final Parsed CV ===")
print(parsed)