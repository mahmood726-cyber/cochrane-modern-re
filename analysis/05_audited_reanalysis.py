"""Prepublication diagnostic reanalysis. Produces evidence and an audit trail, not a manuscript.

Run: python analysis/05_audited_reanalysis.py --data-dir /path/to/Pairwise70/data
"""

from __future__ import annotations

import json
import logging
import platform
import subprocess
from dataclasses import asdict
from pathlib import Path

import click
import numpy as np
import pandas as pd

from src.corpus_audit import audit_corpus, digest
from src.methods import _find_rscript, run_batch

METHODS = ("DL", "REML_only", "REML_HKSJ", "REML_HKSJ_PI", "REML_guidance")


def cluster_interval(frame: pd.DataFrame, seed: int = 20261205, repeats: int = 10000):
    """Percentile review-cluster bootstrap of ratio sum(flips)/sum(comparable).

    Treats reviews as exchangeable clusters; cross-review shared trials are not resolved.
    This describes this convenience corpus; it is not a population-prevalence interval.
    """
    if frame.empty:
        return None, None
    grouped = frame.groupby("review_id")["sig_flip"].agg(["sum", "count"])
    rng = np.random.default_rng(seed)
    values = []
    n = len(grouped)
    counts = grouped["count"].to_numpy()
    flips = grouped["sum"].to_numpy()
    for _ in range(repeats):
        ix = rng.integers(0, n, size=n)
        values.append(float(flips[ix].sum() / counts[ix].sum()))
    return list(map(float, np.quantile(values, [0.025, 0.975])))


def summaries(results: pd.DataFrame, audit: pd.DataFrame) -> pd.DataFrame:
    if results.duplicated(["ma_id", "method"]).any():
        raise ValueError("duplicate method-result key")
    out = []
    dl = results[results.method == "DL"].set_index("ma_id")
    cohorts = {
        "all_computable_common_measures": audit.ma_id,
        "screened_binary_OR": audit.loc[audit.screened & (audit.outcome_type == "binary"), "ma_id"],
        "screened_continuous_MD_exploratory": audit.loc[
            audit.screened & (audit.outcome_type == "continuous"), "ma_id"
        ],
    }
    metadata = audit.set_index("ma_id")
    for cohort, ids in cohorts.items():
        ids = [x for x in ids if x in dl.index]
        for method in METHODS[1:]:
            comp = results[results.method == method].set_index("ma_id").reindex(ids)
            base = dl.reindex(ids)
            valid = base.converged & comp.converged
            for field in ["estimate", "ci_lo", "ci_hi"]:
                valid &= np.isfinite(base[field]) & np.isfinite(comp[field])
            valid &= (base.ci_lo <= base.ci_hi) & (comp.ci_lo <= comp.ci_hi)
            b, c = base.loc[valid], comp.loc[valid]
            bs = (b.ci_lo > 0) | (b.ci_hi < 0)
            cs = (c.ci_lo > 0) | (c.ci_hi < 0)
            flips = bs != cs
            sf = pd.DataFrame(
                {"review_id": metadata.loc[b.index, "review_cluster_id"], "sig_flip": flips}
            )
            lo, hi = cluster_interval(sf)
            direction = (b.estimate * c.estimate) < 0
            out.append(
                {
                    "cohort": cohort,
                    "comparator": method,
                    "n_total": len(ids),
                    "n_comparable": len(b),
                    "n_not_comparable": len(ids) - len(b),
                    "n_sig_to_nonsig": int((bs & ~cs).sum()),
                    "n_nonsig_to_sig": int((~bs & cs).sum()),
                    "n_sig_flips": int(flips.sum()),
                    "sig_flip_rate": float(flips.mean()) if len(b) else None,
                    "review_cluster_ci_lo": lo,
                    "review_cluster_ci_hi": hi,
                    "n_reviews_comparable": sf.review_id.nunique(),
                    "review_weighted_rate": float(sf.groupby("review_id").sig_flip.mean().mean())
                    if len(b)
                    else None,
                    "n_direction_flips": int(direction.sum()),
                    "n_zero_direction": int(((b.estimate == 0) | (c.estimate == 0)).sum()),
                    "n_comparator_ci_excludes_null": int(cs.sum()),
                    "n_pi_computable": int(c.pi_lo.notna().sum()),
                    "n_ci_significant_pi_contains_null": int(
                        (cs & (c.pi_lo <= 0) & (c.pi_hi >= 0)).sum()
                    ),
                }
            )
    return pd.DataFrame(out)


