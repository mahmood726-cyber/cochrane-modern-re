# Separating heterogeneity estimation from interval choice in binary meta-analysis—a project using a reproducible Cochrane-derived benchmark

Mahmood Ahmad

Author-review draft 1.9, 6 December 2026. Unpublished methodological research.

## Abstract

**Background:** When there is a change in a random-effects meta-analysis, this can reflect a different heterogeneity estimator, a different confidence interval (CI) procedure, or both of the above. First, these decisions may need a separate evaluation when interpreting the consequences of updated methods.

**Methods:** We have conducted a descriptive methodological study of the publicly available frozen Cochrane-derived corpus downloaded from the Cochrane website. Analysis identifiers have preserved review, comparison group and the outcome number. The primary cohort needed complete study-level numerical concordance with one odds-ratio or risk-ratio calculation. It used overall-analysis rows and the highest available review version. It excluded analyses with repeated study labels or design-footnote flags. We compared inverse-variance DerSimonian–Laird (DL)/Wald directly with restricted maximum likelihood (REML)/Wald, unmodified Hartung–Knapp–Sidik–Jonkman (HKSJ), modified HKSJ with a variance floor, and a conditional HKSJ/Wald rule. Our outcomes included interval exclusion of the null and interval-width ratios. The numerical results were then checked using a second implementation.

**Results:** Of the 21,288 source analysis keys, 4,014 analyses from 419 review identifiers were then entered into the primary cohort. Fourteen of the REML fits were unavailable, thus leaving 4,000 paired comparisons. Relative to DL/Wald, CI/null classification changed in 66 of the analyses with REML/Wald (1.65%), 596 with HKSJ (14.90%), 647 with the modified HKSJ (16.18%), and 218 with the conditional rule (5.45%). Holding the REML fixed, median interval-width ratios relative to Wald were then 1.51 for HKSJ and 2.20 for the modified HKSJ. Three unmodified HKSJ intervals had zero width. The version, design, study-count and one-analysis-per-review sensitivities were also examined. All the stored primary classification patterns were then reproduced independently.

**Conclusions:** In our selected benchmark, changing the confidence-interval procedure had a larger descriptive effect on the CI/null classification than just replacing DL with REML while retaining Wald intervals. The procedures are distinct choices and therefore should be named explicitly. These results are unable to establish statistical coverage, errors in original reviews, or changes in clinical conclusions.

**Keywords:** meta-analysis; random effects; heterogeneity; restricted maximum likelihood; Hartung–Knapp; reproducibility.

## Introduction

A random-effects meta-analysis often requires choices about the between-study variance as well as the uncertainty in the pooled effect. DerSimonian–Laird (DL) estimation with a normal/Wald confidence interval (CI) is a common combination.[^dl] However, a change to another procedure can alter the estimate, the interval calculation, or both. Therefore, interpreting a difference between the two bundled procedures as the effect of a single methodological update can obscure which decision produced the difference.

The distinction then has immediate relevance to contemporary review practice. The current Cochrane Handbook describes restricted maximum likelihood (REML) as the default heterogeneity estimator in RevMan and Wald as the default confidence-interval method. It then describes a prompt to consider Hartung–Knapp–Sidik–Jonkman (HKSJ) if there are more than two study results and the estimated between-study variance is positive.[^chapter] The unmodified HKSJ and the modification that floors the residual variance factor at one are different procedures. The latter deliberately prevents the factor from then reducing the estimated variance.[^modified]

The empirical sensitivity of random-effects methods is known. Thorlund and colleagues then compared alternative estimators and distributional assumptions in 920 Cochrane meta-analyses.[^thorlund] Langan and colleagues also examined five heterogeneity estimators in 12,894 Cochrane meta-analyses.[^langan] IntHout and colleagues combined simulations with an empirical HKSJ comparison in 689 meta-analyses.[^inthout] Then, more recently, Schulz and colleagues were able to compare conventional and one-stage methods in about 60,000 sparse-data meta-analyses.[^schulz] So a further empirical comparison therefore needs a specific, reproducible purpose rather than just a claim that method-dependent inference is a new discovery.

We have evaluated how heterogeneity estimation and interval choice separately affect results in a fixed Cochrane-derived binary benchmark. We have preserved a numerically compatible odds-ratio or risk-ratio family for each analysis. We have separated the procedures and examined interval widths alongside CI/null classification. We have also taken care to evaluate the consequences of review versions, flagged designs, small study counts, repeated outcomes within reviews, unavailable fits, and degenerate HKSJ intervals. The aim is to describe methodological sensitivity within this specific corpus and not to estimate an error rate in Cochrane reviews or identify what is universally the best method, as this is not our goal.

