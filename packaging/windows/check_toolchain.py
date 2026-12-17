# -*- coding: utf-8 -*-
"""Verify the pinned Python/build-tool chain for Windows packaging.

Usage:
    python check_toolchain.py --python-only
    python check_toolchain.py --installed
    python check_toolchain.py --requirements

Exit code 0 means every checked pin matches toolchain-lock.json; mismatches are
reported to stderr and exit with 1.  No files are modified.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import platform
import re
import struct
import sys
from pathlib import Path

WIN = Path(__file__).resolve().parent
LOCK_PATH = WIN / "toolchain-lock.json"
REQUIREMENTS_PATH = WIN / "requirements-build.txt"


def load_lock() -> dict:
    return json.loads(LOCK_PATH.read_text(encoding="utf-8"))


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def parse_requirements(path: Path = REQUIREMENTS_PATH) -> dict[str, str]:
    pins: dict[str, str] = {}
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+!-]+)", line)
        if not match:
            raise ValueError(f"{path.name}:{lineno}: dependency must be exact name==version pin: {raw!r}")
        name = _norm(match.group(1))
        if name in pins:
            raise ValueError(f"{path.name}:{lineno}: duplicate pin for {name}")
        pins[name] = match.group(2)
    return pins


def expected_pins() -> dict[str, str]:
    lock = load_lock()
    locked = {_norm(k): v for k, v in lock["build_dependencies"].items()}
    required = parse_requirements()
    if locked != required:
        raise ValueError(
            "requirements-build.txt and toolchain-lock.json differ: "
            f"requirements={required!r} lock={locked!r}"
        )
    return locked


def check_python(lock: dict | None = None) -> list[str]:
    lock = lock or load_lock()
    expected = lock["python"]
    errors: list[str] = []
    actual = platform.python_version()
    if actual != expected["version"]:
        errors.append(f"Python version {actual} != pinned {expected['version']}")
    if platform.python_implementation() != expected["implementation"]:
        errors.append(
            f"Python implementation {platform.python_implementation()} != pinned {expected['implementation']}"
        )
    bits = struct.calcsize("P") * 8
    want_bits = 64 if expected["architecture"] == "64-bit" else 32
    if bits != want_bits:
        errors.append(f"Python pointer width {bits}-bit != pinned {expected['architecture']}")
    return errors


def check_installed(lock: dict | None = None) -> list[str]:
    lock = lock or load_lock()
    errors = check_python(lock)
    pins = {_norm(k): v for k, v in lock["build_dependencies"].items()}
    for name, want in sorted(pins.items()):
        try:
            got = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            errors.append(f"{name}: not installed (pinned {want})")
            continue
        if got != want:
            errors.append(f"{name}: installed {got} != pinned {want}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--python-only", action="store_true", help="check interpreter only (before venv creation)")
    mode.add_argument("--installed", action="store_true", help="check interpreter and every pinned distribution")
    mode.add_argument("--requirements", action="store_true", help="check requirements pins match the lock file")
    args = parser.parse_args(argv)
    try:
        if args.requirements:
            pins = expected_pins()
            errors: list[str] = []
            print(f"[toolchain] lock/requirements agree ({len(pins)} exact pins)")
        elif args.python_only:
            errors = check_python()
        else:
            errors = check_installed()
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"[toolchain] configuration error: {exc}", file=sys.stderr)
        return 1
    if errors:
        print("[toolchain] verification failed:", file=sys.stderr)
        for item in errors:
            print(f"  - {item}", file=sys.stderr)
        return 1
    if not args.requirements:
        print(f"[toolchain] OK: CPython {platform.python_version()} and pinned build dependencies verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