@click.command()
@click.option("--data-dir", type=click.Path(exists=True, path_type=Path), required=True)
@click.option(
    "--out-dir", type=click.Path(path_type=Path), default=Path("outputs/audit_2026-12-05")
)
@click.option("--build-only", is_flag=True)
def main(data_dir: Path, out_dir: Path, build_only: bool):
    logging.basicConfig(level=logging.INFO)
    out_dir.mkdir(parents=True, exist_ok=True)
    mas, audit, rows, files = audit_corpus(data_dir)
    audit.to_csv(out_dir / "analysis_audit.csv", index=False)
    rows.to_parquet(out_dir / "study_inputs.parquet", index=False)
    (out_dir / "corpus_manifest.json").write_text(json.dumps(files, indent=2) + "\n")
    (out_dir / "analysis_inputs.json").write_text(
        json.dumps([asdict(m) for m in mas], allow_nan=False) + "\n"
    )
    print(
        f"{len(files)} files; {len(audit)} analyses; {len(mas)} computable; {int(audit.screened.sum())} screened",
        flush=True,
    )
    if build_only:
        return
    allrows = []
    for method in METHODS:
        for scale in sorted({m.effect_scale for m in mas}):
            group = [m for m in mas if m.effect_scale == scale]
            for start in range(0, len(group), 250):
                batch = group[start : start + 250]
                allrows.extend(
                    asdict(r) for r in run_batch(method=method, effect_scale=scale, mas=batch)
                )
                print(f"{method} {scale}: {min(start + 250, len(group))}/{len(group)}", flush=True)
    results = pd.DataFrame(allrows)
    results.to_parquet(out_dir / "method_results.parquet", index=False)
    summaries(results, audit).to_csv(out_dir / "summary.csv", index=False)
    results[~results.converged].to_csv(out_dir / "method_failures.csv", index=False)
    # Transparent, reproducible source-check queue. No author sign-off is inferred.
    sample = (
        audit[audit.screened]
        .groupby("outcome_type", group_keys=False)
        .sample(frac=1, random_state=20261205)
    )
    sample = sample.groupby("outcome_type", group_keys=False).head(15).copy()
    sample["source_checked_by"] = ""
    sample["source_check_date"] = ""
    sample["source_check_notes"] = ""
    sample.to_csv(out_dir / "human_source_check_queue.csv", index=False)
    session = subprocess.run(
        [_find_rscript(), "--vanilla", "-e", "sessionInfo()"],
        capture_output=True,
        text=True,
        check=True,
    )
    (out_dir / "R_session_info.txt").write_text(session.stdout + session.stderr)
    code_files = (
        sorted(Path("src").rglob("*.py"))
        + sorted(Path("src/r_scripts").glob("*.R"))
        + [Path(__file__)]
    )
    provenance = {
        "analysis_status": "diagnostic; not submission-ready",
        "git_base_or_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "working_tree_diff_sha256": __import__("hashlib")
        .sha256(subprocess.check_output(["git", "diff", "--binary"]))
        .hexdigest(),
        "python": platform.python_version(),
        "bootstrap_seed": 20261205,
        "bootstrap_repeats": 10000,
        "code_sha256": {str(p): digest(p) for p in code_files},
        "artifact_sha256": {p.name: digest(p) for p in out_dir.iterdir() if p.is_file()},
        "clinical_MID_analysis": "disabled: no validated thresholds/units",
        "reproducibility_strata": "disabled: external labels not validated",
        "original_published_conclusions": "not reconstructed",
        "cohort_selection": "prepublication exploratory changes after initial results; not prospectively registered",
    }
    (out_dir / "run_manifest.json").write_text(json.dumps(provenance, indent=2) + "\n")
    print("Audit and diagnostic analysis complete.", flush=True)


if __name__ == "__main__":
    main()
