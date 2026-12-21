"""Resume text extraction and candidate metadata parsing utilities."""

import io
import re
from pathlib import Path
from typing import Dict

from docx import Document
from pypdf import PdfReader

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MAX_FILE_SIZE_BYTES = 4 * 1024 * 1024  # 4 MB per file (Vercel-compatible limit)

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_REGEX = re.compile(
    r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}|\d{5}[\s.-]?\d{5}|\d{3}[\s.-]?\d{4}[\s.-]?\d{4})"
)

NON_NAME_KEYWORDS = {
    "resume",
    "curriculum vitae",
    "cv",
    "profile",
    "summary",
    "objective",
    "contact",
    "email",
    "phone",
    "mobile",
    "address",
    "education",
    "experience",
    "work experience",
    "skills",
    "technical skills",
    "projects",
    "certifications",
    "linkedin",
    "github",
    "portfolio",
}


class ResumeParsingError(ValueError):
    """Raised when an uploaded resume cannot be validated or parsed."""


def validate_resume_file(filename: str, file_bytes: bytes) -> str:
    """Validate file extension and size, returning the normalized lowercase extension."""
    if not filename:
        raise ResumeParsingError("Uploaded file is missing a filename.")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ResumeParsingError(
            f"Unsupported file format for '{filename}'. Only PDF (.pdf) and DOCX (.docx) files are allowed."
        )

    if not file_bytes or len(file_bytes) == 0:
        raise ResumeParsingError(f"Uploaded file '{filename}' is empty.")

    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        max_mb = MAX_FILE_SIZE_BYTES / (1024 * 1024)
        raise ResumeParsingError(
            f"File '{filename}' exceeds the {max_mb:.0f} MB size limit."
        )

    return ext


def extract_text_from_pdf(file_bytes: bytes, filename: str) -> str:
    """Extract plain text from a PDF file using pypdf."""
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception as exc:
                raise ResumeParsingError(
                    f"PDF '{filename}' is password-protected and cannot be read."
                ) from exc

        pages_text = []
        for page in reader.pages:
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages_text.append(page_text.strip())

        extracted = "\n".join(pages_text).strip()
    except ResumeParsingError:
        raise
    except Exception as exc:
        raise ResumeParsingError(
            f"Could not read PDF '{filename}'. The file may be corrupted or invalid."
        ) from exc

    if not extracted:
        raise ResumeParsingError(
            f"No readable text could be extracted from '{filename}'. Scanned image-only PDFs are not supported."
        )

    return extracted


def extract_text_from_docx(file_bytes: bytes, filename: str) -> str:
    """Extract plain text from paragraphs and tables of a DOCX file."""
    try:
        doc = Document(io.BytesIO(file_bytes))
        parts = []

        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()
            if text:
                parts.append(text)

        for table in doc.tables:
            for row in table.rows:
                row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_cells:
                    parts.append(" | ".join(dict.fromkeys(row_cells)))

        extracted = "\n".join(parts).strip()
    except Exception as exc:
        raise ResumeParsingError(
            f"Could not read DOCX '{filename}'. The file may be corrupted or invalid."
        ) from exc

    if not extracted:
        raise ResumeParsingError(
            f"No readable text could be extracted from '{filename}'."
        )

    return extracted


def extract_resume_text(filename: str, file_bytes: bytes) -> str:
    """Validate and extract text from a PDF or DOCX resume."""
    ext = validate_resume_file(filename, file_bytes)
    if ext == ".pdf":
        return extract_text_from_pdf(file_bytes, filename)
    return extract_text_from_docx(file_bytes, filename)


def _derive_name_from_filename(filename: str) -> str:
    """Fallback candidate name generated from the uploaded resume filename."""
    stem = Path(filename).stem
    cleaned = re.sub(r"[_\-.]+", " ", stem)
    cleaned = re.sub(r"\b(resume|cv|updated|final|v\d+)\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned.title() if cleaned else "Unknown Candidate"


def _extract_candidate_name(text: str, filename: str) -> str:
    """Heuristically extract the candidate name from the top lines of a resume."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    for line in lines[:10]:
        lower_line = line.lower()

        if "@" in line or "http://" in lower_line or "https://" in lower_line or "www." in lower_line:
            continue
        if any(char.isdigit() for char in line):
            continue
        if lower_line in NON_NAME_KEYWORDS or any(
            lower_line.startswith(kw + ":") for kw in NON_NAME_KEYWORDS
        ):
            continue

        # Split lines that combine Name | Role or Name - Title
        candidate_part = re.split(r"\s*[|•·—–]\s*", line)[0].strip()
        words = candidate_part.split()

        if 1 <= len(words) <= 4 and len(candidate_part) <= 45:
            # Verify words look like name tokens (letters, periods, hyphens, apostrophes)
            if all(re.match(r"^[A-Za-z][A-Za-z.'-]*$", word) for word in words):
                if candidate_part.lower() not in NON_NAME_KEYWORDS:
                    return candidate_part.title() if candidate_part.isupper() else candidate_part

    return _derive_name_from_filename(filename)


def _extract_email(text: str) -> str:
    match = EMAIL_REGEX.search(text)
    return match.group(0) if match else "Not provided"


def _extract_phone(text: str) -> str:
    for match in PHONE_REGEX.finditer(text):
        raw_phone = match.group(0).strip()
        digits_only = re.sub(r"\D", "", raw_phone)
        if 10 <= len(digits_only) <= 15:
            return raw_phone
    return "Not provided"


def extract_candidate_info(text: str, filename: str) -> Dict[str, str]:
    """Extract candidate name, email, and phone number from resume text."""
    return {
        "name": _extract_candidate_name(text, filename),
        "email": _extract_email(text),
        "phone": _extract_phone(text),
    }
