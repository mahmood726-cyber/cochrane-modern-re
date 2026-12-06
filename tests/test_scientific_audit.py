"""Regression tests for errors that can change the scientific results."""

import numpy as np
import pandas as pd
import pytest

from src.aggregator import aggregate_flips
from src.corpus_audit import audit_corpus, effects
from src.flip_classifier import classify_flip
from src.ma_types import MA, MethodResult, Study
from src.methods import run_batch


def test_analysis_numbers_restart_under_comparisons(tmp_path, monkeypatch):
    (tmp_path / "review.rda").write_bytes(b"fixture")
    frame = pd.DataFrame(
        {
            "Analysis.group": [1, 1, 2, 2],
            "Applicability": ["SUBGROUP_AND_OVERALL"] * 4,
            "Analysis.number": [1] * 4,
            "Study": ["a", "b", "c", "d"],
            "Analysis.name": ["mortality"] * 2 + ["stroke"] * 2,
            "Experimental.cases": [1, 2, 8, 9],
            "Experimental.N": [20] * 4,
            "Control.cases": [3, 4, 1, 2],
            "Control.N": [20] * 4,
            # Exported placeholders must not identify continuous or GIV data.
            "Experimental.mean": [0] * 4,
            "Experimental.SD": [0] * 4,
            "Control.mean": [0] * 4,
            "Control.SD": [0] * 4,
            "GIV.Mean": [0] * 4,
            "GIV.SE": [0.5] * 4,
        }
    )
    monkeypatch.setattr("src.corpus_audit.pyreadr.read_r", lambda _: {"data": frame})
    mas, audit, rows, files = audit_corpus(tmp_path)
    assert len(mas) == 2 and len(audit) == 2 and len(rows) == 4
    assert {m.ma_id for m in mas} == {"review__G1__A1", "review__G2__A1"}
    assert all(m.effect_scale == "logOR" for m in mas)
    assert mas[0].studies[0].yi < 0 < mas[1].studies[0].yi
    assert audit.screened.all() and files[0]["status"] == "loaded"


def test_duplicate_study_labels_exclude_from_screened_cohort(tmp_path, monkeypatch):
    (tmp_path / "review.rda").write_bytes(b"fixture")
    frame = pd.DataFrame(
        {
            "Analysis.group": [1, 1],
            "Analysis.number": [1, 1],
            "Study": ["same", "same"],
            "Experimental.cases": [1, 2],
            "Experimental.N": [20, 20],
            "Control.cases": [3, 4],
            "Control.N": [20, 20],
        }
    )
    monkeypatch.setattr("src.corpus_audit.pyreadr.read_r", lambda _: {"data": frame})
    mas, audit, _, _ = audit_corpus(tmp_path)
    assert len(mas) == 1 and not audit.screened.iloc[0]
    assert "repeated_study_label" in audit.reason.iloc[0]


def test_invalid_counts_and_uninformative_binary_rows():
    frame = pd.DataFrame(
        {
            "Experimental.cases": [1, 21, 0, 20, 1.5, np.inf],
            "Experimental.N": [20] * 6,
            "Control.cases": [3, 4, 0, 20, 3, 3],
            "Control.N": [20] * 6,
        }
    )
    _, _, valid = effects(frame, "binary")
    assert valid.tolist() == [True, False, False, False, False, False]


def test_negative_sd_and_se_are_not_rescued_by_squaring():
    g = pd.DataFrame({"GIV.Mean": [0.2, 0.3], "GIV.SE": [-0.1, 0.2]})
    assert effects(g, "giv")[2].tolist() == [False, True]
    c = pd.DataFrame(
        {
            "Experimental.mean": [2, 2],
            "Experimental.SD": [-1, 1],
            "Experimental.N": [10, 10],
            "Control.mean": [1, 1],
            "Control.SD": [1, 1],
            "Control.N": [10, 10],
        }
    )
    assert effects(c, "continuous")[2].tolist() == [False, True]


def result(**kwargs):
    defaults = {
        "ma_id": "x",
        "method": "DL",
        "estimate": 0.2,
        "se": 0.1,
        "ci_lo": 0.01,
        "ci_hi": 0.4,
        "tau2": 0.0,
        "i2": 0.0,
        "pi_lo": None,
        "pi_hi": None,
        "k_effective": 3,
        "converged": True,
        "rhat": None,
        "ess": None,
        "reason_code": "",
    }
    return MethodResult(**(defaults | kwargs))


