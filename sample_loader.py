"""
sample_loader.py — reads USNCO source files and returns a trimmed excerpt for
prompt injection. Supports .txt and .pdf files in samples/{difficulty}/ subfolders.
"""

import os
from pathlib import Path

SAMPLES_DIR = Path("samples")
MAX_CHARS = 4000  # style reference only — enough for tone/format guidance

VALID_DIFFICULTIES = {"local", "national"}


def _read_txt(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def _read_pdf(path: Path) -> str:
    try:
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
        return "\n".join(pages)
    except Exception:
        return ""


def get_sample_excerpt(difficulty: str = "local") -> str | None:
    """
    Returns a combined excerpt from all sample files for the given difficulty,
    capped at MAX_CHARS. Returns None if no samples exist or all files are empty.
    """
    subdir = SAMPLES_DIR / difficulty
    if not subdir.exists():
        return None

    files = sorted(subdir.iterdir())
    chunks = []

    for f in files:
        if f.suffix.lower() == ".txt":
            text = _read_txt(f)
        elif f.suffix.lower() == ".pdf":
            text = _read_pdf(f)
        else:
            continue

        text = text.strip()
        if text:
            chunks.append(f"[From: {f.name}]\n{text}")

    if not chunks:
        return None

    combined = "\n\n".join(chunks)
    if len(combined) > MAX_CHARS:
        combined = combined[:MAX_CHARS] + "\n...[truncated]"

    return combined


def list_samples(difficulty: str = "local") -> list[dict]:
    """Returns metadata for all files in samples/{difficulty}/."""
    subdir = SAMPLES_DIR / difficulty
    if not subdir.exists():
        return []
    result = []
    for f in sorted(subdir.iterdir()):
        if f.suffix.lower() in {".txt", ".pdf"}:
            result.append({
                "name": f.name,
                "size_kb": round(f.stat().st_size / 1024, 1),
            })
    return result