## Methods

### Design, source and analysis history

We carried out a retrospective, descriptive and methodological study using aggregate records from published reviews. The source data were downloaded directly from the Cochrane website, with the final update added to the repository on 8 April 2026, and the exported analysis-row files were converted to R serialised-data (RDA) format in the associated workflow. We have analysed the frozen public Pairwise70 snapshot at commit `c9115b3acde1a0c4df2834de3b57ce1f74322f85`.[^dataset] This contains 595 RDA files, 591 stable Cochrane CD identifiers and 108,732 data rows. This is a snapshot rather than an independently reconstructed search of all Cochrane reviews, and it defines the source population. It includes data from all the Cochrane data packages identified during the download and does not include older reviews without downloadable data packages.

Cochrane packages distinguish study-level analysis rows from overall estimates and analysis settings.[^package] Our converted rows are retained and are publicly inspectable. The original ZIPs and companion settings files were not available to us for this reanalysis, so consequently we do not claim to reproduce the original reviews' pooled-model settings or their pooled results. This, however, does not prevent us from applying explicitly specified methods to the retained study inputs.

Our analysis plan was amended after initial results and during data validation. The dated amendments record changes to comparison identifiers, effect-family selection, as well as source screening. The earlier code and superseded results remain in our repository. The study was not prospectively registered, and so its cohort decisions and analyses are exploratory. The reporting approach does provide the source, selection rules, outcomes and reproducible calculations expected for methodological research.[^reporting]

### Analysis construction and eligibility

Each of the candidate analyses was then identified by the source review version, analysis group and analysis number. This yielded 21,288 keys. The overall pooling included rows marked `OVERALL_ONLY` or `SUBGROUP_AND_OVERALL`. The `SUBGROUP_ONLY` rows were omitted. If the applicability column was absent, rows were interpreted as both subgroup and overall, which was consistent with the source specification. Unknown applicability values were not silently accepted.[^specification]

An analysis required at least two overall study rows with non-missing and unrepeated study labels and complete numerical compatibility of every included row with exactly one of the candidate odds-ratio (OR) or risk-ratio (RR) calculations used. Compatibility required agreement of the displayed effect and both limits with the calculated two-sided 95% study confidence interval. Our displayed values on a six-decimal grid were allowed a half-unit rounding interval together with a small floating-point allowance. The other stored values used an absolute tolerance of 10^-10 × (1 + absolute calculated value). This is an explicit computational compatibility criterion and does not represent recovery of an absent effect-measure label. The analyses that failed this criterion were outside this binary benchmark, and failure was not interpreted as an error in the source review.

After this, for each stable CD identifier we retained the highest available numeric publication suffix, without assuming it was the latest version on the Cochrane website. We have excluded analyses whose supplied footnotes contained terms suggesting clustering, crossover or paired designs, shared arms, or related sample-size adjustments. The complete pattern is provided in our Supplementary Methods. Such analyses were then retained in a sensitivity cohort. The screen is conservative but incomplete. The absence of a footnote flag does not certify independent parallel-group trials. Repeated study labels were then excluded from the primary cohort rather than resolved by an assumed covariance structure.

### Study effects and sampling variances

For each compatible analysis, unrounded log odds ratios or log risk ratios and their sampling variances were then reconstructed from the exported arm-level counts. If any of these four event/non-event cells was zero, then 0.5 was added to all four cells for the candidate calculation. For the risk ratio, this increases each arm denominator by a total of one. Rows with no events in both arms, or no non-events in both arms, were then not eligible for these OR/RR calculations. Each of the overall rows had to pass compatibility; an incompatible row was not simply dropped to make an analysis eligible. Fractional effective counts were permitted because supplied records may also contain adjustments. However, their presence was not treated as proof of an extraction error or proof that the underlying design adjustment was correct.

The same reconstructed study effects and variances were then supplied to every method within an analysis. Thus we have not combined results across different interventions or outcomes into an overall treatment effect. Continuous outcomes, clinical importance thresholds, Bayesian models and one-stage binomial models were outside the present scope.

### Heterogeneity and interval procedures

