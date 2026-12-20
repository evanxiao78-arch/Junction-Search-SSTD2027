# Verification package history

## 20 December 2026 · Post-deadline verification update

This update documents two analyses already reported on pp. 9 and 10 of the Round 1 manuscript. It adds no experimental runs and changes no reported results. The [original repository snapshot](https://github.com/evanxiao78-arch/Junction-Search-SSTD2027/tree/submission-20261219-aoe) is commit `5f6777f16fdcb4270105739037646c846e59f30e`. The tag was added retrospectively.

- Added checks 14 and 15, reference outputs and a [one-page addendum](../Junction_Search_Verification_Addendum.pdf). The [original supplement](../Junction_Search_Supplementary.pdf) and its TeX source remain unchanged.
- Aligned `dates.tex`, `dendritic.tex`, `design.tex`, `sharing.tex`, `span.tex`, `updates.tex` and `workloads.tex` in `results/tables/manuscript_refs/` with the manuscript source. These files are verification inputs. They do not constitute a standalone paper source distribution.
- Updated the [claim map](CLAIM_TO_FILE_MAP.md), [reproduction boundaries](REPRODUCTION_BOUNDARIES.md) and [protocols](DATA_SOURCES_AND_PROTOCOLS.md). The package manifest now covers all tracked files except itself, with stable LF text line endings across platforms.
- The experimental ZIPs, all table row files, CSV/JSON inputs, figures and prior reference logs are unchanged. The original archive digests remain in [ARCHIVE_SHA256.txt](../data/ARCHIVE_SHA256.txt).

### Portable verification on 20 December 2026

The public ZIP at `40cf7ef` exposed a line-ending mismatch in check 13. Git stores `results/tables/baytown.json` with LF. The frozen `joint19/baytown.json` has 163 CRLF line endings. The runner reconstructs CRLF from the repository file in its temporary directory and checks byte equality with the archive. The original `verify26.py` comparison remains active. This fix changes only the staging step, this note and the package checksums.

### Manuscript used for this cross-check

The SHA-256 of the manuscript PDF used to align the excerpts is `a82e3be74c44e5e8afca31e48a5f76539617f0db8941bff81907ece4d7ffecfb`. The paper itself is outside this repository.

### Rebuilding the addendum

With ReportLab 4.4.3 installed, run `python -B -X utf8 documentation/make_addendum.py` from the repository root. The script takes its numerical entries from the two new reference logs. Use a separate copy when regenerating PDFs to preserve the release checksums. ReportLab is optional for verification.
