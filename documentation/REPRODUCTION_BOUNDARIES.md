# Reproducing the results

## Level 1. Verify archived outcomes

Run `python -B -X utf8 verify.py` from a clean copy of the repository with Python 3.12+ and NumPy 2.0+. The runner extracts both archives into a temporary directory, stages the inputs each script expects and removes that directory on exit. Use the runner for scripts that expect files alongside them.

| Check | What it verifies | Script or input |
|---|---|---|
| 1 | Package checksums and the two archive digests | [Package manifest](../SHA256SUMS.txt), [archive digests](../data/ARCHIVE_SHA256.txt) |
| 2 | Search choices, scan counts and recorded times for 1,728 paired states | [Timing](../code/verify_timing.py) |
| 3 | Once, Blind and Adaptive on 12,904 maps under two schedules | [Feedback](../code/verify_feedback.py) |
| 4 | Requests with shared proof paths in the I3F and TF histories | [Nominations](../code/verify_nominations.py) |
| 5 | Supplementary Tables S2–S7, including the exact tree calculations for Theorem 2 | [Supplementary tables](../code/verify_supplementary_tables.py) |
| 6 | The Baytown example in Figs. 1 and 3 | [Baytown trace](../code/check_baytown.py) |
| 7 | Table 4 by omission pattern, regional contrasts and matched requests | [Regional results](../code/verify_regions.py) |
| 8 | Hindsight bounds for single extensions | `Evidence.zip/bounds24.py` |
| 9 | Paired policy comparisons, spatial intervals and timing records | `I3F_controls.zip/verify_ablations.py` |
| 10 | Nomination decisions in 4,000 states on 2,000 small graphs | `Evidence.zip/planners/test_span.py` |
| 11 | One-arc, two-arc and reversed paths | `Evidence.zip/planners/test_span_one.py` |
| 12 | Score updates and FullUnified results | [Update controls](../code/verify_controls.py) |
| 13 | Archived study summaries, internal hashes, table rows and figure inputs | `Evidence.zip/verify26.py` |
| 14 | Span and depth with and without inlet filtering, including the paired change in interaction | [Interaction](../code/verify_interaction.py) |
| 15 | Table 9 and the Austin comparison by remaining hits | [Austin](../code/verify_austin.py) |

For the estimates, comparison groups and denominators see the [paper index](CLAIM_TO_FILE_MAP.md). Use `--save-logs ../junction-logs` to compare each script’s output with the [reference logs](../results/reference_logs/). Check 1 prints its result directly.

### Rebuild the supplementary figures

The figure generator writes to `figures/`. Run it in a separate copy so that the original files still match the checksums. Install Matplotlib for Figs. S1–S4 and ReportLab 4.4.3 for the one-page addendum.

```bash
python -B -X utf8 figures/make_supp_figures.py
python -B -X utf8 documentation/make_addendum.py
```

## Level 2. Replay individual decisions

Replaying the selectors requires the municipal cell snapshots listed in `Evidence.zip/filter18/snapshots.json` and the cached directional weights for each cell and fold. These inputs are external to this package.

- The [controls archive](../data/I3F_controls.zip) includes `paired_ablations.py` and `baytown_case.py`. Its README lists the replay inputs.
- The optional second argument of [verify_nominations.py](../code/verify_nominations.py) points to the local data directory for replaying nominations and recovering the residual-gap split in Fig. S1b.

The reference timing runs used Python 3.12.2, NumPy 2.2.6 and Numba 0.61.2 on Windows 11 with an Intel Core i9-13900HX. Check 2 recounts the recorded scans (520,859 separate and 47,947 shared) and summarizes the recorded times. New timings depend on hardware, scheduling and warm-up.

## Level 3. Regenerate from municipal data

Use the [municipal sources and protocols](DATA_SOURCES_AND_PROTOCOLS.md) to rebuild the networks, repeat endpoint snapping and orientation voting, form 1 km cells, generate omission masks and retrain the predictors. The Austin studies also require the historical records for their respective workloads. Live GIS layers can change after the snapshot date.

## Interpreting the records

- Each checked pair costs one unit. The model assumes known vertex locations, noiseless replies, a candidate radius of 500 ft (152.4 m) and paths confined to a 1 km² cell.
- `trackB25/main_bf_records.json.gz` stores map-level counts for GeoAdapt and FullUnified. The San José files `new_reversal.csv` and `rep_reversal.csv` also contain aggregates. Check 15 uses cell-level Austin traces and proof IDs from `austin14/`, `austin16/` and `filter18/`.
- [Study protocols](DATA_SOURCES_AND_PROTOCOLS.md#bakersfield-study-design) distinguish the planned Bakersfield test from the analyses on the same maps that followed it.
