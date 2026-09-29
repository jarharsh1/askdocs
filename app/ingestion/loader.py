"""Load raw documents from the corpus directory (read-only — never edited)."""

from pathlib import Path

SUPPORTED = {".md", ".txt"}


def load_documents(corpus_dir: str) -> list[dict]:
    docs: list[dict] = []
    for path in sorted(Path(corpus_dir).rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED:
            docs.append(
                {"source": path.name, "text": path.read_text(encoding="utf-8")}
            )
    return docs
