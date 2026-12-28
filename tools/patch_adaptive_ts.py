#!/usr/bin/env python3
"""Recovery-only patch for Infinix X6858 stock adaptive-ts.ko (from firmware dump)."""
import argparse
import hashlib
import struct
from pathlib import Path

# tmp/out/odm_dlkm/lib/modules/adaptive-ts.ko
SOURCE_SHA256 = (
    "859e0f7d2ff90177952c9c3d721b1043e34e259429a821dac2fae75ebd0f925f"
)
SOURCE_SIZE = 296544
# .text+0xdec: mov w9, #0x304  ->  mov w9, #0x300 (allow recovery boot mode 2)
PATCH_OFFSET = 0x5DEC
ORIGINAL = bytes.fromhex("89608052")
REPLACEMENT = bytes.fromhex("09608052")


def boot_mode_result(mode, denied_mask):
    if mode > 9:
        return 0
    if (1 << mode) & 0x52:
        return 2
    return int(bool((1 << mode) & denied_mask))


def patch_module(source: Path, destination: Path) -> None:
    data = source.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != SOURCE_SIZE or digest != SOURCE_SHA256:
        raise ValueError(
            "Input is not the audited stock X6858 adaptive-ts.ko; refusing to patch"
        )
    if data[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<HH", data, 16) != (1, 183):
        raise ValueError("Expected an AArch64 ELF64 little-endian relocatable module")
    if data[PATCH_OFFSET:PATCH_OFFSET + 4] != ORIGINAL:
        raise ValueError(
            f"Recovery boot-mode mask at 0x{PATCH_OFFSET:x} does not match stock"
        )

    original = [boot_mode_result(m, 0x304) for m in range(16)]
    patched = [boot_mode_result(m, 0x300) for m in range(16)]
    if [m for m in range(16) if original[m] != patched[m]] != [2]:
        raise ValueError("Patch must change recovery mode 2 only")

    out = bytearray(data)
    out[PATCH_OFFSET:PATCH_OFFSET + 4] = REPLACEMENT
    changed = [i for i, (a, b) in enumerate(zip(data, out)) if a != b]
    if len(changed) != 1 or changed[0] not in range(PATCH_OFFSET, PATCH_OFFSET + 4):
        raise ValueError(f"Unexpected diff offsets: {[hex(i) for i in changed]}")
    if source.resolve() == destination.resolve():
        raise ValueError("Destination must differ from source (preserve stock copy)")

    destination.write_bytes(out)
    print(f"source_sha256={SOURCE_SHA256}")
    print(f"patched_sha256={hashlib.sha256(out).hexdigest()}")
    print(
        f"offset=0x{PATCH_OFFSET:x} instruction={ORIGINAL.hex()}->{REPLACEMENT.hex()}"
    )
    print("bootmode=2: return 1 (skip touch) -> 0 (load); other modes unchanged")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Stock adaptive-ts.ko from dump")
    parser.add_argument("destination", type=Path, help="Patched output for recovery overlay")
    args = parser.parse_args()
    patch_module(args.source, args.destination)