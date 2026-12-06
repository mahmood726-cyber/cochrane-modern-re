"""Prepare publication tables from frozen evidence and an independent numeric replay.

R nonconvergence remains a failure even when the Python optimizer supplies a value.
The manuscript's new continuous summaries use independently recomputed values,
with mandatory reproduction of every stored primary classification pattern.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "validation/2026-12-05-source-checks"
NAMES = {
    "DL": "DL/Wald",
    "REML_only": "REML/Wald",
    "REML_HKSJ": "REML/HKSJ",
    "REML_HKSJ_PI": "REML/modified HKSJ",
    "REML_guidance": "Conditional HKSJ/Wald",
}
METHODS = list(NAMES)


def main():
    rebuilt = ROOT / "outputs/manuscript_source_rebuild"
    destination = ROOT / "paper/tables"
    destination.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((EVIDENCE / "scientific_checks_manifest.json").read_text())
    actual = hashlib.sha256((rebuilt / "native_inputs.json").read_bytes()).hexdigest()
    assert actual == manifest["artifact_sha256"]["native_inputs.json"], (
        "Frozen numeric inputs changed"
    )
    spec = importlib.util.spec_from_file_location(
        "independent_numeric", ROOT / "scripts/independent_numeric_check.py"
    )
    numeric = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(numeric)
    audit = pd.read_csv(rebuilt / "source_analysis_checks.csv")
    primary = audit[audit.primary_eligible].copy()
    failures = pd.read_csv(EVIDENCE / "native_method_failures.csv")
    failed = set(failures.ma_id)
    inputs = json.loads((rebuilt / "native_inputs.json").read_text())
    rows = []
    for index, ma in enumerate(inputs):
        if not primary.ma_id.eq(ma["ma_id"]).any():
            continue
        y = np.array([x["yi"] for x in ma["studies"]])
        v = np.array([x["vi"] for x in ma["studies"]])
        tau_reml = numeric.reml_tau(y, v)
        for method in METHODS:
            if method != "DL" and ma["ma_id"] in failed:
                continue
            tau = numeric.dl_tau(y, v) if method == "DL" else tau_reml
            mu, se, lo, hi = numeric.statistics(y, v, tau, method)
            w = 1 / (v + tau)
            q = float(np.dot(w, (y - mu) ** 2) / (len(y) - 1))
            rows.append(
                {
                    "ma_id": ma["ma_id"],
                    "method": method,
                    "k": len(y),
                    "estimate": mu,
                    "se": se,
                    "ci_lo": lo,
                    "ci_hi": hi,
                    "tau2": tau,
                    "q": q,
                    "significant": bool(lo > 0 or hi < 0),
                }
            )
        if index % 750 == 0:
            print(f"Replayed {index}/{len(inputs)} source-compatible inputs", flush=True)
    results = pd.DataFrame(rows)
    wide = (
        results.pivot(index="ma_id", columns="method", values="significant").dropna().astype(bool)
    )
    wide = wide[METHODS]
    assert len(wide) == 4000 and len(primary) == 4014
    patterns = (
        wide.apply(lambda r: "".join("1" if x else "0" for x in r), axis=1)
        .value_counts()
        .sort_index()
    )
    known = pd.read_csv(
        EVIDENCE / "component_transition_patterns.csv",
        dtype={"pattern_DL_Wald_REML_Wald_HKSJ_mHKSJ_guidance": str},
    )
    expected = dict(zip(known.iloc[:, 0], known.n))
    assert patterns.to_dict() == dict(sorted(expected.items())), (
        "Classification pattern differs from frozen R evidence"
    )
    inventory_columns = [
        "ma_id",
        "review_cluster_id",
        "review_id",
        "analysis_group",
        "analysis_number",
        "analysis_name",
        "review_doi",
        "k",
        "compatible_effect_family",
        "one_per_review",
    ]
    primary[inventory_columns].to_csv(destination / "primary_analysis_inventory.csv", index=False)
    primary.groupby("compatible_effect_family").size().rename("n").to_csv(
        destination / "primary_effect_families.csv"
    )
    primary.groupby("k").size().rename("n").to_csv(destination / "primary_study_counts.csv")
    audit.groupby("reason", dropna=False).size().rename("n").to_csv(
        destination / "source_screening_reason_combinations.csv"
    )
    cohort = primary.groupby("compatible_effect_family").agg(
        n_eligible=("ma_id", "size"),
        k_median=("k", "median"),
        k_min=("k", "min"),
        k_max=("k", "max"),
    )
    cohort.to_csv(destination / "cohort_characteristics.csv")
    results.to_parquet(rebuilt / "python_reconstructed_primary_results.parquet", index=False)
    comparable = results[results.ma_id.isin(wide.index)]
    estimates = comparable.pivot(index="ma_id", columns="method", values="estimate")
    widths = comparable.assign(width=comparable.ci_hi - comparable.ci_lo).pivot(
        index="ma_id", columns="method", values="width"
    )
    continuous = []
    for base, comp in [
        ("DL", "REML_only"),
        ("REML_only", "REML_HKSJ"),
        ("REML_only", "REML_HKSJ_PI"),
        ("REML_HKSJ", "REML_HKSJ_PI"),
        ("DL", "REML_guidance"),
    ]:
        ratio = widths[comp] / widths[base]
        valid = np.isfinite(ratio) & (widths[base] > 0)
        rr = ratio[valid]
        changes = (estimates[comp] - estimates[base]).abs()
        continuous.append(
            {
                "baseline": base,
                "comparator": comp,
                "n_comparable": len(wide),
                "n_width_ratios": int(valid.sum()),
                "width_ratio_p25": rr.quantile(0.25),
                "width_ratio_median": rr.median(),
                "width_ratio_p75": rr.quantile(0.75),
                "width_ratio_p05": rr.quantile(0.05),
                "width_ratio_p95": rr.quantile(0.95),
                "n_narrower": int((widths[comp] < widths[base] - 1e-12).sum()),
                "n_wider": int((widths[comp] > widths[base] + 1e-12).sum()),
                "abs_log_point_change_median": changes.median(),
                "abs_log_point_change_p95": changes.quantile(0.95),
            }
        )
    pd.DataFrame(continuous).to_csv(destination / "continuous_method_comparisons.csv", index=False)
    stratified = []
    for family in ["OR", "RR"]:
        for k_group in ["all", "2", "3+"]:
            ids = primary[
                (primary.compatible_effect_family == family)
                & (
                    (primary.k == 2)
                    if k_group == "2"
                    else (primary.k >= 3)
                    if k_group == "3+"
                    else True
                )
            ].ma_id
            s = wide.loc[wide.index.isin(ids)]
            for comp in METHODS[1:]:
                change = s.DL != s[comp]
                stratified.append(
                    {
                        "effect_family": family,
                        "k_group": k_group,
                        "comparator": comp,
                        "n_comparable": len(s),
                        "n_changes": int(change.sum()),
                        "n_loss": int((s.DL & ~s[comp]).sum()),
                        "n_gain": int((~s.DL & s[comp]).sum()),
                    }
                )
    pd.DataFrame(stratified).to_csv(
        destination / "effect_family_and_k_sensitivity.csv", index=False
    )
    reml = comparable[comparable.method == "REML_only"]
    degenerate_ids = set(reml.loc[reml.q.eq(0), "ma_id"])
    degenerate = comparable[comparable.ma_id.isin(degenerate_ids)].merge(
        primary[["ma_id", "analysis_name", "review_doi", "compatible_effect_family"]], on="ma_id"
    )
    degenerate.to_csv(destination / "degenerate_hksj_intervals.csv", index=False)
    nondegenerate = wide.loc[~wide.index.isin(degenerate_ids)]
    degenerate_sensitivity = []
    for comp in METHODS[1:]:
        changed = nondegenerate.DL != nondegenerate[comp]
        degenerate_sensitivity.append(
            {
                "comparator": comp,
                "n_comparable": len(nondegenerate),
                "n_changes": int(changed.sum()),
                "n_loss": int((nondegenerate.DL & ~nondegenerate[comp]).sum()),
                "n_gain": int((~nondegenerate.DL & nondegenerate[comp]).sum()),
            }
        )
    pd.DataFrame(degenerate_sensitivity).to_csv(
        destination / "nondegenerate_interval_sensitivity.csv", index=False
    )
    facts = {
        "n_primary": 4014,
        "n_comparable": 4000,
        "n_review_ids": int(primary.review_cluster_id.nunique()),
        "k_quantiles": {
            str(k): float(v) for k, v in primary.k.quantile([0, 0.25, 0.5, 0.75, 1]).items()
        },
        "n_k_two": int((primary.k == 2).sum()),
        "n_reml_tau_zero": int((reml.tau2 == 0).sum()),
        "n_reml_q_lt_one": int((reml.q < 1).sum()),
        "n_reml_q_zero": int((reml.q == 0).sum()),
        "independent_classification_patterns_reproduced": True,
        "frozen_numeric_input_sha256": actual,
        "continuous_summary_implementation": "Independent Python replay; prior R failures retained; all frozen primary classification patterns reproduced",
    }
    (destination / "manuscript_facts.json").write_text(json.dumps(facts, indent=2) + "\n")
    print(json.dumps(facts, indent=2))


if __name__ == "__main__":
    main()
