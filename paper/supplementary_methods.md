# Supplementary methods and results

Separating heterogeneity estimation from interval choice in binary meta-analysis

Author-review draft 1.0, 6 December 2026

## S1. Frozen source and reproducible selection

The analytical source is Pairwise70 commit `c9115b3acde1a0c4df2834de3b57ce1f74322f85`. The source manifest in `validation/2026-12-05-source-checks/source_files_manifest.json` records SHA-256 values for every RDA file. The source was acquired through direct Cochrane downloads followed by conversion of exported data rows to RDA. The retained files provide the reproducible analytical inputs. The original download ZIPs and companion settings files were not retained in the inspected copy; they are not required to rerun the specified benchmark, and no original pooled-setting reconstruction is claimed.

The constructor groups by review version, Analysis.group and Analysis.number. An absent Applicability column implies SUBGROUP_AND_OVERALL. Recognised values are SUBGROUP_AND_OVERALL, SUBGROUP_ONLY and OVERALL_ONLY; any unrecognised value disqualifies the analysis. Only overall-applicable rows enter pooling. At least two such rows are required, with complete nonmissing study labels and no repeated labels.

Every retained overall row must match one and the same candidate OR or RR formula on its displayed point estimate and both study interval limits. The reported interval must be finite, ordered and contain the point estimate. A row may match additional non-OR/RR diagnostic candidates, but the analysis must have exactly one complete OR/RR family. Numeric compatibility cannot prove the original metadata label or confidence level. RD, MD, Peto and generic inverse-variance calculations are diagnostic candidates; they do not enter this paper's primary cohort.

For observed values on the six-decimal grid (absolute difference from rounding to six decimals ≤10^-12), the compatibility tolerance is 0.500001 × 10^-6 on the displayed scale. Other stored values use 10^-10 × (1 + absolute calculated value). These deterministic rules were adopted after inspection of export precision and are exploratory. They are not an estimated error distribution or a tolerance adjusted to achieve a desired discordance rate.

The primary analysis inventory has one row per eligible analysis. It includes the stable review identifier, version, group and outcome, original review DOI, source outcome label, study count, numerically compatible effect family and one-per-review selection flag. It is not an independent certification of trial design or original clinical conclusions.

## S2. Arm-level calculations

Let a and c be experimental and control events, with denominators nE and nC; let b = nE − a and d = nC − c. For a compatible OR row, y = log(ad/bc) and v = 1/a + 1/b + 1/c + 1/d. For a compatible RR row, y = log[(a/nE)/(c/nC)] and v = 1/a − 1/nE + 1/c − 1/nC. If any cell is zero, a correction of 0.5 is added to all four cells before these expressions are evaluated; the RR denominators each increase by one. Studies with no events in either arm, or no non-events in either arm, are ineligible for these candidate OR/RR calculations. Counts must be finite, nonnegative and consistent with positive denominators; reconstructed variances must be finite and positive.

The point and interval used for compatibility are exp(y), exp(y − 1.959963984540054 × sqrt(v)) and exp(y + 1.959963984540054 × sqrt(v)). Passing the numerical check does not establish that this continuity correction or sampling model is optimal for the underlying clinical problem. Fractional effective counts are permitted because pre-adjusted exported inputs may be fractional. No further design adjustment is invented.

## S3. Review versions, footnotes and dependence

Publication suffixes are compared numerically, so pub10 ranks above pub9. Four duplicate-version families are present: CD006742 (pub3/pub4), CD010216 (pub9/pub10), CD014544 (pub2/pub3) and CD016058 (pub2/pub3). Highest available versions remove 14 otherwise compatible analyses. No claim is made about versions absent from the snapshot.

The case-insensitive footnote pattern searches for cluster, crossover, paired, split-mouth/body, intraclass or ICC, design effect, shared control/arm, multi-arm, and terms suggesting division, reduction or splitting of control groups or sample sizes. The exact regular expression is in `src/source_checks.py`. Excluding a flagged analysis is a conservative primary-cohort choice; a flag can describe an adjustment already made by the review authors. Absence of a flag cannot prove independence. Fifty-eight highest-version analyses are flagged and are included in the corresponding sensitivity cohort.

One-per-review selection sorts the SHA-256 digest of each eligible analysis identifier and chooses the first within a stable CD identifier. This uses no model output but is a deterministic sensitivity, not a probability sample of primary outcomes. Review-cluster resampling samples the same number of CD identifiers with replacement and calculates sum(changes)/sum(paired analyses). The same seed, 20261205, and 10,000 replicates are used for each procedure/cohort.

