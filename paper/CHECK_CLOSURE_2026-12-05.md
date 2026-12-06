# Article 1: results of the remaining scientific checks

5 December 2026 · unpublished work · cochrane-modern-re

**Assessment: the available data now support preparation of a narrowly scoped,
reproducible methods manuscript.** The proposed paper is a descriptive replication
and extension using binary Cochrane-derived records. It is not an audit of the
correctness of the underlying trials or of published Cochrane conclusions. Formal
independent editorial/statistical peer review remains part of publication.

The author confirms that the data were downloaded directly from Cochrane. This is
recorded as author-confirmed provenance. The work below checks the interpretation
and processing of those records; it does not allege that Cochrane's data are wrong.

## What is completed, and what remains open

| Check | Result | Status |
|---|---|---|
| Frozen inputs | All 595 RDA file hashes agree with the previously frozen public snapshot. | Completed |
| Source format | Checked Cochrane's official data-package specification, including separate comparison/outcome identifiers, display versus log scale, and applicability. | Completed |
| Overall versus subgroup rows | Subgroup-only rows are excluded from overall pooling. An absent applicability column implies both subgroup and overall, as specified by Cochrane. Unknown values are not silently accepted. | Corrected and tested |
| Reported estimates and intervals | Tested all 108,732 exported rows for compatibility with OR, RR, RD, MD, Peto and GIV calculations. Nonmatching rows are not labelled errors: they may use different measures, adjustments, confidence levels or conventions. | Completed as a numerical compatibility audit |
| Export precision | Most displayed estimates/CI limits lie on a six-decimal grid. Agreement allows exactly half a unit at that resolution; values off the grid use a stricter full-precision rule. | Completed; precision ledger retained |
| Effect measure | 4,086 analyses have complete, unambiguous OR/RR numerical concordance on eligible overall rows. Their unrounded study effects and variances are reconstructed in the compatible OR/RR family, rather than converting every binary outcome to OR. | Completed for this restricted cohort; original setting labels are not claimed recovered |
| Duplicate review versions | Four CD identifiers have two versions. Highest available numeric pub suffix is selected; 14 otherwise eligible analyses from older versions are removed. This is not a claim about unavailable versions. | Completed |
| Design issues | Repeated overall study labels are excluded. 58 highest-version analyses with footnotes suggesting nonparallel designs/shared arms are separated from the primary cohort and retained in sensitivity analyses. A text screen cannot certify every trial's design. | Conservative screen and sensitivity completed |
| Continuous outcome units | Continuous outcomes are excluded from this paper's primary analysis. No unsupported claim of verified units or clinical thresholds is made. | Resolved by the proposed binary-only scope; units remain open if scope expands |
| Dependence | Compared all eligible analyses, one deterministically selected analysis per review, k>=3 analyses, review-cluster resampling and study-label-linked component resampling. Label matches are not verified trial identities. | Sensitivities completed |
| Numerical optimization | A full independent check found one REML likelihood-basin discrepancy. A profile-grid-guided additional starting value resolves it; the regression test reproduces the case. | Corrected and independently rechecked |
| Independent implementation | All 4,086 successful DL fits and 16,288 converged REML-derived results agree with independently written Python calculations. Fourteen REML fits remain explicit failures rather than fabricated estimates. | Completed for every compatible analysis, not a sample |
| Novelty | Prior empirical Cochrane comparisons already exist. This paper must be presented as a reproducible replication/extension with explicit interval-rule comparisons and audit/sensitivity evidence. | Focused assessment completed; no first-ever, largest or new-method claim |
| Original ZIP/settings files | Original CSV/ZIP byte identity and the original pooled-analysis settings cannot be verified from the converted data-row files alone. Companion files have not been located in the inspected repositories/connected files. | Specific source input still needed for those claims |
| Independent human peer review | Software checks and a second implementation do not replace independent human review. | Required before acceptance; not a reason to prevent preparation of a correctly scoped first manuscript |

## Proposed analysis and locked results

The candidate cohort contains **4,014 analyses from 419 Cochrane CD identifiers**,
comprising 306 OR-compatible and 3,708 RR-compatible analyses. Fourteen paired
comparisons are unavailable because the REML fit failed; **4,000 are comparable**.
The final source-compatible numeric input hash is
`ecd7a18b5310f2d2657a745dc71db13f3c28d2d8500489ca5f61032bdf63397a`.

Every comparison below uses the same study inputs within an analysis. The baseline
is a newly calculated inverse-variance DL/Wald result, not a claim to reproduce
the original review's pooled result or its original model settings.

| Comparison against DL/Wald | Changes among 4,000 comparable analyses | Significant to nonsignificant | Nonsignificant to significant |
|---|---:|---:|---:|
| REML/Wald | 66 (1.65%) | 23 | 43 |
| REML, unmodified HKSJ | 596 (14.90%) | 478 | 118 |
| REML, modified HKSJ with variance floor | 647 (16.18%) | 643 | 4 |
| Conditional sensitivity: HKSJ when k>2 and estimated tau²>0, otherwise Wald | 218 (5.45%) | 198 | 20 |