@pytest.mark.parametrize("lo,hi", [(float("nan"), 1.0), (1.0, 0.0), (-1.0, float("inf"))])
def test_invalid_ci_never_becomes_significance(lo, hi):
    f = classify_flip(
        result(),
        result(method="REML_only", ci_lo=lo, ci_hi=hi),
        effect_scale="logOR",
        outcome_code="unknown",
        mid_table={},
    )
    assert f.tier1_sig_flip is None


def test_unvalidated_or_wrong_scale_threshold_is_unavailable():
    b, c = result(), result(method="REML_only", estimate=0.8)
    for entry in [{"mid": 0.05}, {"mid": 0.05, "validated": True, "effect_scale": "logRR"}]:
        assert (
            classify_flip(
                b, c, effect_scale="logOR", outcome_code="death", mid_table={"death": entry}
            ).tier3_mid_flip
            is None
        )


def test_mismatched_ids_and_duplicated_aggregate_cannot_silently_pass():
    with pytest.raises(ValueError):
        classify_flip(
            result(), result(ma_id="y"), effect_scale="logOR", outcome_code="", mid_table={}
        )
    meta = pd.DataFrame(
        {
            "ma_id": ["x", "x"],
            "outcome_type": ["binary"] * 2,
            "reproducibility_status": ["unknown"] * 2,
            "k": [2] * 2,
        }
    )
    flip = classify_flip(
        result(), result(method="REML_only"), effect_scale="logOR", outcome_code="", mid_table={}
    )
    with pytest.raises(ValueError, match="duplicate"):
        aggregate_flips([flip], meta, tier="tier1_sig_flip")


def test_nonfinite_method_input_fails_before_r():
    ma = MA(
        "x", "r", "binary", "unknown", "logOR", (Study(np.inf, 0.1), Study(0.2, 0.1)), 2, "unknown"
    )
    with pytest.raises(ValueError, match="non-finite"):
        run_batch(method="DL", effect_scale="logOR", mas=[ma])


def test_subgroup_only_rows_cannot_enter_screened_overall_cohort(tmp_path, monkeypatch):
    (tmp_path / "review.rda").write_bytes(b"fixture")
    frame = pd.DataFrame(
        {
            "Analysis.group": [1, 1],
            "Analysis.number": [1, 1],
            "Study": ["a", "b"],
            "Applicability": ["SUBGROUP_ONLY", "SUBGROUP_AND_OVERALL"],
            "Experimental.cases": [1, 2],
            "Experimental.N": [20, 20],
            "Control.cases": [3, 4],
            "Control.N": [20, 20],
        }
    )
    monkeypatch.setattr("src.corpus_audit.pyreadr.read_r", lambda _: {"data": frame})
    mas, audit, rows, _ = audit_corpus(tmp_path)
    assert len(mas) == 0  # only one overall row remains: no overall meta-analysis
    assert len(rows) == 2
    assert not audit.screened.iloc[0]
    assert audit.non_overall_rows.iloc[0] == 1
    assert "fewer_than_two_valid_rows" in audit.reason.iloc[0]


def test_overall_combined_rows_supersede_subgroup_only_rows(tmp_path, monkeypatch):
    (tmp_path / "review.rda").write_bytes(b"fixture")
    frame = pd.DataFrame(
        {
            "Analysis.group": [1] * 3,
            "Analysis.number": [1] * 3,
            "Study": ["a", "a", "b"],
            "Applicability": ["SUBGROUP_ONLY", "OVERALL_ONLY", "SUBGROUP_AND_OVERALL"],
            "Experimental.cases": [19, 1, 2],
            "Experimental.N": [20] * 3,
            "Control.cases": [1, 3, 4],
            "Control.N": [20] * 3,
        }
    )
    monkeypatch.setattr("src.corpus_audit.pyreadr.read_r", lambda _: {"data": frame})
    mas, audit, rows, _ = audit_corpus(tmp_path)
    assert len(mas) == 1 and mas[0].k == 2 and mas[0].studies[0].yi < 0
    assert audit.screened.iloc[0]
    assert audit.duplicate_study_labels.iloc[0] == 0
    assert rows.valid.tolist() == [False, True, True]
    frame = frame.drop(columns="Applicability")
    _, audit, _, _ = audit_corpus(tmp_path)
    assert audit.non_overall_rows.iloc[0] == 0
    assert audit.duplicate_study_labels.iloc[0] == 1
