"""v0.2.2 §4 provenance ledger / CI hard-gate regression tests.

All tests use synthetic temporary repositories/archives only.  They never
read or write the real ``evidence/license_fixture_audit.json`` and do not
depend on whether the real fixture migration has completed.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "verify_provenance.py"
REAL_BLOCKLIST = REPO / "evidence" / "license_legacy_blocklist.json"

LEGACY_CONTENT = b'{"type":"LEGACY-SAMPLE","uuid":"deadbeefcafebabe"}||{}\n'
LEGACY_SHA = hashlib.sha256(LEGACY_CONTENT).hexdigest()
LEGACY_TOKEN = "deadbeefcafebabe"
UPSTREAM_REV = "fb441236815e7c0d1c26ed79307064250c25a8cc"

MIT_TEXT = """MIT License

Copyright (c) 2026 Jeason Liu (linxi27667)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

PROJECT_MIT_TEXT = MIT_TEXT.replace(
    "Copyright (c) 2026 Jeason Liu (linxi27667)",
    "Copyright (c) 2026 eprj3-doctor contributors",
)

MIT_NOTICE_BODY = (
    "# Approved third-party MIT fixture\n\n"
    "Source: https://github.com/linxi27667/agent-eda-flow\n"
    f"Fixed revision: {UPSTREAM_REV}\n\n"
    + MIT_TEXT
)
MIT_NOTICE_WITH_CLAIM = (
    "# Approved third-party MIT fixture\n\n"
    "SPDX-License-Identifier: MIT\n"
    "Source: https://github.com/linxi27667/agent-eda-flow\n"
    f"Fixed revision: {UPSTREAM_REV}\n\n"
    "| relative path | SHA256 |\n|---|---|\n"
    "| `project/main.eprj3` | `{sha}` |\n\n"
    + MIT_TEXT
)
CLEAN_PROJECT_BYTES = b'{"type":"MIT-ONLY","uuid":"cafebabedeadbeef"}||{}\n'
MODIFIED_PROJECT_BYTES = b'{"type":"DERIVED","uuid":"deadbeefcafebabe"}||{}\n'


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write(path: Path, data: str | bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        path.write_text(data, encoding="utf-8", newline="\n")
    else:
        path.write_bytes(data)


class ProvenanceTestBase(unittest.TestCase):
    def new_root(self) -> Path:
        td = tempfile.TemporaryDirectory(prefix="eprj3-prov-test-")
        self.addCleanup(td.cleanup)
        return Path(td.name)

    def write_blocklist(self, root: Path) -> Path:
        files = [
            {
                "path": "pcb/PCB1.epcb2",
                "historical_path": "tests/fixtures/eprj3-example/pcb/PCB1.epcb2",
                "sha256": LEGACY_SHA,
                "size": len(LEGACY_CONTENT),
            }
        ]
        for i in range(1, 13):
            data = f"legacy-placeholder-{i}".encode()
            files.append({"path": f"placeholder/{i}.txt", "historical_path": f"tests/fixtures/eprj3-example/placeholder/{i}.txt", "sha256": _sha(data), "size": len(data)})
        obj = {
            "schema_version": "eprj3-doctor.license-legacy-blocklist/v1",
            "source_snapshot": "easyeda/eprj3-format@211ebee8cb269a7c7b05950e4f9f1d443b293859",
            "source_license": "NO_LICENSE_DECLARED",
            "historical_ref": "v0.2.0:tests/fixtures/eprj3-example",
            "files": files,
            "origin_fingerprint_tokens": [LEGACY_TOKEN],
        }
        path = root / "evidence" / "license_legacy_blocklist.json"
        _write(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
        return path

    def write_mit_fixture(self, root: Path, name: str = "mit-good") -> Path:
        base = root / "tests" / "fixtures" / name
        project = base / "project" / "main.eprj3"
        _write(project, CLEAN_PROJECT_BYTES)
        notice = MIT_NOTICE_WITH_CLAIM.format(sha=_sha(CLEAN_PROJECT_BYTES))
        _write(base / "NOTICE.md", notice)
        return base

    def clean_repo(self) -> Path:
        root = self.new_root()
        _write(root / "LICENSE", MIT_TEXT)
        self.write_blocklist(root)
        self.write_mit_fixture(root)
        proc = self.run_cli(root, "--write-audit", "--approve-mit-root", "tests/fixtures/mit-good")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        proc = self.run_cli(root, "--all-tree")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("RESULT: PASS", proc.stdout)
        return root

    def run_cli(self, root: Path, *args: str) -> subprocess.CompletedProcess:
        env = {**__import__("os").environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(root), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            check=False,
        )

    def ledger(self, root: Path) -> dict:
        return json.loads((root / "evidence" / "license_fixture_audit.json").read_text(encoding="utf-8"))

    def write_ledger(self, root: Path, ledger: dict) -> None:
        _write(root / "evidence" / "license_fixture_audit.json", json.dumps(ledger, ensure_ascii=False, indent=2) + "\n")


class ApprovedLicenseTests(ProvenanceTestBase):
    def test_clean_approved_mit_fixture_passes(self):
        root = self.clean_repo()
        ledger = self.ledger(root)
        self.assertEqual(ledger["approved_roots"], ["tests/fixtures/mit-good"])
        self.assertEqual(ledger["first_party_roots"], [])
        self.assertEqual(ledger["unresolved_content"], [])
        self.assertEqual(ledger["source_license"], "NO_LICENSE_DECLARED")
        self.assertEqual(ledger["scan_summary"]["legacy_blocklist_entries"], 13)
        entry = ledger["approvals"][0]
        self.assertEqual(entry["spdx"], "MIT")
        self.assertEqual(entry["approval"], "explicit-reviewed-license")
        self.assertEqual(entry["files"]["NOTICE.md"], _sha((root / "tests/fixtures/mit-good/NOTICE.md").read_bytes()))

    def test_missing_notice_fails(self):
        root = self.clean_repo()
        (root / "tests/fixtures/mit-good/NOTICE.md").unlink()
        proc = self.run_cli(root, "--all-tree")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("missing_license_notice", proc.stdout)

    def test_notice_without_mit_spdx_or_full_text_fails(self):
        root = self.clean_repo()
        _write(root / "tests/fixtures/mit-good/NOTICE.md", "# third-party\nSPDX-License-Identifier: Apache-2.0\nNo MIT grant here.\n")
        proc = self.run_cli(root, "--all-tree")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("missing_mit_license_evidence", proc.stdout)

    def test_notice_claims_hash_mismatch_fails(self):
        root = self.clean_repo()
        # Modify a claimed file and refresh manifest only: NOTICE claim stays stale.
        _write(root / "tests/fixtures/mit-good/project/main.eprj3", b'{"type":"MIT-ONLY-CHANGED"}||{}\n')
        proc = self.run_cli(root, "--all-tree")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("approved_root_file_modified", proc.stdout)
        self.assertIn("notice_hash_claim_mismatch", proc.stdout)

    def test_refresh_updates_manifest_but_keeps_approval_set(self):
        root = self.clean_repo()
        # Adding an unclaimed project file is a manifest change; refresh re-pins it.
        _write(root / "tests/fixtures/mit-good/project/extra.eprj3", CLEAN_PROJECT_BYTES)
        proc = self.run_cli(root, "--write-audit")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        ledger = self.ledger(root)
        self.assertEqual(ledger["approved_roots"], ["tests/fixtures/mit-good"])
        self.assertIn("project/extra.eprj3", ledger["approvals"][0]["files"])
        proc = self.run_cli(root, "--all-tree")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


class DirectoryAndOriginPolicyTests(ProvenanceTestBase):
    def test_unapproved_directory_fails(self):
        root = self.clean_repo()
        _write(root / "tests/fixtures/rogue/project/x.eprj3", b'{"type":"ORIGINAL"}\n')
        proc = self.run_cli(root, "--all-tree")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("unapproved_fixture_directory", proc.stdout)

    def test_write_audit_does_not_auto_approve_new_directory(self):
        root = self.clean_repo()
        self.write_mit_fixture(root, "new-mit")
        proc = self.run_cli(root, "--write-audit")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        ledger = self.ledger(root)
        self.assertNotIn("tests/fixtures/new-mit", ledger["approved_roots"])
        self.assertIn("tests/fixtures/new-mit", ledger["scan_summary"]["fixture_dirs_not_declared"])
        proc = self.run_cli(root, "--all-tree")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("unapproved_fixture_directory", proc.stdout)
        # Only an explicit approval adds it.
        proc = self.run_cli(root, "--write-audit", "--approve-mit-root", "tests/fixtures/new-mit")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        ledger = self.ledger(root)
        self.assertIn("tests/fixtures/new-mit", ledger["approved_roots"])
        proc = self.run_cli(root, "--all-tree")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_explicit_first_party_classification_with_own_mit(self):
        root = self.clean_repo()
        base = root / "tests" / "fixtures" / "orig-with-notice"
        data = b'{"type":"ORIGINAL-SYNTHETIC"}\n'
        _write(base / "project" / "orig.eprj3", data)
        _write(
            base / "NOTICE.md",
            "# Original first-party synthetic fixture\n\nSPDX-License-Identifier: MIT\n\n"
            "first-party original synthesis, not derived from any third-party fixture.\n\n"
            + PROJECT_MIT_TEXT,
        )
        proc = self.run_cli(root, "--write-audit", "--approve-first-party-root", "tests/fixtures/orig-with-notice")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        ledger = self.ledger(root)
        self.assertNotIn("tests/fixtures/orig-with-notice", ledger["approved_roots"])
        fp = [e for e in ledger["first_party_roots"] if e["root"] == "tests/fixtures/orig-with-notice"][0]
        self.assertEqual(fp["spdx"], "MIT")
        self.assertEqual(fp["approval"], "explicit-first-party-declaration")
        self.assertEqual(fp["license_source"], "NOTICE.md")
        proc = self.run_cli(root, "--all-tree")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_first_party_without_notice_requires_explicit_basis(self):
        root = self.clean_repo()
        _write(root / "tests/fixtures/orig-plain/project/plain.eprj3", b'{"type":"ORIGINAL-PLAIN"}\n')
        proc = self.run_cli(root, "--write-audit", "--approve-first-party-root", "tests/fixtures/orig-plain")
        self.assertNotEqual(proc.returncode, 0)
        proc = self.run_cli(
            root, "--write-audit", "--approve-first-party-root", "tests/fixtures/orig-plain",
            "--first-party-basis", "written from scratch by project maintainers",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        ledger = self.ledger(root)
        fp = [e for e in ledger["first_party_roots"] if e["root"] == "tests/fixtures/orig-plain"][0]
        self.assertEqual(fp["license_source"], "LICENSE")
        self.assertIn("written from scratch", fp["basis"])
        proc = self.run_cli(root, "--all-tree")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_mit_derivative_without_upstream_source_rejected(self):
        root = self.clean_repo()
        base = root / "tests" / "fixtures" / "mystery-mit"
        _write(base / "project" / "x.eprj3", b'{"type":"UNKNOWN"}\n')
        _write(base / "NOTICE.md", "SPDX-License-Identifier: MIT\n\n" + MIT_TEXT)
        proc = self.run_cli(root, "--write-audit", "--approve-mit-root", "tests/fixtures/mystery-mit")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("lacks identifiable MIT upstream", proc.stdout + proc.stderr)

    def test_legacy_13_hash_anywhere_fails(self):
        root = self.clean_repo()
        _write(root / "docs" / "closed-loop" / "before-project" / "legacy.epcb2", LEGACY_CONTENT)
        proc = self.run_cli(root, "--all-tree")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("legacy_unlicensed_hash", proc.stdout)

    def test_unapproved_modified_same_origin_fails(self):
        root = self.clean_repo()
        # No exact legacy sibling here: detection relies on the static origin token.
        _write(root / "docs" / "closed-loop" / "before-project" / "modified.eprj3", MODIFIED_PROJECT_BYTES)
        proc = self.run_cli(root, "--all-tree")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("unresolved_modified_same_origin", proc.stdout)
        self.assertIn("unlisted_unresolved", proc.stdout)

    def test_listed_unresolved_is_recorded_truthfully_and_still_fails(self):
        root = self.clean_repo()
        target = root / "docs" / "closed-loop" / "before-project" / "modified.eprj3"
        _write(target, MODIFIED_PROJECT_BYTES)
        proc = self.run_cli(root, "--write-audit")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        ledger = self.ledger(root)
        self.assertEqual(
            ledger["unresolved_content"],
            [{"path": "docs/closed-loop/before-project/modified.eprj3", "sha256": _sha(MODIFIED_PROJECT_BYTES), "match": "modified_same_origin"}],
        )
        proc = self.run_cli(root, "--all-tree")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("listed_unresolved_present", proc.stdout)
        self.assertIn("unresolved_modified_same_origin", proc.stdout)

    def test_listed_unresolved_present_even_if_not_content_flagged(self):
        root = self.clean_repo()
        planted = root / "docs" / "closed-loop" / "before-project" / "planted.eprj3"
        data = b'{"type":"PLANTED-NO-ORIGIN-TOKEN"}\n'
        _write(planted, data)
        ledger = self.ledger(root)
        ledger["unresolved_content"].append({"path": "docs/closed-loop/before-project/planted.eprj3", "sha256": _sha(data), "match": "modified_same_origin"})
        self.write_ledger(root, ledger)
        proc = self.run_cli(root, "--all-tree")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("listed_unresolved_present", proc.stdout)

    def test_ledger_stale_unresolved_requires_refresh(self):
        root = self.clean_repo()
        target = root / "docs" / "closed-loop" / "before-project" / "modified.eprj3"
        _write(target, MODIFIED_PROJECT_BYTES)
        proc = self.run_cli(root, "--write-audit")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        target.unlink()
        proc = self.run_cli(root, "--all-tree")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("ledger_unresolved_stale", proc.stdout)
        proc = self.run_cli(root, "--write-audit")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        proc = self.run_cli(root, "--all-tree")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_write_audit_refuses_to_bless_root_with_legacy_content(self):
        root = self.clean_repo()
        _write(root / "tests" / "fixtures" / "mit-good" / "project" / "old.epcb2", LEGACY_CONTENT)
        proc = self.run_cli(root, "--write-audit")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("refusing to write", proc.stdout + proc.stderr)

    def test_wildcards_and_nested_paths_are_not_explicit_approvals(self):
        root = self.clean_repo()
        proc = self.run_cli(root, "--write-audit", "--approve-mit-root", "tests/fixtures/*")
        self.assertNotEqual(proc.returncode, 0)
        ledger = self.ledger(root)
        self.assertNotIn("tests/fixtures/*", ledger["approved_roots"])
        ledger["approved_roots"].append("tests/fixtures/*")
        self.write_ledger(root, ledger)
        proc = self.run_cli(root, "--all-tree")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("approved_root", proc.stdout)
        self.assertIn("wildcard", proc.stdout)

    def test_approval_flags_require_write_audit(self):
        root = self.clean_repo()
        proc = self.run_cli(root, "--approve-mit-root", "tests/fixtures/mit-good")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("require --write-audit", proc.stderr)


class ReleaseArtifactTests(ProvenanceTestBase):
    def _zip(self, target: Path, entries: dict[str, bytes]) -> Path:
        target.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, data in entries.items():
                zf.writestr(name, data)
        return target

    def _clean_entries(self) -> dict[str, bytes]:
        return {
            "tests/fixtures/mit-good/NOTICE.md": MIT_NOTICE_WITH_CLAIM.format(sha=_sha(CLEAN_PROJECT_BYTES)).encode(),
            "tests/fixtures/mit-good/project/main.eprj3": CLEAN_PROJECT_BYTES,
            "eprj3_doctor/__init__.py": b'__version__ = "0.2.2"\n',
        }

    def test_clean_mit_only_zip_and_wheel_pass_and_are_not_modified(self):
        root = self.clean_repo()
        out = self.new_root()
        for name in ("clean.zip", "clean-0.2.2-py3-none-any.whl"):
            archive = self._zip(out / name, self._clean_entries())
            before = _sha(archive.read_bytes())
            proc = self.run_cli(root, "--all-tree", "--release-zips", str(archive))
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("RESULT: PASS", proc.stdout)
            self.assertIn("[ARTIFACT]", proc.stdout)
            self.assertEqual(_sha(archive.read_bytes()), before)

    def test_zip_hiding_legacy_bytes_under_innocent_name_fails(self):
        root = self.clean_repo()
        out = self.new_root()
        entries = self._clean_entries()
        entries["package/resources/notes.bin"] = LEGACY_CONTENT
        archive = self._zip(out / "hidden-legacy.zip", entries)
        proc = self.run_cli(root, "--all-tree", "--release-zips", str(archive))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("legacy_unlicensed_hash", proc.stdout)
        self.assertIn("unresolved_in_release_artifact", proc.stdout)

    def test_wheel_with_unapproved_project_file_fails(self):
        root = self.clean_repo()
        out = self.new_root()
        entries = self._clean_entries()
        entries["tests/fixtures/rogue/project/x.eprj3"] = b'{"type":"ORIGINAL-UNLISTED"}\n'
        archive = self._zip(out / "rogue-0.2.2-py3-none-any.whl", entries)
        proc = self.run_cli(root, "--all-tree", "--release-zips", str(archive))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("unapproved_fixture_directory", proc.stdout)

    def test_zip_with_modified_same_origin_project_fails(self):
        root = self.clean_repo()
        out = self.new_root()
        entries = self._clean_entries()
        entries["docs/closed-loop/before-project/mod.eprj3"] = MODIFIED_PROJECT_BYTES
        archive = self._zip(out / "hidden-modified.zip", entries)
        proc = self.run_cli(root, "--all-tree", "--release-zips", str(archive))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("unresolved_in_release_artifact", proc.stdout)

    def test_tar_gz_wrapper_passes_and_unpacked_directory_legacy_bytes_fail(self):
        root = self.clean_repo()
        out = self.new_root()
        # Clean tar.gz with one wrapper directory (sdist-style).
        tgz = out / "eprj3-doctor-0.2.2.tar.gz"
        with tarfile.open(tgz, "w:gz") as tf:
            import io
            # setuptools sdists explicitly materialize directories (for example
            # eprj3_doctor-0.2.2/eprj3_doctor/), not just regular file members.
            directories: set[str] = set()
            for name in self._clean_entries():
                parent = Path("eprj3-doctor-0.2.2/" + name).parent
                while str(parent) not in (".", "eprj3-doctor-0.2.2"):
                    directories.add(parent.as_posix())
                    parent = parent.parent
            for directory in sorted(directories):
                d = tarfile.TarInfo(directory)
                d.type = tarfile.DIRTYPE
                d.mode = 0o755
                tf.addfile(d)
            for name, data in self._clean_entries().items():
                info = tarfile.TarInfo("eprj3-doctor-0.2.2/" + name)
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))
        proc = self.run_cli(root, "--all-tree", "--release-zips", str(tgz))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        # Directory support must not weaken rejection of links in tarballs.
        unsafe = out / "unsafe.tar.gz"
        with tarfile.open(unsafe, "w:gz") as tf:
            link = tarfile.TarInfo("eprj3-doctor-0.2.2/escape")
            link.type = tarfile.SYMTYPE
            link.linkname = "/etc/passwd"
            tf.addfile(link)
        proc = self.run_cli(root, "--all-tree", "--release-zips", str(unsafe))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("unsafe non-regular tar member", proc.stdout)
        # Unpacked Windows-style directory argument with hidden legacy bytes fails.
        unpacked = out / "EPRJ3-Doctor-Studio-Windows-x64"
        _write(unpacked / "resources" / "old.bin", LEGACY_CONTENT)
        proc = self.run_cli(root, "--all-tree", "--release-zips", str(unpacked))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("legacy_unlicensed_hash", proc.stdout)

    def test_default_discovery_finds_dist_artifacts(self):
        root = self.clean_repo()
        self._zip(root / "dist" / "clean-0.2.2-py3-none-any.whl", self._clean_entries())
        proc = self.run_cli(root, "--all-tree", "--release-zips")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("clean-0.2.2-py3-none-any.whl", proc.stdout)

    def test_no_release_artifact_found_is_failure(self):
        root = self.clean_repo()
        proc = self.run_cli(root, "--all-tree", "--release-zips")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("no_release_artifacts", proc.stdout)


class StaticEvidenceTests(unittest.TestCase):
    def test_real_blocklist_is_static_13_file_historical_record(self):
        data = json.loads(REAL_BLOCKLIST.read_text(encoding="utf-8"))
        self.assertEqual(data["schema_version"], "eprj3-doctor.license-legacy-blocklist/v1")
        self.assertEqual(data["source_snapshot"], "easyeda/eprj3-format@211ebee8cb269a7c7b05950e4f9f1d443b293859")
        self.assertEqual(data["source_license"], "NO_LICENSE_DECLARED")
        self.assertEqual(len(data["files"]), 13)
        hashes = {f["sha256"] for f in data["files"]}
        self.assertEqual(len(hashes), 13)
        self.assertTrue(all(len(h) == 64 for h in hashes))
        self.assertGreater(len(data["origin_fingerprint_tokens"]), 100)

    def test_script_is_stdlib_importable(self):
        proc = subprocess.run([sys.executable, "-m", "py_compile", str(SCRIPT)], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
