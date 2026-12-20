# Verification package history

## Round 1 snapshot

The [submission snapshot](https://github.com/evanxiao78-arch/Junction-Search-SSTD2027/tree/submission-20261219-aoe) points to commit `5f6777f16fdcb4270105739037646c846e59f30e`. The tag was added retrospectively. It preserves the eight-page supplement, both archives and the original 13 checks.

## 20 December 2026 · After the Round 1 deadline

All updates below use the same experimental records and reported results. The [archive digests](../data/ARCHIVE_SHA256.txt) identify the two original ZIP files.

- [40cf7ef](https://github.com/evanxiao78-arch/Junction-Search-SSTD2027/commit/40cf7ef7a38a40b61cb9306fed1835859e2505de) added checks 14 and 15, their reference logs and the [verification addendum](../Junction_Search_Verification_Addendum.pdf) for the analyses on pp. 9–10. Seven [manuscript excerpts](../results/tables/manuscript_refs/) were aligned with the paper. The checksum manifest now covers every tracked file except itself.
- [c274efa](https://github.com/evanxiao78-arch/Junction-Search-SSTD2027/commit/c274efa21c789902b69e94dca1d91c0e8a060a34) fixed check 13 for GitHub downloads. The runner restores the 163 CRLF line endings in a temporary copy of `baytown.json` before the archive’s byte comparison.
- The documentation update simplified the [quick start](../README.md), clarified the source files for Tables 1 and 4, and separated the package citation from the submitted manuscript. The [paper index](CLAIM_TO_FILE_MAP.md) uses the manuscript’s figure and table numbers.

The manuscript PDF used to check the excerpts has SHA-256 digest `a82e3be74c44e5e8afca31e48a5f76539617f0db8941bff81907ece4d7ffecfb`.
