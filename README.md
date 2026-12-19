# Supplementary Material and Verification Package

**Paper:** *Budgeted Connectivity Verification in Incomplete Drainage Networks: A Junction Search Approach*  
**Venue:** SSTD 2027 (Research Track, Round 1, Paper ID 19)  
**Authors:** Chufan Xiao, Wenlong Li, Yifei Xu, Binqing Zhai (Xi'an Jiaotong University, China)

This directory contains the supplementary PDF, verification scripts, figure generator, and archived experimental records for the tables, figures, theoretical checks, and numerical claims reported in the paper.

## Quick Start

Level-1 verification requires Python 3.12+ and NumPy (`>=2.0`). No internet connection, GIS downloads, model training, or GPU is needed.

```bash
python -m pip install -r requirements.txt
python -B -X utf8 verify.py
```

`verify.py` validates archive SHA-256 digests and runs thirteen read-only checks covering archived tables, figure inputs, paired contrasts, feedback traces, sharing latency records, hindsight bounds, Theorem 2 arithmetic, and synthetic nomination unit tests. Use `--quick` to skip the full historical integrity pass (`verify26.py`). Use `--save-logs results/reference_logs` to store per-step output logs. Keep assertions enabled (avoid `python -O`).

To regenerate supplementary vector figures S1 through S4 (requires Matplotlib):

```bash
python -B -X utf8 figures/make_supp_figures.py
```

## Directory Layout

```text
Supplementary/
├── Junction_Search_Supplementary.pdf      # Standalone supplementary PDF
├── README.md                              # Overview and quick start (this file)
├── CITATION.cff                           # Citation metadata
├── requirements.txt                       # Minimal Python dependency
├── verify.py                              # Unified Level-1 verification runner (13 checks)
├── SHA256SUMS.txt                         # File checksums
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