For study effects y_i with variances v_i, inverse-variance weights were w_i = 1/(v_i + estimated τ²), with pooled mean equal to the weighted mean and conditional variance equal to 1/sum(w_i). We compared five named procedures:

1. **DL/Wald:** DL heterogeneity estimation and a normal critical value.
2. **REML/Wald:** REML heterogeneity estimation and the same Wald interval.
3. **REML/HKSJ:** REML with the residual factor q = sum[w_i(y_i − pooled mean)²]/(k − 1) multiplying the conditional variance, and a t critical value with k − 1 degrees of freedom.
4. **REML/modified HKSJ:** the same calculation using max(1, q).
5. **Conditional HKSJ/Wald:** unmodified HKSJ when k > 2 and the REML τ² estimate was positive, and Wald otherwise.

The two HKSJ procedures themselves implement established formulas.[^modified2] The conditional rule then operationalises the Handbook prompt as a deterministic sensitivity analysis. It does not claim to emulate every RevMan option, user decision or default.[^chapter2] All four REML procedures shared one heterogeneity fit, pooled mean and study inputs. The historical code label `REML_HKSJ_PI` denotes the modified HKSJ procedure. Adding a prediction interval does not cause a confidence-interval classification change.

### Numerical implementation and validation

The models were fitted in R 4.5.0 with metafor 4.8-0. The exact sessions and software locks accompany the evidence.[^metafor] REML used tightened convergence criteria, a boundary likelihood check and a wide profile-grid comparison. However, if the grid identified a better likelihood basin, then the model was refitted with an additional starting value. Fits that remained inconsistent with the profile check or failed the convergence checks were retained as unavailable. No alternative heterogeneity estimator was silently substituted.

We used an independently written Python implementation with closed-form DL calculations and a scaled profile search with scalar optimisation for REML. Using this, we checked all 4,086 compatible analyses, including those outside the narrower primary cohort. The recorded comparison then covered 4,086 successful DL fits and 16,288 converged REML-derived procedure results. The tolerances were relative and absolute 10^-8 for DL, and relative 10^-6 plus absolute 10^-7 for REML. Our complete local software suite recorded 113 passing tests without failures or skips. These computational checks validate implementation agreement but not source-trial validity or statistical coverage.

For the manuscript's additional interval-width and point-estimate summaries, our independent Python equations were replayed on the same hash-verified inputs. The R failures remained unavailable. Every stored primary five-procedure classification pattern had to be reproduced before the new summaries were accepted. Thus our supplementary continuous summaries were generated by independent replay and not presented as a fresh R run.

### Outcomes and denominators

Our primary descriptive outcomes were changes in whether a two-sided 95% interval excluded the null, as well as changes in interval width. An interval excluded the null if its lower log limit was strictly above zero. It also excluded the null if its upper log limit was strictly below zero. An interval touching zero included the null. We have reported both directions of classification change and their common paired denominator. We have also reported losses among baseline-significant analyses using that explicitly different denominator.

Interval widths have been evaluated on the analysis scale, log odds ratio or log risk ratio. The ratios compare procedures within the same analysis. Medians and interquartile ranges summarise these dimensionless ratios. A zero-width interval in the numerator was retained as zero. A width ratio with a zero denominator was undefined and was omitted, with the number of available ratios reported. The absolute pooled log-effect differences describe changes in point estimates. These measures in themselves do not express clinical importance across unrelated outcomes.

We have examined raw HKSJ intervals with q = 0 as degenerate formula outputs. We retained them visibly in the main formula comparison and repeated classification summaries after excluding their analyses. We have not treated a zero-width HKSJ output as evidence of precise knowledge of an intervention effect.

### Sensitivity analyses and dependence

Cohort sensitivities have included all compatible versions and design flags; the highest available versions with flags retained; the primary cohort restricted to k ≥ 3; and one eligible analysis per CD identifier selected by ascending SHA-256 hash of its analysis identifier. This deterministic selection does not use a fitted result. We have also separated OR- and RR-compatible analyses and two-study versus larger analyses.

The primary fractions describe the fixed corpus exactly. The exploratory percentile resampling intervals used 10,000 replicates with seed 20261205, sampling CD identifiers as clusters and calculating the ratio of total changes to total paired analyses in each replicate. We also carried out an additional sensitivity that joined reviews sharing normalised study labels containing a year or trial-registration pattern into connected components. These labels were not independently verified trial identities. The component graph was constructed in the highest-version compatible cohort before restriction to the primary cohort. The component resampling may over-link reviews and may miss true shared trials and does not eliminate all dependence. We have also reported the unweighted mean of within-review change proportions.

