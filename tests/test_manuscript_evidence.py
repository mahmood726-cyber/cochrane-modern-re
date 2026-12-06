"""Cross-artifact scientific consistency checks for the publication package."""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "paper/tables"
E = ROOT / "validation/2026-12-05-source-checks"
METHODS = ["DL", "REML_only", "REML_HKSJ", "REML_HKSJ_PI", "REML_guidance"]


def test_primary_inventory_matches_source_flow_and_characteristics():
    inventory = pd.read_csv(T / "primary_analysis_inventory.csv")
    flow = pd.read_csv(E / "cohort_flow.csv").set_index("step").n
    facts = json.loads((T / "manuscript_facts.json").read_text())
    assert len(inventory) == flow.primary_eligible == facts["n_primary"]
    assert inventory.ma_id.is_unique
    assert inventory.review_cluster_id.nunique() == flow.primary_review_identifiers
    assert inventory.one_per_review.sum() == inventory.review_cluster_id.nunique()
    assert inventory.k.ge(2).all()
    families = (
        pd.read_csv(T / "primary_effect_families.csv").set_index("compatible_effect_family").n
    )
    assert inventory.groupby("compatible_effect_family").size().to_dict() == families.to_dict()


def test_all_primary_patterns_reconcile_with_directed_transitions():
    patterns = pd.read_csv(
        E / "component_transition_patterns.csv",
        dtype={"pattern_DL_Wald_REML_Wald_HKSJ_mHKSJ_guidance": str},
    )
    summary = pd.read_csv(E / "sensitivity_summary.csv")
    primary = summary[summary.cohort.eq("primary_no_design_footnote")].set_index("comparator")
    for j, method in enumerate(METHODS[1:], 1):
        loss = gain = 0
        for _, r in patterns.iterrows():
            pattern = str(r.iloc[0])
            n = int(r.n)
            loss += n * (pattern[0] == "1" and pattern[j] == "0")
            gain += n * (pattern[0] == "0" and pattern[j] == "1")
        row = primary.loc[method]
        assert patterns.n.sum() == row.n_comparable
        assert loss == row.n_sig_to_nonsig
        assert gain == row.n_nonsig_to_sig
        assert loss + gain == row.n_sig_flips


def test_degenerate_interval_sensitivity_accounts_for_exact_removed_cases():
    deg = pd.read_csv(T / "degenerate_hksj_intervals.csv")
    p = deg.pivot(index="ma_id", columns="method", values="significant")
    raw = deg[deg.method.eq("REML_HKSJ")]
    assert raw.ci_lo.eq(raw.ci_hi).all()
    assert raw.ma_id.nunique() == 3
    summary = pd.read_csv(E / "sensitivity_summary.csv")
    primary = summary[summary.cohort.eq("primary_no_design_footnote")].set_index("comparator")
    sensitivity = pd.read_csv(T / "nondegenerate_interval_sensitivity.csv").set_index("comparator")
    for method in METHODS[1:]:
        loss = int((p.DL & ~p[method]).sum())
        gain = int((~p.DL & p[method]).sum())
        assert primary.loc[method, "n_sig_to_nonsig"] - loss == sensitivity.loc[method, "n_loss"]
        assert primary.loc[method, "n_nonsig_to_sig"] - gain == sensitivity.loc[method, "n_gain"]
        assert (
            primary.loc[method, "n_comparable"] - len(p) == sensitivity.loc[method, "n_comparable"]
        )


def test_interval_width_denominators_and_modification_direction():
    widths = pd.read_csv(T / "continuous_method_comparisons.csv")
    floor = widths[(widths.baseline == "REML_only") & (widths.comparator == "REML_HKSJ_PI")].iloc[0]
    raw_denominator = widths[
        (widths.baseline == "REML_HKSJ") & (widths.comparator == "REML_HKSJ_PI")
    ].iloc[0]
    assert floor.n_narrower == 0 and floor.n_wider == floor.n_comparable
    assert floor.width_ratio_p05 > 1
    deg = pd.read_csv(T / "degenerate_hksj_intervals.csv").ma_id.nunique()
    assert raw_denominator.n_width_ratios == raw_denominator.n_comparable - deg
