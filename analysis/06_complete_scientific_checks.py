"""Export-concordance, design, version and dependence checks for article 1.

Eligibility rules are computational checks on supplied Cochrane-derived records.
A numeric match does not recover absent settings or independently re-download a
source file. The author's direct-download provenance statement is recorded as such.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from dataclasses import asdict
from pathlib import Path

import click
import numpy as np
import pandas as pd
import pyreadr

from src.corpus_audit import digest
from src.ma_types import MA, Study
from src.methods import run_all_frequentist
from src.source_checks import (
    DESIGN_PATTERN,
    highest_available_versions,
    normalize_columns,
    numeric_candidates,
    overall_rows,
    reported_concordance,
)

METHODS = ("DL", "REML_only", "REML_HKSJ", "REML_HKSJ_PI", "REML_guidance")


def stable_choice(identifier):
    return hashlib.sha256(identifier.encode()).hexdigest()


def label_components(audit, labels):
    parents = {x: x for x in audit.review_cluster_id.unique()}

    def find(x):
        while x != parents[x]:
            parents[x] = parents[parents[x]]
            x = parents[x]
        return x

    edges = []
    for label, rows in labels.groupby("study_key"):
        reviews = sorted(set(rows.review_cluster_id))
        if len(reviews) > 1:
            for r in reviews[1:]:
                parents[find(r)] = find(reviews[0])
            edges.append(
                {"study_key": label, "n_reviews": len(reviews), "review_ids": ";".join(reviews)}
            )
    mapping = {x: find(x) for x in parents}
    return mapping, pd.DataFrame(edges, columns=["study_key", "n_reviews", "review_ids"])


def build(data_dir, out_dir, settings_dir):
    paths = sorted(data_dir.glob("*.rda"))
    latest, versions = highest_available_versions(paths)
    audit = []
    native = []
    rowchecks = []
    labelrows = []
    files = []
    precision_rows = []
    for p in paths:
        files.append({"file": p.name, "sha256": digest(p)})
        df = next(iter(pyreadr.read_r(str(p)).values()))
        for column in ["Mean", "CI.start", "CI.end"]:
            values = pd.to_numeric(df[column], errors="coerce").to_numpy(float)
            values = values[np.isfinite(values)]
            precision_rows.append(
                {
                    "file": p.name,
                    "column": column,
                    "n_finite": len(values),
                    "n_six_decimal_grid": int((abs(values - np.round(values, 6)) <= 1e-12).sum()),
                }
            )
        checks = reported_concordance(df)
        for (group, number), g in df.groupby(["Analysis.group", "Analysis.number"]):
            mid = f"{p.stem}__G{int(group)}__A{int(number)}"
            cd = p.stem.split("_")[0]
            chosen = overall_rows(g)
            used = g.loc[chosen]
            cx = checks.loc[used.index]
            names = (
                used.Study.fillna("").astype(str).str.strip()
                if "Study" in used
                else pd.Series("", index=used.index)
            )
            notes = " ".join(used.Footnotes.fillna("").astype(str)) if "Footnotes" in used else ""
            families = [m for m in ["OR", "RR"] if len(used) >= 2 and cx[f"match_{m}"].all()]
            reasons = []
            if len(used) < 2:
                reasons.append("fewer_than_two_overall_rows")
            if (
                "Applicability" in g
                and (
                    ~g["Applicability"].isin(
                        ["SUBGROUP_AND_OVERALL", "SUBGROUP_ONLY", "OVERALL_ONLY"]
                    )
                ).any()
            ):
                reasons.append("unknown_applicability")
            if names.eq("").any():
                reasons.append("missing_study_label")
            if names.duplicated().any():
                reasons.append("repeated_study_label")
            if len(families) != 1:
                reasons.append("no_unique_complete_OR_RR_concordance")
            rec = {
                "ma_id": mid,
                "review_id": p.stem,
                "review_cluster_id": cd,
                "analysis_group": int(group),
                "analysis_number": int(number),
                "analysis_name": str(g["Analysis.name"].iloc[0]),
                "outcome_type": "binary"
                if len(families) == 1
                else "unclassified_for_this_binary_check",
                "review_doi": str(g["review_doi"].iloc[0]) if "review_doi" in g else "",
                "n_source_rows": len(g),
                "k": len(used),
                "n_subgroup_only_or_unknown": int((~chosen).sum()),
                "duplicate_overall_labels": int(names.duplicated().sum()),
                "design_footnote_flag": bool(DESIGN_PATTERN.search(notes)),
                "highest_available_version": p.stem in latest,
                "compatible_effect_family": families[0]
                if len(families) == 1
                else ";".join(families),
                "export_concordant": not reasons,
                "reason": ";".join(reasons),
            }
            for family in ["OR", "RR", "RD", "MD", "Peto_OR", "GIV_log", "GIV_linear"]:
                rec["n_match_" + family] = int(cx["match_" + family].sum())
            audit.append(rec)
            for pos, (idx, row) in enumerate(g.iterrows()):
                rc = checks.loc[idx]
                rowchecks.append(
                    {
                        "ma_id": mid,
                        "row_position": pos,
                        "study_label": str(row.get("Study", "")),
                        "used_in_overall": bool(chosen.loc[idx]),
                        "matching_candidates": rc.matching_candidates,
                        "reported_interval_usable": bool(rc.reported_interval_usable),
                    }
                )
            if reasons:
                continue
            family = families[0]
            # Recompute the unrounded study effects/variances only after their
            # point and interval agree with the exported rounding intervals.
            y, v = numeric_candidates(used)[family]
            native.append(
                MA(
                    mid,
                    p.stem,
                    "binary",
                    "unknown_outcome",
                    "logOR" if family == "OR" else "logRR",
                    tuple(Study(float(yi), float(vi)) for yi, vi in zip(y, v)),
                    len(y),
                    "unknown",
                )
            )
            for name in names:
                key = re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()
                if re.search(r"\b(?:19|20)\d{2}[a-z]?\b|\bnct\s*\d{8}\b", key):
                    labelrows.append({"ma_id": mid, "review_cluster_id": cd, "study_key": key})
    a = pd.DataFrame(audit)
    labels = pd.DataFrame(labelrows, columns=["ma_id", "review_cluster_id", "study_key"])
    retained = a[a.export_concordant & a.highest_available_version]
    mapping, edges = label_components(retained, labels[labels.ma_id.isin(retained.ma_id)])
    a["label_component_id"] = (
        a.review_cluster_id.map(mapping)
        .astype("string")
        .fillna(a.review_cluster_id.astype("string"))
    )
    a["primary_eligible"] = (
        a.export_concordant & a.highest_available_version & ~a.design_footnote_flag
    )
    a["selection_hash"] = a.ma_id.map(stable_choice)
    one = set(
        a[a.primary_eligible]
        .sort_values("selection_hash")
        .groupby("review_cluster_id")
        .head(1)
        .ma_id
    )
    a["one_per_review"] = a.ma_id.isin(one)
    inventory = []
    for path in (
        sorted(settings_dir.rglob("*overall-estimates-and-settings*.csv")) if settings_dir else []
    ):
        f = normalize_columns(pd.read_csv(path))
        required = {
            "Analysis.group",
            "Analysis.number",
            "Effect.measure",
            "Unit.of.effect.measure",
            "Log.scale.data",
            "Analysis.model",
        }
        inventory.append(
            {
                "file": str(path),
                "sha256": digest(path),
                "n_rows": len(f),
                "missing_required_columns": sorted(required - set(f)),
            }
        )
    a.to_csv(out_dir / "source_analysis_checks.csv", index=False)
    pd.DataFrame(rowchecks).to_parquet(out_dir / "row_concordance_checks.parquet", index=False)
    versions.to_csv(out_dir / "review_version_checks.csv", index=False)
    pd.DataFrame(precision_rows).to_csv(out_dir / "export_precision_audit.csv", index=False)
    edges.to_csv(out_dir / "cross_review_label_links.csv", index=False)
    (out_dir / "source_files_manifest.json").write_text(json.dumps(files, indent=2) + "\n")
    (out_dir / "settings_inventory.json").write_text(
        json.dumps(
            {
                "files": inventory,
                "status": "files_located_require_semantic_join"
                if inventory
                else "original_settings_files_not_located",
                "provenance": "Direct Cochrane download confirmed by author; original ZIP/CSV byte match not yet independently verified",
            },
            indent=2,
        )
        + "\n"
    )
    (out_dir / "native_inputs.json").write_text(
        json.dumps([asdict(m) for m in native], allow_nan=False) + "\n"
    )
    return native, a


def summarize(results, audit):
    spec = importlib.util.spec_from_file_location("audited05", "analysis/05_audited_reanalysis.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rows = []
    cohorts = {
        "export_concordant_all_versions": audit.export_concordant,
        "highest_version_export_concordant": audit.export_concordant
        & audit.highest_available_version,
        "primary_no_design_footnote": audit.primary_eligible,
        "primary_k_ge_3": audit.primary_eligible & (audit.k >= 3),
        "primary_one_per_review": audit.one_per_review,
    }
    for name, mask in cohorts.items():
        md = audit.loc[mask].copy()
        ids = set(md.ma_id)
        rr = results[results.ma_id.isin(ids)]
        if rr.empty:
            continue
        # Reuse the validated transition/interval summarizer; this cohort is binary.
        md["screened"] = True
        s = mod.summaries(rr, md)
        s = s[s.cohort == "screened_binary_OR"].copy()
        s["cohort"] = name
        rows.append(s)
        if name == "primary_no_design_footnote":
            linked = md.copy()
            linked["review_cluster_id"] = linked.label_component_id
            sl = mod.summaries(rr, linked)
            sl = sl[sl.cohort == "screened_binary_OR"].copy()
            sl["cohort"] = "primary_label_linked_cluster_sensitivity"
            rows.append(sl)
    output = pd.concat(rows, ignore_index=True).rename(
        columns={"n_reviews_comparable": "n_resampling_clusters"}
    )
    output["minimum_change_fraction_all_eligible"] = output.n_sig_flips / output.n_total
    output["maximum_change_fraction_all_eligible"] = (
        output.n_sig_flips + output.n_not_comparable
    ) / output.n_total
    output["cluster_unit"] = output.cohort.map(
        lambda c: (
            "matching-study-label-linked review component (sensitivity)"
            if "label_linked" in c
            else "Cochrane CD identifier"
        )
    )
    return output


@click.command()
@click.option("--data-dir", type=click.Path(exists=True, path_type=Path), required=True)
@click.option(
    "--out-dir",
    type=click.Path(path_type=Path),
    default=Path("outputs/scientific_checks_2026-12-05"),
)
@click.option("--settings-dir", type=click.Path(exists=True, path_type=Path), default=None)
@click.option("--audit-only", is_flag=True)
def main(data_dir, out_dir, settings_dir, audit_only):
    out_dir.mkdir(parents=True, exist_ok=True)
    mas, a = build(data_dir, out_dir, settings_dir)
    print(
        f"{len(a)} source keys; {len(mas)} complete OR/RR-concordant; {int(a.primary_eligible.sum())} primary-eligible",
        flush=True,
    )
    if audit_only:
        return
    rows = []
    for scale in sorted({m.effect_scale for m in mas}):
        subset = [m for m in mas if m.effect_scale == scale]
        for start in range(0, len(subset), 250):
            rows.extend(
                asdict(r)
                for r in run_all_frequentist(effect_scale=scale, mas=subset[start : start + 250])
            )
            print(f"{scale}: {min(start + 250, len(subset))}/{len(subset)}", flush=True)
    results = pd.DataFrame(rows)
    results.to_parquet(out_dir / "native_method_results.parquet", index=False)
    summarize(results, a).to_csv(out_dir / "sensitivity_summary.csv", index=False)
    results[~results.converged].to_csv(out_dir / "native_method_failures.csv", index=False)
    manifest = {
        "study_status": "prepublication; exploratory amendments after original results",
        "input_source": "author-confirmed direct Cochrane downloads, converted to RDA",
        "eligibility": "Complete 95% exported point/CI concordance with exactly one OR/RR formula on overall rows; unique study labels; highest available pub suffix; primary excludes design-footnote flags",
        "concordance_tolerance": "half-unit of six-decimal export precision on displayed scale; full-precision values use 1e-10*(1+abs(expected))",
        "source_estimates": "unrounded OR/RR study effects and sampling variances computed from the exported arm data, after displayed point/95% CI rounding-interval concordance",
        "metadata_status": "Numerical compatibility does not recover original effect-measure settings",
        "source_byte_identity": "not established without original CSV/ZIP files",
        "label_linkage": "sensitivity only: matching names/year are not verified trial identities",
        "bootstrap_seed": 20261205,
        "bootstrap_repeats": 10000,
        "code_sha256": {
            str(p): digest(p)
            for p in [
                Path(__file__),
                Path("src/source_checks.py"),
                Path("src/methods.py"),
                Path("src/r_scripts/run_metafor.R"),
            ]
        },
        "artifact_sha256": {p.name: digest(p) for p in out_dir.iterdir() if p.is_file()},
    }
    (out_dir / "scientific_checks_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("Scientific computational checks and sensitivity analyses complete.", flush=True)


if __name__ == "__main__":
    main()