For our unavailable REML comparisons, we calculated deterministic bounds by assuming that none or all would change classification. These are missing-result bounds and not confidence intervals. No hypothesis testing between the procedures, multiplicity-adjusted significance claim or population-wide prevalence inference was intended. Our prediction intervals were generated as an ancillary reproducibility output for k ≥ 3. We describe them in the supplement; their coverage was not evaluated.

## Results

### Cohort and numerical checks

Figure 1 shows the cohort construction. The complete OR/RR compatibility and label criteria retained 4,086 out of 21,288 source keys. Then selecting the highest available versions removed 14 analyses. Excluding 58 design-footnote-flagged analyses also reduced the number to 4,014 primary analyses from 419 CD identifiers. These were 306 OR-compatible and 3,708 RR-compatible analyses. Four review identifiers then had more than one available version. The exclusion combinations were supplied in the reproducible screening ledger. The unselected keys include other effect measures and analyses unsuitable for this benchmark.

Our median number of study rows was 3, with an interquartile range of 2–6 and a range of 2–66. There were 1,442 two-study analyses (35.92%). All the primary DL fits were available, with 14 REML fits unavailable, leaving 4,000 paired comparisons. The 14 unavailable fits were in the RR-compatible cohort. Among the paired analyses, 1,311 DL/Wald intervals excluded the null and 2,689 included it.

The full independent numerical check did not find any remaining discrepancies beyond tolerance. The maximum scaled REML discrepancy was 3.84 × 10^-8. During our development, it identified one different REML likelihood basin, with the corrected starting-value check resolving that case. This was retained as a regression example. The manuscript replay reproduced all stored primary classification patterns.

### Estimator and confidence-interval effects

Replacing DL with REML while retaining Wald intervals changed the CI/null classification in 66 out of 4,000 analyses (1.65%). Of these, 23 changed from excluding to including the null and 43 changed in the opposite direction (Table 1; Figure 2). Furthermore, with the same DL/Wald baseline, the counts were 596/4,000 (14.90%) for unmodified HKSJ, 647/4,000 (16.18%) for modified HKSJ, and 218/4,000 (5.45%) for the conditional rule.

Within the REML fit, replacing Wald with unmodified HKSJ changed the classification in 616 analyses. On the other hand, modified HKSJ changed the classification in 659 analyses. Applying the floor to unmodified HKSJ changed the classification in 279 analyses, which were all from excluding to including the null (Table 2). These paired transitions cannot be recovered by subtracting the overall percentages in Table 1. The sets of changing analyses overlap differently.

The modified HKSJ changed 643 out of the 1,311 baseline-significant analyses to nonsignificant (49.05%). It changed four of 2,689 baseline-nonsignificant analyses to significant (0.15%). The 49.05% conditional fraction carries a different denominator from the overall 16.18% discordance fraction. Our procedures produced 1,331, 951, 672 and 1,133 intervals excluding the null for REML/Wald, HKSJ, modified HKSJ and the conditional rule, respectively. These in themselves are classifications of newly calculated intervals. They are not counts of corrected clinical conclusions.

### Interval widths, point estimates and degenerate intervals

The median REML/Wald-to-DL/Wald width ratio was 1.00. The interquartile range was 1.00–1.00, rounded to two decimals, with 5th and 95th percentiles of 0.87 and 1.21. The median absolute pooled log-effect difference was below 10^-8. The 95th percentile was 0.046. Therefore, a small median difference did not imply identical results in every analysis.

Holding REML itself fixed, the median HKSJ-to-Wald width ratio was then 1.51 (interquartile range 1.13–3.02). The median modified-HKSJ-to-Wald ratio was 2.20 (1.34–6.48) (Table 3; Figure 3). The unmodified HKSJ intervals were then narrower than REML/Wald intervals in 602 out of 4,000 analyses (15.05%). The modified HKSJ intervals were wider in all 4,000 analyses, as expected from the floor and the t multiplier in this specific comparison. The intervals concerned the same REML pooled mean. These width changes do not reflect different pooled point estimates.

Three of the two-study analyses had q = 0 and zero-width unmodified HKSJ intervals. Two of them excluded the null under the literal formula despite the DL/Wald intervals including it. The third was a point interval at the null. The identifiers, the data-derived estimates and all five procedure outputs are supplied in Supplementary Table S4. After excluding these three analyses, unmodified HKSJ changed classification in 594 out of 3,997 analyses (14.86%), compared with 596/4,000 (14.90%) in the main formula comparison. The degenerate outputs were therefore visible but did not explain the overall pattern.

