"""Keyless answerer: extractive, grounded and cited — no model, no network.

It picks the sentences from the retrieved passages that best match the
question's keywords and cites the passage each came from. If nothing matches,
it says so instead of guessing, which is the core RAG behaviour. It is also the
automatic fallback when a real LLM provider fails.
"""

from app.core.text import estimate_tokens, keywords, split_units
from app.llm.base import Context, LLMClient, LLMResult

NOT_FOUND = (
    "I couldn't find that in the documents. Try rephrasing, or ask about one of "
    "the topics in the knowledge base."
)


class MockLLM(LLMClient):
    max_units = 3
    rank_penalty = 0.5  # prefer sentences from the best-matching passage
    keep_ratio = 0.5    # drop sentences far weaker than the best one
    min_score = 0.75

    def generate(self, question: str, contexts: list[Context]) -> LLMResult:
        prompt_tokens = estimate_tokens(question) + sum(estimate_tokens(c.text) for c in contexts)
        q_terms = keywords(question)

        # Score each sentence: question keywords it contains, a bonus when its
        # section title matches too, and a penalty for lower-ranked passages.
        candidates: list[tuple[float, int, int, str]] = []
        seen: set[str] = set()
        for rank, ctx in enumerate(contexts, 1):
            section_hits = len(q_terms & keywords(f"{ctx.title} {ctx.section}"))
            for pos, unit in enumerate(split_units(ctx.text)):
                hits = len(q_terms & keywords(unit))
                if hits and unit not in seen:
                    seen.add(unit)
                    score = hits + 0.5 * section_hits - self.rank_penalty * (rank - 1)
                    candidates.append((score, rank, pos, unit))

        if candidates:
            top = max(c[0] for c in candidates)
            floor = max(self.keep_ratio * top, self.min_score)
            candidates = [c for c in candidates if c[0] >= floor]
        if not candidates:
            return LLMResult(NOT_FOUND, prompt_tokens, estimate_tokens(NOT_FOUND), estimated=True)

        best = sorted(candidates, key=lambda c: (-c[0], c[1], c[2]))[: self.max_units]
        best.sort(key=lambda c: (c[1], c[2]))  # restore reading order
        if len(best) == 1:
            answer = f"{best[0][3]} [{best[0][1]}]"
        else:
            answer = "\n".join(f"- {unit} [{rank}]" for _, rank, _, unit in best)
        return LLMResult(answer, prompt_tokens, estimate_tokens(answer), estimated=True)
