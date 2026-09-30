"""Load raw documents from the corpus directory (read-only — never edited)."""

from pathlib import Path

SUPPORTED = {".md", ".txt"}


def _title(path: Path, text: str) -> str:
    """The first level-1 Markdown heading, else a title made from the filename."""
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return path.stem.replace("-", " ").replace("_", " ").title()


def load_documents(corpus_dir: Path) -> list[dict]:
    root = Path(corpus_dir)
    docs: list[dict] = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED:
            text = path.read_text(encoding="utf-8")
            docs.append(
                {
                    "source": path.relative_to(root).as_posix(),
                    "title": _title(path, text),
                    "text": text,
                }
            )
    return docs
