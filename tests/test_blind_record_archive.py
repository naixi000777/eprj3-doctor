"""Agent 盲测归档：路径脱敏必须 JSON-aware，不能破坏双重编码的 MCP 回执。"""
from __future__ import annotations

import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RESULTS = REPO / "benchmarks" / "agent_blind" / "results" / "real_agent"


def load_archiver():
    path = REPO / "scripts" / "archive_blind_records.py"
    spec = importlib.util.spec_from_file_location("archive_blind_records_for_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BlindRecordArchiveTests(unittest.TestCase):
    def setUp(self) -> None:
        self.archiver = load_archiver()
        self.src = Path(tempfile.gettempdir()) / "eprj3-archive-fixture-root"
        self.task = "02"
        self.project = self.src / f"task{self.task}" / "nested" / "myboard"
        self.inner = {
            "project": {
                "name": "公开合成夹具",
                "root_dir": str(self.project),
                "index_file": str(self.project / "board.eprj3"),
            },
            "notes": [r"C:\Users\ExampleUser\private\notes.txt", "D:/synthetic/work/file.txt"],
            "attributes": {"SymbolName": '{"name":"GND","uuid":"abc","source":""}'},
        }

    def test_nested_json_text_keeps_escaping_and_matches_structured_content(self) -> None:
        envelope = {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "content": [{"type": "text", "text": json.dumps(self.inner, ensure_ascii=False)}],
                "structuredContent": self.inner,
                "isError": False,
            },
        }
        raw = json.dumps(envelope, ensure_ascii=False, indent=2)
        cleaned = self.archiver.desensitize(raw, self.task, self.src)
        outer = json.loads(cleaned)
        embedded = json.loads(outer["result"]["content"][0]["text"])
        self.assertEqual(embedded, outer["result"]["structuredContent"])
        self.assertEqual(embedded["project"]["root_dir"], f"<workdir>{os.sep}nested{os.sep}myboard")
        self.assertEqual(embedded["project"]["index_file"], f"<workdir>{os.sep}nested{os.sep}myboard{os.sep}board.eprj3")
        self.assertEqual(embedded["notes"], ["<abs_path>", "<abs_path>"])
        self.assertEqual(embedded["attributes"]["SymbolName"], '{"name":"GND","uuid":"abc","source":""}')
        self.assertNotIn("ExampleUser", cleaned)
        self.assertNotIn(str(self.src), cleaned)

    def test_plain_text_fallback_does_not_require_json(self) -> None:
        raw = f"MCP error while reading {self.project}: path {self.project / 'board.eprj3'}"
        cleaned = self.archiver.desensitize(raw, self.task, self.src)
        self.assertIn("<workdir>", cleaned)
        self.assertNotIn(str(self.src), cleaned)
        self.assertIsInstance(cleaned, str)

    def test_archive_task_writes_only_valid_json_and_records_scope(self) -> None:
        with tempfile.TemporaryDirectory(prefix="eprj3-archive-test-") as td:
            tmp = Path(td)
            src = tmp / "runs"
            rec = src / f"task{self.task}" / "record"
            rec.mkdir(parents=True)
            payload = {
                "jsonrpc": "2.0",
                "result": {
                    "content": [{"type": "text", "text": json.dumps(self.inner, ensure_ascii=False)}],
                    "structuredContent": self.inner,
                },
            }
            (rec / "parse_raw.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            (rec / "plain.json").write_text(json.dumps({"message": f"读取 {self.project} 失败"}, ensure_ascii=False), encoding="utf-8")
            old_dest = self.archiver.DEST
            old_repo = self.archiver.REPO
            self.archiver.REPO = tmp / "repo"
            self.archiver.DEST = tmp / "repo" / "archived"
            try:
                outcome = self.archiver.archive_task(self.task, src)
            finally:
                self.archiver.DEST = old_dest
                self.archiver.REPO = old_repo
            self.assertEqual(outcome["status"], "archived")
            dest = tmp / "repo" / "archived" / "records" / f"task{self.task}"
            for p in (dest / "parse_raw.json", dest / "plain.json", dest / "meta.json"):
                self.assertIsInstance(json.loads(p.read_text(encoding="utf-8")), (dict, list), p.name)
            saved = json.loads((dest / "parse_raw.json").read_text(encoding="utf-8"))
            self.assertEqual(json.loads(saved["result"]["content"][0]["text"]), saved["result"]["structuredContent"])
            self.assertNotIn(str(src), "".join(p.read_text(encoding="utf-8") for p in dest.glob("*.json")))
            meta = json.loads((dest / "meta.json").read_text(encoding="utf-8"))
            self.assertIn("绝对路径以占位符表示", "".join(meta["known_limitations"]))
            self.assertIn("公开测试夹具", "".join(meta["known_limitations"]))

    def test_checked_in_real_agent_records_are_strict_json_with_embedded_copy_intact(self) -> None:
        files = sorted(RESULTS.rglob("*.json"))
        self.assertEqual(len(files), 78)
        parsed = {p: json.loads(p.read_text(encoding="utf-8")) for p in files}
        task02 = parsed[RESULTS / "records" / "task02" / "parse_raw.json"]
        self.assertEqual(task02["jsonrpc"], "2.0")
        embedded = json.loads(task02["result"]["content"][0]["text"])
        self.assertEqual(embedded, task02["result"]["structuredContent"])
        self.assertEqual(embedded["project"]["root_dir"], "<abs_path>")
        self.assertEqual(embedded["project"]["index_file"], "<abs_path>")

    def test_real_record_repair_keeps_bad_bytes_accounted_and_current_manifest_bound(self) -> None:
        import hashlib
        rec = json.loads((REPO / "evidence" / "reconciliation.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rec["entries"]), 31)  # 历史账本计数不被新修复污染
        self.assertEqual(rec["summary"]["subsequent_repairs"], 1)
        repairs = rec["subsequent_repairs"]
        self.assertEqual(len(repairs), 1)
        entry = repairs[0]
        current = REPO / entry["path"]
        archived = REPO / entry["archived_original"]
        self.assertEqual(entry["category"], "repair_json_escaping")
        self.assertEqual(entry["old_sha256"], "87576174c28a2715d16e1b63487a332f6aecddea20f74e268a4e2f511ddec193")
        self.assertEqual(hashlib.sha256(archived.read_bytes()).hexdigest(), entry["old_sha256"])
        self.assertEqual(hashlib.sha256(current.read_bytes()).hexdigest(), entry["new_sha256"])
        self.assertNotEqual(entry["old_sha256"], entry["new_sha256"])
        self.assertTrue(entry["explanation"].strip())
        # 归档旧字节保持损坏原样（用于复核）；当前字节已可解析。
        with self.assertRaises(json.JSONDecodeError):
            json.loads(archived.read_text(encoding="utf-8"))
        json.loads(current.read_text(encoding="utf-8"))

    def test_repair_ledger_rejects_wrong_new_digest_or_wrong_archived_bytes(self) -> None:
        ve_path = REPO / "scripts" / "verify_evidence.py"
        spec = importlib.util.spec_from_file_location("verify_evidence_for_archive_test", ve_path)
        ve = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ve)
        original = json.loads((REPO / "evidence" / "reconciliation.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory(prefix="eprj3-repair-ledger-") as td:
            probe = Path(td) / "reconciliation.json"
            wrong_new = json.loads(json.dumps(original))
            wrong_new["subsequent_repairs"][0]["new_sha256"] = "0" * 64
            probe.write_text(json.dumps(wrong_new, ensure_ascii=False), encoding="utf-8")
            bad = ve.check_reconciliation(REPO, probe)
            self.assertTrue(any(x.startswith("RECONCILIATION REPAIR_NEW_SHA_MISMATCH ") for x in bad), bad)

            wrong_old = json.loads(json.dumps(original))
            wrong_old["subsequent_repairs"][0]["archived_original"] = "evidence/archive/legacy/checksums.d975319.sha256"
            probe.write_text(json.dumps(wrong_old, ensure_ascii=False), encoding="utf-8")
            bad = ve.check_reconciliation(REPO, probe)
            self.assertTrue(any(x.startswith("RECONCILIATION REPAIR_ORIGINAL_SHA_MISMATCH ") for x in bad), bad)

    def test_repair_ledger_cannot_be_used_for_a_different_category_or_duplicate_path(self) -> None:
        ve_path = REPO / "scripts" / "verify_evidence.py"
        spec = importlib.util.spec_from_file_location("verify_evidence_for_archive_test2", ve_path)
        ve = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ve)
        original = json.loads((REPO / "evidence" / "reconciliation.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory(prefix="eprj3-repair-ledger-category-") as td:
            probe = Path(td) / "reconciliation.json"
            altered = json.loads(json.dumps(original))
            altered["subsequent_repairs"][0]["category"] = "redaction_json_escaping"
            probe.write_text(json.dumps(altered, ensure_ascii=False), encoding="utf-8")
            bad = ve.check_reconciliation(REPO, probe)
            self.assertTrue(any(x.startswith("RECONCILIATION REPAIR_CATEGORY_INVALID ") for x in bad), bad)

            duplicate = json.loads(json.dumps(original))
            duplicate["subsequent_repairs"].append(json.loads(json.dumps(duplicate["subsequent_repairs"][0])))
            probe.write_text(json.dumps(duplicate, ensure_ascii=False), encoding="utf-8")
            bad = ve.check_reconciliation(REPO, probe)
            self.assertTrue(any(x.startswith("RECONCILIATION DUPLICATE_REPAIR_ENTRY ") for x in bad), bad)

    def test_invalid_source_json_is_rejected_instead_of_writing_corrupt_archive(self) -> None:
        with tempfile.TemporaryDirectory(prefix="eprj3-archive-invalid-") as td:
            tmp = Path(td)
            rec = tmp / "runs" / f"task{self.task}" / "record"
            rec.mkdir(parents=True)
            (rec / "parse_raw.json").write_text('{"broken": "unterminated}', encoding="utf-8")
            old_dest = self.archiver.DEST
            old_repo = self.archiver.REPO
            self.archiver.REPO = tmp / "repo"
            self.archiver.DEST = tmp / "repo" / "archived"
            try:
                with self.assertRaisesRegex(ValueError, "拒绝写入"):
                    self.archiver.archive_task(self.task, tmp / "runs")
            finally:
                self.archiver.DEST = old_dest
                self.archiver.REPO = old_repo
            self.assertFalse((tmp / "repo" / "archived" / "records" / f"task{self.task}" / "parse_raw.json").exists())


if __name__ == "__main__":
    unittest.main()
