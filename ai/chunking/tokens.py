"""Token counting. The real counter wraps the SAME sentence-transformers model object used for embedding, so
`max_seq_length` and the tokenizer are exactly what the embedder uses. A fake counter exists for offline tests."""
from __future__ import annotations

import math
from typing import Protocol, Sequence


class TokenCounter(Protocol):
    max_seq_length: int          # what the embedder truncates at (INCLUDING special tokens)
    num_special: int             # special tokens added around every input (e.g. <s> </s>)

    def count(self, text: str) -> int: ...      # content tokens, WITHOUT special tokens


class FakeTokenCounter:
    """Deterministic offline stand-in: each whitespace word costs ceil(len/chars_per_token) tokens."""

    def __init__(self, chars_per_token: int = 5, max_seq_length: int = 128, num_special: int = 2):
        self.cpt, self.max_seq_length, self.num_special = chars_per_token, max_seq_length, num_special

    def count(self, text: str) -> int:
        return sum(math.ceil(len(w) / self.cpt) for w in text.split())


class SentenceTransformerCounter:
    def __init__(self, model):                       # a loaded sentence_transformers.SentenceTransformer
        self._m = model
        self._tok = model.tokenizer
        self.max_seq_length = int(model.max_seq_length)
        self.num_special = int(self._tok.num_special_tokens_to_add(pair=False))

    @classmethod
    def from_model_id(cls, model_id: str) -> "SentenceTransformerCounter":
        from sentence_transformers import SentenceTransformer  # lazy
        return cls(SentenceTransformer(model_id))

    def count(self, text: str) -> int:
        if not text.strip():
            return 0
        return len(self._tok(text, add_special_tokens=False)["input_ids"])

    def count_many(self, texts: Sequence[str]) -> list[int]:
        return [len(x) for x in self._tok(list(texts), add_special_tokens=False)["input_ids"]]

    def info(self) -> dict:
        return {"max_seq_length": self.max_seq_length, "num_special_tokens": self.num_special,
                "tokenizer_model_max_length": getattr(self._tok, "model_max_length", None)}