### Sensitivity analyses

The modified-HKSJ discordance fraction was 16.38% with all compatible versions and flagged designs. It was 16.36% after selecting the highest available versions, 16.18% in the primary cohort, 14.70% among primary analyses with k ≥ 3, and 17.66% using one analysis per review (Table 4). The corresponding conditional-rule fractions were 5.65%, 5.64%, 5.45%, 8.52% and 5.25%. The larger conditional fraction after excluding two-study analyses reflects the removal of 1,442 analyses in which this rule used Wald and then produced no classification changes against DL/Wald in this corpus.

The modified-HKSJ changes occurred in 46 out of 306 OR-compatible analyses (15.03%) and 601/3,694 paired RR-compatible analyses (16.27%). The conditional-rule changes occurred in 17/306 (5.56%) and 201/3,694 (5.44%). These subgroup descriptions do not test equality between effect families.

If none or all of these 14 unavailable REML comparisons changed classification, then the all-eligible primary modified-HKSJ fraction would lie between 647/4,014 and 661/4,014 (16.12%–16.47%). The conditional-rule bounds were 218/4,014 to 232/4,014 (5.43%–5.78%). Our exploratory review-cluster resampling interval for the modified-HKSJ fraction was 14.22%–18.10%, with the unweighted mean within reviews being 17.03%. Using label linkage yielded 304 resampling components within the primary analyses, including one component spanning 87 reviews in the candidate graph. The corresponding modified-HKSJ component-resampling interval was then 14.98%–18.50%. These intervals describe sensitivity to assumed clustering, not sampling from all Cochrane reviews.

## Discussion

### Principal findings

In this frozen binary benchmark, changing DL to REML while retaining Wald intervals changed CI/null classification much less frequently than changing to either of the two HKSJ procedures. The conditional rule gave a third, distinct result. The interval-width summaries show why classification counts alone are incomplete. The median REML/Wald-to-DL/Wald width ratio was close to one, whereas interval choice changed widths substantially, even though the REML pooled mean itself was held fixed. Unmodified HKSJ also produced narrower intervals in some analyses and three degenerate intervals.

The central practical finding, therefore, is the need to specify both parts of the procedure. A statement that a meta-analysis was updated to “modern random effects” does not identify the heterogeneity estimator, the residual variance adjustment, the critical distribution or the small-study rule. Our study results quantify these choices separately in a reproducible dataset. They do not justify, however, selecting the procedure that gives a preferred significance label.

### Relation to earlier work

Our direction of methodological sensitivity is consistent with earlier empirical comparisons, but our percentages are not directly interchangeable. Thorlund and colleagues varied estimators and distributional assumptions in primary-outcome analyses. Langan and colleagues focused on heterogeneity estimators.[^earlier] IntHout and colleagues reported losses among DL-significant findings, whereas our overall discordance denominator also includes analyses initially classified as nonsignificant.[^inthout2] Our 49.05% modified-HKSJ loss among DL-significant analyses should likewise not be directly compared with an overall discordance percentage or treated as a replication of their unmodified HKSJ procedure.

The variance floor can address the possibility of a small residual factor while producing more conservative intervals in this comparison.[^modified3] The larger loss of statistical significance does not establish superior coverage or better clinical decisions. Our data contain unknown true effects. Therefore, this empirical study cannot measure false-positive rates, false-negative rates or coverage. The sparse-data results reported by Schulz and colleagues also underline the broader importance of model choice, including one-stage approaches outside our comparison.[^schulz2]

This contribution is a transparent replication and extension with preserved numerical effect families, conditional-rule sensitivity, explicit denominator transitions, interval-width summaries and an auditable treatment of source selection and numerical failures. It is not a new estimator or the first empirical demonstration of method-dependent results.

### Implications for review authors and journals

We suggest that review authors should report the heterogeneity estimator and the exact interval procedure, including whether q is floored, as well as how two-study analyses are handled. For a sensitivity analysis, paired estimates and intervals are more informative than a headline percentage of changed significance labels. A change in classification near the null does not itself establish a meaningful change in the underlying intervention effect.

