"""Split documents into chunks.

Markdown is split on its headings, so each chunk is one coherent section that
carries its section title (which makes citations precise). Sections longer
than ``chunk_size`` words are split further on line boundaries, with a little
overlap so context isn't cut mid-thought.
"""

import re

from app.core.text import unwrap

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


def chunk_text(text: str, chunk_size: int = 200, overlap: int = 40) -> list[str]:
    """Plain word windows — the fallback for text without useful structure."""
    words = text.split()
    if not words:
        return []
    step = max(1, chunk_size - overlap)
    chunks: list[str] = []
    for start in range(0, len(words), step):
        chunk = " ".join(words[start : start + chunk_size]).strip()
        if chunk:
            chunks.append(chunk)
        if start + chunk_size >= len(words):
            break
    return chunks


def split_sections(text: str, doc_title: str) -> list[tuple[str, str]]:
    """Return ``(section_title, body)`` pairs, splitting on level-2+ headings.

    Text before the first sub-heading is the document's intro and is named after
    the document title. Headings inside fenced code blocks are ignored.
    """
    sections: list[tuple[str, str]] = []
    current_title, lines = doc_title, []
    in_code = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        match = None if in_code else _HEADING.match(line)
        if match and len(match.group(1)) >= 2:
            body = "\n".join(lines).strip()
            if body:
                sections.append((current_title, body))
            current_title, lines = match.group(2).strip(), []
        elif match:  # the level-1 title line itself is not body text
            continue
        else:
            lines.append(line)
    body = "\n".join(lines).strip()
    if body:
        sections.append((current_title, body))
    return sections


def _split_long(body: str, chunk_size: int, overlap: int) -> list[str]:
    """Split a long section on line boundaries, carrying ~overlap words over."""
    if len(body.split()) <= chunk_size:
        return [body]
    pieces: list[str] = []
    current: list[str] = []
    count = 0
    for line in body.splitlines():
        words = len(line.split())
        if current and count + words > chunk_size:
            pieces.append("\n".join(current).strip())
            carry: list[str] = []
            carried = 0
            for prev in reversed(current):
                n = len(prev.split())
                if carried + n > overlap:
                    break
                carry.insert(0, prev)
                carried += n
            current, count = carry, carried
        current.append(line)
        count += words
    if current:
        pieces.append("\n".join(current).strip())
    # A single enormous line can still exceed the limit: fall back to word windows.
    result: list[str] = []
    for piece in filter(None, pieces):
        if len(piece.split()) > chunk_size:
            result.extend(chunk_text(piece, chunk_size, overlap))
        else:
            result.append(piece)
    return result


def chunk_document(doc: dict, chunk_size: int = 200, overlap: int = 40) -> list[dict]:
    chunks: list[dict] = []
    # Unwrap hard-wrapped lines first so every paragraph / list item is whole.
    for section, body in split_sections(unwrap(doc["text"]), doc["title"]):
        for piece in _split_long(body, chunk_size, overlap):
            chunks.append(
                {
                    "text": piece,
                    "source": doc["source"],
                    "title": doc["title"],
                    "section": section,
                    "chunk_index": len(chunks),
                }
            )
    return chunks
