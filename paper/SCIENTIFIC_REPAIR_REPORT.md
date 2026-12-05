> **Historical repair record.** The follow-up checks, revised binary scope and
> current readiness assessment are in [CHECK_CLOSURE_2026-12-05.md](CHECK_CLOSURE_2026-12-05.md).
> The counts and preliminary holds below describe the earlier common-measure run.

# Article 1: scientific repair record

5 December 2026 · cochrane-modern-re · unpublished working manuscript

**Decision: retain as a candidate, with a revised scope; do not submit or designate
it as a validated flagship article yet.** The principal computational faults have
been repaired. Source/design validation and independent scientific review remain
necessary. No manuscript draft is supplied in place of these checks.

The author explicitly confirmed that this is unpublished. The earlier inference
of publication from website metadata was incorrect. No correction of a published
version of record is proposed. Public staging metadata should eventually reflect
the author's intended status; the live journal site has not been changed here.

## Issues in priority order

| Priority | Issue | Action and current status |
|---|---|---|
| Critical | Distinct comparisons were pooled because Analysis.number restarts within Analysis.group. | Fixed. Keys now contain review, group and number. The corpus has 21,288 distinct keys; the legacy grouping produced 7,545. Of those legacy groups, 3,844 contain more than one comparison group. The old 8.2% headline is withdrawn. |
| Critical | Unused numeric columns sometimes contain zeros, defeating nonmissing-field type detection. | Fixed construction screen using positive event counts or SDs, with ambiguous inputs logged. This is a documented heuristic; source confirmation remains open. |
| Critical | The original effect measure and model were not preserved. | Claim corrected. Reanalysis is a deliberately common-OR comparison, with MD results exploratory. It cannot estimate changes in published Cochrane conclusions. |
| Critical | Clinical importance was inferred from speculative MIDs and outcome-name matching. | Disabled. Active MID table is empty. The 3.9% clinical claim is removed. The earlier numbers are archived, not described as validated thresholds. |
| High | Invalid counts, nonfinite values, negative SD/SE and uninformative OR rows could enter or disappear silently. | Fixed numeric screening; every file/analysis/row is accounted for. Both-zero and both-all-event studies are excluded for the specified OR construction. |
| High | Repeated study labels, subgroup-only rows and unknown applicability can compromise a naive overall analysis. | Excluded from screened cohorts; retained and flagged in the broad diagnostic ledger. Repeated labels can be legitimate arms or subgroups and are not allegations of source error. |
| High | A particular variance-floor HKSJ procedure was presented as a modern default. | Fixed interpretation and expanded comparisons. DL/Wald, REML/Wald, raw HKSJ, modified HKSJ and a conditional sensitivity rule are separate. No procedure is declared universally superior. |
| High | Numerical residue near tau²=0 can change the conditional rule's CI family. | Tightened REML precision and explicitly checked the zero boundary using restricted likelihood and its score. All inference variants share one REML fit. Independent numerical validation is required below. |
| High | Convergence warnings, missing result rows or duplicate keys could give misleading denominators. | Optimizer/stability warnings are failures; no silent DL fallback. Finite inputs, method-result keys and cardinality are checked. Totals, comparable cases and directed transitions are reported. |
| High | Meta-analyses within reviews are dependent; review versions may repeat a CD identifier. | Added diagnostic bootstrap intervals by stable Cochrane CD identifier, keeping versions in one cluster. Cross-review shared trials and selection bias remain unresolved. |
| High | Reproduction-status labels and the approximately twofold association were not independently validated. | Withheld. The compatibility loader no longer merges these labels. All statuses are unknown in this analysis. |
| Medium | Manuscript, citation metadata, dashboards and release gates repeated unsupported findings. | Active manuscript is on hold; old text/tables are archived and dashboards carry a warning. Citation metadata no longer asserts an article or release. Full-corpus CI no longer converts a failing check into a successful job. |

## Scope that the repaired inputs can support

A descriptive comparison of specified inverse-variance random-effects procedures
on constructed common effect measures in a fixed convenience corpus. For binary
outcomes the measure is a log odds ratio; a study with any zero cell receives a
0.5 correction in all four cells. These choices must be reported explicitly and
rare-event sensitivity analyses considered before finalizing the paper.

Continuous mean differences remain exploratory until outcome units, change/final
scores and compatible trial designs are checked. GIV results have unverified
scales and belong only to the broad diagnostic exercise. Neither a significance
transition nor an estimate sign change establishes a clinical reversal or an error
in the original review. No coverage or superiority claim follows from these data.

The original collection is not a probability sample of Cochrane. There are 595
files representing 591 distinct CD identifiers. Historical descriptions of the
collection give other counts; the frozen file manifest is authoritative for this
run. Its selection history still needs a complete account. Revised decisions
follow inspection of initial results and must not be called prospectively registered.

## Methods and reporting

The modified HKSJ variance uses max(1,q), where q is the weighted residual sum of
squares at the fitted REML weights divided by k−1. The conditional sensitivity
selects unmodified HKSJ for k>2 and estimated tau²>0, otherwise Wald. It operationalises
a prompt in current Cochrane guidance; it is not an automatic RevMan emulator.
Prediction intervals for k>=3 use the corresponding CI multiplier and pooled SE.
Their calculation does not establish reliable coverage for small k.

