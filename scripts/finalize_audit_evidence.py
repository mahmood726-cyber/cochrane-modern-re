"""Freeze evidence only if current source construction exactly matches fitted inputs.

Allows stronger audit metadata screens to be applied without refitting unchanged
numeric inputs. Any change to an identifier, input effect or variance is fatal.
"""

import argparse
import importlib.util
import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from src.corpus_audit import audit_corpus, digest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    d = args.output_dir
    expected = json.loads((d / "analysis_inputs.json").read_text())
    mas, audit, rows, files = audit_corpus(args.data_dir)
    if [asdict(m) | {"studies": [asdict(s) for s in m.studies]} for m in mas] != expected:
        raise RuntimeError("Current source/effect inputs differ from fitted inputs: refit required")
    spec = importlib.util.spec_from_file_location(
        "audited_analysis", "analysis/05_audited_reanalysis.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    results = pd.read_parquet(d / "method_results.parquet")
    keys = {(m.ma_id, method) for m in mas for method in module.METHODS}
    actual = set(zip(results.ma_id, results.method))
    if actual != keys or len(results) != len(keys):
        raise RuntimeError("Missing or duplicated fitted results")
    audit.to_csv(d / "analysis_audit.csv", index=False)
    rows.to_parquet(d / "study_inputs.parquet", index=False)
    (d / "corpus_manifest.json").write_text(json.dumps(files, indent=2) + "\n")
    module.summaries(results, audit).to_csv(d / "summary.csv", index=False)
    sample = (
        audit[audit.screened]
        .groupby("outcome_type", group_keys=False)
        .sample(frac=1, random_state=20261205)
    )
    sample = sample.groupby("outcome_type", group_keys=False).head(15).copy()
    sample["source_checked_by"] = ""
    sample["source_check_date"] = ""
    sample["source_check_notes"] = ""
    sample.to_csv(d / "human_source_check_queue.csv", index=False)
    manifest = json.loads((d / "run_manifest.json").read_text())
    manifest.update(
        fit_inputs_unchanged_verified=True,
        metadata_screen_finalized=True,
        cluster_unit="stable Cochrane CD identifier; review versions share a cluster",
    )
    code = (
        sorted(Path("src").rglob("*.py"))
        + sorted(Path("src/r_scripts").glob("*.R"))
        + sorted(Path("scripts").glob("*.py"))
        + [Path("analysis/05_audited_reanalysis.py")]
    )
    manifest["code_sha256"] = {str(p): digest(p) for p in code}
    manifest["artifact_sha256"] = {
        p.name: digest(p) for p in d.iterdir() if p.is_file() and p.name != "run_manifest.json"
    }
    (d / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(
        f"Frozen {len(files)} files; {len(audit)} analysis keys; {len(mas)} fitted inputs; {int(audit.screened.sum())} screened."
    )


if __name__ == "__main__":
    main()
