"""Auditable common-measure corpus construction, separate from published-review replay.

No original effect measure, model choice, units or sampling design are inferred.
Every file, analysis and row is accounted for. Screened cohorts exclude ambiguous
GIV scales, mixed inputs, invalid rows, duplicate study labels and missing labels.
Repeated labels can be legitimate multiple arms; their exclusion is conservative,
not a finding of error in a review. Human source verification remains necessary.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadr

from src.ma_types import MA, Study
from src.source_checks import overall_rows

BINARY = ["Experimental.cases", "Experimental.N", "Control.cases", "Control.N"]
CONTINUOUS = [
    "Experimental.mean",
    "Experimental.SD",
    "Experimental.N",
    "Control.mean",
    "Control.SD",
    "Control.N",
]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def effects(df: pd.DataFrame, kind: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return yi, vi and valid-input mask. Zero-cell correction adds .5 to all cells.

    Both-zero/both-all-event studies are excluded as uninformative for an OR.
    Invalid count/SD/SE values are never rescued by squaring or correction.
    """
    with np.errstate(all="ignore"):
        if kind == "binary":
            a, ne, c, nc = df[BINARY].to_numpy(float).T
            b, d = ne - a, nc - c
            valid = np.isfinite(np.c_[a, ne, c, nc]).all(axis=1)
            valid &= (ne > 0) & (nc > 0) & (a >= 0) & (c >= 0) & (b >= 0) & (d >= 0)
            valid &= (np.c_[a, ne, c, nc] == np.floor(np.c_[a, ne, c, nc])).all(axis=1)
            valid &= ~(((a == 0) & (c == 0)) | ((b == 0) & (d == 0)))
            cc = ((a == 0) | (b == 0) | (c == 0) | (d == 0)) * 0.5
            yi = np.log((a + cc) * (d + cc) / ((b + cc) * (c + cc)))
            vi = 1 / (a + cc) + 1 / (b + cc) + 1 / (c + cc) + 1 / (d + cc)
        elif kind == "continuous":
            me, se, ne, mc, sc, nc = df[CONTINUOUS].to_numpy(float).T
            valid = np.isfinite(df[CONTINUOUS].to_numpy(float)).all(axis=1)
            valid &= (ne > 1) & (nc > 1) & (se >= 0) & (sc >= 0)
            yi = me - mc
            vi = se**2 / ne + sc**2 / nc
        else:
            yi, se = df[["GIV.Mean", "GIV.SE"]].to_numpy(float).T
            vi = se**2
            valid = np.isfinite(yi) & np.isfinite(se) & (se > 0)
    valid &= np.isfinite(yi) & np.isfinite(vi) & (vi > 0)
    return yi, vi, valid


