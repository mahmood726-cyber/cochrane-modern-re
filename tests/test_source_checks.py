import numpy as np
import pandas as pd
from scipy.stats import norm

from src.source_checks import highest_available_versions, overall_rows, reported_concordance


def test_missing_applicability_means_overall_according_to_cochrane():
    assert overall_rows(pd.DataFrame({"Study": ["a", "b"]})).tolist() == [True, True]
    assert overall_rows(
        pd.DataFrame(
            {"Applicability": ["SUBGROUP_ONLY", "OVERALL_ONLY", "SUBGROUP_AND_OVERALL", None]}
        )
    ).tolist() == [False, True, True, False]


def test_pub_versions_are_compared_numerically(tmp_path):
    paths = [
        tmp_path / x
        for x in ["CD001234_pub9_data.rda", "CD001234_pub10_data.rda", "CD005678_data.rda"]
    ]
    selected, ledger = highest_available_versions(paths)
    assert selected == {"CD001234_pub10_data", "CD005678_data"}
    assert len(ledger) == 3


def binary_fixture(measure):
    a, ne, c, nc = (
        np.array([10.0, 15.0]),
        np.array([100.0, 120.0]),
        np.array([20.0, 25.0]),
        np.array([100.0, 110.0]),
    )
    if measure == "OR":
        y = np.log(a * (nc - c) / ((ne - a) * c))
        v = 1 / a + 1 / (ne - a) + 1 / c + 1 / (nc - c)
    else:
        y = np.log((a / ne) / (c / nc))
        v = 1 / a - 1 / ne + 1 / c - 1 / nc
    z = norm.ppf(0.975)
    return pd.DataFrame(
        {
            "Experimental.cases": a,
            "Experimental.N": ne,
            "Control.cases": c,
            "Control.N": nc,
            "Mean": np.exp(y),
            "CI.start": np.exp(y - z * np.sqrt(v)),
            "CI.end": np.exp(y + z * np.sqrt(v)),
        }
    )


def test_concordance_distinguishes_original_rr_from_recomputed_or():
    result = reported_concordance(binary_fixture("RR"))
    assert result.match_RR.all() and not result.match_OR.any()


def test_concordance_recognizes_original_or():
    result = reported_concordance(binary_fixture("OR"))
    assert result.match_OR.all() and not result.match_RR.any()


def test_wrong_confidence_level_is_not_silently_called_95_percent():
    f = binary_fixture("RR")
    m = f.Mean.to_numpy()
    ratio = (f["CI.end"] / f["CI.start"]).to_numpy()
    se = np.log(ratio) / (2 * norm.ppf(0.975))
    f["CI.start"] = np.exp(np.log(m) - norm.ppf(0.95) * se)
    f["CI.end"] = np.exp(np.log(m) + norm.ppf(0.95) * se)
    assert not reported_concordance(f).match_RR.any()


def test_reported_giv_can_preserve_a_non_arm_based_standard_error():
    y = np.array([-0.2, -0.1])
    se = np.array([0.12, 0.08])
    z = norm.ppf(0.975)
    f = pd.DataFrame(
        {
            "GIV.Mean": y,
            "GIV.SE": se,
            "Mean": np.exp(y),
            "CI.start": np.exp(y - z * se),
            "CI.end": np.exp(y + z * se),
        }
    )
    r = reported_concordance(f)
    assert r.match_GIV_log.all() and not r.match_GIV_linear.any()


def test_six_decimal_export_rounding_does_not_create_false_mismatch():
    frame = binary_fixture("RR")
    for c in ["Mean", "CI.start", "CI.end"]:
        frame[c] = frame[c].round(6)
    result = reported_concordance(frame)
    assert result.match_RR.all()
    frame.loc[0, "CI.start"] += 2e-6
    assert not reported_concordance(frame).match_RR.iloc[0]


def test_source_cohort_uses_overall_rows_and_rejects_unknown_applicability(tmp_path, monkeypatch):
    import importlib.util
    from pathlib import Path

    spec = importlib.util.spec_from_file_location(
        "source06", Path(__file__).parents[1] / "analysis/06_complete_scientific_checks.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    data = tmp_path / "data"
    data.mkdir()
    (data / "CD000001_pub2_data.rda").write_bytes(b"fixture")
    frame = binary_fixture("RR")
    frame["Analysis.group"] = 1
    frame["Analysis.number"] = 1
    frame["Analysis.name"] = "Outcome"
    frame["Study"] = ["a", "b"]
    frame["Applicability"] = ["OVERALL_ONLY", "SUBGROUP_AND_OVERALL"]
    subgroup = frame.iloc[[0]].copy()
    subgroup["Applicability"] = "SUBGROUP_ONLY"
    subgroup["Experimental.cases"] = 90  # subgroup-only values must not be pooled
    frame = pd.concat([subgroup, frame], ignore_index=True)
    monkeypatch.setattr("pyreadr.read_r", lambda _: {"data": frame})
    out = tmp_path / "out"
    out.mkdir()
    mas, audit = module.build(data, out, None)
    assert len(mas) == 1 and mas[0].k == 2 and mas[0].effect_scale == "logRR"
    assert audit.primary_eligible.iloc[0]
    frame.loc[0, "Applicability"] = None
    mas, audit = module.build(data, out, None)
    assert not mas and not audit.primary_eligible.iloc[0]
    assert "unknown_applicability" in audit.reason.iloc[0]
