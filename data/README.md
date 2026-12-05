# Inputs and provenance

The canonical reanalysis reads `.rda` files from a pinned Pairwise70 checkout:
`mahmood726-cyber/Pairwise70@c9115b3acde1a0c4df2834de3b57ce1f74322f85`.
There are 595 files in that checkout. Each file is hashed into the run manifest.

The analysis key is **(review filename, Analysis.group, Analysis.number)**.
`Analysis.number` alone is not unique within a review. The new code does not
rely on MetaAudit's historical grouping or any reproduction-status classification.
Unused input columns sometimes contain zero placeholders. The type screen uses
positive event counts or positive SDs; ambiguous cases are logged, not guessed.
This is an audit heuristic requiring source confirmation, not validated metadata.

Binary data are deliberately reconstructed as common log odds ratios. A .5
continuity correction is added to all four cells of a study with any zero cell.
Both-zero and both-all-event studies are uninformative for this OR construction
and excluded. Continuous data are reconstructed as mean differences and remain
exploratory until common units and compatible designs are verified. GIV inputs
have unknown scale and are included only in the broad diagnostic cohort.

The screened cohorts exclude analyses with invalid or uninformative rows, repeated
or missing study labels, mixed input signals, unverified GIV scales, or fewer than
two usable rows. Repeated labels are not allegations of error: multiple arms and
subgroups can be legitimate, but their dependence needs a design-aware analysis.

`mid_lookup.yaml` is empty: no clinical threshold is validated. Original values
and their unsupported citations are preserved in the historical archive for audit.
