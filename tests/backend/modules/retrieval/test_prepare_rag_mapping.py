"""Offline contract tests; unittest deliberately avoids the DB pytest conftest."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "backend/scripts"))
import prepare_rag_mapping as mapping
import audit_rag_mapping as audit


class MappingEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = mapping.load_inputs(ROOT)

    def setUp(self):
        self.data = deepcopy(self.inputs)

    def refresh_baseline_for_fixture(self):
        """Simulate an independently re-audited catalog in memory; no files changed."""
        self.data["baseline"] = audit.audit(dict(self.data, input_sha256={
            path: self.data["input_sha256"][path] for path in audit.INPUTS.values()}))

    def test_repository_counts_and_no_unearned_confirmations(self):
        report = mapping.prepare(self.data)
        s = report["summary"]
        self.assertEqual((s["chunks"], s["sources"], s["lesson_groups"]), (653, 10, 60))
        self.assertEqual(s["confirmed_chunks"], dict(source_identity=653, edition=33, lesson=6, knowledge_unit=0, full_chain=0))
        self.assertTrue(all(v == 0 for v in s["new_confirmed_chunks"].values()))
        self.assertEqual(s["ku_candidate_chunks"], 5)
        self.assertEqual(s["source_label_conflict_chunks"], 78)
        self.assertEqual(s["catalog_proposals"], dict(book_series=2, textbook_editions=4, curriculum_topics=21, lessons=58, source_documents=10))
        self.assertTrue(all(c["mapping_status"] == "needs_review" and not c["ready_for_import"] for c in report["chunks"]))

    def test_five_page_candidates_are_not_inherited_by_whole_lesson(self):
        rows = mapping.prepare(self.data)["chunks"]
        candidates = {r["unit_key"] for r in rows if r["knowledge_units"]["candidates"]}
        self.assertEqual(candidates, {"cd3-a1-b1-components", "cd3-a1-b1-functions", "cd3-a2-b1-information",
                                      "cd3-a2-b1-action", "cd3-a2-b1-summary"})
        benefits = next(r for r in rows if r["unit_key"] == "cd3-a1-b1-benefits")
        self.assertTrue(benefits["knowledge_units"]["lesson_context_candidate_ids"])
        self.assertEqual(benefits["knowledge_units"]["candidates"], [])
        self.assertTrue(all(not r["knowledge_units"]["selected_ids"] for r in rows))

    def test_conflicting_vbt_reference_does_not_confirm_edition_or_lesson(self):
        report = mapping.prepare(self.data)
        rows = [r for r in report["chunks"] if r["grade_level"] == 3 and r["series_code"] == "CD"
                and r["lesson_code"] in {"A1-B1", "A2-B1"} and r["content_type"] in {"question", "solution"}]
        self.assertEqual(len(rows), 18)
        for r in rows:
            self.assertEqual(r["edition"]["status"], "candidate")
            self.assertEqual(r["lesson"]["status"], "conflict")
            self.assertIsNone(r["lesson"]["selected_id"])
            self.assertTrue(r["issues"][0]["evidence"])

    def test_same_lesson_code_different_grade_or_book_is_not_joined(self):
        for r in mapping.prepare(self.data)["chunks"]:
            if (r["grade_level"], r["series_code"]) != (3, "CD"):
                self.assertEqual(r["lesson"]["candidate_ids"], [])
                self.assertEqual(r["knowledge_units"]["candidates"], [])

    def test_duplicate_full_lesson_key_blocks_confirmation(self):
        lesson = deepcopy(self.data["catalog"]["lessons"][0])
        lesson["id"] = str(uuid4())
        self.data["catalog"]["lessons"].append(lesson)
        self.refresh_baseline_for_fixture()
        rows = [r for r in mapping.prepare(self.data)["chunks"] if r["unit_key"] == "cd3-a1-b1-components"]
        self.assertEqual(rows[0]["lesson"]["status"], "conflict")
        self.assertIsNone(rows[0]["lesson"]["selected_id"])
        self.assertEqual(len(rows[0]["lesson"]["candidate_ids"]), 2)

    def test_duplicate_edition_candidate_does_not_select_first(self):
        edition = deepcopy(self.data["catalog"]["textbook_editions"][0])
        edition["id"] = str(uuid4())
        self.data["catalog"]["textbook_editions"].append(edition)
        self.refresh_baseline_for_fixture()
        summary = mapping.prepare(self.data)["summary"]
        self.assertEqual(summary["confirmed_chunks"]["edition"], 0)
        self.assertEqual(summary["confirmed_chunks"]["lesson"], 0)
        source = next(s for s in mapping.prepare(self.data)["sources"] if s["document_key"] == "sgk-cd3")
        self.assertEqual(source["edition"]["status"], "conflict")
        self.assertEqual(source["edition"]["reason"], "ambiguous_edition_candidates")

    def test_missing_edition_stays_missing_without_invented_id(self):
        report = mapping.prepare(self.data)
        for s in report["sources"]:
            if (s["grade_level"], s["series_code"]) != (3, "CD"):
                self.assertEqual(s["edition"]["status"], "missing")
                self.assertIsNone(s["edition"]["selected_id"])
        for p in report["catalog_proposals"]:
            self.assertEqual(p["status"], "needs_review")
            if p["table"] != "source_documents":
                self.assertIsNone(p["proposed_id"])
            self.assertTrue(p["evidence"])

    def test_metadata_wrong_grade_is_rejected(self):
        self.data["dataset"]["rag_chunks"][0]["metadata"]["grade_level"] = 5
        with self.assertRaisesRegex(audit.AuditError, "grade_level mismatch"):
            mapping.prepare(self.data)

    def test_metadata_wrong_series_is_rejected(self):
        self.data["dataset"]["rag_chunks"][0]["metadata"]["series_code"] = "CTST"
        with self.assertRaisesRegex(audit.AuditError, "series_code mismatch"):
            mapping.prepare(self.data)

    def test_pilot_wrong_grade_or_book_cannot_suggest_ku(self):
        for field, value in (("grade_level", 4), ("series_code", "KNTT")):
            with self.subTest(field=field):
                self.data = deepcopy(self.inputs)
                self.data["pilot"][field] = value
                self.refresh_baseline_for_fixture()
                report = mapping.prepare(self.data)
                self.assertEqual(report["summary"]["ku_candidate_chunks"], 0)
                self.assertEqual(report["summary"]["confirmed_chunks"]["edition"], 0)

    def test_changed_reference_sha_removes_page_candidate(self):
        for doc in self.data["pilot"]["documents"]:
            if doc["key"] == "sgk_cd3":
                doc["sha256"] = "0" * 64
        self.refresh_baseline_for_fixture()
        self.assertEqual(mapping.prepare(self.data)["summary"]["ku_candidate_chunks"], 0)

    def test_partial_conflict_or_nonoverlapping_pages_do_not_suggest_ku(self):
        for unit in self.data["pilot_selection"]["units"]:
            for ref in unit["reference_checks"]:
                if ref["document_key"] == "sgk_cd3":
                    ref["status"] = "partial"
        self.assertEqual(mapping.prepare(self.data)["summary"]["ku_candidate_chunks"], 0)
        self.data = deepcopy(self.inputs)
        for unit in self.data["pilot_selection"]["units"]:
            for ref in unit["reference_checks"]:
                ref["pdf_pages"] = [999]
        self.assertEqual(mapping.prepare(self.data)["summary"]["ku_candidate_chunks"], 0)

    def test_inactive_or_wrong_grade_ku_not_suggested(self):
        for ku in self.data["catalog"]["knowledge_units"]:
            ku["is_active"] = False
        self.refresh_baseline_for_fixture()
        self.assertEqual(mapping.prepare(self.data)["summary"]["ku_candidate_chunks"], 0)
        self.data = deepcopy(self.inputs)
        for ku in self.data["catalog"]["knowledge_units"]:
            ku["grade_level"] = 4
        self.refresh_baseline_for_fixture()
        self.assertEqual(mapping.prepare(self.data)["summary"]["ku_candidate_chunks"], 0)

    def test_even_explicit_ku_confidence_is_not_human_approval(self):
        chunk = next(c for c in self.data["dataset"]["rag_chunks"] if c["metadata"]["unit_key"] == "cd3-a1-b1-components")
        ku = self.data["catalog"]["knowledge_units"][0]
        self.data["dataset"]["chunk_knowledge_map"].append(dict(chunk_id=chunk["id"], knowledge_unit_id=ku["id"], role="primary", confidence="high"))
        self.refresh_baseline_for_fixture()
        report = mapping.prepare(self.data)
        self.assertEqual(report["summary"]["confirmed_chunks"]["knowledge_unit"], 0)
        self.assertEqual(report["summary"]["withheld_prior_confirmations"]["knowledge_unit"], 1)
        self.assertEqual(report["summary"]["new_confirmed_chunks"]["knowledge_unit"], 0)

    def test_unknown_or_changed_conflict_policy_is_rejected(self):
        self.data["policy"]["pilot_conflicts"][0]["expected_detail"] = "Not the original statement"
        with self.assertRaisesRegex(audit.AuditError, "Stale pilot conflict policy"):
            mapping.prepare(self.data)

    def test_review_queue_covers_every_chunk_once_and_preserves_pairs(self):
        report = mapping.prepare(self.data)
        queued = [c for g in report["review_groups"] for s in g["unit_subsets"] for c in s["chunks"]]
        self.assertEqual(len(queued), 653)
        self.assertEqual({c["chunk_id"] for c in queued}, {c["id"] for c in self.data["dataset"]["rag_chunks"]})
        for g in report["review_groups"]:
            for subset in g["unit_subsets"]:
                ids = {c["chunk_id"] for c in subset["chunks"]}
                for c in subset["chunks"]:
                    if c["content_type"] == "solution":
                        self.assertIn(c["parent_question_id"], ids)
                    self.assertEqual(len(c["content_sha256"]), 64)
                self.assertEqual(subset["decision"], "needs_review")

    def test_every_citation_resolves_to_exact_snapshot_value(self):
        report = mapping.prepare(self.data)
        files = {v: k for k, v in (audit.INPUTS | mapping.EXTRA_INPUTS).items()}
        for entry in report["evidence"].values():
            self.assertEqual(entry["file_sha256"], self.data["input_sha256"][entry["file"]])
            locator = entry["locator"]
            if "json_pointer" in locator:
                self.assertEqual(mapping.pointer_value(self.data[files[entry["file"]]], locator["json_pointer"]), entry["value"])
            else:
                rows = [r for r in self.data["catalog"][locator["table"]] if all(r[k] == v for k, v in locator["match"].items())]
                self.assertEqual(rows, [entry["value"]])
        for r in report["chunks"]:
            for field in ("source_identity", "edition", "lesson"):
                if r[field]["status"] == "confirmed":
                    self.assertTrue(r[field]["evidence"])
                    self.assertTrue(all(e in report["evidence"] for e in r[field]["evidence"]))

    def test_prepare_is_deterministic_immutable_and_offline(self):
        before = deepcopy(self.data)
        with patch.object(socket, "socket", side_effect=AssertionError("Network forbidden")):
            first, second = mapping.prepare(self.data), mapping.prepare(self.data)
        self.assertEqual(first, second)
        self.assertEqual(self.data, before)
        self.assertFalse(first["database_accessed"])
        self.assertFalse(first["import_performed"])


class FileSafetyTests(unittest.TestCase):
    def copy_root(self, folder):
        root = Path(folder)
        inputs = set(audit.INPUTS.values()) | set(mapping.EXTRA_INPUTS.values()) | set(mapping.HANDOFF_FILES)
        for relative in inputs - {mapping.FOLDER + name for name in mapping.OUTPUTS}:
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / relative).read_bytes())
        return root

    def cli(self, root, write=False):
        output = io.StringIO()
        with redirect_stdout(output), patch.object(socket, "socket", side_effect=AssertionError("Network forbidden")):
            status = mapping.main(["--root", str(root)] + (["--write-reports"] if write else []))
        return status, json.loads(output.getvalue())

    def test_checksum_corruption_in_each_evidence_source_is_rejected(self):
        paths = [audit.INPUTS["dataset"], audit.INPUTS["manifest"], mapping.EXTRA_INPUTS["pilot_selection"],
                 mapping.EXTRA_INPUTS["baseline"], audit.INPUTS["seed"]]
        for path in paths:
            with self.subTest(path=path), tempfile.TemporaryDirectory() as folder:
                root = self.copy_root(folder)
                target = root / path
                target.write_bytes(target.read_bytes() + b"\n")
                code, report = self.cli(root)
                self.assertEqual(code, 1)
                self.assertEqual(report["status"], "invalid_input")

    def test_invalid_pinned_checksum_and_missing_pin_rejected(self):
        for missing in (False, True):
            with tempfile.TemporaryDirectory() as folder:
                root = self.copy_root(folder)
                path = root / mapping.EXTRA_INPUTS["policy"]
                policy = json.loads(path.read_bytes())
                key = mapping.EXTRA_INPUTS["pilot_selection"]
                if missing:
                    del policy["pinned_sha256"][key]
                else:
                    policy["pinned_sha256"][key] = "invalid"
                path.write_text(json.dumps(policy), encoding="utf-8")
                self.assertEqual(self.cli(root)[0], 1)

    def test_stale_report_rejected_even_if_pin_updated(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_root(folder)
            path = root / mapping.EXTRA_INPUTS["baseline"]
            doc = json.loads(path.read_bytes())
            doc["summary"]["edition_confirmed_chunks"] = 653
            path.write_text(json.dumps(doc), encoding="utf-8")
            policy_path = root / mapping.EXTRA_INPUTS["policy"]
            policy = json.loads(policy_path.read_bytes())
            policy["pinned_sha256"][mapping.EXTRA_INPUTS["baseline"]] = audit.sha256(path.read_bytes())
            policy_path.write_text(json.dumps(policy), encoding="utf-8")
            code, result = self.cli(root)
            self.assertEqual(code, 1)
            self.assertIn("Stage 1 report is stale", result["error"])

    def test_default_no_writes_and_export_reproducible_with_complete_handoff(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_root(folder)
            before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            self.assertEqual(self.cli(root)[0], 0)
            self.assertEqual(before, {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()})
            self.assertEqual(self.cli(root, write=True)[0], 0)
            paths = [root / mapping.FOLDER / n for n in mapping.OUTPUTS + ("handoff_manifest.json",)]
            written = {p: p.read_bytes() for p in paths}
            self.assertEqual(self.cli(root, write=True)[0], 0)
            self.assertEqual(written, {p: p.read_bytes() for p in paths})
            self.assertEqual(before, {p: (root / p).read_bytes() for p in before})
            manifest = json.loads((root / mapping.FOLDER / "handoff_manifest.json").read_bytes())
            self.assertEqual(set(manifest["files"]), set(mapping.HANDOFF_FILES))
            self.assertEqual(len(manifest["files"]), len(mapping.HANDOFF_FILES))
            for path, value in manifest["files"].items():
                blob = (root / path).read_bytes()
                self.assertEqual(value, {"sha256": audit.sha256(blob), "bytes": len(blob)})

    def test_failure_invalidates_all_old_outputs_without_touching_stage1(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_root(folder)
            original = (root / mapping.EXTRA_INPUTS["baseline"]).read_bytes()
            self.assertEqual(self.cli(root, write=True)[0], 0)
            target = root / mapping.EXTRA_INPUTS["pilot_selection"]
            target.write_bytes(target.read_bytes() + b"\n")
            self.assertEqual(self.cli(root, write=True)[0], 1)
            for name in mapping.OUTPUTS:
                value = (root / mapping.FOLDER / name).read_text(encoding="utf-8")
                if name.endswith(".json"):
                    self.assertEqual(json.loads(value)["integrity_status"], "failed")
                    self.assertNotIn("chunks", json.loads(value))
                else:
                    self.assertIn("thất bại", value)
            self.assertEqual(original, (root / mapping.EXTRA_INPUTS["baseline"]).read_bytes())


if __name__ == "__main__":
    unittest.main()