def audit_corpus(
    data_dir: Path, *, max_reviews: int | None = None
) -> tuple[list[MA], pd.DataFrame, pd.DataFrame, list[dict]]:
    files = sorted(data_dir.glob("*.rda"))
    if not files:
        raise ValueError(f"No .rda files: {data_dir}")
    if max_reviews is not None:
        if max_reviews < 1:
            raise ValueError("max_reviews must be positive")
        files = files[:max_reviews]
    mas = []
    audit = []
    rows = []
    manifest = []
    seen = set()
    for path in files:
        item = {"file": path.name, "sha256": digest(path), "status": "loaded"}
        manifest.append(item)
        try:
            objects = pyreadr.read_r(str(path))
            if len(objects) != 1:
                raise ValueError("expected one R object per file")
            df = next(iter(objects.values()))
            if not isinstance(df, pd.DataFrame) or df.empty or "Analysis.number" not in df:
                raise ValueError("empty input or absent Analysis.number")
            if df["Analysis.number"].isna().any() or (df["Analysis.number"] % 1 != 0).any():
                raise ValueError("missing Analysis.number")
        except Exception as exc:  # noqa: BLE001 — file failure is recorded, never hidden
            item.update(status="file_failure", detail=f"{type(exc).__name__}: {exc}")
            continue
        if "Analysis.group" not in df or df["Analysis.group"].isna().any():
            item.update(status="file_failure", detail="missing comparison group identifier")
            continue
        for (group, number), g in df.groupby(["Analysis.group", "Analysis.number"], sort=True):
            mid = f"{path.stem}__G{int(group)}__A{int(number)}"
            if mid in seen:
                raise ValueError(f"duplicate analysis identifier: {mid}")
            seen.add(mid)
            name = str(g["Analysis.name"].iloc[0]) if "Analysis.name" in g else ""
            doi = str(g["review_doi"].iloc[0]) if "review_doi" in g else ""
            # Exporters may fill unused fields with zero. Require a positive
            # SD or positive event count as evidence, not merely nonmissing data.
            binary_signal = (
                set(BINARY) <= set(g)
                and (
                    g[["Experimental.cases", "Control.cases"]].apply(pd.to_numeric, errors="coerce")
                    > 0
                )
                .any()
                .any()
            )
            continuous_signal = (
                set(CONTINUOUS) <= set(g)
                and (g[["Experimental.SD", "Control.SD"]].apply(pd.to_numeric, errors="coerce") > 0)
                .any()
                .any()
            )
            if binary_signal and continuous_signal:
                kind = "ambiguous"
            elif binary_signal:
                kind = "binary"
            elif continuous_signal:
                kind = "continuous"
            elif (
                {"GIV.Mean", "GIV.SE"} <= set(g)
                and (g["GIV.Mean"].apply(pd.to_numeric, errors="coerce") != 0).fillna(False).any()
                and g["GIV.Mean"].notna().any()
            ):
                kind = "giv"
            elif set(BINARY) <= set(g) and g["Experimental.cases"].notna().any():
                kind = "binary"  # all-zero events are retained in the audit, not analysed
            else:
                kind = "ambiguous"
            overall_mask = overall_rows(g).to_numpy()
            rec = {
                "ma_id": mid,
                "review_id": path.stem,
                "review_cluster_id": path.stem.split("_")[0],
                "review_doi": doi,
                "analysis_group": int(group),
                "analysis_number": int(number),
                "analysis_name": name,
                "outcome_type": kind,
                "n_rows": len(g),
                "n_valid": 0,
                "n_invalid_or_uninformative": len(g),
                "duplicate_study_labels": 0,
                "missing_study_labels": 0,
                "multiple_analysis_groups": False,
                "non_overall_rows": int((~overall_mask).sum()),
                "unknown_applicability_rows": int(
                    (
                        ~g["Applicability"].isin(
                            ["SUBGROUP_AND_OVERALL", "OVERALL_ONLY", "SUBGROUP_ONLY"]
                        )
                    ).sum()
                )
                if "Applicability" in g
                else 0,
                "screened": False,
                "reason": "",
            }
            if kind == "ambiguous":
                rec["reason"] = "mixed_or_unidentified_input_type"
                audit.append(rec)
                for pos, (_, source) in enumerate(g.iterrows()):
                    rows.append(
                        {
                            "ma_id": mid,
                            "row_position": pos,
                            "study_label": str(source.get("Study", "")),
                            "valid": False,
                            "yi": None,
                            "vi": None,
                        }
                    )
                continue
            yi, vi, valid = effects(g, kind)
            invalid_overall = overall_mask & ~valid
            valid &= overall_mask
            labels = (
                g["Study"].fillna("").astype(str).str.strip()
                if "Study" in g
                else pd.Series([""] * len(g), index=g.index)
            )
            # Screen the complete source analysis, including rows excluded numerically.
            overall_labels = labels.iloc[np.flatnonzero(overall_mask)]
            rec["duplicate_study_labels"] = int(
                overall_labels[overall_labels != ""].duplicated().sum()
            )
            rec["missing_study_labels"] = int((overall_labels == "").sum())
            rec["multiple_analysis_groups"] = bool(
                "Analysis.group" in g and g["Analysis.group"].nunique(dropna=False) > 1
            )
            rec["n_valid"] = int(valid.sum())
            rec["n_invalid_or_uninformative"] = int(invalid_overall.sum())
            reasons = []
            if valid.sum() < 2:
                reasons.append("fewer_than_two_valid_rows")
            if invalid_overall.any():
                reasons.append("invalid_or_uninformative_rows")
            if rec["duplicate_study_labels"]:
                reasons.append("repeated_study_label")
            if rec["missing_study_labels"]:
                reasons.append("missing_study_label")
            if rec["multiple_analysis_groups"]:
                reasons.append("multiple_analysis_groups")
            if rec["unknown_applicability_rows"]:
                reasons.append("unknown_applicability")
            if kind == "giv":
                reasons.append("unverified_giv_scale")
            rec["reason"] = ";".join(reasons)
            rec["screened"] = not reasons
            audit.append(rec)
            for pos, ((_, source), y, v, ok, label) in enumerate(
                zip(g.iterrows(), yi, vi, valid, labels)
            ):
                rows.append(
                    {
                        "ma_id": mid,
                        "row_position": pos,
                        "study_label": label,
                        "valid": bool(ok),
                        "yi": float(y) if np.isfinite(y) else None,
                        "vi": float(v) if np.isfinite(v) else None,
                    }
                )
            if valid.sum() >= 2:
                scale = {"binary": "logOR", "continuous": "MD", "giv": "GIV"}[kind]
                mas.append(
                    MA(
                        mid,
                        path.stem,
                        {"giv": "GIV"}.get(kind, kind),
                        "unknown_outcome",
                        scale,
                        tuple(Study(float(y), float(v)) for y, v in zip(yi[valid], vi[valid])),
                        int(valid.sum()),
                        "unknown",
                    )
                )
    return mas, pd.DataFrame(audit), pd.DataFrame(rows), manifest