Review-cluster intervals use 10,000 percentile bootstrap replicates with seed
20261205, resampling stable CD identifiers and retaining all their analyses.
Rates remain analysis-weighted; an equal-review-weighted descriptive rate is also
reported. These intervals do not solve between-review trial overlap or establish
population prevalence. Failed method comparisons are reported explicitly.

Primary methodological sources:

- [Cochrane Handbook, chapter 10](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-10), especially sections 10.10.4.4–5.
- [metafor rma.uni documentation](https://wviechtb.github.io/metafor/reference/rma.uni.html), including Knapp–Hartung and the ad hoc variance-floor option.

## Evidence from the final run

The final run audited **595 files, 591 stable CD identifiers and 21,288 distinct
comparison–outcome keys**. There were **12,677 computable common-measure inputs**,
**4,156 screened binary analyses** and **3,238 screened continuous analyses**.
The 63,385 result records include all five methods, including failures.

The binary diagnostic matrix is below. These rows are *not* estimates of changed
published conclusions, and source/design verification is still outstanding.

| comparator    |   n_total |   n_comparable |   n_sig_to_nonsig |   n_nonsig_to_sig |   n_sig_flips | sig_flip_rate   | review_cluster_ci_lo   | review_cluster_ci_hi   |
|:--------------|----------:|---------------:|------------------:|------------------:|--------------:|:----------------|:-----------------------|:-----------------------|
| REML_only     |      4156 |           4148 |                31 |                41 |            72 | 1.74%           | 1.05%                  | 2.47%                  |
| REML_HKSJ     |      4156 |           4148 |               511 |               117 |           628 | 15.14%          | 13.59%                 | 16.60%                 |
| REML_HKSJ_PI  |      4156 |           4148 |               684 |                 3 |           687 | 16.56%          | 14.61%                 | 18.53%                 |
| REML_guidance |      4156 |           4148 |               215 |                24 |           239 | 5.76%           | 4.76%                  | 6.74%                  |

The full summary, including exploratory MDs and the broad diagnostic cohort,
is in [summary.csv](../validation/2026-12-05/summary.csv). The screened binary
comparison has 8 unavailable paired results. Across the broad diagnostic cohort,
11 DL fits and 60 fits for each REML-derived procedure were recorded as failures.
These are retained in method_failures.csv rather than treated as agreement.

**Independent numerical check: passed.** Closed-form Python DL calculations matched
all 12,666 successful R DL fits at rtol=atol=1e-8. A deterministic sample selected
511 screened analyses; 2,028 converged REML-derived method results were checked by
independent restricted-likelihood minimization and interval calculations at
rtol=1e-6, atol=1e-7. Maximum scaled discrepancy was 9.26e-8; there were no failures
of the comparison tolerance. Unconverged results are not counted as verified.
This establishes numerical agreement, not source-data or clinical validity.

**Local tests: 103 passed, no failures or skips**, including real-corpus integration.
The profile-free startup preflight subsequently passed all 6 checks. Static checks
and git whitespace checks pass for the newly added analysis code. The first
remote slow-tier CI failed because restored renv libraries were invisible to
profile-free R; explicit library-path export has been added to both workflows.
Final remote CI status is reported in the pull request; do not substitute the
local result for an unobserved remote pass.

The exact diagnostic environment is R 4.5.0, metafor 4.8-0 and jsonlite 1.9.1.
The repository lockfile requests R 4.5.2 and jsonlite 2.0.0. Software sessions,
SHA-256 input/code/output manifests, independent-check results, flow counts,
legacy collision examples and an unsigned human source-check queue are retained
under validation/2026-12-05/. The full raw ledgers and method-result parquet can be
regenerated from the pinned corpus and current code. No independent human source
check or statistical-review sign-off is implied by these files.


## Remaining scientific work before drafting

1. Check the extracted data against review tables and underlying trial sources,
   starting with the supplied unsigned source-check queue and all suspicious cases.
   Record who checked each value, arm identity, outcome, time point and design.
   Automated validation is not an independent human extraction sign-off.
2. Resolve multi-arm, crossover and cluster-randomized designs, subgroup-only rows,
   repeated study labels and duplicated review versions. Document exclusions and
   quantify their effect. Unique labels alone do not prove independent samples.
3. Verify the original effect measures and model choices if the research question
   is to concern published-review conclusions. Otherwise retain the common-OR
   question and remove that claim throughout. Verify common units before promoting
   continuous MD results into a principal analysis.
4. Document corpus selection, provenance, source-data reuse terms and missing
   coverage. Complete a focused novelty assessment and final analysis-plan amendment.
5. Obtain independent statistical review of the estimand, sparse-event treatment,
   selection screens, dependencies, numerical evidence and interpretation. Human
   authors must approve the final claims, disclosures and limitations.

These requirements are substantive. Polished writing cannot replace them, and
passing software checks does not certify PMC suitability or guarantee indexing.
