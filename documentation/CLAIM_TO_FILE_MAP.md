# Guide to the paper’s figures, tables and analyses

This index follows the Round 1 manuscript. Earlier study notes inside the ZIPs use their original numbering. Paths below refer to the [table and figure inputs](../results/tables/), [verification scripts](../code/) and [archived records](../data/). Archive paths are relative to `Evidence.zip` unless marked `I3F_controls.zip`.

The [verification guide](REPRODUCTION_BOUNDARIES.md) distinguishes archived recounts (L1), replay with cached inputs (L2) and regeneration from municipal GIS layers (L3).

## Figures

| Paper Item | Content | Archive / Table Source | Verification | Level |
|---|---|---|---|---|
| **Fig. 1** | Baytown cell 41 map, 11-path topology, 12-check curve | `results/tables/panels.json`, `baytown.json` | `code/check_baytown.py` | L1 |
| **Fig. 2** | Gap geometries: Austin `19_30`, Baytown 41, Bakersfield 3 | `results/tables/austin_19_30.json`, `panels.json` | Plot geometry inputs | L1 |
| **Fig. 3** | I3F replay on Baytown cell 41 before/after check 7 | `Evidence.zip/planners/wide.py`, `filter18/policy18.py` | `code/check_baytown.py` (proofs) | L1 / L2 |
| **Fig. 4** | Bakersfield route `51->109`, contrasts, residual gaps | `bakersfield.csv`, `effects.csv`, `layered.csv`, `by_gap.csv` | `verify26.py` | L1 |
| **Fig. 5** | `I2F - A3F` (shared=1) pooled and per-register CIs | `matched.csv`, `matched_sensitivity.csv` | `code/verify_regions.py` | L1 |
| **Fig. 6** | Prop. 1 example, `I3F - I3` forest plot, Baytown sweep | `filter.csv`, `sweep.csv`, `filter18/structure.csv` | `verify26.py` | L1 |

## Tables

