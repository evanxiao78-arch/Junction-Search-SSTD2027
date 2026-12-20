# Supplementary Material and Verification Package

**Paper:** *Budgeted Connectivity Verification in Incomplete Drainage Networks: A Junction Search Approach*  
**Venue:** SSTD 2027 (Research Track, Round 1, Paper ID 19)  
**Authors:** Chufan Xiao, Wenlong Li, Yifei Xu, Binqing Zhai (Xi'an Jiaotong University, China)

[Original supplementary PDF](Junction_Search_Supplementary.pdf) · [Verification addendum](Junction_Search_Verification_Addendum.pdf) · [Claim-to-file map](documentation/CLAIM_TO_FILE_MAP.md)

**20 December 2026, after the Round 1 deadline.** This update adds two offline checks for analyses reported on pp. 9–10, aligns seven manuscript excerpts, and expands the checksum manifest. The [deadline snapshot](https://github.com/evanxiao78-arch/Junction-Search-SSTD2027/tree/submission-20261219-aoe) preserves the original 13 checks and eight-page supplement. Both experimental archives, all table row files, the figure inputs and the original PDF are byte-for-byte unchanged. [Change record](documentation/CHANGELOG.md)

## Quick Start

Level-1 verification requires Python 3.12+ and NumPy (`>=2.0`). No internet connection, GIS downloads, model training, or GPU is needed.

```bash
python -m pip install -r requirements.txt
python -B -X utf8 verify.py
```

A full run should report **15/15 checks passed**. Check 1 verifies the package and both frozen archives. Checks 2–13 cover the original results. Checks 14–15 print the two analyses below. Use `--quick` for 14 checks, skipping only the historical `verify26.py` pass. Use `--save-logs ../junction-logs` to save a separate run. Keep Python assertions enabled and preserve LF line endings when cloning.

### Two checks for the paper

**Span and depth (Sec. 5.4, p. 9).** At one shared check, the joint gain exceeded the sum of the single extensions even with inlet filtering off. The last row measures how much filtering changes that interaction. Its paired 95% intervals include zero in both panels. Counts are net verified connections. Rates and intervals are per 100 maps.

| Inlet filter | Main, 7,144 maps | Rate [95% CI] | Bakersfield, 5,760 maps | Rate [95% CI] |
|---|---:|---:|---:|---:|
| Off | +196 | 2.74 [0.75, 4.78] | +325 | 5.64 [3.24, 8.21] |
| On | +247 | 3.46 [1.54, 5.44] | +377 | 6.55 [3.80, 9.54] |
| On minus off | +51 | 0.71 [−0.75, 2.21] | +52 | 0.90 [−0.59, 2.37] |

**Delayed entry in Austin (Sec. 5.7, p. 10).** Table 9 compares I3F with I3 for the win/tie/loss counts. The exploratory comparison below uses **I3F minus T** across 587 cells. Each group counts the additional hits needed after the shared checks. With refreshed scores, the gain on harder requests fell from 46 to 10. The pending requests and the remaining budget both changed. All four intervals for the net rate include zero.

| Scores | Shared checks | 1–2 hits | 3+ hits | Net proofs | Per 100 cells [95% CI] |
|---|---:|---:|---:|---:|---:|
| Refreshed | 1 | −26 | +46 | +20 | 3.41 [−7.17, 14.24] |
| Fixed | 1 | −25 | +54 | +29 | 4.94 [−3.78, 14.36] |
| Fixed | 6 | −23 | +12 | −11 | −1.87 [−8.14, 3.32] |
| Refreshed | 6 | −44 | +10 | −34 | −5.79 [−13.80, 0.87] |

To run these checks separately from the repository root:

```bash
python -B -X utf8 code/verify_interaction.py data/Evidence.zip
python -B -X utf8 code/verify_austin.py data/Evidence.zip
```

Compare the output with the [interaction log](results/reference_logs/verify_interaction.log) and [Austin log](results/reference_logs/verify_austin.log). The [protocols](documentation/DATA_SOURCES_AND_PROTOCOLS.md) give formulas, sampling units and seeds.

To regenerate supplementary vector figures S1 through S4 (requires Matplotlib):

```bash
python -B -X utf8 figures/make_supp_figures.py
```

Regenerate figures in a separate copy. This command writes new plot files, which can change the package checksums.

## Directory Layout

```text
Supplementary/
├── Junction_Search_Supplementary.pdf      # Original eight-page supplement
├── Junction_Search_Verification_Addendum.pdf  # Dated post-deadline verification note
├── README.md                              # Overview and quick start (this file)
├── CITATION.cff                           # Citation metadata
├── requirements.txt                       # Minimal Python dependency
├── verify.py                              # Unified Level-1 verification runner (15 checks)
├── SHA256SUMS.txt                         # All tracked files except the manifest itself
├── data/
│   ├── Evidence.zip                       # Frozen archive (372 entries; internal hashes intact)
│   ├── I3F_controls.zip                   # Paired I3F feedback and timing traces (13 entries)
│   └── ARCHIVE_SHA256.txt                 # Expected SHA-256 checksums for data/*.zip
├── code/
│   ├── check_baytown.py                   # Baytown cell 41 trace check (Figs. 1 and 3)
│   ├── verify_timing.py                   # Sharing scans and latency audit (Sec. 5.2)
│   ├── verify_feedback.py                 # Once/Blind/Adaptive I3F audit (Sec. 5.5)
│   ├── verify_regions.py                  # Table 4, regional, and matched-list recounts
│   ├── verify_nominations.py              # Shared-path nomination audit (Sec. 5.2)
│   ├── verify_controls.py                 # Score-update controls cross-check (Table 7)
│   ├── verify_interaction.py              # Span by depth with and without the inlet filter
│   ├── verify_austin.py                   # Table 9 and I3F minus T by remaining hits
│   └── verify_supplementary_tables.py     # Tables S2-S7 direct archive and math checks
├── figures/
│   ├── make_supp_figures.py               # Reproduces figs. S1-S4 directly from data/*.zip
│   ├── fig_s1_interaction_thm2.{pdf,png}  # Interaction splits and Theorem 2 bounds
│   ├── fig_s2_scaling_bounds.{pdf,png}    # Sharing latency and four I3F benchmarks
│   ├── fig_s3_feedback_lists.{pdf,png}    # Feedback arms and X-T list sensitivity
│   └── fig_s4_updates_regions.{pdf,png}   # Update-rule stability and regional breakdown
├── results/
│   ├── tables/                            # Extracted LaTeX row files and plot CSV/JSONs
│   └── reference_logs/                    # Verification logs from a clean run
└── documentation/
    ├── CHANGELOG.md                       # Snapshot, update scope and manuscript identifier
    ├── make_addendum.py                   # One-page verification note (optional ReportLab)
    ├── CLAIM_TO_FILE_MAP.md               # Paper item to file traceability
    ├── DATA_SOURCES_AND_PROTOCOLS.md      # Municipal GIS URLs, masks, seeds, formulas
    ├── REPRODUCTION_BOUNDARIES.md         # Scope of Levels 1, 2, and 3
    └── Junction_Search_Supplementary.tex  # LaTeX source for the supplementary PDF
```

## Frozen Archives

`data/Evidence.zip` and `data/I3F_controls.zip` remain unmodified so internal SHA-256 manifests (`inputs.json`, `SHA256.json`) verify directly. Subfolder names inside `Evidence.zip` (such as `joint19`, `filter18`, `structure26`, `synergy26`, and `trackB25`) preserve the directory layout from earlier analysis stages and map to the paper's numbering in `documentation/CLAIM_TO_FILE_MAP.md`. `verify.py` extracts them into a temporary folder and removes that folder on exit.

## Reproduction Levels

Three levels describe what can be reproduced directly versus with external files (details in `documentation/REPRODUCTION_BOUNDARIES.md`).

- **Level 1 (included here):** Archive checksums, statistical recounts of archived outcomes, paired spatial block bootstrap intervals (2 km blocks, 10,000 draws), sharing scan and latency summaries, feedback traces, hindsight bounds, Theorem 2 arithmetic, and synthetic nomination checks (4,000 states on 2,000 graphs).
- **Level 2 (external snapshots required):** Replaying `I3F_controls.zip/paired_ablations.py` or the optional second argument of `code/verify_nominations.py` against local cell snapshots and cached directional weights.
- **Level 3 (raw municipal GIS required):** Downloading public layers listed in `documentation/DATA_SOURCES_AND_PROTOCOLS.md`, rebuilding 1 km cells, and retraining predictors `A` and `C`.

## Reading Notes

- **Protocol status:** Only the Bakersfield `X - H` comparison after six shared checks (uniform-minus-connected contrast, then uniform gain in Table 3) was locked locally before downloading Bakersfield geometry. Other comparisons, exclusions, detector thresholds, and update variants are exploratory.
- **Two `+221` entries:** Table 3 reports `+221` net proofs for `X - H` on uniform Bakersfield maps (six shared checks). Table 7 reports `+221` for the draw-1 scoring-update interaction (`Both - Outdegree - Incident + I3F`, one shared check).
- **Negative and null outcomes:** Per-map hindsight gaps (`-671` Main, `-5` Bakersfield), San José batch B own and rescore values (`-24`, `-2`), earlier unfiltered tests (Beaverton, Kamloops, Virginia Beach), Austin delayed entry (6/396 separated), and cross-draw update interactions (`+221` to `-12` and `+18`) appear in the PDF and scripts alongside the main gains.
- **Theorem 2 scope:** Applies to instances with unique two-gap routes, independent pipe presences, known directions, exact marginal weights, and a paid shared first check.

## Citation and Contact

See `CITATION.cff` or cite the SSTD 2027 submission (Paper ID 19). For questions about the data endpoints or verification scripts, contact the corresponding author listed in the manuscript.
