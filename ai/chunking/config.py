"""Chunking configuration + a version that changes when the IMPLEMENTATION changes (lesson from audit F-01)."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

CHUNKER_IMPL_VERSION = "chunker-1"        # bump on ANY behavioural change in chunkers.py
STRATEGIES = ("full", "sentence", "recursive")


@dataclass(frozen=True)
class ChunkConfig:
    """All sizes are in CONTENT tokens of the EMBEDDED (normalised) text, i.e. without special tokens."""
    strategy: str = "sentence"
    target_tokens: int = 105
    max_tokens: int = 126
    overlap_tokens: int = 20
    min_tokens: int = 20

    def validate(self) -> None:
        if self.strategy not in STRATEGIES:
            raise ValueError(f"strategy must be one of {STRATEGIES}")
        if self.strategy == "full":
            return
        if not (0 < self.min_tokens <= self.target_tokens <= self.max_tokens):
            raise ValueError("need 0 < min_tokens <= target_tokens <= max_tokens")
        if not (0 <= self.overlap_tokens < self.target_tokens):
            raise ValueError("need 0 <= overlap_tokens < target_tokens")

    def version(self) -> str:
        """Hash of config + implementation version + splitter pattern fingerprint."""
        from ai.chunking.splitter import pattern_fingerprint
        cfg = asdict(self)
        if self.strategy == "full":                       # numeric fields are irrelevant for 'full'
            cfg = {"strategy": "full"}
        blob = json.dumps({"cfg": cfg, "impl": CHUNKER_IMPL_VERSION, "splitter": pattern_fingerprint()},
                          sort_keys=True).encode()
        return "chunk-" + hashlib.sha256(blob).hexdigest()[:10]


# Pre-registered experiment arms (see the design document). Do not tune these on the test split.
PRESETS: dict[str, ChunkConfig] = {
    "A0": ChunkConfig("full", 0, 0, 0, 0),
    "S1": ChunkConfig("sentence", 105, 126, 20, 20),
    "S2": ChunkConfig("sentence", 64, 80, 12, 15),
    "R1": ChunkConfig("recursive", 105, 126, 20, 20),
    "R2": ChunkConfig("recursive", 64, 80, 12, 15),
}
