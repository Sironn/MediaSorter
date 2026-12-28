#!/usr/bin/env python3
"""Fail the macOS build if any bundled Mach-O binary requires a newer macOS than allowed."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

MINOS_RE = re.compile(r"^\s*minos\s+(\d+(?:\.\d+){1,2})\s*$", re.M)
LEGACY_RE = re.compile(r"LC_VERSION_MIN_MACOSX.*?^\s*version\s+(\d+(?:\.\d+){1,2})\s*$", re.M | re.S)


def version_tuple(text: str) -> tuple[int, ...]:
    parts = [int(part) for part in text.split(".")]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def binary_min_os(path: Path) -> str:
    out = subprocess.run(["vtool", "-show-build", str(path)], capture_output=True, text=True).stdout
    mins = MINOS_RE.findall(out)
    if not mins:
        mins = LEGACY_RE.findall(out)
    if not mins:
        return ""
    return max(mins, key=version_tuple)


def main() -> int:
    if len(sys.argv) < 2:
        raise SystemExit("usage: check_min_os.py <bundle> [max_min_os]")
    bundle = Path(sys.argv[1])
    maximum = sys.argv[2] if len(sys.argv) > 2 else "12.0"
    if not bundle.exists():
        raise SystemExit(f"bundle not found: {bundle}")

    offenders: list[tuple[str, str]] = []
    scanned = 0
    for path in bundle.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue
        try:
            if path.read_bytes()[:4] not in (b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf",
                                              b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca"):
                continue
        except OSError:
            continue
        scanned += 1
        min_os = binary_min_os(path)
        if min_os and version_tuple(min_os) > version_tuple(maximum):
            offenders.append((min_os, str(path.relative_to(bundle))))

    if offenders:
        print(f"macOS minimum version check failed (allowed <= {maximum}):")
        for min_os, name in sorted(offenders, reverse=True)[:20]:
            print(f"  {min_os}: {name}")
        return 1
    print(f"macOS minimum version check passed: {scanned} binaries <= {maximum}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
