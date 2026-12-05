"""Refit frozen, audited source-compatible inputs and run a full independent check.

The selected analyses and numeric inputs cannot change during an optimizer repair.
This script verifies the saved input hash before fitting and records the current
code and output hashes. No source settings or human peer review are imputed.
"""

import argparse
import importlib.util
import json
import platform
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from src.corpus_audit import digest
from src.ma_types import MA, Study
from src.methods import _find_rscript, run_all_frequentist


def component_tables(results, audit, directory):
    ids = set(audit.loc[audit.primary_eligible, "ma_id"])
    wide = results[results.ma_id.isin(ids)].pivot(
        index="ma_id", columns="method", values=["ci_lo", "ci_hi", "converged"]
    )
    wide = wide[wide["converged"].all(axis=1)]
    sig = (wide["ci_lo"] > 0) | (wide["ci_hi"] < 0)
    records = []
    for base, comp in [
        ("DL", "REML_only"),
        ("REML_only", "REML_HKSJ"),
        ("REML_only", "REML_HKSJ_PI"),
        ("REML_HKSJ", "REML_HKSJ_PI"),
        ("REML_only", "REML_guidance"),
    ]:
        records.append(
            {
                "baseline": base,
                "comparator": comp,
                "n_comparable": len(sig),
                "n_baseline_significant": int(sig[base].sum()),
                "n_baseline_nonsignificant": int((~sig[base]).sum()),
                "n_sig_to_nonsig": int((sig[base] & ~sig[comp]).sum()),
                "n_nonsig_to_sig": int((~sig[base] & sig[comp]).sum()),
                "n_changes": int((sig[base] != sig[comp]).sum()),
            }
        )
    pd.DataFrame(records).to_csv(directory / "component_comparisons.csv", index=False)
    order = ["DL", "REML_only", "REML_HKSJ", "REML_HKSJ_PI", "REML_guidance"]
    pattern = sig.apply(
        lambda row: "".join("1" if row[k] else "0" for k in order), axis=1
    ).value_counts()
    pattern.rename_axis("pattern_DL_Wald_REML_Wald_HKSJ_mHKSJ_guidance").rename("n").to_csv(
        directory / "component_transition_patterns.csv"
    )
    directed = []
    for cohort, mask in [
        ("primary", audit.primary_eligible),
        ("k_ge_3", audit.primary_eligible & (audit.k >= 3)),
    ]:
        chosen = set(audit.loc[mask, "ma_id"])
        w = results[results.ma_id.isin(chosen)].pivot(
            index="ma_id", columns="method", values=["ci_lo", "ci_hi", "converged"]
        )
        w = w[w.converged.all(axis=1)]
        flags = (w.ci_lo > 0) | (w.ci_hi < 0)
        baseline = flags.DL
        for method in ["REML_only", "REML_HKSJ", "REML_HKSJ_PI", "REML_guidance"]:
            comparator = flags[method]
            lost = int((baseline & ~comparator).sum())
            gained = int((~baseline & comparator).sum())
            directed.append(
                {
                    "cohort": cohort,
                    "method": method,
                    "n_comparable": len(flags),
                    "n_DL_significant": int(baseline.sum()),
                    "n_DL_nonsignificant": int((~baseline).sum()),
                    "n_lost": lost,
                    "n_gained": gained,
                    "loss_fraction_among_DL_significant": lost / baseline.sum()
                    if baseline.sum()
                    else None,
                    "gain_fraction_among_DL_nonsignificant": gained / (~baseline).sum()
                    if (~baseline).sum()
                    else None,
                }
            )
    pd.DataFrame(directed).to_csv(directory / "directed_transition_denominators.csv", index=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--verify-only", action="store_true", help="Validate existing fits without refitting"
    )
    args = parser.parse_args()
    d = args.directory
    manifest = json.loads((d / "scientific_checks_manifest.json").read_text())
    expected = manifest["artifact_sha256"]["native_inputs.json"]
    if digest(d / "native_inputs.json") != expected:
        raise RuntimeError("Audited numeric inputs changed; full construction audit required")
    payload = json.loads((d / "native_inputs.json").read_text())
    mas = [MA(**(m | {"studies": tuple(Study(**s) for s in m["studies"])})) for m in payload]
    audit = pd.read_csv(d / "source_analysis_checks.csv")
    spec = importlib.util.spec_from_file_location(
        "source06", "analysis/06_complete_scientific_checks.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if args.verify_only:
        results = pd.read_parquet(d / "native_method_results.parquet")
    else:
        records = []
        for scale in sorted({m.effect_scale for m in mas}):
            subset = [m for m in mas if m.effect_scale == scale]
            for start in range(0, len(subset), 250):
                records.extend(
                    asdict(r)
                    for r in run_all_frequentist(
                        effect_scale=scale, mas=subset[start : start + 250]
                    )
                )
                print(f"{scale}: {min(start + 250, len(subset))}/{len(subset)}", flush=True)
        results = pd.DataFrame(records)

    expected_keys = {(m.ma_id, k) for m in mas for k in mod.METHODS}
    if (
        len(results) != len(expected_keys)
        or set(zip(results.ma_id, results.method)) != expected_keys
    ):
        raise RuntimeError("Incomplete or duplicated method results")
    results.to_parquet(d / "native_method_results.parquet", index=False)
    mod.summarize(results, audit).to_csv(d / "sensitivity_summary.csv", index=False)
    results[~results.converged].to_csv(d / "native_method_failures.csv", index=False)
    component_tables(results, audit, d)
    v = d / "independent_validation"
    v.mkdir(exist_ok=True)
    (v / "analysis_inputs.json").write_text(json.dumps(payload) + "\n")
    va = audit.copy()
    va["screened"] = va.export_concordant
    va["n_valid"] = va.k
    va.loc[va.export_concordant, "outcome_type"] = "binary"
    va.to_csv(v / "analysis_audit.csv", index=False)
    results.to_parquet(v / "method_results.parquet", index=False)
    # All available compatible analyses, not a sample, undergo the second optimizer.
    check = subprocess.run(
        [sys.executable, "scripts/independent_numeric_check.py", str(v), "--sample-size", "all"],
        text=True,
        capture_output=True,
        check=False,
    )
    (d / "independent_numeric_check.json").write_text(
        (v / "independent_numeric_check.json").read_text()
    )
    session = subprocess.run(
        [_find_rscript(), "--vanilla", "-e", "sessionInfo()"],
        capture_output=True,
        text=True,
        check=True,
    )
    (d / "R_session_info.txt").write_text(session.stdout + session.stderr)
    manifest.update(
        numeric_input_hash_unchanged=True,
        python=platform.python_version(),
        optimizer="metafor REML with zero-boundary likelihood check and a profile-grid-guided multistart when needed",
        independent_check="all compatible analyses; numerical implementation only",
        original_source_settings="not located; no original settings or source-file byte identity claimed",
    )
    files = [
        Path("analysis/06_complete_scientific_checks.py"),
        Path(__file__),
        Path("src/source_checks.py"),
        Path("src/corpus_audit.py"),
        Path("src/methods.py"),
        Path("src/r_scripts/run_metafor.R"),
        Path("scripts/independent_numeric_check.py"),
    ]
    manifest["code_sha256"] = {str(p): digest(p) for p in files}
    manifest["artifact_sha256"] = {
        p.name: digest(p)
        for p in d.iterdir()
        if p.is_file() and p.name != "scientific_checks_manifest.json"
    }
    (d / "scientific_checks_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(check.stdout, flush=True)
    if check.returncode:
        print(check.stderr, file=sys.stderr)
        raise SystemExit(check.returncode)
    print("Frozen-cohort replay and full independent numerical check passed.", flush=True)


if __name__ == "__main__":
    main()
