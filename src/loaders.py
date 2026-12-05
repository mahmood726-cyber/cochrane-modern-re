"""Compatibility interface backed by the corrected, auditable corpus construction.

All outputs use common OR/MD conventions, never inferred published-review choices.
Use analysis/05_audited_reanalysis.py to retain complete row and exclusion ledgers.
External reproduction labels are intentionally not merged without validation.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.corpus_audit import BINARY, CONTINUOUS, audit_corpus, effects
from src.ma_types import MA, EffectScale, OutcomeType, ReproStatus, Study

logger = logging.getLogger(__name__)
try:
    from src.paths_local import DEFAULT_PAIRWISE70 as _DEFAULT_PAIRWISE70
except ImportError:
    _DEFAULT_PAIRWISE70 = None


class LoaderError(Exception):
    """Invalid configuration or corpus integrity failure."""


@dataclass(frozen=True)
class LoadResult:
    mas: list[MA]
    skip_log: dict[str, str]


def load_reproducibility_status(atlas_csv: Path | None) -> dict[str, ReproStatus]:
    if atlas_csv is not None:
        logger.warning("Reproduction-status labels withheld pending independent validation")
    return {}


def _effect_scale_for(data_type: str) -> EffectScale:
    try:
        return {"binary": "logOR", "continuous": "MD", "giv": "GIV"}[data_type]
    except KeyError as exc:
        raise LoaderError(f"unknown data_type: {data_type!r}") from exc


def _outcome_type_for(data_type: str) -> OutcomeType:
    if data_type not in ("binary", "continuous", "giv"):
        raise LoaderError(f"unknown data_type: {data_type!r}")
    return "GIV" if data_type == "giv" else data_type


def _studies_from_inputs(inputs) -> list[Study] | None:
    """Legacy payload adapter using the canonical finite/count/SD/SE validation."""
    kind = inputs.data_type
    if kind == "binary" and inputs.binary is not None:
        b = inputs.binary
        frame = pd.DataFrame(dict(zip(BINARY, [b.e_cases, b.e_n, b.c_cases, b.c_n])))
    elif kind == "continuous" and inputs.continuous is not None:
        c = inputs.continuous
        frame = pd.DataFrame(
            dict(zip(CONTINUOUS, [c.e_mean, c.e_sd, c.e_n, c.c_mean, c.c_sd, c.c_n]))
        )
    elif kind == "giv" and inputs.giv is not None:
        frame = pd.DataFrame({"GIV.Mean": inputs.giv.yi, "GIV.SE": inputs.giv.se})
    else:
        return None
    yi, vi, valid = effects(frame, kind)
    if valid.sum() < 2:
        return None
    return [Study(float(y), float(v)) for y, v in zip(yi[valid], vi[valid])]


def iter_mas_with_log(
    *,
    pairwise70_dir: Path | None = None,
    metaaudit_dir: Path | None = None,
    atlas_csv: Path | None = None,
    max_reviews: int | None = None,
) -> LoadResult:
    data = pairwise70_dir or os.environ.get("PAIRWISE70_DIR") or _DEFAULT_PAIRWISE70
    if data is None:
        raise LoaderError("PAIRWISE70_DIR not set and no paths_local.py fallback found")
    if metaaudit_dir is not None or atlas_csv is not None:
        logger.warning(
            "Legacy MetaAudit/atlas arguments are unused; corrected construction supplies unknown reproduction status"
        )
    try:
        mas, audit, _, files = audit_corpus(Path(data), max_reviews=max_reviews)
    except ValueError as exc:
        raise LoaderError(f"dataset_integrity_error: {exc}") from exc
    if len({m.ma_id for m in mas}) != len(mas):
        raise LoaderError("dataset_integrity_error: duplicate ma_id")
    computable = {m.ma_id for m in mas}
    skip = {str(r.ma_id): str(r.reason) for r in audit.itertuples() if r.ma_id not in computable}
    for item in files:
        if item["status"] != "loaded":
            skip[item["file"]] = "file_failure: " + item.get("detail", "")
    return LoadResult(mas, skip)


def iter_mas(**kwargs) -> Iterator[MA]:
    yield from iter_mas_with_log(**kwargs).mas
