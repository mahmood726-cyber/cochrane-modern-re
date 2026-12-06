"""Checks on the exported Cochrane records, without alleging errors in the reviews.

This module distinguishes provenance reported by the author from independently
matched export files, and distinguishes numerical agreement from clinical/design
verification. Original settings are never inferred from an outcome-name regex.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

DESIGN_PATTERN = re.compile(
    r"cluster|cross[ -]?over|paired|split[ -]?(?:mouth|body)|intra[ -]?class|"
    r"\bICC\b|design effect|shared.{0,35}(?:control|arm)|multi[ -]?arm|"
    r"(?:divid|reduc|split).{0,50}(?:control|group|sample|participant)",
    re.IGNORECASE,
)
OVERALL = {"SUBGROUP_AND_OVERALL", "OVERALL_ONLY"}
Z95 = float(norm.ppf(0.975))


def normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    out.columns = [re.sub(r"[\s_-]+", ".", str(c).strip()) for c in out.columns]
    return out


def overall_rows(frame: pd.DataFrame) -> pd.Series:
    # Cochrane's specification explicitly defines this default when absent.
    if "Applicability" not in frame:
        return pd.Series(True, index=frame.index)
    return frame["Applicability"].isin(OVERALL)


def highest_available_versions(paths: list[Path]) -> tuple[set[str], pd.DataFrame]:
    records = []
    for path in paths:
        match = re.fullmatch(r"(CD\d+)(?:_pub(\d+))?_data", path.stem)
        if not match:
            raise ValueError(f"Unrecognised review filename: {path.name}")
        records.append(
            {"review_id": path.stem, "cd_id": match[1], "pub_suffix": int(match[2] or 1)}
        )
    versions = pd.DataFrame(records)
    versions["highest_available_pub"] = versions.groupby("cd_id")["pub_suffix"].transform("max")
    versions["selected"] = versions.pub_suffix == versions.highest_available_pub
    if versions[versions.selected].cd_id.duplicated().any():
        raise ValueError("Ambiguous highest available review version")
    return set(versions.loc[versions.selected, "review_id"]), versions


def numeric_candidates(frame: pd.DataFrame) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Candidate study effects/variances to compare with reported Mean and CI.

    Fractional effective counts are allowed in this diagnostic: Cochrane authors
    may already have adjusted group sizes for clustering or shared arms. This is
    not proof that a particular design adjustment is appropriate.
    """
    f = frame
    n = len(f)

    def col(c):
        return (
            pd.to_numeric(f[c], errors="coerce").to_numpy(float) if c in f else np.full(n, np.nan)
        )

    a, ne, c, nc = map(col, ["Experimental.cases", "Experimental.N", "Control.cases", "Control.N"])
    with np.errstate(invalid="ignore"):
        b, d = ne - a, nc - c
    valid = (
        np.isfinite(np.c_[a, b, c, d, ne, nc]).all(axis=1)
        & (ne > 0)
        & (nc > 0)
        & (a >= 0)
        & (b >= 0)
        & (c >= 0)
        & (d >= 0)
    )
    cc = ((a == 0) | (b == 0) | (c == 0) | (d == 0)) * 0.5
    out = {}
    with np.errstate(all="ignore"):
        candidates = {
            "OR": (
                np.log((a + cc) * (d + cc) / ((b + cc) * (c + cc))),
                1 / (a + cc) + 1 / (b + cc) + 1 / (c + cc) + 1 / (d + cc),
            ),
            "RR": (
                np.log(((a + cc) / (ne + 2 * cc)) / ((c + cc) / (nc + 2 * cc))),
                1 / (a + cc) - 1 / (ne + 2 * cc) + 1 / (c + cc) - 1 / (nc + 2 * cc),
            ),
            "RD": (a / ne - c / nc, (a / ne) * (1 - a / ne) / ne + (c / nc) * (1 - c / nc) / nc),
        }
        for label, (y, v) in candidates.items():
            ok = valid & np.isfinite(y) & np.isfinite(v) & (v > 0)
            if label in ("OR", "RR"):
                ok &= ~(((a == 0) & (c == 0)) | ((b == 0) & (d == 0)))
            out[label] = (np.where(ok, y, np.nan), np.where(ok, v, np.nan))
        me, se, mc, sc = map(
            col, ["Experimental.mean", "Experimental.SD", "Control.mean", "Control.SD"]
        )
        y = me - mc
        v = se**2 / ne + sc**2 / nc
        ok = (
            np.isfinite(np.c_[me, se, mc, sc, ne, nc]).all(axis=1)
            & (ne > 1)
            & (nc > 1)
            & (se >= 0)
            & (sc >= 0)
            & (v > 0)
        )
        out["MD"] = (np.where(ok, y, np.nan), np.where(ok, v, np.nan))
        oe, var = map(col, ["O.E", "Variance"])
        ok = np.isfinite(oe) & np.isfinite(var) & (var > 0)
        out["Peto_OR"] = (np.where(ok, oe / var, np.nan), np.where(ok, 1 / var, np.nan))
        y, s = map(col, ["GIV.Mean", "GIV.SE"])
        ok = np.isfinite(y) & np.isfinite(s) & (s > 0)
        out["GIV_log"] = (np.where(ok, y, np.nan), np.where(ok, s**2, np.nan))
        out["GIV_linear"] = out["GIV_log"]
    return out


def rounding_compatible(observed, expected):
    """Six-decimal export values denote a half-unit rounding interval.

    Values off the six-decimal grid are checked at full-precision tolerance.
    No broader, fitted tolerance is substituted for the export precision.
    """
    observed = np.asarray(observed, dtype=float)
    expected = np.asarray(expected, dtype=float)
    on_grid = np.isfinite(observed) & (abs(observed - np.round(observed, 6)) <= 1e-12)
    tolerance = np.where(on_grid, 0.500001e-6, 1e-10 * (1 + abs(expected)))
    return np.isfinite(observed) & np.isfinite(expected) & (abs(observed - expected) <= tolerance)


def reported_concordance(frame: pd.DataFrame) -> pd.DataFrame:
    """Numerical matches to reported point/95% interval, allowing export rounding.

    This does not recover the original metadata settings or independently prove
    the confidence level. Six-decimal storage precision is audited separately.
    """
    f = frame
    m, lo, hi = [
        pd.to_numeric(f[c], errors="coerce").to_numpy(float) for c in ["Mean", "CI.start", "CI.end"]
    ]
    out = pd.DataFrame(index=f.index)
    out["reported_estimate"] = m
    out["reported_lo"] = lo
    out["reported_hi"] = hi
    out["reported_interval_usable"] = (
        np.isfinite(np.c_[m, lo, hi]).all(axis=1) & (lo < hi) & (lo <= m) & (m <= hi)
    )
    matches = []
    for label, (y, v) in numeric_candidates(f).items():
        with np.errstate(all="ignore"):
            se = np.sqrt(v)
            estimated = y
            lower = y - Z95 * se
            upper = y + Z95 * se
            if label in ("OR", "RR", "Peto_OR", "GIV_log"):
                estimated, lower, upper = np.exp(estimated), np.exp(lower), np.exp(upper)
            matched = out.reported_interval_usable.to_numpy() & np.isfinite(y) & np.isfinite(v)
            matched &= (
                rounding_compatible(m, estimated)
                & rounding_compatible(lo, lower)
                & rounding_compatible(hi, upper)
            )
        out[f"match_{label}"] = matched
        matches.append(label)
    out["matching_candidates"] = [
        ";".join(k for k in matches if out.loc[i, f"match_{k}"]) for i in out.index
    ]
    return out
