# Junction Search

*Budgeted Connectivity Verification in Incomplete Drainage Networks: A Junction Search Approach*

Chufan Xiao, Wenlong Li, Yifei Xu and Binqing Zhai · Xi'an Jiaotong University

SSTD 2027 research submission · Round 1 · Paper 19

[Supplementary PDF](Junction_Search_Supplementary.pdf) · [Verification addendum](Junction_Search_Verification_Addendum.pdf) · [Guide to figures and tables](documentation/CLAIM_TO_FILE_MAP.md) · [Data and protocols](documentation/DATA_SOURCES_AND_PROTOCOLS.md)

Junction Search plans pipe inspections to verify as many inlet-to-outlet connections as possible within a fixed budget. This repository contains the archived inspection records and code for checking the paper’s results.

## Verify the results

Use Python 3.12 or later and NumPy 2.0 or later. From the repository root, install the dependency and run the verifier.

```bash
python -m pip install -r requirements.txt
python -B -X utf8 verify.py
```

The verifier runs offline. It compares [file digests](SHA256SUMS.txt), recounts verified connections, recomputes paired intervals and checks the examples and theoretical calculations. A successful run prints **15/15 checks passed**. Compare your output with the [reference logs](results/reference_logs/).

- `--save-logs ../junction-logs` saves the output of each script in a separate directory.
- `--quick` runs 14 checks, skipping the historical archive recount in check 13.

## Find a result

Use the [paper index](documentation/CLAIM_TO_FILE_MAP.md) for the current numbering. Notes inside the archives retain the figure and table numbers from the studies that produced the records.

| Paper | Question | Evidence |
|---|---|---|
| Sec. 5.2 | How many connections did each policy verify, and how much computation did sharing save? | [Table 2](results/tables/rows_full.tex) · [Timing](results/reference_logs/verify_timing.log) |
| Sec. 5.3 | How did gap placement affect the value of search span in Bakersfield? | [Table 3](results/tables/rows_masks.tex) · [Study design](documentation/DATA_SOURCES_AND_PROTOCOLS.md#bakersfield-study-design) |
| Sec. 5.4 | Did span and depth complement each other with inlet filtering off? | [Filter on and off](documentation/CLAIM_TO_FILE_MAP.md#span-and-depth-with-and-without-filtering) · [Estimates](results/reference_logs/verify_interaction.log) |
| Sec. 5.5 | How did inspection replies change the decisions? | [Feedback results](results/reference_logs/verify_feedback.log) |
| Sec. 5.6 | How did the scoring rules perform across draws? | [Table 7](results/tables/rows_scoring.tex) |
| Sec. 5.7 | Which requests account for the Austin results? | [Table 9](results/tables/rows_dates.tex) · [Remaining hits](documentation/CLAIM_TO_FILE_MAP.md#delayed-entry-in-austin) |

The [addendum](Junction_Search_Verification_Addendum.pdf) reports the paired estimates and intervals for the analyses on pp. 9–10. These commands run the two checks separately.

```bash
python -B -X utf8 code/verify_interaction.py data/Evidence.zip
python -B -X utf8 code/verify_austin.py data/Evidence.zip
```

## Reproduction options

The [two archives](data/) supply the records for offline verification. Replaying decisions requires cell snapshots and cached weights. Rebuilding the networks and retraining the predictors require municipal GIS layers. See [inputs and commands](documentation/REPRODUCTION_BOUNDARIES.md) for each level and for figure generation.

## Versions and citation

The [Round 1 snapshot](https://github.com/evanxiao78-arch/Junction-Search-SSTD2027/tree/submission-20261219-aoe) preserves the original supplement and verification package. On 20 December 2026, after the deadline, we added checks for Sections 5.4 and 5.7 using the same experimental records. See the [change history](documentation/CHANGELOG.md) and [citation metadata](CITATION.cff).
