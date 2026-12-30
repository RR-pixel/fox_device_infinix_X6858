#!/usr/bin/env python3
"""Static requirements report for Trustonic gatekeeper/keymint HAL in recovery overlay.

Same idea as patch_adaptive_ts.py: derive facts from the binary + dump files, not guesses.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

RE_MCREGISTRY_TLBIN = re.compile(
    r"(?:vendor/app/mcRegistry/|/data/vendor/mcRegistry/)([0-9a-f]{32}\.tlbin)"
)
RE_ABS_PATH = re.compile(
    r"^/(?:mnt/vendor|data/vendor|vendor)[^\s\"']+$"
)
RE_VENDOR_REL = re.compile(r"^vendor/[^\s\"']+$")
RE_LOG_FMT = re.compile(
    r"(mcOpenDevice|mcOpenTrustlet|mcOpenSession|Failed to open session|Keymaster Trusted Application not found)"
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def readelf_needed(elf: Path) -> list[str]:
    out = subprocess.check_output(["readelf", "-d", str(elf)], text=True, errors="replace")
    libs: list[str] = []
    for line in out.splitlines():
        if "(NEEDED)" not in line:
            continue
        part = line.split("[", 1)[-1]
        libs.append(part.rsplit("]", 1)[0].strip())
    return libs


def strings_blob(elf: Path) -> list[str]:
    out = subprocess.check_output(["strings", "-n", "4", str(elf)], text=True, errors="replace")
    return out.splitlines()


def analyze_hal(elf: Path, label: str) -> dict:
    lines = strings_blob(elf)
    tlbin_names = sorted(
        {m.group(1) for line in lines for m in [RE_MCREGISTRY_TLBIN.search(line)] if m}
    )
    paths = sorted(
        {
            line.strip()
            for line in lines
            if RE_ABS_PATH.match(line.strip()) or RE_VENDOR_REL.match(line.strip())
        }
    )
    tee_api = sorted({line for line in lines if line in ("mcOpenDevice", "mcOpenTrustlet", "mcOpenSession")})
    log_hints = sorted({m.group(1) for line in lines for m in [RE_LOG_FMT.search(line)] if m})
    src_paths = sorted(
        line for line in lines if "trustonic/source/external/" in line and line.endswith(".cpp")
    )
    return {
        "label": label,
        "path": elf,
        "size": elf.stat().st_size,
        "sha256": sha256(elf),
        "needed": readelf_needed(elf),
        "tlbin_vendor_paths": tlbin_names,
        "fs_paths": paths,
        "tee_client_api": tee_api,
        "log_hints": log_hints,
        "source_files": src_paths[:8],
    }


def check_registry(
    required_tlbins: set[str],
    vendor_registry: Path,
    data_registry: Path | None,
    dump_registry: Path | None,
    ref_registry: Path | None,
) -> list[str]:
    issues: list[str] = []
    for name in sorted(required_tlbins):
        v = vendor_registry / name
        if not v.is_file():
            issues.append(f"MISSING overlay: vendor/app/mcRegistry/{name} (keymint opens this path)")
            continue
        if dump_registry:
            d = dump_registry / name
            if d.is_file() and sha256(v) != sha256(d):
                issues.append(
                    f"SHA mismatch vs dump: {name} overlay != tmp/out (use X6858 dump, not ref device)"
                )
        if ref_registry:
            r = ref_registry / name
            if r.is_file() and dump_registry and (dump_registry / name).is_file():
                if sha256(r) != sha256(dump_registry / name):
                    issues.append(
                        f"REF vs DUMP differ: {name} — prebuilt keymint is from X6850 tree; "
                        f"0706* must come from X6858 dump"
                    )
        if data_registry:
            du = data_registry / name
            if not du.is_file():
                issues.append(f"OPTIONAL preseed missing: data/vendor/mcRegistry/{name}")
    return issues


def print_report(
    km: dict,
    gk: dict,
    issues: list[str],
    mobicore_drbin: list[str],
) -> int:
    print("=== Trustonic HAL static report ===\n")
    for hal in (km, gk):
        print(f"--- {hal['label']} ---")
        print(f"path: {hal['path']}")
        print(f"size: {hal['size']} sha256: {hal['sha256']}")
        print("NEEDED:", ", ".join(hal["needed"]))
        tee_api = hal["tee_client_api"]
        print("TEE client API:", ", ".join(tee_api) if tee_api else "(none in strings)")
        if hal["tlbin_vendor_paths"]:
            print("Hard-coded vendor tlbin:")
            for t in hal["tlbin_vendor_paths"]:
                print(f"  vendor/app/mcRegistry/{t}")
        if hal["fs_paths"]:
            print("Other filesystem paths:")
            for p in hal["fs_paths"]:
                print(f"  {p}")
        if hal["log_hints"]:
            print("Log strings (match logcat):", ", ".join(hal["log_hints"]))
        print()

    print("--- mobicore -r preload (init.tee.rc) ---")
    for d in mobicore_drbin:
        print(f"  {d}")
    print()

    print("--- Keymint boot chain (from strings, MTK TlcKM) ---")
    print("  1. mcOpenDevice()")
    print("  2. mcOpenTrustlet(rel_path) — ONLY path embedded in binary:")
    for t in km["tlbin_vendor_paths"]:
        print(f"       vendor/app/mcRegistry/{t}")
    print("  3. mcOpenSession() → TEE commands (begin/import/decrypt metadata, etc.)")
    print("  Failure before step 3 → log: 'Cannot open file' / 'Keymaster Trusted Application not found'")
    print("                            / 'Failed to open session to Keymint TA'")
    print()
    print("--- Gatekeeper (TlcTeeGatekeeper) ---")
    print("  Uses mcOpenDevice + mcOpenSession (no tlbin path in strings).")
    print("  Trustlet 0717… loaded via /data/vendor/mcRegistry/ by mobicore when GK opens session.")
    print("  Persist: /mnt/vendor/persist/mcRegistry/failure_records.dat")
    print()

    if issues:
        print("--- ISSUES ---")
        for i in issues:
            print(f"  * {i}")
        print()
        return 1
    print("--- OK: overlay covers keymint hard-coded tlbin paths ---")
    return 0


def parse_drbin_list(init_tee: Path) -> list[str]:
    text = init_tee.read_text(errors="replace")
    return re.findall(r"/vendor/app/mcRegistry/([0-9a-f]{32}\.drbin)", text)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--device",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Device tree root (default: repo root)",
    )
    parser.add_argument(
        "--dump-registry",
        type=Path,
        default=None,
        help="Stock vendor/app/mcRegistry from firmware dump (e.g. tmp/out/...)",
    )
    parser.add_argument(
        "--ref-registry",
        type=Path,
        default=None,
        help="Optional ref X6850 overlay mcRegistry for SHA comparison",
    )
    args = parser.parse_args()
    root = args.device
    hw = root / "recovery/root/vendor/bin/hw"
    km_elf = hw / "android.hardware.security.keymint@3.0-service.trustonic"
    gk_elf = hw / "android.hardware.gatekeeper-service.trustonic"
    vendor_reg = root / "recovery/root/vendor/app/mcRegistry"
    data_reg = root / "recovery/root/data/vendor/mcRegistry"
    init_tee = root / "recovery/root/init.tee.rc"

    if not km_elf.is_file() or not gk_elf.is_file():
        print("HAL binaries not found under recovery/root/vendor/bin/hw", file=sys.stderr)
        return 2

    km = analyze_hal(km_elf, "keymint (recovery prebuilt)")
    gk = analyze_hal(gk_elf, "gatekeeper (recovery prebuilt)")
    required = {f"vendor/app/mcRegistry/{n}" for n in km["tlbin_vendor_paths"]}
    required_names = {n for n in km["tlbin_vendor_paths"]}

    issues = check_registry(
        required_names,
        vendor_reg,
        data_reg if data_reg.is_dir() else None,
        args.dump_registry,
        args.ref_registry,
    )

    # Runtime copies in init (071x set) without hard-coded path in keymint — still needed for GK / TEE
    if init_tee.is_file():
        copy_tlbins = re.findall(
            r"copy /vendor/app/mcRegistry/([0-9a-f]{32}\.tlbin)", init_tee.read_text(errors="replace")
        )
        init_rc = root / "recovery/root/init.recovery.mt6789.rc"
        if init_rc.is_file():
            copy_tlbins += re.findall(
                r"copy /vendor/app/mcRegistry/([0-9a-f]{32}\.tlbin)",
                init_rc.read_text(errors="replace"),
            )
        for name in sorted(set(copy_tlbins)):
            if name not in required_names and not (vendor_reg / name).is_file():
                issues.append(f"init copy but missing in vendor overlay: {name}")

    drbins = parse_drbin_list(init_tee) if init_tee.is_file() else []
    return print_report(km, gk, issues, drbins)


if __name__ == "__main__":
    raise SystemExit(main())