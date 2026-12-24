#!/usr/bin/env python3
"""Read, validate and bump MediaSorter's version in mediasorter/__init__.py."""

from __future__ import annotations

import re
import sys
from pathlib import Path

INIT = Path(__file__).resolve().parents[1] / "mediasorter" / "__init__.py"
PATTERN = re.compile(r'^(__version__\s*=\s*")([^"]+)(")', re.M)
SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")


def get_version() -> str:
    match = PATTERN.search(INIT.read_text(encoding="utf-8"))
    if not match:
        raise SystemExit("Cannot find __version__ in mediasorter/__init__.py")
    version = match.group(2)
    if not SEMVER.match(version):
        raise SystemExit(f"Invalid semantic version: {version}")
    return version


def bump(version: str, level: str) -> str:
    if not SEMVER.match(version):
        raise SystemExit(f"Invalid semantic version: {version}")
    major, minor, patch = (int(part) for part in version.split("."))
    if level == "major":
        major, minor, patch = major + 1, 0, 0
    elif level == "minor":
        minor, patch = minor + 1, 0
    elif level == "patch":
        patch += 1
    else:
        raise SystemExit(f"Invalid bump level: {level}")
    return f"{major}.{minor}.{patch}"


def set_version(version: str) -> None:
    if not SEMVER.match(version):
        raise SystemExit(f"Invalid semantic version: {version}")
    text = INIT.read_text(encoding="utf-8")
    updated, count = PATTERN.subn(lambda m: f"{m.group(1)}{version}{m.group(3)}", text, count=1)
    if count != 1:
        raise SystemExit("Cannot find __version__ in mediasorter/__init__.py")
    INIT.write_text(updated, encoding="utf-8")


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "get"
    if cmd == "get":
        print(get_version())
    elif cmd == "bump":
        print(bump(get_version(), argv[1] if len(argv) > 1 else "patch"))
    elif cmd == "set":
        if len(argv) < 2:
            raise SystemExit("usage: version.py set <x.y.z>")
        set_version(argv[1])
        print(argv[1])
    else:
        raise SystemExit(f"Unknown command: {cmd}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
