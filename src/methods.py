"""Python façade over R method runners.

Batches by (effect_scale × method) and calls `Rscript run_metafor.R` or
`Rscript run_bayesmeta.R` with JSON over stdio. Returns MethodResult objects.
"""

from __future__ import annotations

import json
import logging
import math
import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from src.ma_types import MA, MethodResult

logger = logging.getLogger(__name__)

SRC_DIR = Path(__file__).resolve().parent
R_SCRIPTS = SRC_DIR / "r_scripts"
BATCH_TIMEOUT_SEC = 600  # 10 min per batch hard cap

DeterministicMethod = Literal["DL", "REML_only", "REML_HKSJ", "REML_HKSJ_PI", "REML_guidance"]

# Tau prior half-normal scale — 0.5 for log-scale outcomes, 1.0 for SMD/MD/GIV.
# Per spec §2.2. Override via run_bayesmeta(tau_prior_scale=...).
_DEFAULT_TAU_SCALE = {
    "logRR": 0.5,
    "logOR": 0.5,
    "logHR": 0.5,
    "SMD": 1.0,
    "MD": 1.0,
    "GIV": 1.0,
}


def _find_rscript() -> str:
    rscript = shutil.which("Rscript")
    if rscript:
        return rscript
    fallback = r"C:\Program Files\R\R-4.5.2\bin\Rscript.exe"
    if Path(fallback).exists():
        return fallback
    raise RuntimeError("Rscript not found on PATH or at default Windows path")


def _call_r(script: Path, payload: dict) -> list[dict]:
    proc = subprocess.run(
        [_find_rscript(), "--vanilla", str(script)],
        input=json.dumps(payload, allow_nan=False),
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=BATCH_TIMEOUT_SEC,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"R subprocess failed (exit={proc.returncode}): {proc.stderr[-2000:]}")
    # R may emit warning messages on stderr; they're not fatal. Parse stdout.
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as e:
        raise RuntimeError(
            f"R subprocess produced non-JSON stdout: {proc.stdout[:500]!r} "
            f"(stderr={proc.stderr[:500]!r})"
        ) from e


def _batch_payload(mas: Sequence[MA]) -> list[dict]:
    if len({m.ma_id for m in mas}) != len(mas):
        raise ValueError("duplicate ma_id in method input")
    for m in mas:
        if m.k != len(m.studies):
            raise ValueError(f"{m.ma_id}: k does not match study count")
        if any(not math.isfinite(s.yi) or not math.isfinite(s.vi) or s.vi <= 0 for s in m.studies):
            raise ValueError(f"{m.ma_id}: non-finite effect or invalid variance")
    return [
        {
            "ma_id": m.ma_id,
            "yi": [float(s.yi) for s in m.studies],
            "vi": [float(s.vi) for s in m.studies],
        }
        for m in mas
    ]


def run_batch(
    *,
    method: DeterministicMethod,
    effect_scale: str,
    mas: Sequence[MA],
) -> list[MethodResult]:
    """Run one deterministic method (DL / REML_only / REML_HKSJ_PI) on a batch.

    All MAs must share the same effect_scale (caller groups them).
    """
    if not mas:
        return []
    if any(m.effect_scale != effect_scale for m in mas):
        raise ValueError("mixed effect scales in method batch")
    payload = {
        "method": method,
        "effect_scale": effect_scale,
        "batch": _batch_payload(mas),
    }
    raw = _call_r(R_SCRIPTS / "run_metafor.R", payload)
    expected = {m.ma_id for m in mas}
    if len(raw) != len(mas) or {r["ma_id"] for r in raw} != expected:
        raise RuntimeError("R result identifiers/cardinality do not match input")
    if any(type(r["converged"]) is not bool for r in raw):
        raise RuntimeError("R convergence field must be a JSON boolean")
    return [_to_metafor_result(r, method) for r in raw]


def _to_metafor_result(raw: dict, method: DeterministicMethod) -> MethodResult:
    return MethodResult(
        ma_id=raw["ma_id"],
        method=method,
        estimate=raw.get("estimate"),
        se=raw.get("se"),
        ci_lo=raw.get("ci_lo"),
        ci_hi=raw.get("ci_hi"),
        tau2=raw.get("tau2"),
        i2=raw.get("i2"),
        pi_lo=raw.get("pi_lo"),
        pi_hi=raw.get("pi_hi"),
        k_effective=int(raw["k_effective"]),
        converged=bool(raw["converged"]),
        rhat=None,
        ess=None,
        reason_code=raw.get("reason_code", ""),
    )


def run_bayesmeta(
    *,
    effect_scale: str,
    mas: Sequence[MA],
    tau_prior_scale: float | None = None,
) -> list[MethodResult]:
    """Bayesian RE with half-normal prior on tau.

    tau_prior_scale defaults to 0.5 for log-scale outcomes (logRR/logOR/logHR)
    and 1.0 for SMD/MD/GIV. Override by passing an explicit value.

    bayesmeta is grid-deterministic so there's no MCMC retry loop — if the
    subprocess fails, we mark the MA as unconverged with reason_code.
    """
    if not mas:
        return []
    scale = (
        tau_prior_scale
        if tau_prior_scale is not None
        else _DEFAULT_TAU_SCALE.get(effect_scale, 0.5)
    )
    payload = {
        "effect_scale": effect_scale,
        "tau_prior_scale": float(scale),
        "batch": _batch_payload(mas),
    }
    raw = _call_r(R_SCRIPTS / "run_bayesmeta.R", payload)
    return [_to_bayes_result(r) for r in raw]


def _to_bayes_result(raw: dict) -> MethodResult:
    return MethodResult(
        ma_id=raw["ma_id"],
        method="bayesmeta_HN",
        estimate=raw.get("estimate"),
        se=raw.get("se"),
        ci_lo=raw.get("ci_lo"),
        ci_hi=raw.get("ci_hi"),
        tau2=raw.get("tau2"),
        i2=raw.get("i2"),
        pi_lo=raw.get("pi_lo"),
        pi_hi=raw.get("pi_hi"),
        k_effective=int(raw["k_effective"]),
        converged=bool(raw["converged"]),
        rhat=raw.get("rhat"),
        ess=raw.get("ess"),
        reason_code=raw.get("reason_code", ""),
    )


def run_all_frequentist(*, effect_scale: str, mas: Sequence[MA]) -> list[MethodResult]:
    """Fit each heterogeneity model once and derive all five inference variants."""
    if not mas:
        return []
    if any(m.effect_scale != effect_scale for m in mas):
        raise ValueError("mixed effect scales in method batch")
    raw = _call_r(
        R_SCRIPTS / "run_metafor.R",
        {
            "method": "all",
            "effect_scale": effect_scale,
            "batch": _batch_payload(mas),
        },
    )
    methods = {"DL", "REML_only", "REML_HKSJ", "REML_HKSJ_PI", "REML_guidance"}
    expected = {(m.ma_id, name) for m in mas for name in methods}
    if len(raw) != len(expected) or {(r["ma_id"], r["method"]) for r in raw} != expected:
        raise RuntimeError("R result identifiers/cardinality do not match input")
    if any(type(r["converged"]) is not bool for r in raw):
        raise RuntimeError("R convergence field must be a JSON boolean")
    return [_to_metafor_result(r, r["method"]) for r in raw]
