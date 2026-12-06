# Changelog

## [2026-12-06 manuscript — unreleased]

- Prepare the complete author-review manuscript, supplementary methods and editorial handoff.
- Rebuild the frozen source-compatible inputs and reproduce every primary classification pattern.
- Add continuous interval-width and point-estimate summaries, effect-family/study-count strata and explicit zero-width HKSJ sensitivity.
- Add self-contained Word export, publication figures, machine-readable tables and a primary-analysis inventory.
- Replace the historical dashboard with the current unpublished-study overview.
- Add four cross-artifact scientific consistency checks; 24 manuscript/source-audit tests pass locally.


## [2026-12-05 source checks — unreleased]

- Add full source-row numerical compatibility and export-rounding checks.
- Follow official Cochrane applicability defaults and overall-row selection.
- Resolve duplicate review versions and add design/dependence sensitivities.
- Preserve compatible OR/RR families for the proposed binary manuscript.
- Check every compatible analysis with an independently written optimizer.
- Fix a REML local-likelihood-basin case using a profile-guided additional start.
- Retain explicit failures, directed denominators, missing-result bounds and provenance limits.
- Document prior literature and replication/extension scope without first-ever claims.


All notable changes to `cochrane-modern-re` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [2026-12-05 scientific repair — unreleased]

- Treat the manuscript as unpublished, as confirmed by the author.
- Replace analysis-number-only grouping with review + comparison group + outcome number.
- Detect exported zero placeholders; audit all files, analyses and numeric rows.
- Exclude invalid, repeated-label, subgroup-only and ambiguous inputs from screened cohorts.
- Add raw HKSJ and conditional-guidance sensitivities alongside DL, REML/Wald and modified HKSJ.
- Validate method identifiers, finite inputs, result cardinality and CI bounds.
- Disable unvalidated clinical MIDs and reproduction-status associations.
- Withdraw the old 8.2% headline and archive draft text and tables.
- Add independent Python numerical checks, review-cluster diagnostic intervals and full-corpus CI.
- See paper/SCIENTIFIC_REPAIR_REPORT.md for actual evidence and unresolved scientific checks.

## Historical implementation notes (superseded; not current claims)

## [Unreleased]

### Added
- End-to-end analytical pipeline: loader → 4 methods (DL / REML_only / REML+HKSJ+PI / bayesmeta_HN) → 3-tier flip classifier → stratified aggregator → static HTML dashboard.
- Heuristic outcome-code mapper (`src/outcome_mapper.py`) for Tier 3 MID flip classification.
- MID lookup table (`data/mid_lookup.yaml`) covering 15 cardiology-focused outcomes + Cohen d = 0.2 SMD fallback.
- HKSJ Q/(k−1) floor enforcement (documented deviation from raw `metafor::rma(..., test="knha")`).
- Independent numerical validation harness (`src/validation.py` + `scripts/validation_reference.R`) at 1e-6 tolerance.
- CI: fast + slow + release tiers via GitHub Actions.
- Sentinel pre-push hook with BLOCK=0 scan at first install.
- Manuscript skeleton (`paper/manuscript.md`) targeting Research Synthesis Methods.
- Non-reproducible-subset results pinned in `paper/tables/non_reproducible/`.

### Known issues / deferred
- Full-corpus bayesmeta run deferred (~4 hrs compute); deterministic full-corpus is in progress.
- MID table coverage is ~10% of Cochrane outcomes — widen the mapping for higher Tier 3 coverage in v0.2.
- PET-PEESE and Copas publication-bias methods are out of scope for v0.1 (planned for follow-on paper).

## [0.1.0] — TBC (target: end 2026-Q2)

Initial demonstrator release. Headline results:

**Full corpus (6,386 loadable MAs from 7,545 parsed):**
- **Tier 1 significance flip (DL → REML+HKSJ+PI): 8.2%** (514 / 6,305 comparable)
- **Tier 2 direction flip: 0.6%** (36 / 6,305)
- **Tier 3 clinically-important flip: 3.9%** (27 / 688 MID-available subset)
- Deterministic-method convergence: 98.7% (REML_HKSJ_PI)

**Non-reproducible subset (680 MAs), 2× higher sensitivity:**
- Tier 1: 15.7%, Tier 2: 1.3%, Tier 3: 1.6% on MID-available

**Most-sensitive stratum:** continuous, k<5, non-reproducible = 23.3% Tier-1 flip rate (vs 1.8% for binary k≥20 reproducible).

**Bayesian comparator:** deferred to overnight run (~3 hrs compute at corpus scale).

Companion paper in preparation for Research Synthesis Methods.

### Numerical validation follow-up, 5 December 2026

The first independent Python check found 36 REML-related interval discrepancies,
mostly caused by near-zero optimizer residue selecting HKSJ in the conditional
sensitivity. REML precision and the constrained zero boundary are now checked
explicitly, and all inference variants share one REML fit. Numerical stability
warnings produce failures. The earlier mismatch report is archived transparently;
the final check is recorded under validation/2026-12-05/.

The compatibility loader now uses the corrected constructor as well. Its helpers
no longer require MetaAudit, and unvalidated atlas labels cannot re-enter results.
The six-review integration snapshot changes from 37 pooled groups to 90 distinct
analysis keys; the snapshot is reviewed and tests cannot silently regenerate it.
Historical headline-rate regression snapshots are archived, not used as acceptance
criteria for the corrected analysis. The fully provisioned local suite passes
103 tests, including the real-corpus integration and Bayesian helper checks.

The first remote slow-tier job exposed an environment issue: `--vanilla` correctly
skips project startup profiles, so restored renv packages were not visible in the
R subprocess. Both CI workflows now export the restored library paths explicitly
via R_LIBS_USER, and preflight uses the same profile-free startup as the methods.
The original failed run is retained in Actions history; it is not called passed.
