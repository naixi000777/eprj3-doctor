#!/usr/bin/env python3
"""Run one official CLI command and preserve an auditable raw transcript.

Usage:
  python cli_capture.py --log-dir logs --label 01_doctor --exe PATH -- doctor

The child receives a case-insensitively de-duplicated copy of the current
environment. This avoids a Windows PowerShell 5 Start-Process bug when both
NO_PROXY and no_proxy exist. No network or editor state is changed here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def clean_env() -> dict[str, str]:
    # Windows environment names are case-insensitive. Keep the last spelling.
    result: dict[str, str] = {}
    for key, value in os.environ.items():
        result[key.upper()] = value
    return result


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", required=True)
    parser.add_argument("--log-dir", required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--timeout", type=float, default=None)
    parser.add_argument("--stdin-file", default=None)
    parser.add_argument("args", nargs=argparse.REMAINDER)
    ns = parser.parse_args()
    args = ns.args
    if args and args[0] == "--":
        args = args[1:]
    log_dir = Path(ns.log_dir).resolve()
    log_dir.mkdir(parents=True, exist_ok=True)
    stem = ns.label
    out_path = log_dir / f"{stem}.stdout"
    err_path = log_dir / f"{stem}.stderr"
    meta_path = log_dir / f"{stem}.meta.json"
    # Windows PowerShell 5 strips JSON quotes from native command arguments.
    # A token `@json:path/to/file.json` is expanded here so structured --args
    # reaches the official CLI byte-for-byte without shell quoting surprises.
    expanded_args: list[str] = []
    for arg in args:
        if arg.startswith("@json:"):
            expanded_args.append(Path(arg[len("@json:"):]).read_text(encoding="utf-8-sig").strip())
        else:
            expanded_args.append(arg)
    command = [ns.exe, *expanded_args]
    started = utc_now()
    t0 = time.monotonic()
    timed_out = False
    stdin = open(ns.stdin_file, "rb") if ns.stdin_file else None
    try:
        p = subprocess.run(
            command,
            input=None if stdin else None,
            stdin=stdin,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=clean_env(),
            timeout=ns.timeout,
            cwd=str(Path.cwd()),
        )
        rc = p.returncode
        out, err = p.stdout, p.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        rc = None
        out = exc.stdout or b""
        err = exc.stderr or b""
        if not isinstance(out, bytes):
            out = str(out).encode()
        if not isinstance(err, bytes):
            err = str(err).encode()
    finally:
        if stdin:
            stdin.close()
        elapsed = round((time.monotonic() - t0) * 1000, 1)
        finished = utc_now()
    out_path.write_bytes(out)
    err_path.write_bytes(err)
    meta = {
        "label": stem,
        "startedAtUtc": started,
        "finishedAtUtc": finished,
        "elapsedMs": elapsed,
        "executable": ns.exe,
        "argvTail": expanded_args,
        "cwd": str(Path.cwd()),
        "commandLineDisplay": subprocess.list2cmdline(command),
        "exitCode": rc,
        "timedOut": timed_out,
        "stdout": {"path": str(out_path), "bytes": len(out), "sha256": sha(out)},
        "stderr": {"path": str(err_path), "bytes": len(err), "sha256": sha(err)},
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{stem}] exit={rc} timeouts={timed_out} elapsed_ms={elapsed} stdout={len(out)} stderr={len(err)}")
    if out:
        sys.stdout.buffer.write(out)
        if not out.endswith(b"\n"):
            sys.stdout.buffer.write(b"\n")
    if err:
        sys.stderr.buffer.write(err)
    return 0 if rc == 0 and not timed_out else (rc if rc is not None else 124)


if __name__ == "__main__":
    raise SystemExit(main())
