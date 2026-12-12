# """Evaluation integrity: dev for tuning, test only for explicit final runs."""
# from __future__ import annotations

# from typing import Sequence

# from ai.contracts import EvalQuery
# from ai.dataset.splits import dev_split


# def select_queries(queries: Sequence[EvalQuery], which: str, final: bool = False,
#                    dev_fraction: float = 0.1) -> list[EvalQuery]:
#     train = [q for q in queries if q.split == "train"]
#     if which == "dev":
#         return dev_split(train, dev_fraction)[1]
#     if which == "test":
#         if not final:
#             raise PermissionError("The official test split is reserved for final reporting; pass final=True.")
#         return [q for q in queries if q.split == "test"]
#     raise ValueError("which must be 'dev' or 'test'")
"""Evaluation integrity: dev for tuning, test only for explicit final runs."""

from __future__ import annotations

from typing import Sequence

from ai.contracts import EvalQuery
from ai.dataset.splits import dev_split


def select_queries(
    queries: Sequence[EvalQuery],
    which: str,
    final: bool = False,
    dev_fraction: float = 0.1,
) -> list[EvalQuery]:

    train = [q for q in queries if q.split == "train"]

    if which == "dev":
        return dev_split(train, dev_fraction)[1]

    if which == "test":
        if not final:
            raise PermissionError(
                "The official test split is reserved for final reporting; "
                "pass final=True."
            )

        return [q for q in queries if q.split == "test"]

    raise ValueError("which must be 'dev' or 'test'")