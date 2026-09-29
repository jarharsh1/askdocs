"""LLM client interface + result type."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMResult:
    answer: str
    prompt_tokens: int = 0
    completion_tokens: int = 0


class LLMClient(ABC):
    @abstractmethod
    def generate(self, question: str, contexts: list[str]) -> LLMResult:
        """Produce an answer grounded in the given context chunks."""