Journals assessing computational reproducibility can require stable source identifiers, preserved comparison/outcome keys, explicit failure records and executable calculations. Original data provenance and correct processing answer different questions. Downloading from a reputable source does not ensure that downstream grouping, scale handling or numerical optimisation is correct. These processing decisions were checked directly without treating the original Cochrane reviews as an error target.

### Strengths and limitations

Our strengths include a pinned source snapshot and preservation of comparison identifiers, row-level compatibility checks, the same study inputs across procedures, component-specific contrasts, explicit unavailable fits and a second implementation. Our additional replay reproduced all stored primary classification patterns before producing the continuous summaries. The version, design, small-study, one-per-review and clustering sensitivities also make several choices inspectable rather than hidden.

Several limitations constrain interpretation. First, source selection and the strict compatibility filter define a selected convenience corpus. Requiring complete agreement with a specified study-level interval may thus favour particular data configurations or conventions. The retained analyses represent 4,086 compatible keys before later restrictions, not all binary evidence in Cochrane. The numerical OR/RR classification does not recover missing setting labels. The original pooled-model settings were unavailable, and the original clinical conclusions were not reproduced.

Second, trial design, study identity, extraction against primary publications and risk of bias were not independently re-adjudicated, as they were beyond the remit of this analysis. A footnote screen cannot identify every shared control, correlated result or nonparallel design. Already adjusted fractional counts may thus remain. Analyses and outcomes within and across reviews are dependent. Hash selection and cluster sensitivities explore aspects of this dependence without proving independence.

Third, OR and RR inverse-variance approximations and the specified continuity correction have their own limitations. This especially applies to sparse data. The study neither compares every suitable estimator nor evaluates one-stage models. Method agreement is therefore not proof of statistical validity, and a conservative interval is not automatically preferable.

Fourth, this analysis is exploratory, with amendments after earlier results were inspected. The full cohort and all named procedures are reported, but dated amendments do not confer prospective registration. Fourteen REML failures remained, and deterministic bounds limit their possible effect on the reported descriptive fractions. They do not explain the causes in every setting. Finally, the threshold classifications, interval widths and point-estimate shifts were themselves methodological summaries. They do not establish treatment importance, certainty of evidence or the appropriate clinical recommendation.

## Conclusions

In a selected and reproducible Cochrane-derived binary benchmark, estimator replacement and confidence-interval choice produced different magnitudes and directions of change. Keeping Wald intervals while replacing DL with REML changed CI/null classification in 1.65% of paired analyses. Unmodified HKSJ, modified HKSJ and the conditional rule produced distinct larger fractions. The interval widths and degenerate outputs clarify the mechanisms behind these classifications. Transparent reporting should name the complete procedure and show paired sensitivity results while separating empirical discordance from statistical performance and clinical interpretation.

## Data and code availability

