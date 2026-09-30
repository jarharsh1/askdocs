"""Lightweight text utilities shared by the hash embedder and the keyless answerer.

Dependency-free: tokens are lowercased, stopwords are dropped, and a tiny
suffix stemmer makes "probes", "probe" and "probing" match each other.
"""

import re

STOPWORDS = frozenset(
    """
    a about above after again against all also am an and any are as at be because been
    before being below between both but by can could did do does doing done down during
    each few for from further get gets got had has have having he her here hers him his
    how i if in into is it its itself just let like me more most my no nor not now of off
    on once only or other our ours out over own same she should so some such than that
    the their theirs them then there these they this those through to too under until up
    very was we were what when where which while who whom why will with would you your
    yours tell explain describe give show please doc docs document documents say says
    said mean means
    """.split()
)

_RAW_WORD = re.compile(r"[A-Za-z0-9]+")
_CAMEL = re.compile(r"(?<=[a-z])(?=[A-Z])")
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9`*\"'(\[])")
_BULLET = re.compile(r"^\s*(?:[-*•+]|\d+[.)])\s+")


def _undouble(word: str) -> str:
    """'embedd' -> 'embed', 'runn' -> 'run' (but keep 'll', 'ss', 'zz')."""
    if len(word) > 2 and word[-1] == word[-2] and word[-1] not in "aeiouslz":
        return word[:-1]
    return word


def stem(word: str) -> str:
    """A deliberately small stemmer: plural, -ing/-ed, -ation and final -e."""
    w = word
    if len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    elif len(w) > 4 and w.endswith("es") and w[:-2].endswith(("ss", "sh", "ch", "x", "z")):
        w = w[:-2]
    elif len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        w = w[:-1]
    if len(w) > 6 and w.endswith("ation"):
        w = w[:-5] + "ate"
    elif len(w) > 5 and w.endswith("ing"):
        w = _undouble(w[:-3])
    elif len(w) > 5 and w.endswith("ed"):  # keeps short words like "embed", "speed"
        w = _undouble(w[:-2])
    if len(w) > 4 and w.endswith("e"):
        w = w[:-1]
    return w


def tokenize(text: str) -> list[str]:
    """Stemmed, stopword-free tokens. camelCase words also yield their parts,
    so 'livenessProbe' matches both 'liveness' and 'probe'."""
    tokens: list[str] = []
    for raw in _RAW_WORD.findall(text):
        parts = _CAMEL.split(raw)
        for word in (raw, *parts) if len(parts) > 1 else (raw,):
            lower = word.lower()
            if len(lower) > 1 and lower not in STOPWORDS:
                tokens.append(stem(lower))
    return tokens


def keywords(text: str) -> set[str]:
    return set(tokenize(text))


def unwrap(text: str) -> str:
    """Join hard-wrapped lines so each paragraph / list item is one line.

    Blank lines, headings, list items, tables and fenced code keep their structure.
    """
    out: list[str] = []
    in_code = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            out.append(line.rstrip())
            continue
        if in_code:
            out.append(line.rstrip())
            continue
        if not stripped:
            out.append("")
            continue
        prev = out[-1].strip() if out else ""
        starts_block = stripped.startswith(("#", ">", "|")) or _BULLET.match(line)
        if starts_block or not prev or prev.startswith(("#", "```", "|")):
            out.append(line.rstrip() if _BULLET.match(line) else stripped)
        else:
            out[-1] = f"{out[-1].rstrip()} {stripped}"
    return "\n".join(out).strip()


def split_units(text: str) -> list[str]:
    """Split Markdown into answer-sized units: sentences and list items.
    Headings and code fences are skipped."""
    units: list[str] = []
    for line in unwrap(text).splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "```", "|")):
            continue
        line = _BULLET.sub("", line)
        units.extend(u.strip() for u in _SENTENCE.split(line) if u.strip())
    return units


def estimate_tokens(text: str) -> int:
    """Rough token count (~4 characters per token for English text)."""
    return max(1, round(len(text) / 4)) if text else 0
