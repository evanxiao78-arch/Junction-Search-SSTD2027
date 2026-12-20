"""Unified Level-1 verification runner for Junction Search (SSTD 2027, Paper ID 19).

Verifies package and archive hashes, statistical recounts, paired contrasts, sharing latency,
feedback controls, hindsight bounds, and synthetic nomination checks without modifying
the frozen archives under data/.

Usage:
    python -B -X utf8 verify.py
    python -B -X utf8 verify.py --quick   # skips full historical archive integrity pass
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
CODE = ROOT / "code"
TABLES = ROOT / "results" / "tables"
EV_ZIP = DATA / "Evidence.zip"
CT_ZIP = DATA / "I3F_controls.zip"
SUMS = DATA / "ARCHIVE_SHA256.txt"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_step(label: str, cmd: list[str], cwd: Path, log_dir: Path | None = None, log_name: str | None = None) -> tuple[bool, float]:
    t0 = time.perf_counter()
    print(f"\n[{label}] running...", flush=True)
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = time.perf_counter() - t0
    out = proc.stdout + ("\n--- STDERR ---\n" + proc.stderr if proc.stderr else "")
    if log_dir and log_name:
        (log_dir / log_name).write_text(out, encoding="utf-8", newline="\n")
    lines = [line for line in proc.stdout.strip().splitlines() if line.strip()]
    tail = lines if log_name in {"verify_austin.log", "verify_interaction.log"} else lines[-3:]
    for line in tail:
        print("  ", line)
    if proc.returncode != 0:
        print(f"  FAILED (exit {proc.returncode}, {dt:.2f}s)")
        print(out[-2000:])
        return False, dt
    print(f"  OK ({dt:.2f}s)")
    return True, dt


def check_archive_hashes() -> bool:
    print("[1. Package and archive SHA-256 checksums]", flush=True)
    manifest = ROOT / "SHA256SUMS.txt"
    checked = set()
    for line in manifest.read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        path = (ROOT / name).resolve()
        if (not path.is_relative_to(ROOT) or name in checked
                or not path.is_file() or sha256_file(path) != digest):
            print(f"  Package checksum failed: {name}. Use a clean checkout with LF line endings.")
            return False
        checked.add(name)
    if not {"data/Evidence.zip", "data/I3F_controls.zip", "data/ARCHIVE_SHA256.txt"} <= checked:
        print("  Incomplete package manifest.")
        return False
    print(f"  Verified {len(checked)} files against SHA256SUMS.txt.")
    expected = {}
    for line in SUMS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        digest, name = line.split(None, 1)
        expected[name.strip()] = digest.strip()
    if set(expected) != {EV_ZIP.name, CT_ZIP.name}:
        print("  Expected one digest for each of the two frozen archives.")
        return False
    ok = True
    for name, exp in expected.items():
        p = DATA / name
        got = sha256_file(p)
        status = "OK" if got == exp else "MISMATCH"
        print(f"  {name}: {got[:16]}... [{status}]")
        if got != exp:
            ok = False
    return ok


def main() -> int:
    if not __debug__:
        raise SystemExit("Run without Python -O so assertions remain enabled.")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--quick", action="store_true", help="Skip full verify26.py historical archive recount.")
    ap.add_argument("--save-logs", type=Path, default=None, help="Optional directory to write step logs.")
    args = ap.parse_args()

    if args.save_logs:
        if args.save_logs.resolve() == (ROOT / "results" / "reference_logs").resolve():
            ap.error("Choose a different output directory to preserve the reference checksums.")
        args.save_logs.mkdir(parents=True, exist_ok=True)

    py = sys.executable
    flags = ["-B", "-X", "utf8"]
    results: list[tuple[str, bool, float]] = []
    t_all = time.perf_counter()

    ok_h = check_archive_hashes()
    results.append(("1. Package and archive SHA-256", ok_h, 0.0))
    if not ok_h:
        return 1

    # Direct zip-reading scripts (do not modify data/*.zip)
    direct = [
        ("2. Sharing scans & latency (Sec. 5.2)", [py, *flags, str(CODE / "verify_timing.py"), str(EV_ZIP), str(CT_ZIP)], "verify_timing.log"),
        ("3. I3F feedback controls (Sec. 5.5)", [py, *flags, str(CODE / "verify_feedback.py"), str(EV_ZIP), str(CT_ZIP)], "verify_feedback.log"),
        ("4. Shared-path nominations (Sec. 5.2)", [py, *flags, str(CODE / "verify_nominations.py"), str(EV_ZIP)], "verify_nominations.log"),
        ("5. Supplementary tables S2-S7", [py, *flags, str(CODE / "verify_supplementary_tables.py"), str(EV_ZIP), str(CT_ZIP)], "verify_supplementary_tables.log"),
    ]
    for label, cmd, lname in direct:
        ok, dt = run_step(label, cmd, ROOT, args.save_logs, lname)
        results.append((label, ok, dt))

    # Archive-internal & sibling-file checks executed in a clean temporary extraction directory
    with tempfile.TemporaryDirectory(prefix="junction_verify_") as td:
        tmp = Path(td)
        ev_dir = tmp / "evidence"
        ct_dir = tmp / "controls"
        ev_dir.mkdir()
        ct_dir.mkdir()
        with zipfile.ZipFile(EV_ZIP) as z:
            z.extractall(ev_dir)
        with zipfile.ZipFile(CT_ZIP) as z:
            z.extractall(ct_dir)

        # Stage expected table rows, reference .tex snippets, and figure CSV/JSONs in temp dir
        tab_dir = tmp / "paper_tables"
        fig_dir = tab_dir / "figures"
        fig_dir.mkdir(parents=True)
        for p in TABLES.glob("rows_*.tex"):
            shutil.copy2(p, tab_dir / p.name)
        ref_dir = TABLES / "manuscript_refs"
        if ref_dir.exists():
            for p in ref_dir.glob("*.tex"):
                shutil.copy2(p, tab_dir / p.name)
        for p in TABLES.glob("*"):
            if p.name == "baytown.json":
                # Git stores LF. The frozen verify26.py compares this one file byte for
                # byte against the CRLF original. Recreate it only in the scratch copy.
                staged = p.read_bytes().replace(b"\n", b"\r\n")
                if staged != (ev_dir / "joint19" / p.name).read_bytes():
                    raise ValueError("Baytown figure input differs beyond line endings")
                (fig_dir / p.name).write_bytes(staged)
            elif p.suffix in (".csv", ".json"):
                shutil.copy2(p, fig_dir / p.name)
        shutil.copy2(CODE / "verify_controls.py", tab_dir / "verify_controls.py")
        shutil.copy2(CODE / "verify_regions.py", tab_dir / "verify_regions.py")
        shutil.copy2(CODE / "check_baytown.py", fig_dir / "check_baytown.py")

        internal = [
            ("6. Baytown cell 41 trace (Fig. 1, Fig. 3)", [py, *flags, str(fig_dir / "check_baytown.py"), str(EV_ZIP)], fig_dir, "check_baytown.log"),
            ("7. Regional & Table 4 recounts (Sec. 5.4)", [py, *flags, str(tab_dir / "verify_regions.py"), str(EV_ZIP)], tab_dir, "verify_regions.log"),
            ("8. Hindsight & per-mask bounds", [py, *flags, str(ev_dir / "bounds24.py")], ev_dir, "bounds24.log"),
            ("9. I3F paired ablations + block CIs", [py, *flags, str(ct_dir / "verify_ablations.py"), str(EV_ZIP), str(ct_dir)], ct_dir, "verify_ablations.log"),
            ("10. Nomination exhaustive check (4,000 states)", [py, *flags, str(ev_dir / "planners" / "test_span.py")], ev_dir, "test_span.log"),
            ("11. One-arc span unit check", [py, *flags, str(ev_dir / "planners" / "test_span_one.py")], ev_dir, "test_span_one.log"),
            ("12. Score-update controls cross-check", [py, *flags, str(tab_dir / "verify_controls.py"), str(ev_dir)], tab_dir, "verify_controls.log"),
        ]
        if not args.quick:
            internal.append((
                "13. Full archive recount (verify26.py)",
                [py, *flags, str(ev_dir / "verify26.py"), str(tab_dir)],
                ev_dir,
                "verify26.log",
            ))

        for label, cmd, cwd, lname in internal:
            ok, dt = run_step(label, cmd, cwd, args.save_logs, lname)
            results.append((label, ok, dt))

    # Keep the original IDs, including optional check 13, stable across releases.
    for label, stem in [
        ("14. Span by depth with and without inlet filtering (Sec. 5.4)", "verify_interaction"),
        ("15. Austin Table 9 and remaining-hit contrasts (Sec. 5.7)", "verify_austin"),
    ]:
        cmd = [py, *flags, str(CODE / (stem + ".py")), str(EV_ZIP)]
        ok, dt = run_step(label, cmd, ROOT, args.save_logs, stem + ".log")
        results.append((label, ok, dt))

    total_t = time.perf_counter() - t_all
    passed = sum(1 for _, ok, _ in results if ok)
    print("\n" + "=" * 64)
    print(f"VERIFICATION SUMMARY: {passed}/{len(results)} checks passed in {total_t:.1f}s")
    for label, ok, dt in results:
        print(f"  [{'OK' if ok else 'FAIL':4s}] {label} ({dt:.1f}s)")
    print("=" * 64)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
