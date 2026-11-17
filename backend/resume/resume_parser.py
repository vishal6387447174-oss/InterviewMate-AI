"""Conservative extraction: report only text and skill names present in the PDF."""
import io
import re
from pypdf import PdfReader

SKILLS = ["Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "C", "React", "Next.js", "Node.js", "HTML", "CSS", "Tailwind", "SQL", "PostgreSQL", "MySQL", "MongoDB", "SQLite", "Redis", "FastAPI", "Django", "Flask", "Spring", "Git", "Docker", "Kubernetes", "AWS", "Azure", "Google Cloud", "Linux", "TensorFlow", "PyTorch", "Pandas", "NumPy", "Scikit-learn", "Machine Learning", "Deep Learning", "Power BI", "Tableau", "Excel", "REST", "GraphQL", "OOP", "DSA"]
SECTIONS = {
    "skills": ["skills", "technical skills", "technologies", "core competencies"],
    "education": ["education", "academic qualifications", "academic background"],
    "projects": ["projects", "personal projects", "academic projects", "selected projects"],
    "experience": ["experience", "work experience", "professional experience", "employment", "internships", "internship experience"],
    "certifications": ["certifications", "certificates", "licenses and certifications", "courses"],
}


def parse_resume(content: bytes) -> dict:
    if not content.startswith(b"%PDF-"):
        raise ValueError("Please upload a valid PDF resume.")
    try:
        reader = PdfReader(io.BytesIO(content), strict=False)
        if reader.is_encrypted:
            raise ValueError("This PDF is password protected. Upload an unlocked copy.")
        if len(reader.pages) > 15:
            raise ValueError("Please upload a resume of 15 pages or fewer.")
        pages = []
        for page in reader.pages:
            # Check decoded content size before text layout to reject oversized streams.
            stream = page.get_contents()
            if stream and len(stream.get_data()) > 10 * 1024 * 1024:
                raise ValueError("This PDF is too complex to read. Export a simpler text-based PDF.")
            pages.append((page.extract_text() or "")[:40000])
        text = "\n".join(pages).replace("\x00", "").strip()[:100000]
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("We could not read this PDF. Try exporting your resume as a new PDF.") from exc
    if len(re.sub(r"\s", "", text)) < 25:
        raise ValueError("This PDF has no readable text. Scanned images need OCR before upload.")
    detected = [skill for skill in SKILLS if re.search(r"(?<![\w+#])" + re.escape(skill) + r"(?![\w+#])", text, re.IGNORECASE)]
    sections = {name: [] for name in SECTIONS}
    current = None
    heading_map = {heading: name for name, headings in SECTIONS.items() for heading in headings}
    for raw_line in text.splitlines():
        line = raw_line.strip().strip("•●▪ ")
        if not line:
            continue
        normalized = re.sub(r"\s+", " ", line).strip(" :-").lower()
        if normalized in heading_map:
            current = heading_map[normalized]
        elif normalized in {"summary", "objective", "interests", "references", "achievements", "contact", "languages"}:
            current = None
        elif current and len(sections[current]) < 30:
            sections[current].append(line[:600])
    return {"text": text, "skills": detected, "technologies": detected, "education": sections["education"], "projects": sections["projects"], "experience": sections["experience"], "certifications": sections["certifications"], "extraction_note": "Extracted from the PDF text. Review the results; complex layouts may need a simpler PDF."}