Study-label linkage lowercases labels, replaces nonalphanumeric characters with spaces, and links exact resulting labels containing a 19xx/20xx year pattern or an NCT-like registration pattern. Reviews sharing such labels form graph components. The graph is built from compatible highest-version analyses, including design-footnote flags, before restriction to the primary cohort. Some links can be false and some true shared trials remain unlinked. Primary component resampling uses 304 components; a large candidate component spans 87 review identifiers. Component results are therefore exploratory.

## S4. Model calculations, numerical checks and availability

For weights w_i = 1/(v_i + τ²), the pooled mean is sum(w_i y_i)/sum(w_i) and its conditional variance is 1/sum(w_i). DL estimates τ² by max[0, (Q − k + 1)/C], where Q is calculated with inverse-variance fixed-effect weights and C = sum(w0_i) − sum(w0_i²)/sum(w0_i). REML minimises, up to a constant, one half of the sum of log(v_i + τ²), log(sum(w_i)), and the weighted residual sum of squares.

Wald uses the standard normal 97.5th percentile. Unmodified HKSJ multiplies the conditional variance by q = sum[w_i(y_i − pooled mean)²]/(k − 1) and uses the t 97.5th percentile with k − 1 degrees of freedom. Modified HKSJ replaces q by max(1,q). The conditional rule uses raw HKSJ only if k > 2 and fitted REML τ² > 0. These definitions are operational procedures; the conditional rule is not a full RevMan emulator.

The R runner uses metafor REML with convergence threshold 10^-10 and at most 1,000 iterations. A likelihood/score check handles the zero boundary. A grid consisting of zero and 96 logarithmically spaced positive values checks for a better likelihood basin, prompting an additional REML starting value if needed. Stability/nonconvergence warnings and unresolved profile disagreement produce unavailable outputs. All REML procedures share one fit.

The independent Python implementation scales variances by their median, evaluates a 160-point positive profile grid plus zero and minimises within the best neighbouring interval. It compares the zero boundary with the positive optimum. The saved full check covered 4,086 successful DL calculations and 16,288 available REML-derived procedure outputs; the maximum scaled REML discrepancy was 3.844776134495541 × 10^-8, below the declared tolerance. It found and helped resolve one local-likelihood case, CD011689_pub4_data__G10__A11. An initial disagreement report and regression test are preserved.

The 14 unavailable primary REML analyses remain unavailable even if the independent optimizer returns a numerical value. There is no silent substitution in the primary denominator. The manuscript's additional Python replay reproduced every stored five-procedure classification pattern among all 4,000 paired primary analyses. It then produced interval-width and point-estimate summaries from the same inputs. The frozen input hash is unchanged.

Prediction intervals are ancillary outputs for k ≥ 3. The selected procedure's critical multiplier is multiplied by sqrt(τ² + variance of the estimated pooled mean). No interval is generated for k = 2, and no performance or coverage claim is made for these prediction intervals. They are not the outcome responsible for the confidence-interval classification comparisons.

## S5. Additional descriptive results

Tables S1–S3 provide cluster sensitivity summaries, effect-family/study-count strata and the nondegenerate-interval sensitivity. Table S4 gives the three q = 0 cases on the log-effect scale. These cases are formula outputs, not clinical-effect claims. Where raw HKSJ is the denominator for a width ratio, its three zero widths make the ratio undefined; 3,997 such ratios remain. Otherwise zero-width numerators are explicitly retained as zero.

## S6. Reproduction

Use the pinned Pairwise70 commit and the publication branch of cochrane-modern-re. Install the repository's Python dependencies and restore the documented R environment. Run the source-compatible constructor and model runner, followed by the full independent check. The manuscript preparation script then requires that constructor's output and the recorded validation evidence.

```
python analysis/06_complete_scientific_checks.py --data-dir external/Pairwise70/data --out-dir outputs/manuscript_source_rebuild
python scripts/replay_source_effects.py outputs/manuscript_source_rebuild --verify-only
python scripts/prepare_manuscript_results.py
python scripts/build_publication_assets.py
python scripts/build_manuscript_documents.py --output-dir /absolute/path/to/exports
```

R subprocesses are profile-free. When using renv, expose restored library locations through R_LIBS_USER as in the workflows. For a source-only rebuild, add --audit-only to the first command; this does not recreate the fitted R results. The manuscript replay can use the frozen R-failure/classification evidence to reproduce the independent continuous summaries without representing itself as a fresh R run.

The repository contains exact source hashes, code/output manifests, the primary analysis inventory, all named-procedure summary tables and numerical failures. The full local 113-test result and the successful remote CI run at computational baseline 51c5ed9 are recorded separately from later manuscript-production checks. No prospective registration or independent human review is implied by automated checks.
