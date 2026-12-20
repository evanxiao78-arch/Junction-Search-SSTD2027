# Paper Claims to Files and Verifiers

This reference maps each figure, numbered table, theorem, and main quantitative claim in the SSTD 2027 paper (*Budgeted Connectivity Verification in Incomplete Drainage Networks: A Junction Search Approach*, Paper ID 19) to its source file, verification script, and reproduction level (`L1`: archived recount, `L2`: cached-state replay, `L3`: raw GIS regeneration).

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

| Paper Item | Content | Extracted File (`results/tables/`) | Primary Archive Origin | Verification | Level |
|---|---|---|---|---|---|
| **Table 1** | Study design across 7 registers | `filter18/structure.csv` | Protocol docs in `Evidence.zip` | `verify_supplementary_tables.py` | L1 |
| **Table 2** | 12-check proofs, multi, disjoint, hits (shared=1, own, A) | `rows_full.tex`, `rows_tf.tex` | `joint19/by_mask.csv`, `tfilter26/results.csv` | `verify26.py` | L1 |
| **Table 3** | Six-shared-check proofs (`H, X, T, I3, I3F`, BF `X-H`) | `rows_masks.tex` | `joint19/`, `prospective/` | `verify26.py` | L1 |
| **Table 4** | Pattern gains over `A2F` and interaction (shared=1, own) | `manuscript_refs/workloads.tex` (pattern gains) | `joint19/by_mask.csv`, `joint19/spatial.csv` | `code/verify_regions.py` | L1 |
| **Table 5** | Net proofs by remaining hits after six shared checks | `rows_gaps.tex` | `joint19/comparisons.csv` | `verify26.py` | L1 |
| **Table 6** | `I2F - A3F` in stratum `S` vs. `Other` (shared=6) | `rows_structure.tex` | `structure26/structure.csv` | `verify26.py` | L1 |
| **Table 7** | Score-rule and weight-update gains over `I3F` (shared=1) | `rows_scoring.tex` | `synergy26/effects.csv`, `trackB25/main_bf_records.json.gz` | `verify26.py`, `code/verify_controls.py` | L1 |
| **Table 8** | Earlier unfiltered tests (Beaverton, Kamloops, VB) | `rows_earlier.tex` | `new/`, `guard/`, `external/` | `verify26.py` | L1 |
| **Table 9** | Austin delayed record entry (587 cells, `I3F` vs `I3`) | `rows_dates.tex` | `austin14/`, `austin16/adj.gz`, `filter18/austin.gz` | `verify26.py`, `code/verify_austin.py` | L1 |

## In-Text Analyses and Theory

| Section / Claim | Key Values | Archive File and Script | Level |
|---|---|---|---|
| **Thm. 1** (NP-hardness) | Maximum Coverage reduction, DAG, unit cost | Proof in paper Sec. 3.1 | Proof |
| **Prop. 1** (Multi-outlet risk) | Bound `sum(\|O*(s)\| - \|O_t(s)\|)`, tight in Fig. 6a | Proof in Sec. 4.3, `filter18/structure.csv` | Proof / L1 |
| **Thm. 2** (`Theta(B)` feedback) | Tree bounds for `B=6, 8, 12, 20, 40` | Proof in Sec. 4.5, `verify_supplementary_tables.py` | Proof / L1 |
| **Sec. 4.4** (Nomination checks) | 4,000 states on 2,000 small graphs match | `planners/test_span.py`, `test_span_one.py` | L1 |
| **Sec. 5.2** (Sharing efficiency) | 90.8% scans cut, 1.39x median / 2.11x total, P95 `7.615 -> 2.572 ms` | `I3F_controls.zip/timing.json.gz`, `code/verify_timing.py` | L1 (L2 replay) |
| **Sec. 5.2** (Austin entropy) | `H` 3,259, `T` 2,696, Entropy 2,226, Hit-first 355 | `Evidence.zip/v6/austin.csv`, `v6/austin.py` | L1 |
| **Sec. 5.2** (Missed shared paths) | Exclusive 2-hit groups: `I3F` 857/290, `TF` 285/114 | `code/verify_nominations.py` (209/56 nominations need L2) | L1 / L2 |
| **Sec. 5.3** (Bakersfield test) | `X-H` `Delta=17.08 [12.00, 22.66]`, unif `+221`, conn `-25` | `Evidence.zip/prospective/` | L1 |
| **Sec. 5.4** (Single-extension bounds) | Pooled `+447/+656`, per-pattern `+230/+396`, map oracle `-671/-5` | `bounds24.py`, `code/verify_supplementary_tables.py` | L1 |
| **Sec. 5.4, p. 9** (Span by depth) | Off `+196/+325`, on `+247/+377`, paired change `+51/+52` | `joint19/` proof records, `rows_full.tex`, `manuscript_refs/sharing.tex`, [check 14](../code/verify_interaction.py) | L1 |
| **Sec. 5.4** (Outside Chesterfield) | `I3F-A2F` `+74 [-1.16, 11.20]`, interaction `+57 [0.50, 7.08]` | `code/verify_regions.py` | L1 |
| **Sec. 5.4** (Geometry detector) | AUC `0.774 / 0.907` (unif vs conn), vs `I3F` `-479 / -442` | `geometry26/choice.csv`, `geometry26/check.py` | L1 |
| **Sec. 5.5** (I3F feedback) | `Once/Blind/Adaptive` on 12,904 maps, 1,473 and 883 subset | `I3F_controls.zip/feedback.json.gz`, `code/verify_feedback.py` | L1 (L2 replay) |
| **Sec. 5.5** (X vs T and handoff) | Main `+1,073 / +311 / +478`, 3-6 gap subset `339`, `XT8-HT8 = +45` | `own/scores.gz`, `handoff26/paired.csv` | L1 |
| **Sec. 5.5** (San José X-T) | Uniform draws 7-8 (`+33, +39, +66`) and 9-10 (`-24, -2, +59`) | `trackB25/new_reversal.csv`, `rep_reversal.csv` | L1 |
| **Sec. 5.6** (Update controls) | Interaction `+221` (draw 1), `-12` (draw 2), `+18` (BF) | `synergy26/effects.csv`, `trackB25/fullunified.csv` | L1 |
| **Sec. 5.7, p. 10** (Austin, I3F minus T) | Refreshed `+20/−34`, fixed `+29/−11` for one/six shared checks | `austin14/controls.gz`, `austin14/planners.gz`, `austin16/adj.gz`, `filter18/austin.gz`, [check 15](../code/verify_austin.py) | L1 |

## Reading the two added checks

- [Interaction output](../results/reference_logs/verify_interaction.log) uses `joint19/end2end_main_bf.gz` for block identifiers and `full19.gz`, `independent_paths.json.gz` and `additional_paths.json.gz` in the same directory for eight policies. The script checks Table 2 totals, the Table 4 interaction pooled across patterns, the unnumbered table on p. 9 and the stronger single extension in each panel. The per-pattern Table 4 rows are in `manuscript_refs/workloads.tex`. The `rows_joint.tex` file supplies additional contrasts referenced in the text.
- [Austin output](../results/reference_logs/verify_austin.log) checks all six policy columns and I3F versus I3 win/tie/loss counts against `rows_dates.tex`. The breakdown in `manuscript_refs/dates.tex` uses T as the comparator. For the grouping rule and uncertainty estimates see the [analysis protocols](DATA_SOURCES_AND_PROTOCOLS.md#two-additional-archive-checks).
