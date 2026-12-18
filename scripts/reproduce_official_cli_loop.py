#!/usr/bin/env python3
"""Reproduce the official EasyEDA/JLCEDA CLI real-project evidence loop.

What it does, from fresh copies under --run-root:
  A. STM32Ruler public board: headless open -> explicit PCB openDocument ->
     waitForDocumentReady -> official Gerber/BOM/PnP export -> close own session.
  B. agent-eda-flow "case2 fixed" public board:
     Doctor strict original FAIL(W001) -> official API silkscreen remediation ->
     Doctor strict PASS -> controlled R1 regression -> Doctor strict FAIL(W001) ->
     official API repair -> Doctor strict PASS -> fresh reopen -> verify on-disk
     positions in the live model -> official Gerber/BOM/PnP export -> close.

Requirements: Python 3.10+, git, installed official lceda-pro/easyeda-pro with
its CLI bridge available, and the EPRJ3 Doctor source in this checkout (src/).
No server stop/activate/abort is called. Only sessions opened by this run are
closed with --destroy true. Network is used only for git clone of the two
pinned public repositories (unless a clone cache already exists).

Example (replace placeholders; all paths are passed as native arguments):
  python scripts/reproduce_official_cli_loop.py --run-root <FRESH_WORK_DIR> \
    --client "<OFFICIAL_CLIENT_EXE>" --doctor-src "<THIS_REPO>/src"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
# Callback JavaScript, capture helper and artifact checker are archived next to
# the public evidence so this script does not depend on the private run folder.
HELPER_DIR = REPO_ROOT / "evidence" / "official-cli-loop" / "repro"
CALLS_DIR = REPO_ROOT / "evidence" / "official-cli-loop" / "calls"
PY = sys.executable


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json_bytes(b: bytes):
    return json.loads(b.decode("utf-8-sig"))


class Repro:
    def __init__(self, a):
        self.a = a
        self.root = Path(a.run_root).resolve()
        self.logdir = self.root / "logs"
        self.reqdir = self.root / "requests"
        self.docdir = self.root / "evidence" / "doctor"
        for d in (self.logdir, self.reqdir, self.docdir, self.root / "sources", self.root / "projects"):
            d.mkdir(parents=True, exist_ok=True)
        self.client = self._find_client(a.client)
        self.doctor_src = self._find_doctor_src(a.doctor_src)
        self.doctor_python = a.doctor_python or PY
        self.artifacts = {}
        self.checks = {}
        self.sessions = []
        self.sources = {}
        self.env = os.environ.copy()
        old_pp = self.env.get("PYTHONPATH", "")
        self.env["PYTHONPATH"] = str(self.doctor_src) + (os.pathsep + old_pp if old_pp else "")
        self.env["PYTHONDONTWRITEBYTECODE"] = "1"
        print(f"[setup] root={self.root}\n[setup] client={self.client}\n[setup] doctor_src={self.doctor_src}")

    @staticmethod
    def _find_client(explicit):
        if explicit:
            return explicit
        for k in ("LCEDA_CLI", "EASYEDA_CLI"):
            if os.environ.get(k):
                return os.environ[k]
        for n in ("lceda-pro", "easyeda-pro"):
            p = shutil.which(n)
            if p:
                return p
        raise SystemExit("Official CLI executable not found. Pass --client or set LCEDA_CLI.")

    @staticmethod
    def _find_doctor_src(explicit):
        cands = []
        if explicit:
            cands.append(Path(explicit))
        if os.environ.get("EPRJ3_DOCTOR_SRC"):
            cands.append(Path(os.environ["EPRJ3_DOCTOR_SRC"]))
        cands += [REPO_ROOT / "src", Path.cwd() / "src"]
        for c in cands:
            for sub in (c, c / "src"):
                if (sub / "eprj3_doctor" / "__init__.py").is_file():
                    return sub.resolve()
        raise SystemExit("Doctor source not found. Pass --doctor-src pointing at .../eprj3_doctor parent.")

    def capture(self, label, exe, tail, timeout):
        cmd = [PY, str(HELPER_DIR / "cli_capture.py"), "--exe", str(exe), "--log-dir", str(self.logdir),
               "--label", label, "--timeout", str(timeout), "--", *[str(x) for x in tail]]
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=self.env,
                           timeout=timeout + 15)
        prefix = self.logdir / label
        meta = json.loads(Path(str(prefix) + ".meta.json").read_text(encoding="utf-8"))
        if not Path(str(prefix) + ".stdout").exists() or not Path(str(prefix) + ".meta.json").exists():
            raise RuntimeError(f"{label}: capture failed rc={p.returncode} {p.stderr[-500:]!r}")
        print(f"[{label}] exit={meta['exitCode']} elapsedMs={meta['elapsedMs']} stderrBytes={meta['stderr']['bytes']}")
        return meta

    def cli(self, label, tail, timeout=180):
        return self.capture(label, self.client, tail, timeout)

    def cli_json(self, label, tail, timeout=180, require_ok=True):
        m = self.cli(label, tail, timeout)
        raw = Path(m["stdout"]["path"])
        try:
            j = load_json_bytes(raw.read_bytes())
        except Exception as e:
            stderr = Path(m["stderr"]["path"]).read_text(encoding="utf-8", errors="replace")
            raise RuntimeError(f"{label}: invalid JSON stdout, stderr={stderr[-500:]!r}: {e}")
        if require_ok and not j.get("ok"):
            raise RuntimeError(f"{label}: official CLI error: {j.get('error')}")
        return j, m

    def doctor(self, label, project_file, report_name, expect_exit, expect_warning=None):
        report = self.docdir / report_name
        if report.exists():
            report.unlink()
        args = ["-c",
                "import sys; from eprj3_doctor.cli import main; sys.argv=['eprj3-doctor']+sys.argv[1:]; sys.exit(main())",
                "check", project_file.as_posix(), "--strict", "--format", "json", "--no-color", "--json-out", report.as_posix()]
        m = self.capture(label, self.doctor_python, args, 120)
        rep = json.loads(report.read_text(encoding="utf-8-sig"))
        s = rep["summary"]
        print(f"    Doctor: exit={m['exitCode']} total={s['total_findings']} error={s['error']} warning={s['warning']} coverage={rep['coverage']['coverage_status']}")
        self.checks[label] = {"exitCode": m["exitCode"], "summary": s,
                              "coverage": rep["coverage"]["coverage_status"],
                              "report": str(report), "reportSha256": sha256_file(report)}
        if m["exitCode"] != expect_exit:
            raise RuntimeError(f"{label}: expected Doctor exit {expect_exit}, got {m['exitCode']}")
        if expect_warning is not None and s["warning"] != expect_warning:
            raise RuntimeError(f"{label}: expected {expect_warning} warnings, got {s['warning']}")
        return rep, m

    def invoke(self, label, sid, script, args=None, budget_ms=170000):
        tail = ["invoke", "--session", sid, "--ext-uuid", "eda",
                "--code-file", (CALLS_DIR / script).as_posix(), "--timeout", str(budget_ms)]
        if args is not None:
            req = self.reqdir / f"{label}.json"
            req.write_text(json.dumps(args, ensure_ascii=False, indent=2), encoding="utf-8")
            tail += ["--args", "@json:" + req.as_posix()]
        j, m = self.cli_json(label, tail, timeout=budget_ms / 1000 + 25)
        if "value" not in j:
            raise RuntimeError(f"{label}: invoke returned no value: {j}")
        return j, m

    def git_clone(self, name, url, commit):
        dest = self.root / "sources" / name
        if not (dest / ".git").is_dir():
            subprocess.run(["git", "clone", "--quiet", url, str(dest)], check=True)
        head = subprocess.run(["git", "-C", str(dest), "rev-parse", "HEAD"], check=True,
                              stdout=subprocess.PIPE, text=True).stdout.strip()
        if head != commit:
            subprocess.run(["git", "-C", str(dest), "checkout", "--quiet", commit], check=True)
        actual = subprocess.run(["git", "-C", str(dest), "rev-parse", "HEAD"], check=True,
                                stdout=subprocess.PIPE, text=True).stdout.strip()
        if actual != commit:
            raise RuntimeError(f"{name}: commit mismatch {actual} != {commit}")
        lic = dest / "LICENSE"
        self.sources[name] = {"url": url, "commit": actual,
                              "licenseFile": str(lic) if lic.exists() else None,
                              "licenseFirstLine": lic.read_text(encoding="utf-8", errors="replace").splitlines()[0] if lic.exists() else None,
                              "licenseSha256": sha256_file(lic) if lic.exists() else None}
        return dest

    def open_session(self, label, project_file):
        j, _ = self.cli_json(label, ["open", "--path", project_file.as_posix(), "--headless", "true"], timeout=90)
        sid = j["value"]["sessionId"]
        self.sessions.append(sid)
        return sid

    def close_session(self, label, sid):
        j, _ = self.cli_json(label, ["session", "close", "--session", sid, "--destroy", "true"], timeout=45)
        if j["value"].get("status") != "closed":
            raise RuntimeError(f"{label}: session not closed: {j}")
        self.sessions.remove(sid)

    @staticmethod
    def _pcb_file(project_dir: Path) -> Path:
        # The official save canonicalizes PCB1.epcb2 to pcb1.epcb2 on Windows.
        matches = [p for p in (project_dir / "pcb").iterdir() if p.suffix.lower() == ".epcb2"]
        if len(matches) != 1:
            raise RuntimeError(f"Expected one PCB source, found {matches}")
        return matches[0]

    @staticmethod
    def _disk_designators(disk: Path):
        """Return visible top-silkscreen Designator value -> y (mil), or None if mid-write."""
        try:
            out = {}
            for ln in disk.read_text(encoding="utf-8").splitlines():
                if '"key":"Designator"' not in ln or '"layerId":3' not in ln:
                    continue
                _, payload = ln.split("||", 1)
                d = json.loads(payload.rstrip("|"))
                if d.get("valueVisible") is True and d.get("layerId") == 3:
                    out[d["value"]] = d["y"]
            return out if len(out) == 13 else None
        except (OSError, UnicodeDecodeError, ValueError, KeyError):
            return None

    def _await_disk_designators(self, label, disk: Path, expected: dict, timeout_s=30):
        """Official docs: PCB_Document.save()==true does NOT mean disk is updated.

        Poll the actual .epcb2 source until its visible designators match the
        just-acknowledged in-memory state before running the independent gate.
        """
        deadline = time.monotonic() + timeout_s
        last = None
        while time.monotonic() < deadline:
            last = self._disk_designators(disk)
            if last == expected:
                return last
            time.sleep(0.15)
        raise RuntimeError(f"{label}: disk did not reach expected persisted state within {timeout_s}s; last={last}; expected={expected}")

    def export_all(self, tag, sid, outdir, display):
        # saveFileToFileSystem returns false when the destination directory is absent.
        outdir.mkdir(parents=True, exist_ok=True)
        reqs = {
            "gerber": {"kind": "gerber", "fileName": display + "_Gerber", "storedName": display + "_Gerber.zip"},
            "bom": {"kind": "bom", "fileName": display + "_BOM", "fileType": "xlsx", "storedName": display + "_BOM.xlsx"},
            "pnp": {"kind": "pnp", "fileName": display + "_PnP", "fileType": "xlsx", "unit": "mm", "storedName": display + "_PnP.xlsx"},
        }
        out = {}
        for kind in ("gerber", "bom", "pnp"):
            req = dict(reqs[kind]); req["outDir"] = outdir.as_posix()
            j, m = self.invoke(f"{tag}_export_{kind}", sid, "export_one.js", req)
            v = j["value"]
            if not (v.get("ok") is True and v.get("saved") is True and v.get("file", {}).get("size", 0) > 0):
                raise RuntimeError(f"{tag}: {kind} export did not succeed: {v}")
            actual = next((p for p in outdir.iterdir() if p.name.lower() == req["storedName"].lower()), None)
            if actual is None or actual.stat().st_size <= 0:
                raise RuntimeError(f"{tag}: {kind} output missing/empty on disk")
            if actual.stat().st_size != v["file"]["size"]:
                raise RuntimeError(f"{tag}: {kind} byte count mismatch API vs disk")
            out[kind] = {"path": str(actual), "bytes": actual.stat().st_size, "sha256": sha256_file(actual),
                         "officialInvokeExit": m["exitCode"], "getterMs": v.get("getterMs"),
                         "cliElapsedMs": m["elapsedMs"], "rawResponse": m["stdout"]["path"],
                         "stderrBytes": m["stderr"]["bytes"], "responseFile": v.get("file")}
            print(f"    {kind}: {actual.name} {actual.stat().st_size} B sha256={out[kind]['sha256']}")
        self.artifacts[tag] = out
        return out

    def run_stm32(self):
        print("\n=== A. STM32Ruler export on original public board ===")
        repo = self.git_clone("STM32Ruler", "https://github.com/klxf/STM32Ruler_Demo.eprj3.git",
                              "b8485fc911f9e98571d5891d1356d8e5d9f0f178")
        proj = self.root / "projects" / "stm32-ruler"
        if not proj.exists():
            shutil.copytree(repo, proj, ignore=shutil.ignore_patterns(".git"))
        target = proj / "STM32Ruler_Demo.eprj3"
        sid = self.open_session("stm32_open", target)
        try:
            load, _ = self.invoke("stm32_open_pcb", sid, "open_pcb.js", budget_ms=95000)
            lv = load["value"]
            if not lv.get("ready") or lv.get("readyStateAfter") != "ready":
                raise RuntimeError(f"PCB was not ready after explicit openDocument: {lv}")
            if "Ruler1" not in [t.get("title") for t in lv.get("treeAfter", {}).get("tabs", [])]:
                raise RuntimeError("Ruler1 tab absent after explicit openDocument")
            self.export_all("stm32_original", sid, self.root / "exports" / "stm32-orig", "STM32Ruler")
        finally:
            self.close_session("stm32_close", sid)

    def run_emc(self):
        print("\n=== B. agent-eda-flow case2 fixed: remediation/regression/repair/export ===")
        repo = self.git_clone("agent-eda-flow", "https://github.com/linxi27667/agent-eda-flow.git",
                              "fb441236815e7c0d1c26ed79307064250c25a8cc")
        src = repo / "examples" / "case2-4layer-mcu-emc-audit" / "fixed_board"
        proj = self.root / "projects" / "emc-fixed"
        if not proj.exists():
            shutil.copytree(src, proj)
        target = proj / "mcu_4layer_emc_fixed.eprj3"
        rep, _ = self.doctor("emc_original", target, "emc_original_v031.json", 1, 12)
        if rep["summary"]["by_rule"] != {"silkscreen_clearance": 12} or rep["coverage"]["coverage_status"] != "FULL":
            raise RuntimeError("Unexpected original EMC Doctor baseline")
        original_hash = sha256_file(self._pcb_file(proj))
        orig_y = {"CN1": 1100, "D1": 960, "R1": 1100, "R2": 1100, "C1": 1100, "C4": 775,
                  "X1": 700, "C2": 520, "C3": 520, "R3": 960, "CN2": 960, "D2": 1160}
        target_y = {"CN1": 1150, "D1": 1010, "R1": 1150, "R2": 1150, "C1": 1150, "C4": 820,
                    "X1": 750, "C2": 560, "C3": 560, "R3": 1000, "CN2": 1020, "D2": 1210}
        expected_clean = dict(target_y); expected_clean["U1"] = 700
        expected_regressed = dict(expected_clean); expected_regressed["R1"] = 1100
        sid = self.open_session("emc_open_edit", target)
        try:
            load, _ = self.invoke("emc_open_pcb", sid, "open_pcb.js", budget_ms=95000)
            if not load["value"].get("ready"):
                raise RuntimeError("EMC PCB did not become ready")
            inv, _ = self.invoke("emc_inspect_before", sid, "inspect_pcb_primitives.js", budget_ms=65000)
            model = inv["value"]["model"]
            if model["components"]["count"] != 13 or not model["attributes"]["rows"]:
                raise RuntimeError("Unexpected EMC primitive inventory")
            by_des = {r["Value"]: r for r in model["attributes"]["rows"]
                      if r.get("Key") == "Designator" and r.get("ValueVisible") is True}
            moves = []
            for d, yy in orig_y.items():
                r = by_des.get(d)
                if not r or r.get("Layer") != 3 or r.get("Y") != yy:
                    raise RuntimeError(f"Unexpected original designator state for {d}: {r}")
                moves.append({"designator": d, "primitiveId": r["PrimitiveId"], "fromYMil": yy, "toYMil": target_y[d]})
            inv, _ = self.invoke("emc_relocate_silks", sid, "relocate_designators.js",
                                 {"purpose": "Move visible reference designators clear of top-layer pads; leave component placement/copper untouched.", "moves": moves})
            v = inv["value"]
            if not (v.get("saveReturned") is True and all(x.get("ok") for x in v.get("moves", []))):
                raise RuntimeError("Relocation invocation did not verify/save")
            observed_clean = self._await_disk_designators("emc_relocate_silks", self._pcb_file(proj), expected_clean)
            self.checks["emc_disk_y_after_remediation"] = observed_clean
            cleaned_hash = sha256_file(self._pcb_file(proj))
            if cleaned_hash == original_hash:
                raise RuntimeError("Official save returned true but disk hash did not change")
            clean_rep, _ = self.doctor("emc_clean_strict_pass", target, "emc_cleaned_baseline_pass_v031.json", 0, 0)
            if clean_rep["coverage"]["coverage_status"] != "FULL" or not all(
                    v["status"] in ("executed", "disabled") for v in clean_rep["coverage"]["rules"].values()):
                raise RuntimeError("Doctor clean coverage not FULL")
            # Controlled regression on the already-clean derivative.
            inv, _ = self.invoke("emc_regress_r1", sid, "relocate_designators.js",
                                 {"purpose": "Controlled W001 regression: move R1 reference designator back over pads.", "moves": [moves[2] | {"fromYMil": 1150, "toYMil": 1100}]})
            if not (inv["value"].get("saveReturned") is True and inv["value"]["moves"][0]["ok"]):
                raise RuntimeError("Regression write failed")
            observed_bad = self._await_disk_designators("emc_regress_r1", self._pcb_file(proj), expected_regressed)
            self.checks["emc_disk_y_after_regression"] = observed_bad
            bad_hash = sha256_file(self._pcb_file(proj))
            bad_rep, _ = self.doctor("emc_regression_strict_fail", target, "emc_regression_fail_v031.json", 1, 1)
            fs = bad_rep["findings"]
            if len(fs) != 1 or fs[0]["rule_id"] != "W001" or fs[0]["location"].get("designator") != "R1" or fs[0]["extra"].get("issue") != "silk_on_pad":
                raise RuntimeError(f"Unexpected regression finding: {fs}")
            # Repair the regression.
            inv, _ = self.invoke("emc_repair_r1", sid, "relocate_designators.js",
                                 {"purpose": "Repair W001: return R1 reference designator to the verified clear position.", "moves": [moves[2] | {"fromYMil": 1100, "toYMil": 1150}]})
            if not (inv["value"].get("saveReturned") is True and inv["value"]["moves"][0]["ok"]):
                raise RuntimeError("Repair write failed")
            observed_repaired = self._await_disk_designators("emc_repair_r1", self._pcb_file(proj), expected_clean)
            self.checks["emc_disk_y_after_repair"] = observed_repaired
            repaired_hash = sha256_file(self._pcb_file(proj))
            rep_rep, _ = self.doctor("emc_repaired_strict_pass", target, "emc_repaired_pass_v031.json", 0, 0)
            self.checks["emc_hashes"] = {"original": original_hash, "cleaned": cleaned_hash,
                                         "regression": bad_hash, "repaired": repaired_hash}
            print(f"    disk hashes: original={original_hash[:12]} cleaned={cleaned_hash[:12]} regress={bad_hash[:12]} repaired={repaired_hash[:12]}")
            # Both passes have identical deterministic Doctor reports; official saves regenerate UUID/serialization.
            self.checks["emc_reports_equal_clean_vs_repaired"] = (clean_rep == rep_rep)
        finally:
            self.close_session("emc_close_edit_session", sid)
        # Fresh reopen proves recovered state came from persisted disk, then export that exact version.
        sid2 = self.open_session("emc_reopen_repaired", target)
        try:
            load, _ = self.invoke("emc_reopen_load_pcb", sid2, "open_pcb.js", budget_ms=95000)
            if not load["value"].get("ready") or "PCB1" not in [t.get("title") for t in load["value"]["treeAfter"].get("tabs", [])]:
                raise RuntimeError("Reopened repaired PCB not ready")
            inv, _ = self.invoke("emc_inspect_repaired_fresh", sid2, "inspect_pcb_primitives.js", budget_ms=65000)
            model = inv["value"]["model"]
            by_des = {r["Value"]: r for r in model["attributes"]["rows"]
                      if r.get("Key") == "Designator" and r.get("ValueVisible") is True}
            observed = {d: by_des[d]["Y"] for d in target_y}
            if observed != target_y or by_des["U1"]["Y"] != 700 or model["components"]["count"] != 13:
                raise RuntimeError(f"Fresh live model does not match repaired design: {observed}")
            self.checks["emc_persisted_designator_y_mil"] = {d: by_des[d]["Y"] for d in sorted(by_des)}
            self.export_all("emc_repaired_final", sid2, self.root / "exports" / "emc-final", "EMC4Layer")
            self.checks["emc_disk_hash_at_export"] = sha256_file(self._pcb_file(proj))
            if self.checks["emc_disk_hash_at_export"] != repaired_hash:
                raise RuntimeError("Disk changed between repaired Doctor gate and export")
        finally:
            self.close_session("emc_close_export_session", sid2)

    def run(self):
        j, m = self.cli_json("00_doctor_initial", ["doctor"], timeout=45)
        state = j["value"]
        jm, _ = self.cli_json("00_mode_query", ["mode", "query"], timeout=45)
        self.checks["initial_bridge"] = {"doctor": state, "mode": jm["value"], "doctorElapsedMs": m["elapsedMs"]}
        print(f"[bridge] connected={state.get('connected')} versionMatch={state.get('versionMatch')} bridge={state.get('bridgeVersion')} mode={jm['value'].get('mode')}")
        if self.a.only in ("all", "stm32"):
            self.run_stm32()
        if self.a.only in ("all", "emc"):
            self.run_emc()
        jl, _ = self.cli_json("99_session_list_final", ["session", "list"], timeout=45)
        mine = [s for s in jl["value"] if s["sessionId"] in self.sessions]
        if mine:
            raise RuntimeError(f"Sessions still live: {mine}")
        self.checks["own_sessions_remaining"] = mine
        summary = {"schema": "cli-loop.repro/v1", "finishedAtUtc": now(), "client": self.client,
                   "platform": platform.platform(), "python": PY, "doctorSource": str(self.doctor_src),
                   "sources": self.sources, "checks": self.checks, "artifacts": self.artifacts}
        (self.root / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n[done] summary={self.root / 'summary.json'}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run-root", default=str(Path.cwd() / "official-cli-loop-run" / datetime.now().strftime("%Y%m%d-%H%M%S")))
    p.add_argument("--only", choices=["all", "stm32", "emc"], default="all")
    p.add_argument("--client", default=None, help="official lceda-pro/easyeda-pro executable; or LCEDA_CLI")
    p.add_argument("--doctor-src", default=None, help="path to src containing eprj3_doctor; or EPRJ3_DOCTOR_SRC")
    p.add_argument("--doctor-python", default=None)
    a = p.parse_args()
    Repro(a).run()


if __name__ == "__main__":
    main()
