"""Prompt construction — this is where 'grounding' happens.

The retrieved passages are injected as numbered context and the model is told
to answer ONLY from them, citing passages as [n].
"""

from app.llm.base import Context

SYSTEM_PROMPT = (
    "You are AskDocs, a precise assistant that answers questions using ONLY the "
    "numbered context passages provided. Cite every claim with the passage number "
    "in square brackets, like [1] or [2]. If the passages do not contain the answer, "
    "reply exactly: \"I couldn't find that in the documents.\" Be concise (under 150 "
    "words unless asked for detail) and use Markdown bullet points for lists."
)


def build_prompt(question: str, contexts: list[Context]) -> tuple[str, str]:
    blocks = [f"[{i}] {c.label}\n{c.text}" for i, c in enumerate(contexts, 1)]
    context_block = "\n\n".join(blocks) if blocks else "(no passages found)"
    user = f"Context passages:\n\n{context_block}\n\nQuestion: {question}"
    return SYSTEM_PROMPT, user
