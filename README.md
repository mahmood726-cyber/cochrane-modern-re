# cochrane-modern-re

**Unpublished working study — scientific repair in progress (5 December 2026).**
The author confirmed it is unpublished. Website publication metadata must not be
used as evidence of publication. The historical draft and 8.2% headline are
withdrawn from active reporting pending a rebuilt analysis and source validation.

## Why the original results cannot be reused

The old loader grouped by `Analysis.number` alone. In this corpus the number can
restart under `Analysis.group`, so distinct comparisons were merged. It also
identified data types from nonmissing fields even where exporters used zeros in
unused numeric columns. The new construction keys review, group **and** number,
logs all exclusions, and screens repeated study labels and invalid inputs.

The original review's effect measure and model are not fully encoded in these
inputs. A common OR/MD comparison cannot establish how many published Cochrane
conclusions would change. The old clinical MID claims and reproduction-status
associations are withheld. Bayesian analysis is outside the repaired analysis
because outcome-specific prior scales have not been justified.

See [the repair report](paper/SCIENTIFIC_REPAIR_REPORT.md) for completed checks,
actual rerun results and remaining requirements. No submission-ready manuscript
is claimed. Historical content is retained under `paper/archive/2026-12-05/`.

## Canonical reanalysis

Python >=3.11, `metafor` 4.8-0 and `jsonlite` are required. The recorded diagnostic
run uses R 4.5.0; the older `renv.lock` requests R 4.5.2 and jsonlite 2.0.0.
The exact diagnostic session and package versions are recorded with the outputs;
replay in the lockfile environment remains a release requirement.

```bash
pip install -e '.[dev]'
git clone https://github.com/mahmood726-cyber/Pairwise70.git external/Pairwise70
git -C external/Pairwise70 checkout c9115b3acde1a0c4df2834de3b57ce1f74322f85
python analysis/05_audited_reanalysis.py --data-dir external/Pairwise70/data --out-dir outputs/audit_2026-12-05_final
python scripts/independent_numeric_check.py outputs/audit_2026-12-05_final
pytest -q
```

The canonical analysis does not require MetaAudit or reproduction-status labels.
Older `analysis/01`–`04` scripts and the legacy loader are retained for historical
inspection; the compatibility loader now delegates to the corrected corpus construction. They are
not the release path for the repaired study.

Outputs contain a SHA-256 corpus manifest, per-analysis exclusions, per-row effect
inputs, method results and failures, directed significance transitions, diagnostic
review-cluster bootstrap intervals (10,000 replicates, fixed seed), exact software
session information, and an unsigned source-check queue. Repeated trial use across
reviews is not resolved by clustering on review alone. The convenience sample
does not support prevalence estimates for all Cochrane reviews.

## Explicit methods

All comparisons use identical constructed study inputs within an analysis:

- `DL`: DerSimonian–Laird heterogeneity, normal/Wald 95% CI.
- `REML_only`: REML heterogeneity, normal/Wald 95% CI.
- `REML_HKSJ`: REML, unmodified HKSJ, t critical value with k−1 df.
- `REML_HKSJ_PI`: historical label for REML with modified HKSJ variance factor
  max(1,q), where q=sum(w*(yi−mean)^2)/(k−1). It is a sensitivity variant.
- `REML_guidance`: exploratory rule selecting unmodified HKSJ if k>2 and estimated
  tau²>0, and Wald otherwise. This operationalises a prompt described in current
  Cochrane guidance; it does not reproduce an automatic RevMan default or every
  option in RevMan.

Prediction intervals are reported for k>=3 with the same multiplier and pooled
variance as the corresponding CI. PI availability is a reporting choice, not a
claim of reliable coverage for very small k. A significance transition is a
change in whether a 95% CI includes zero, not proof of error or clinical reversal.

References: [Cochrane Handbook, chapter 10](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-10),
[metafor rma documentation](https://wviechtb.github.io/metafor/reference/rma.uni.html).

## Licence

MIT for the code; see LICENSE. Record and verify the source corpus's provenance
and applicable reuse terms before any archival release. No DOI is asserted.

The repaired REML fit uses an absolute Fisher-scoring threshold of 1e-10 and up
to 1,000 iterations. The constrained tau²=0 boundary is checked against the fitted
restricted likelihood and the likelihood score at zero; only floating-point
roundoff is allowed in that comparison. This avoids using optimizer residue as
observed heterogeneity in the conditional sensitivity rule. All inference variants
share the same fitted REML model within an analysis.

R subprocesses use `--vanilla`. When using a restored renv library, expose its
library paths through `R_LIBS_USER` before invoking Python; the CI workflows do
this explicitly. Restoring renv alone does not make project libraries visible to
a profile-free subprocess. Preflight tests use the same profile-free startup.
