"""Prompt construction — this is where 'grounding' happens.

We inject the retrieved chunks as context and instruct the model to answer
ONLY from them, citing sources as [n].
"""

SYSTEM_PROMPT = (
    "You are AskDocs, a precise assistant. Answer the user's question using ONLY "
    "the provided context. If the answer is not in the context, say you don't know. "
    "Cite the context you used with bracketed numbers like [1], [2]."
)


def build_prompt(question: str, contexts: list[str]) -> tuple[str, str]:
    context_block = "\n\n".join(f"[{i + 1}] {c}" for i, c in enumerate(contexts))
    user = f"Context:\n{context_block}\n\nQuestion: {question}\n\nAnswer:"
    return SYSTEM_PROMPT, user
