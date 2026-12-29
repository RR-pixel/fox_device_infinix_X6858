#!/usr/bin/env python3
"""
Pack a recovery ramdisk directory into a newc cpio, then ZSTD-compress (OrangeFox build style).

    python3 tools/repack_recovery_ramdisk.py RAMDISK_DIR -o OUT.cpio.zst
    python3 tools/repack_recovery_ramdisk.py RAMDISK_DIR -o OUT.cpio.zst --level 19

Feed OUT.cpio.zst to make_vendor_boot.py as NEW_RAMDISK.
"""
from __future__ import annotations

import argparse
import os
import stat
import struct
import subprocess
import sys


def walk_files(root: str) -> list[tuple[str, str]]:
    """Return (absolute_path, cpio_name) sorted for reproducible archives."""
    out: list[tuple[str, str]] = []
    root = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        filenames.sort()
        for name in filenames:
            ap = os.path.join(dirpath, name)
            rel = os.path.relpath(ap, root)
            if rel == ".":
                continue
            cpio_name = "./" + rel.replace(os.sep, "/")
            out.append((ap, cpio_name))
        for name in dirnames:
            ap = os.path.join(dirpath, name)
            rel = os.path.relpath(ap, root)
            cpio_name = "./" + rel.replace(os.sep, "/")
            out.append((ap, cpio_name + "/"))
    out.sort(key=lambda x: x[1])
    return out


def pack_newc(root: str) -> bytes:
    root = os.path.abspath(root)
    buf = bytearray()
    inode = 300000

    def emit(
        name: str,
        mode: int,
        data: bytes,
        link_target: str | None = None,
    ) -> None:
        nonlocal inode
        namesz = len(name) + 1
        if link_target is not None:
            # newc symlinks: target bytes only (no NUL); matches unpack_vendor_boot.py
            data = link_target.encode()
        filesize = len(data)
        hdr = (
            "070701"
            + "%08x" % inode
            + "%08x" % mode
            + "%08x" % 0  # uid
            + "%08x" % 0  # gid
            + "%08x" % 0  # nlink
            + "%08x" % 0  # mtime
            + "%08x" % filesize
            + "%08x" % 0  # major
            + "%08x" % 0  # minor
            + "%08x" % 0  # rmajor
            + "%08x" % 0  # rminor
            + "%08x" % namesz
            + "%08x" % 0
        ).encode("ascii")
        assert len(hdr) == 110
        buf.extend(hdr)
        buf.extend(name.encode() + b"\0")
        pad = (4 - (len(buf) % 4)) % 4
        buf.extend(b"\0" * pad)
        if filesize:
            buf.extend(data)
            pad = (4 - (len(buf) % 4)) % 4
            buf.extend(b"\0" * pad)
        inode += 1

    for ap, cpio_name in walk_files(root):
        st = os.lstat(ap)
        mode = st.st_mode & 0o177777
        if stat.S_ISDIR(st.st_mode) and not cpio_name.endswith("/"):
            cpio_name += "/"
        if stat.S_ISLNK(st.st_mode):
            emit(cpio_name, stat.S_IFLNK | 0o777, b"", os.readlink(ap))
        elif stat.S_ISDIR(st.st_mode):
            emit(cpio_name, stat.S_IFDIR | (mode & 0o777), b"")
        elif stat.S_ISREG(st.st_mode):
            with open(ap, "rb") as f:
                emit(cpio_name, stat.S_IFREG | (mode & 0o777), f.read())
        else:
            raise ValueError("unsupported file type: %s" % ap)

    emit("TRAILER!!!", 0, b"")
    return bytes(buf)


def zstd_compress(data: bytes, level: int) -> bytes:
    return subprocess.run(
        ["zstd", "-q", f"-{level}", "--no-check", "-c"],
        input=data,
        stdout=subprocess.PIPE,
        check=True,
    ).stdout


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ramdisk_dir", help="Unpacked recovery ramdisk root (cpio paths)")
    ap.add_argument("-o", "--output", required=True, help="Output .cpio.zst path")
    ap.add_argument("--level", type=int, default=19, help="ZSTD level (default 19)")
    args = ap.parse_args()
    if not os.path.isdir(args.ramdisk_dir):
        print("not a directory: %s" % args.ramdisk_dir, file=sys.stderr)
        return 1
    raw = pack_newc(args.ramdisk_dir)
    comp = zstd_compress(raw, args.level)
    with open(args.output, "wb") as f:
        f.write(comp)
    print(
        "raw_cpio=%d (%.2f MiB) compressed=%d (%.2f MiB) ratio=%.2fx -> %s"
        % (
            len(raw),
            len(raw) / 1048576,
            len(comp),
            len(comp) / 1048576,
            len(raw) / len(comp),
            args.output,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())