The source snapshot is available from [Pairwise70 at the pinned commit](https://github.com/mahmood726-cyber/Pairwise70/tree/c9115b3acde1a0c4df2834de3b57ce1f74322f85). The computational baseline is [cochrane-modern-re commit 51c5ed9](https://github.com/mahmood726-cyber/cochrane-modern-re/tree/51c5ed9a15f752e40f4d119370fb1cdf6ab6a0fc). The manuscript branch adds preparation scripts, machine-readable inventories, tables, vector figures and supplementary methods. File hashes identify the exact inputs; the frozen numeric-input SHA-256 is `ecd7a18b5310f2d2657a745dc71db13f3c28d2d8500489ca5f61032bdf63397a`. Code is distributed under the repository's MIT licence; source data are credited to the originating Cochrane reviews. The source package guidance describes data reuse.[^reuse]

## Declarations for author completion

This study used aggregate records from published reviews, accessed no individual participant records and recruited no participants. The author confirms that institutional ethics approval was not required for this use of published aggregate data.

Generative AI assistance was used to write programs, code the numerical checks and help prepare figures. The systems used were Claude Code and Codex. An initial AI-assisted draft supplied sections that were checked and rewritten by the author in their own words. Codex also assisted with transcription correction, language editing and manuscript preparation. The author confirms that all data used in the analyses underwent human verification and retains responsibility for the manuscript.

Affiliation, correspondence details, funding, competing interests and final contribution statements remain for the author to complete before submission. No independent human peer-review sign-off is asserted in this author-review draft.

## Tables and figures

### Table 1. Changes in CI/null classification against DL/Wald

| Procedure | Loss, n | Gain, n | Any change, n/N (%) |
| --- | --- | --- | --- |
| REML/Wald | 23 | 43 | 66/4,000 (1.65) |
| REML/HKSJ | 478 | 118 | 596/4,000 (14.90) |
| REML/modified HKSJ | 643 | 4 | 647/4,000 (16.18) |
| Conditional HKSJ/Wald | 198 | 20 | 218/4,000 (5.45) |

All procedures use the same paired study inputs. Loss means that an interval excluding the null under DL/Wald includes it under the comparator. Fourteen REML comparisons are unavailable; the denominator here is 4,000. Percentages describe this selected corpus.

### Table 2. Component-specific changes in CI/null classification

| Paired contrast | Loss, n | Gain, n | Any change, n/N (%) |
| --- | --- | --- | --- |
| DL/Wald to REML/Wald | 23 | 43 | 66/4,000 (1.65) |
| REML/Wald to REML/HKSJ | 498 | 118 | 616/4,000 (15.40) |
| REML/Wald to REML/modified HKSJ | 659 | 0 | 659/4,000 (16.48) |
| REML/HKSJ to REML/modified HKSJ | 279 | 0 | 279/4,000 (6.97) |
| REML/Wald to Conditional HKSJ/Wald | 202 | 4 | 206/4,000 (5.15) |

Loss and gain are defined relative to the first named procedure. REML contrasts share the identical fitted mean and heterogeneity estimate. The modified-HKSJ floor changes 279 classifications relative to raw HKSJ; this is not the difference between their separate discordance counts against DL/Wald.

### Table 3. Within-analysis interval-width ratios

| Numerator / denominator | Defined ratios, n | Median (IQR) | 5th–95th percentile |
| --- | --- | --- | --- |
| REML/Wald / DL/Wald | 4000 | 1.00 (1.00–1.00) | 0.87–1.21 |
| REML/HKSJ / REML/Wald | 4000 | 1.51 (1.13–3.02) | 0.63–6.48 |
| REML/modified HKSJ / REML/Wald | 4000 | 2.20 (1.34–6.48) | 1.11–6.48 |
| REML/modified HKSJ / REML/HKSJ | 3997 | 1.08 (1.00–1.51) | 1.00–5.61 |
| Conditional HKSJ/Wald / DL/Wald | 4000 | 1.00 (1.00–1.23) | 0.99–2.16 |

Widths are measured on the log OR or log RR scale and compared within each analysis. Ratios are dimensionless. Three raw-HKSJ widths are zero; ratios with these as the denominator are undefined, leaving 3,997 modified/raw-HKSJ ratios. Continuous summaries come from the independent replay, which reproduced every frozen primary classification pattern. IQR, interquartile range.

### Table 4. Cohort sensitivity analyses

| Cohort | Paired N | Modified HKSJ, n (%) | Conditional rule, n (%) |
| --- | --- | --- | --- |
| All compatible versions and design flags | 4072 | 667 (16.38) | 230 (5.65) |
| Highest versions, including design flags | 4058 | 664 (16.36) | 229 (5.64) |
| Primary cohort | 4000 | 647 (16.18) | 218 (5.45) |
| Primary with k ≥ 3 | 2558 | 376 (14.70) | 218 (8.52) |
| One analysis per review | 419 | 74 (17.66) | 22 (5.25) |

All classification changes use the newly calculated DL/Wald baseline. Cohorts overlap and are sensitivity analyses, not independent replications. One analysis per review is selected by an outcome-independent identifier hash.

### Figure 1. Construction of the source-compatible binary benchmark. Excluded keys are outside the defined benchmark and are not classified as erroneous reviews.

![Figure 1. Construction of the source-compatible binary benchmark. Excluded keys are outside the defined benchmark and are not classified as erroneous reviews.](figures/figure_1_cohort_flow.svg)

### Figure 2. Directed CI/null classification changes against DL/Wald. All bars use denominator 4,000. Colours distinguish loss and gain of null exclusion.

![Figure 2. Directed CI/null classification changes against DL/Wald. All bars use denominator 4,000. Colours distinguish loss and gain of null exclusion.](figures/figure_2_directed_changes.svg)

### Figure 3. Within-analysis interval-width ratios. Boxes show quartiles and medians; whiskers show the 5th and 95th percentiles. The reference line is one. Each contrast uses the specified denominator procedure and the same study inputs; widths are on the log-effect scale.

![Figure 3. Within-analysis interval-width ratios. Boxes show quartiles and medians; whiskers show the 5th and 95th percentiles. The reference line is one. Each contrast uses the specified denominator procedure and the same study inputs; widths are on the log-effect scale.](figures/figure_3_interval_widths.svg)

[^dl]: Rebecca DerSimonian and Nan Laird, “Meta-analysis in clinical trials,” Controlled Clinical Trials 7, no. 3 (1986): 177–188, https://doi.org/10.1016/0197-2456(86)90046-2.
[^chapter]: J. J. Deeks, J. P. T. Higgins, D. G. Altman, J. E. McKenzie, A. A. Veroniki and M. Simmonds, eds., “Chapter 10: Analysing data and undertaking meta-analyses,” Cochrane Handbook for Systematic Reviews of Interventions, updated November 2026, section 10.10.4.4, https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-10 (accessed 6 December 2026).
[^modified]: Christian Röver, Guido Knapp and Tim Friede, “Hartung-Knapp-Sidik-Jonkman approach and its modification for random-effects meta-analysis with few studies,” BMC Medical Research Methodology 15 (2015): 99, https://doi.org/10.1186/s12874-015-0091-1.
[^thorlund]: Kristian Thorlund, Jørn Wetterslev, Tahany Awad, Lehana Thabane and Christian Gluud, “Comparison of statistical inferences from the DerSimonian–Laird and alternative random-effects model meta-analyses: an empirical assessment of 920 Cochrane primary outcome meta-analyses,” Research Synthesis Methods 2, no. 4 (2011): 238–253, https://doi.org/10.1002/jrsm.53.
[^langan]: Dean Langan, Julian P. T. Higgins and Mark Simmonds, “An empirical comparison of heterogeneity variance estimators in 12,894 meta-analyses,” Research Synthesis Methods 6, no. 2 (2015): 195–205, https://doi.org/10.1002/jrsm.1140.
[^inthout]: Joanna IntHout, John P. A. Ioannidis and George F. Borm, “The Hartung-Knapp-Sidik-Jonkman method for random effects meta-analysis is straightforward and considerably outperforms the standard DerSimonian-Laird method,” BMC Medical Research Methodology 14 (2014): 25, https://doi.org/10.1186/1471-2288-14-25.
[^schulz]: Maxi Schulz, Malte Kramer, Oliver Kuss and Tim Mathes, “A re-analysis of about 60,000 sparse data meta-analyses suggests that using an adequate method for pooling matters,” Research Synthesis Methods 15, no. 6 (2024): 978–987, https://doi.org/10.1002/jrsm.1748.
[^dataset]: Mahmood Ahmad, Pairwise70, GitHub data repository, commit c9115b3acde1a0c4df2834de3b57ce1f74322f85, https://github.com/mahmood726-cyber/Pairwise70/tree/c9115b3acde1a0c4df2834de3b57ce1f74322f85.
[^package]: Cochrane, “Data package user guide,” RevMan Knowledge Base, https://documentation.cochrane.org/revman-kb/data-package-user-guide-243761660.html (accessed 6 December 2026).
[^reporting]: Mohammad Hassan Murad and Zhen Wang, “Guidelines for reporting meta-epidemiological methodology research,” Evidence-Based Medicine 22, no. 4 (2017): 139–142, https://doi.org/10.1136/ebmed-2017-110713.
[^specification]: Cochrane, “Data package specification,” RevMan Knowledge Base, https://documentation.cochrane.org/revman-kb/data-package-specification-249561249.html (accessed 6 December 2026).
[^modified2]: Röver, Knapp and Friede, “Hartung-Knapp-Sidik-Jonkman approach,” equations 7–11.
[^chapter2]: Deeks et al., “Chapter 10,” section 10.10.4.4.
[^metafor]: Wolfgang Viechtbauer, “Conducting meta-analyses in R with the metafor package,” Journal of Statistical Software 36, no. 3 (2010): 1–48, https://doi.org/10.18637/jss.v036.i03.
[^earlier]: Thorlund et al., “Comparison of statistical inferences”; Langan, Higgins and Simmonds, “An empirical comparison.”
[^inthout2]: IntHout, Ioannidis and Borm, “The Hartung-Knapp-Sidik-Jonkman method.”
[^modified3]: Röver, Knapp and Friede, “Hartung-Knapp-Sidik-Jonkman approach.”
[^schulz2]: Schulz et al., “A re-analysis of about 60,000 sparse data meta-analyses.”
[^reuse]: Cochrane, “Data package user guide.”