Table 1 groups eight registers into seven rows. The first row combines three registers, and both Austin studies use the same 587 cells. For Table 4, the pattern rows in [workloads.tex](../results/tables/manuscript_refs/workloads.tex#L31-L38) are the input to [check 7](../code/verify_regions.py#L173-L184). This clarifies the `rows_joint.tex` entry in Table S1 of the original supplement. [rows_joint.tex](../results/tables/rows_joint.tex) supplies the pooled contrasts used in the text.

| Table | Comparison | Manuscript input | Source in `Evidence.zip` | Offline check |
|---|---|---|---|---|
| 1 | Study design and cell counts | [Design](../results/tables/manuscript_refs/design.tex#L3-L20) | `filter18/structure.csv`, [protocols](DATA_SOURCES_AND_PROTOCOLS.md) | [5, cell counts](../code/verify_supplementary_tables.py#L26-L42) |
| 2 | Proofs, disjoint proofs and hits after 12 checks | [Policies](../results/tables/rows_full.tex) · [TF](../results/tables/rows_tf.tex) | `joint19/by_mask.csv`, `tfilter26/results.csv` | 13, 14 |
| 3 | Proofs after six shared checks, including X vs. H in Bakersfield | [Omission patterns](../results/tables/rows_masks.tex) | `joint19/`, `prospective/` | 13 |
| 4 | Gains over A2F and filtered interaction by pattern | [Pattern gains](../results/tables/manuscript_refs/workloads.tex#L31-L38) | `joint19/by_mask.csv`, `joint19/spatial.csv` | [7](../results/reference_logs/verify_regions.log), [14, pooled](../results/reference_logs/verify_interaction.log) |
| 5 | Net proofs by remaining hits after six shared checks | [Remaining hits](../results/tables/rows_gaps.tex) | `joint19/comparisons.csv` | 13 |
| 6 | I2F minus A3F on maps with and without separated requests | [Map groups](../results/tables/rows_structure.tex) | `structure26/structure.csv` | 13 |
| 7 | Path scores and weight updates relative to I3F | [Scoring](../results/tables/rows_scoring.tex) · [Full update](../results/tables/rows_update.tex) | `synergy26/effects.csv`, `trackB25/main_bf_records.json.gz` | 12, 13 |
| 8 | Earlier tests in Beaverton, Kamloops and Virginia Beach | [Unfiltered comparisons](../results/tables/rows_earlier.tex) | `new/`, `guard/`, `external/` | 13 |
| 9 | Delayed entry in Austin, with wins, ties and losses for I3F vs. I3 | [Austin counts](../results/tables/rows_dates.tex) | `austin14/`, `austin16/adj.gz`, `filter18/austin.gz` | 13, [15](../results/reference_logs/verify_austin.log) |

## In-Text Analyses and Theory

| Section / Claim | Key Values | Archive File and Script | Level |
|---|---|---|---|
| **Thm. 1** (NP-hardness) | Maximum Coverage reduction, DAG, unit cost | Proof in paper Sec. 3.1 | Proof |
| **Prop. 1** (Multi-outlet risk) | Bound `sum(\|O*(s)\| - \|O_t(s)\|)`, tight in Fig. 6a | Proof in Sec. 4.3, `filter18/structure.csv` | Proof / L1 |
| **Thm. 2** (`Theta(B)` feedback) | Unique two-gap routes, independent pipe presences, known directions, exact marginal weights and a paid shared first check. Tree bounds for `B=6, 8, 12, 20, 40` | Proof in Sec. 4.5, `verify_supplementary_tables.py` | Proof / L1 |
| **Sec. 4.4** (Nomination checks) | 4,000 states on 2,000 small graphs match | `planners/test_span.py`, `test_span_one.py` | L1 |
| **Sec. 5.2** (Sharing efficiency) | 90.8% scans cut, 1.39x median / 2.11x total, P95 `7.615 -> 2.572 ms` | `I3F_controls.zip/timing.json.gz`, `code/verify_timing.py` | L1 (L2 replay) |
| **Sec. 5.2** (Austin entropy) | `H` 3,259, `T` 2,696, Entropy 2,226, Hit-first 355 | `Evidence.zip/v6/austin.csv`, `v6/austin.py` | L1 |
| **Sec. 5.2** (Missed shared paths) | Exclusive 2-hit groups: `I3F` 857/290, `TF` 285/114 | `code/verify_nominations.py` (209/56 nominations need L2) | L1 / L2 |
| **Sec. 5.3** (Bakersfield test) | X minus H after six shared checks. Uniform +221, connected −25. Contrast 17.08 [12.00, 22.66] per 100 pairs | `Evidence.zip/prospective/` | L1 |
| **Sec. 5.4** (Single-extension bounds) | Pooled `+447/+656`, per-pattern `+230/+396`, map oracle `-671/-5` | `bounds24.py`, `code/verify_supplementary_tables.py` | L1 |
| **Sec. 5.4, p. 9** (Span by depth) | Off `+196/+325`, on `+247/+377`, paired change `+51/+52` | `joint19/` proof records, `rows_full.tex`, `manuscript_refs/sharing.tex`, [check 14](../code/verify_interaction.py) | L1 |
| **Sec. 5.4** (Outside Chesterfield) | `I3F-A2F` +74 proofs (4.72 [−1.16, 11.20] per 100 maps), interaction +57 (3.64 [0.50, 7.08] per 100 maps) | `code/verify_regions.py` | L1 |
| **Sec. 5.4** (Geometry detector) | AUC `0.774 / 0.907` (unif vs conn), vs `I3F` `-479 / -442` | `geometry26/choice.csv`, `geometry26/check.py` | L1 |
| **Sec. 5.5** (I3F feedback) | `Once/Blind/Adaptive` on 12,904 maps, 1,473 and 883 subset | `I3F_controls.zip/feedback.json.gz`, `code/verify_feedback.py` | L1 (L2 replay) |
| **Sec. 5.5** (X vs T and handoff) | Main `+1,073 / +311 / +478`, 3-6 gap subset `339`, `XT8-HT8 = +45` | `own/scores.gz`, `handoff26/paired.csv` | L1 |
| **Sec. 5.5** (San José X-T) | Uniform draws 7-8 (`+33, +39, +66`) and 9-10 (`-24, -2, +59`) | `trackB25/new_reversal.csv`, `rep_reversal.csv` | L1 |
| **Sec. 5.6** (Update controls) | Both − Outdegree − Incident + I3F after one shared check. Main +221 (draw 1), −12 (draw 2). Bakersfield +18 | `synergy26/effects.csv`, `trackB25/fullunified.csv` | L1 |
| **Sec. 5.7, p. 10** (Austin, I3F minus T) | Refreshed `+20/−34`, fixed `+29/−11` for one/six shared checks | `austin14/controls.gz`, `austin14/planners.gz`, `austin16/adj.gz`, `filter18/austin.gz`, [check 15](../code/verify_austin.py) | L1 |

## Span and depth with and without filtering

[Check 14](../code/verify_interaction.py) uses one shared check, fixed weights A and own lists. The first two rows show how much the joint gain exceeds the sum of the gains from extending span and depth separately. In both panels, the 95% interval for the paired change in interaction includes zero. Rates are per 100 maps.

| Inlet filter | Main, 7,144 maps | Rate [95% CI] | Bakersfield, 5,760 maps | Rate [95% CI] |
|---|---:|---:|---:|---:|
| Off | +196 | 2.74 [0.75, 4.78] | +325 | 5.64 [3.24, 8.21] |
| On | +247 | 3.46 [1.54, 5.44] | +377 | 6.55 [3.80, 9.54] |
| On minus off | +51 | 0.71 [−0.75, 2.21] | +52 | 0.90 [−0.59, 2.37] |

Compare the [interaction log](../results/reference_logs/verify_interaction.log) with the [paper’s interval table on p. 9](../results/tables/manuscript_refs/sharing.tex#L56-L67). Under `joint19/`, `end2end_main_bf.gz` provides block IDs. The eight policies come from `full19.gz`, `independent_paths.json.gz` and `additional_paths.json.gz`.

## Delayed entry in Austin

[Check 15](../code/verify_austin.py) first checks the six policy totals and I3F vs. I3 win/tie/loss counts in Table 9. The exploratory analysis on p. 10 compares **I3F minus T**. It groups requests by the additional hits needed after the shared checks. With refreshed scores, gains on requests needing at least three hits fell from 46 to 10. Both the pending requests and the remaining budget changed.

| Scores | Shared checks | 1–2 hits | 3+ hits | Net proofs | Per 100 cells [95% CI] |
|---|---:|---:|---:|---:|---:|
| Refreshed | 1 | −26 | +46 | +20 | 3.41 [−7.17, 14.24] |
| Fixed | 1 | −25 | +54 | +29 | 4.94 [−3.78, 14.36] |
| Fixed | 6 | −23 | +12 | −11 | −1.87 [−8.14, 3.32] |
| Refreshed | 6 | −44 | +10 | −34 | −5.79 [−13.80, 0.87] |

The [Austin log](../results/reference_logs/verify_austin.log) also separates requests needing one and two hits. The intervals describe the net difference across 587 cells. See the [sampling protocols](DATA_SOURCES_AND_PROTOCOLS.md#two-additional-archive-checks) for both analyses.
