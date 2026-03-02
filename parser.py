"""
parser.py — PDF text extraction and chunking.
Extracts full text from a PDF file and splits into overlapping chunks.
"""

import re
from typing import List
from pypdf import PdfReader
from rich.console import Console

console = Console()


def extract_text(filepath: str) -> str:
    """Extract all text from a PDF file, page by page."""
    reader = PdfReader(filepath)
    pages = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        # Normalize whitespace
        text = re.sub(r"\s+", " ", text).strip()
        if text:
            pages.append(text)
    full_text = "\n\n".join(pages)
    return full_text


def chunk_text(text: str, chunk_size: int = 2000, overlap: int = 200) -> List[str]:
    """
    Split text into overlapping chunks.
    chunk_size: approximate characters per chunk
    overlap:    characters to repeat between consecutive chunks
    """
    chunks = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= text_len:
            break
        # Next chunk starts with overlap
        start = end - overlap

    return chunks


def parse_pdf(filepath: str, chunk_size: int = 2000, overlap: int = 200) -> List[str]:
    """
    Full pipeline: PDF file → list of text chunks.
    Returns empty list if parsing fails.
    """
    try:
        text = extract_text(filepath)
        if not text.strip():
            console.print(f"[yellow]⚠️  No extractable text found in {filepath}[/yellow]")
            return []
        chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)
        console.print(f"[dim]  → Extracted {len(text):,} chars → {len(chunks)} chunks[/dim]")
        return chunks
    except Exception as e:
        console.print(f"[red]✗ PDF parsing failed: {e}[/red]")
        return []
