"""Independent Python numerical checks against the audited R results.

DL: all available converged analyses, closed-form implementation.
REML: deterministically sampled screened analyses plus k-extremes, minimising
restricted negative log likelihood with scipy, without calling metafor.
Checks five inference variants' estimates, SEs and CI endpoints on that sample.
Not an independent check of source extraction, design, units or study dependence.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from scipy.stats import norm, t


def reml_tau(y, v):
    scale = float(np.median(v))
    vs = v / scale
    ys = y / np.sqrt(scale)

    def objective(x):
        w = 1 / (vs + x)
        mu = np.dot(w, ys) / w.sum()
        return 0.5 * (np.log(vs + x).sum() + np.log(w.sum()) + np.dot(w, (ys - mu) ** 2))

    upper = max(10.0, float(np.var(ys, ddof=1)) * 10.0)
    grid = np.r_[0.0, np.geomspace(1e-10, upper, 160)]
    obj = np.array([objective(x) for x in grid])
    best = int(np.argmin(obj))
    lo = grid[max(0, best - 1)]
    hi = grid[min(len(grid) - 1, best + 1)]
    fit = minimize_scalar(objective, bounds=(lo, hi), method="bounded", options={"xatol": 1e-12})
    choices = [(objective(0), 0.0), (fit.fun, float(fit.x))]
    return min(choices)[1] * scale


def dl_tau(y, v):
    w = 1 / v
    sw = w.sum()
    mu = np.dot(w, y) / sw
    return max(0.0, (np.dot(w, (y - mu) ** 2) - (len(y) - 1)) / (sw - np.dot(w, w) / sw))


def statistics(y, v, tau, method):
    w = 1 / (v + tau)
    mu = np.dot(w, y) / w.sum()
    se = np.sqrt(1 / w.sum())
    crit = norm.ppf(0.975)
    if method in ("REML_HKSJ", "REML_HKSJ_PI") or (
        method == "REML_guidance" and len(y) > 2 and tau > 0
    ):
        q = np.dot(w, (y - mu) ** 2) / (len(y) - 1)
        if method == "REML_HKSJ_PI":
            q = max(1.0, q)
        se *= np.sqrt(q)
        crit = t.ppf(0.975, len(y) - 1)
    return np.array([mu, se, mu - crit * se, mu + crit * se])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--sample-size", default="500", help="Number of screened analyses, or all")
    args = parser.parse_args()
    d = args.directory
    inputs = {m["ma_id"]: m for m in json.loads((d / "analysis_inputs.json").read_text())}
    results = pd.read_parquet(d / "method_results.parquet")
    audit = pd.read_csv(d / "analysis_audit.csv")
    errors = []
    checked = 0
    max_scaled_error = 0.0
    # Exact DL equations should agree on the entire computed corpus.
    for _, row in results[(results.method == "DL") & results.converged].iterrows():
        ma = inputs[row.ma_id]
        y = np.array([x["yi"] for x in ma["studies"]])
        v = np.array([x["vi"] for x in ma["studies"]])
        ref = statistics(y, v, dl_tau(y, v), "DL")
        actual = row[["estimate", "se", "ci_lo", "ci_hi"]].to_numpy(float)
        if not np.allclose(ref, actual, rtol=1e-8, atol=1e-8):
            errors.append({"ma_id": row.ma_id, "method": "DL", "detail": "closed-form mismatch"})
        checked += 1
    candidates = audit[audit.screened].copy()
    candidates["k"] = candidates.n_valid
    sample_n = (
        len(candidates)
        if args.sample_size == "all"
        else min(int(args.sample_size), len(candidates))
    )
    sample = candidates.sample(n=sample_n, random_state=20261205)
    extremes = pd.concat(
        [g.sort_values("k").head(3) for _, g in candidates.groupby("outcome_type")]
        + [g.sort_values("k").tail(3) for _, g in candidates.groupby("outcome_type")]
    )
    ids = sorted(set(sample.ma_id) | set(extremes.ma_id))
    n_reml = 0
    for mid in ids:
        ma = inputs[mid]
        y = np.array([x["yi"] for x in ma["studies"]])
        v = np.array([x["vi"] for x in ma["studies"]])
        tau = reml_tau(y, v)
        for _, row in results[
            (results.ma_id == mid) & (results.method != "DL") & results.converged
        ].iterrows():
            actual = row[["estimate", "se", "ci_lo", "ci_hi"]].to_numpy(float)
            ref = statistics(y, v, tau, row.method)
            scaled = float(np.max(abs(ref - actual) / (1 + abs(actual))))
            max_scaled_error = max(max_scaled_error, scaled)
            # Two independent numerical optimisers need a declared practical tolerance.
            if not np.allclose(ref, actual, rtol=1e-6, atol=1e-7):
                errors.append(
                    {
                        "ma_id": mid,
                        "method": row.method,
                        "detail": "REML numerical mismatch",
                        "max_scaled_error": scaled,
                        "tau2_python": tau,
                        "tau2_R": row.tau2,
                    }
                )
            n_reml += 1
    report = {
        "status": "passed" if not errors else "mismatch_requires_review",
        "DL_analyses_checked": checked,
        "REML_analyses_selected": len(ids),
        "REML_method_results_checked": n_reml,
        "REML_max_scaled_error": max_scaled_error,
        "tolerance_DL": "rtol=atol=1e-8",
        "tolerance_REML": "rtol=1e-6; atol=1e-7",
        "seed": 20261205,
        "scope": "numerical implementation only; source-data and clinical validity not established",
        "errors": errors,
    }
    (d / "independent_numeric_check.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
