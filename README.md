# cochrane-modern-re

**Unpublished methods study — complete author-review manuscript prepared on
6 December 2026.** The article uses a restricted binary benchmark.
The original 8.2% headline and clinical-MID claims are withdrawn.

The source workflow downloaded and extracted data directly from Cochrane. We checked the processing and
interpretation of the converted export rows, including comparison identifiers,
applicability, effect-family compatibility, export rounding, review versions,
design footnotes, and dependence sensitivities. The retained RDA snapshot is the reproducible analytical source. Original settings
CSVs are unavailable, so original pooled-model settings are not claimed reconstructed.
Re-downloading is not a condition of drafting this benchmark. Independent human peer review remains required before
publication.

Read the [complete manuscript](paper/manuscript.md), [supplementary methods](paper/supplementary_methods.md),
and [author/editorial handoff](paper/AUTHOR_REVIEW_AND_EDITORIAL_HANDOFF.md).
Four machine-readable publication tables, a full primary-analysis inventory and
three vector figures are under `paper/tables/` and `paper/figures/`.
The [check-closure report](paper/CHECK_CLOSURE_2026-12-05.md) records the preceding validation.
The [earlier repair record](paper/SCIENTIFIC_REPAIR_REPORT.md) is retained as history.
Current evidence is under `validation/2026-12-05-source-checks/`; older validation
files describe earlier diagnostic runs rather than the proposed manuscript cohort.

## Proposed manuscript scope

A reproducible, descriptive comparison of variance-estimator and confidence-interval
choices using Cochrane-derived binary study inputs. The main cohort contains
4,014 analyses from 419 Cochrane CD identifiers. Every eligible overall row agrees,
within its export precision, with exactly one OR/RR formula for the displayed point
and 95% interval. There are 306 OR-compatible and 3,708 RR-compatible analyses.

Effects/variances are reconstructed in the compatible family from the exported
arm data. Fractional effective counts are not automatically treated as data errors;
Cochrane authors may have adjusted them. Analyses with design-footnote flags are
excluded from the primary cohort and retained in a sensitivity cohort. Repeated
overall study labels are excluded. Highest available numeric publication suffixes
are selected, and subgroup-only rows do not enter overall pooling.

This is a study of method sensitivity in a fixed convenience corpus. It does not
reproduce the original published pooled analyses or establish how many original
clinical conclusions are wrong. No clinical MID, first-ever, largest-study,
method-superiority or population-prevalence claim is made. Prior empirical
comparisons are discussed in the closure report; the contribution is a transparent
replication/extension, including explicit interval-rule and audit sensitivities.

## Results and numerical validation

Fourteen REML fits remain unavailable, leaving 4,000 comparable primary analyses.
Against a newly computed inverse-variance DL/Wald baseline:

| Procedure | CI/null classification changes |
|---|---:|
| REML/Wald | 66/4,000 (1.65%) |
| REML with unmodified HKSJ | 596/4,000 (14.90%) |
| REML with modified HKSJ variance floor | 647/4,000 (16.18%) |
| Conditional sensitivity rule | 218/4,000 (5.45%) |

Directed transitions, missing-result bounds, k>=3, one-analysis-per-review and
label-linked-review sensitivity results are reported in the evidence tables.
Primary proportions are descriptive. Bootstrap intervals are exploratory
resampling summaries and do not establish prevalence across Cochrane.

The independent Python implementation checks **all 4,086 compatible analyses**,
including those outside the narrower primary cohort: 4,086 successful DL fits and
16,288 converged REML-derived results agree within the declared tolerances. Failed
fits are retained explicitly. The full local suite and CI results are documented
with the current evidence and pull request.

A full check exposed one REML likelihood-basin discrepancy. The R runner now checks
a broad likelihood profile and refits from an additional starting value when a
better basin is found. This remains REML, not a fallback to another estimator.
The case has a regression test and passes the independent optimizer check.

## Reproduce

Python >=3.11, R with `metafor` 4.8-0 and `jsonlite` are required. The recorded
local environment uses R 4.5.0; `renv.lock` requests R 4.5.2. Exact sessions and
input/code/output hashes accompany the evidence.

```bash
pip install -e '.[dev]'
git clone https://github.com/mahmood726-cyber/Pairwise70.git external/Pairwise70
git -C external/Pairwise70 checkout c9115b3acde1a0c4df2834de3b57ce1f74322f85
python analysis/06_complete_scientific_checks.py --data-dir external/Pairwise70/data --out-dir outputs/source_checks
python scripts/replay_source_effects.py outputs/source_checks --verify-only
pytest -q
```

`--audit-only` builds the source/eligibility ledgers without fitting models.
Without `--verify-only`, the replay script refits the same hash-verified numeric
inputs, then runs the full independent numerical check. It cannot silently change
the cohort during an optimizer repair. Optional `--settings-dir` inventories
companion settings CSVs; locating them is not itself a completed semantic join.

R subprocesses use `--vanilla`. With renv, expose restored library paths through
`R_LIBS_USER`; both CI workflows do this explicitly. The earlier library-path CI
failure remains in Actions history.

## Procedures

All procedures use the same study inputs within an analysis:

- `DL`: DerSimonian–Laird heterogeneity, normal/Wald 95% CI.
- `REML_only`: REML heterogeneity, normal/Wald 95% CI.
- `REML_HKSJ`: REML and unmodified HKSJ, t critical value with k−1 df.
- `REML_HKSJ_PI`: historical label for modified HKSJ using max(1,q), where
  q=sum(w*(yi−mean)^2)/(k−1). This is an explicitly conservative sensitivity variant.
- `REML_guidance`: sensitivity using unmodified HKSJ if k>2 and estimated tau²>0,
  otherwise Wald. It operationalises a prompt in Cochrane guidance and is not an
  exact RevMan emulator or an automatic RevMan default.

Prediction intervals for k>=3 use the selected CI multiplier and pooled variance.
Their calculation does not prove reliable coverage for very small k. Bayesian
comparisons and continuous-outcome clinical interpretation are outside this scope.

## Historical code and documents

`analysis/05_audited_reanalysis.py` retains the earlier common-OR/MD diagnostic
construction. The compatibility loader now uses corrected comparison identifiers
and overall-row applicability. Older `analysis/01`–`04`, drafts and dashboards
are retained for traceability, not as the proposed article's release path.

The analysis-plan amendments follow initial results and are not prospectively
registered. No DOI or independent human sign-off is asserted. Code is MIT; see
LICENSE. Source documentation and reuse context are linked in the closure report.

## Rebuild the manuscript outputs

Install publication dependencies with `pip install -e ".[dev,publication]"`.
After constructing the source-compatible inputs at `outputs/manuscript_source_rebuild`, run
`python scripts/prepare_manuscript_results.py`, `python scripts/build_publication_assets.py`,
and `python scripts/build_manuscript_documents.py --output-dir /absolute/path/to/exports`.
The manuscript replay preserves recorded R failures and requires exact reproduction
of every primary classification pattern. Its interval-width summaries and the
three degenerate HKSJ cases are additional exploratory analyses. PDF rendering
and final citation style follow the chosen production environment.
