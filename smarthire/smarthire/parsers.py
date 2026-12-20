from io import BytesIO
from pathlib import Path
import re

import docx
import fitz


def clean_text(text: str) -> str:
    """Normalize extracted text while preserving useful word boundaries."""
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_resume_text(uploaded_file) -> str:
    """Extract text from an uploaded PDF, DOCX or TXT Streamlit file."""
    suffix = Path(uploaded_file.name).suffix.lower()
    raw = uploaded_file.getvalue()
    if suffix == ".pdf":
        with fitz.open(stream=raw, filetype="pdf") as pdf:
            text = "\n".join(page.get_text("text") for page in pdf)
    elif suffix == ".docx":
        document = docx.Document(BytesIO(raw))
        text = "\n".join(p.text for p in document.paragraphs)
        for table in document.tables:
            for row in table.rows:
                text += "\n" + " | ".join(cell.text for cell in row.cells)
    elif suffix == ".txt":
        text = raw.decode("utf-8", errors="replace")
    else:
        raise ValueError("Supported formats are PDF, DOCX and TXT.")
    text = clean_text(text)
    if not text:
        raise ValueError("No readable text found. The PDF may be scanned; OCR is not included.")
    return text
