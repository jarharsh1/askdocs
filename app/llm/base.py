"""LLM client interface + the data passed in and out of it."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class Context:
    """One retrieved passage handed to the LLM."""

    text: str
    source: str = ""
    title: str = ""
    section: str = ""

    @property
    def label(self) -> str:
        head = self.title or self.source
        return f"{head} › {self.section}" if self.section and self.section != head else head


@dataclass
class LLMResult:
    answer: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated: bool = False  # True when token counts are approximations


class LLMClient(ABC):
    @abstractmethod
    def generate(self, question: str, contexts: list[Context]) -> LLMResult:
        """Produce an answer grounded in the given context passages."""