Among the 1,311 baseline-significant comparable analyses, 643 lose significance
under the modified procedure (49.05%). That is a different denominator from
647/4,000 and must not be interchanged with it. A changed CI/null classification
is not proof of an original error, a clinical reversal, or improved statistical
coverage. The modified procedure is an explicitly conservative sensitivity
variant, not an automatic RevMan default.

## Robustness checks

| Cohort | Comparable analyses | Modified-HKSJ changes | Conditional-rule changes |
|---|---:|---:|---:|
| All complete compatible analyses, including older versions/design flags | 4,072 | 667 (16.38%) | 230 (5.65%) |
| Highest available version, including design flags | 4,058 | 664 (16.36%) | 229 (5.64%) |
| Proposed primary cohort | 4,000 | 647 (16.18%) | 218 (5.45%) |
| Primary cohort with k>=3 | 2,558 | 376 (14.70%) | 218 (8.52%) |
| One analysis per review, selected by a hash independent of the results | 419 | 74 (17.66%) | 22 (5.25%) |

Across all 4,014 eligible primary inputs, treating every unavailable comparison as
either unchanged or changed bounds the modified-HKSJ rate at 16.12%–16.47% and
the conditional-rule rate at 5.43%–5.78%. These are deterministic missing-result
bounds, not confidence intervals.

The primary results are exact descriptive proportions in this fixed convenience
corpus. They are not estimates of prevalence across all Cochrane reviews. The
10,000-replicate resampling intervals are exploratory sensitivity summaries.
Study-label links join some reviews into components, including one with 87
reviews; common labels may also create false links. Component results therefore
do not certify trial identity or eliminate all dependence.

## Prior literature and contribution

A focused search on 5 December 2026 examined empirical Cochrane comparisons of
DL, REML, HKSJ, interval rules and sparse-data methods. This was a novelty check,
not a new systematic review of statistical-methods research.

| Primary source | Relevance and implication |
|---|---|
| [Thorlund et al., DOI 10.1002/jrsm.53](https://onlinelibrary.wiley.com/doi/10.1002/jrsm.53) | Compared estimator and distributional choices in 920 Cochrane primary-outcome meta-analyses. Method-dependent inference is already established. |
| [IntHout et al., 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4015721/) | Simulation and empirical HKSJ/DL comparison, including 689 meta-analyses. Their conditional percentage among significant findings has a different denominator from an overall discordance rate. |
| [Langan et al., 2015, DOI 10.1002/jrsm.1140](https://onlinelibrary.wiley.com/doi/10.1002/jrsm.1140) | Compared heterogeneity estimators in 12,894 Cochrane meta-analyses. This rules out first-ever and largest-comparison claims for the present work. |
| [Schulz et al., 2024, DOI 10.1002/jrsm.1748](https://onlinelibrary.wiley.com/doi/10.1002/jrsm.1748) | Large sparse-data reanalysis including one-stage models. The present inverse-variance comparison cannot establish which method has the best coverage or is universally preferable. |

The defensible contribution is transparent reuse of a fixed Cochrane-derived
benchmark, preserving compatible effect families, separating estimator from CI
choices, operationalising a current conditional rule, and documenting version,
rounding, design and dependence sensitivities. Cochrane reports that updated
random-effects methods were fully released in RevMan on 23 January 2025
([Statistical Methods Group newsletter](https://methods.cochrane.org/statistics/news/issue-5-february-2026-newsletter)).
This provides a contemporary rationale; it does not establish novelty by itself.

## Source documentation and the remaining input

[Cochrane's data package specification](https://documentation.cochrane.org/revman-kb/data-package-specification-249561249.html)
identifies the meaning of the exported fields and the applicability rules.
The [user guide](https://documentation.cochrane.org/revman-kb/data-package-user-guide-243761660.html)
explains the separate files and their use in statistical tools. The older
[meta package import implementation](https://github.com/guido-s/meta/blob/master/R/read.cdir.R)
also demonstrates the separate settings/data-row join across format versions.

To independently match the original downloads or reconstruct original published
analyses, the remaining input is the original Cochrane ZIPs, or at minimum the
companion `*-overall-estimates-and-settings.csv` files with review-version
identification. Settings contain the effect measure, units, confidence levels,
model and related options that are absent from the RDA data-row-only copy. The
extractor repository currently contains documentation rather than those originals.

The author has been asked where these files are stored. No source download,
original-settings check or independent human sign-off is recorded as completed
without evidence. The restricted benchmark manuscript can be drafted with these
limits stated; final flagship selection follows author review and independent
peer review. No PMC acceptance guarantee is made.
