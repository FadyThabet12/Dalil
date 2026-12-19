"""Blue/green promotion of a Qdrant collection behind a stable ALIAS (e.g. `arabicragb_live`).
The backend always queries the alias; promotion = atomic alias switch after validation + quality gate.
Rollback = point the alias back to the previous collection (kept, never deleted automatically)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from ai.pipeline.indexing.indexer import ValidationOutcome


class PromotionBlocked(RuntimeError):
    pass


class AliasClient(Protocol):
    def get_alias(self, alias: str) -> str | None: ...
    def set_alias(self, alias: str, collection: str) -> None: ...   # must be atomic


@dataclass(frozen=True)
class PromotionResult:
    alias: str
    new_collection: str
    previous_collection: str | None
    changed: bool


def promote(client: AliasClient, alias: str, new_collection: str, validation: ValidationOutcome,
            gate_ok: bool, gate_messages: list[str]) -> PromotionResult:
    if not validation.ok:
        raise PromotionBlocked("index validation failed: " + "; ".join(validation.errors[:5]))
    if not gate_ok:
        raise PromotionBlocked("quality gate failed: " + "; ".join(gate_messages))
    prev = client.get_alias(alias)
    if prev == new_collection:
        return PromotionResult(alias, new_collection, prev, False)      # idempotent
    client.set_alias(alias, new_collection)
    return PromotionResult(alias, new_collection, prev, True)


def rollback(client: AliasClient, alias: str, previous_collection: str) -> None:
    client.set_alias(alias, previous_collection)


class QdrantAliases:
    """Qdrant implementation (UNTESTED offline). One update call = atomic swap."""
    def __init__(self, url: str, api_key: str | None = None):
        from qdrant_client import QdrantClient
        self._c = QdrantClient(url=url, api_key=api_key)

    def get_alias(self, alias):
        return next((a.collection_name for a in self._c.get_aliases().aliases if a.alias_name == alias), None)

    def set_alias(self, alias, collection):
        from qdrant_client.models import CreateAlias, CreateAliasOperation, DeleteAlias, DeleteAliasOperation
        ops = []
        if self.get_alias(alias) is not None:
            ops.append(DeleteAliasOperation(delete_alias=DeleteAlias(alias_name=alias)))
        ops.append(CreateAliasOperation(create_alias=CreateAlias(collection_name=collection, alias_name=alias)))
        self._c.update_collection_aliases(change_aliases_operations=ops)
