# Reproduction Boundaries and Modeling Assumptions

This package supports Level-1 verification directly. Levels 2 and 3 require additional data outside the repository.

## Level 1: Direct Offline Verification

Running `python -B -X utf8 verify.py` requires only Python 3.12+ and NumPy. It performs fifteen read-only checks on a clean copy.

1. Verification of the package manifest, SHA-256 verification of `data/Evidence.zip`, `data/I3F_controls.zip`, and internal manifests (`inputs.json`, `SHA256.json`).
2. Recounts of Tables 2 through 9 and paired 2 km block bootstrap intervals from archived map outcomes and proof IDs.
3. Cross-checks of CSV and JSON datasets backing main-paper Figs. 1 and 4 through 6.
4. Verification of Supplementary Tables S2 through S7 (`code/verify_supplementary_tables.py`), including exact Theorem 2 calculations and regional shared=6 interactions (`El Paso Co. +9`, `Baytown +44`).
5. Sharing scan and latency summaries from `I3F_controls.zip/timing.json.gz` (1,728 paired states, 152 fallback passes, choice agreement with `filter18/timing.gz`, quartiles, P95 latency, and per-register ratios).
6. Feedback trace checks across 25,808 adaptive traces (`12,904` maps across two schedules), `Once`/`Blind`/`Adaptive` proof totals, the check-7/8 subset (`1,473` Main and `883` Bakersfield requests), and Baytown cell 41.
7. Synthetic unit tests of pair nomination on 4,000 states of 2,000 small graphs (`planners/test_span.py` and `test_span_one.py`).
8. Auxiliary archived audits: hindsight bounds (`bounds24.py`), structural strata (`structure26`), geometry detector (`geometry26`), checks 7-8 handoff (`handoff26`), `TF` control (`tfilter26`), score-update interactions (`synergy26`), and `FullUnified` cross-checks (`verify_controls.py`).
9. Check 14 recomputes the span-by-depth interaction for each filter setting and the paired change in that interaction. It checks all six rounded rates and intervals on p. 9.
10. Check 15 recomputes Table 9 and decomposes I3F minus T by remaining hits in each Austin setting. The four intervals describe total contrasts across cells. The hit groups are exploratory.

## Level 2: State-Level Replay (External Inputs Required)

Re-running selectors from saved states or repeating wall-clock timing runs requires files not included here: hashed municipal cell snapshots listed in `Evidence.zip/filter18/snapshots.json` and cached directional score arrays for all cells and folds. Commands needing Level-2 inputs are `I3F_controls.zip/paired_ablations.py`, `baytown_case.py`, and the optional second directory argument of `code/verify_nominations.py` (which also reproduces the residual-gap interaction split plotted in Fig. S1b).

Wall-clock timing varies with CPU, OS scheduling, and JIT warm-up. Reference timings used Python 3.12.2, NumPy 2.2.6, and Numba 0.61.2 on Windows 11 (Intel Core i9-13900HX). Scan counts (`520,859 -> 47,947`) and decision agreement are hardware-independent.

## Level 3: Regeneration from Raw Public GIS Layers

End-to-end regeneration requires fetching public municipal layers from the URLs in `documentation/DATA_SOURCES_AND_PROTOCOLS.md`, repeating endpoint snapping, orientation voting, 1 km tiling, and mask generation, and retraining predictors `A` and `C` plus the Austin corridor GNN. Live ArcGIS services change over time, so vertex and edge counts depend on snapshot dates (for example, Austin August 4, 2026). Level-3 steps are documented here but not automated in `verify.py`.

## Modeling Assumptions and Archive Constraints

- **Problem assumptions:** Known vertex coordinates, noiseless binary and directional replies, unit cost per checked pair (no field travel distance), candidate radius `R = 500 ft` (`152.4 m`), and paths truncated at 1 km² tile boundaries.
- **Aggregate-only records:** For `GeoAdapt` and `FullUnified` in `Evidence.zip/trackB25/main_bf_records.json.gz`, map-level counts are stored without proof IDs or action codes. San José summary files (`new_reversal.csv`, `rep_reversal.csv`) contain aggregates. Austin also has summary JSON files. Its separate compressed records in `austin14/`, `austin16/` and `filter18/` retain the cell-level traces and proof IDs used by check 15.
- **Archive directory names:** Subfolder names inside `Evidence.zip` preserve original analysis labels so SHA-256 digests referenced by `inputs.json` and `verify_ablations.py` remain valid.
- **Local locking:** Only the Bakersfield `X - H` comparison (six shared checks, uniform-minus-connected contrast and uniform gain) was fixed locally before retrieving Bakersfield geometry, with no third-party preregistration registry.
