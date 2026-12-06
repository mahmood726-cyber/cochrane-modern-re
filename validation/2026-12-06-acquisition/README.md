# Source acquisition chronology

Checked 6 December 2026, following the author’s suggestion to inspect the latest review and repository history.

The 595-file analytical snapshot was assembled in stages. It cannot be described as a single download on 4 March 2026.

| Record | Date | Evidence |
|---|---|---|
| Initial 501 RDA files | 22 October 2025 | [Initial data commit](https://github.com/mahmood726-cyber/Pairwise70/commit/cdc933f739307a57340a377c7c68a1815476f825) |
| Latest review among the 94 additions: CD014221.pub2, Antibiotic treatment for low back pain, radicular pain, or both | 7 April 2026 | [Cochrane publication date](https://www.cochrane.org/evidence/CD014221_can-antibiotics-help-improve-low-back-pain-radicular-pain-pain-radiating-down-leg-lower-back-or-both) |
| Addition of 94 RDA files, taking the corpus from 501 to 595 | 8 April 2026, 04:38:25 UTC | [Data-update commit](https://github.com/mahmood726-cyber/Pairwise70/commit/de39438e7663ab0e593b7109c0133256823fd0b7) |

The update commit explicitly describes an April 2026 incremental update from the Cochrane Library: 99 reviews scraped, 96 downloaded and 94 new pairwise analysis-row datasets converted. These are the commit’s recorded process counts, not a new reconstruction of the download run.

Comparison of Git trees establishes that all 501 original RDA blob hashes are unchanged in the pinned snapshot and that the only data-file changes are the 94 additions in the April update. This places the newer source acquisition after the initial corpus. The latest review date was obtained by checking the exact DOI publication metadata for the additions: 93 from Crossref’s publisher-deposited records, with one exact-DOI lookup absent there and resolved on the Cochrane review page. The accompanying CSV lists all 94 results and their source URLs. The latest date was separately confirmed on Cochrane’s own website.

The evidence supports **7–8 April 2026 as an inferred final download window**. It does not turn the commit timestamp into an original download timestamp. The manuscript therefore states the exact, directly documented fact: **the final update was added to the repository on 8 April 2026**. Earlier downloads remain represented by the initial 501 files. The frozen analysis still uses commit `c9115b3acde1a0c4df2834de3b57ce1f74322f85`.

No original ZIP download, trial extraction or statistical rerun was required for this chronology check. The analytical data, eligibility decisions, estimates and results are unchanged. The date inventory does not assert a census of every downloadable Cochrane review.

The archived Cochrane listing in the extractor repository contains a latest displayed review date of 20 October 2025. This is consistent with the initial 22 October 2025 commit but pertains to the earlier collection; it does not date the subsequent April update.

Reproduction uses `git ls-tree -r` for the initial and pinned commits, `git diff-tree --no-commit-id --name-only -r` for the update, and review publication dates linked in the CSV. The 93 Crossref matches were obtained from the journal’s electronic ISSN 1465-1858 with publication dates between 20 October 2025 and 8 April 2026. CD015151.pub2 was confirmed as 9 December 2025 on Cochrane.
