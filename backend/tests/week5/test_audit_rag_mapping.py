"""Run with unittest, without loading Week 4 pytest fixtures or any database."""
from contextlib import redirect_stdout
from copy import deepcopy
import importlib.util
import io
import json
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location("audit_rag_mapping", ROOT / "backend/scripts/audit_rag_mapping.py")
audit_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit_module)


class MappingAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = audit_module.load_inputs(ROOT)

    def setUp(self):
        self.data = deepcopy(self.inputs)

    def chunk(self, key="cd3-a1-b1-components", kind="theory"):
        return next(c for c in self.data["dataset"]["rag_chunks"]
                    if c["metadata"]["unit_key"] == key and c["content_type"] == kind)

    def reject(self, pattern):
        with self.assertRaisesRegex(audit_module.AuditError, pattern):
            audit_module.audit(self.data)

    def test_repository_inventory_and_partial_mapping_counts(self):
        report = audit_module.audit(self.data)
        summary = report["summary"]
        self.assertEqual((summary["chunks"], summary["source_documents"], summary["lesson_groups"]), (653, 10, 60))
        self.assertEqual(summary["source_identity_confirmed_chunks"], 653)
        self.assertEqual(summary["edition_confirmed_chunks"], 33)
        self.assertEqual(summary["lesson_confirmed_chunks"], 6)
        self.assertEqual(summary["lesson_candidate_only_chunks"], 18)
        self.assertEqual(summary["lesson_missing_from_seed_chunks"], 629)
        self.assertEqual(summary["full_mapping_confirmed_chunks"], 0)
        self.assertEqual(summary["needs_review_chunks"], 653)
        self.assertEqual(len(report["catalog_gaps"]["edition_scopes"]), 4)
        self.assertEqual(len(report["catalog_gaps"]["lesson_keys"]), 58)
        self.assertEqual(report["catalog_gaps"]["book_series_codes"], ["CTST", "KNTT"])

    def test_grade_and_series_are_not_inferred_from_lesson_code(self):
        report = audit_module.audit(self.data)
        for record in report["chunk_mappings"]:
            if record["grade_level"] == 4 and record["lesson_code"] == "A1-B1":
                self.assertEqual(record["lesson"]["candidate_ids"], [])
                self.assertEqual(record["lesson"]["status"], "needs_review")

    def test_unique_grade_series_candidate_does_not_confirm_vbt_edition(self):
        report = audit_module.audit(self.data)
        vbt = next(s for s in report["source_mappings"] if s["document_key"] == "vbt-cd3")
        self.assertEqual(len(vbt["textbook_edition"]["candidate_ids"]), 1)
        self.assertEqual(vbt["textbook_edition"]["status"], "needs_review")
        self.assertEqual(vbt["catalog_presence"], "absent_from_seed")

    def test_removing_exact_checksum_anchor_removes_confirmation(self):
        for doc in self.data["pilot"]["documents"]:
            if doc["key"] == "sgk_cd3":
                doc["sha256"] = "0" * 64
        report = audit_module.audit(self.data)
        self.assertEqual(report["summary"]["edition_confirmed_chunks"], 0)
        self.assertEqual(report["summary"]["lesson_confirmed_chunks"], 0)

    def test_ambiguous_edition_never_selects_first_candidate(self):
        edition = deepcopy(self.data["catalog"]["textbook_editions"][0])
        edition["id"] = str(uuid4())
        self.data["catalog"]["textbook_editions"].append(edition)
        self.assertEqual(audit_module.audit(self.data)["summary"]["edition_confirmed_chunks"], 0)

    def test_ambiguous_lesson_never_selects_first_candidate(self):
        lesson = deepcopy(self.data["catalog"]["lessons"][0])
        lesson["id"] = str(uuid4())
        self.data["catalog"]["lessons"].append(lesson)
        report = audit_module.audit(self.data)
        row = next(r for r in report["chunk_mappings"] if r["chunk_id"] == self.chunk()["id"])
        self.assertEqual(row["lesson"]["status"], "needs_review")
        self.assertEqual(len(row["lesson"]["candidate_ids"]), 2)

    def test_lesson_ku_is_only_candidate_even_for_confirmed_lesson(self):
        row = next(r for r in audit_module.audit(self.data)["chunk_mappings"] if r["chunk_id"] == self.chunk()["id"])
        self.assertEqual(row["lesson"]["status"], "confirmed")
        self.assertTrue(row["knowledge_units"]["candidate_ids"])
        self.assertEqual(row["knowledge_units"]["status"], "needs_review")

    def test_explicit_ku_identity_does_not_authorize_import(self):
        self.data["dataset"]["chunk_knowledge_map"].append({"chunk_id": self.chunk()["id"],
            "knowledge_unit_id": self.data["catalog"]["knowledge_units"][0]["id"], "role": "primary", "confidence": "high"})
        report = audit_module.audit(self.data)
        self.assertEqual(report["summary"]["full_mapping_confirmed_chunks"], 1)
        self.assertFalse(report["ready_for_import"])
        self.assertEqual(self.chunk()["verification_status"], "needs_review")

    def test_inactive_or_unreviewed_ku_is_not_confirmed(self):
        self.data["dataset"]["chunk_knowledge_map"].append({"chunk_id": self.chunk()["id"],
            "knowledge_unit_id": self.data["catalog"]["knowledge_units"][0]["id"], "role": "primary", "confidence": "needs_review"})
        self.assertEqual(audit_module.audit(self.data)["summary"]["ku_confirmed_chunks"], 0)
        self.data["dataset"]["chunk_knowledge_map"][0]["confidence"] = "high"
        self.data["catalog"]["knowledge_units"][0]["is_active"] = False
        self.assertEqual(audit_module.audit(self.data)["summary"]["ku_confirmed_chunks"], 0)

    def test_duplicate_ku_pair_different_roles_is_rejected(self):
        for role in ["primary", "supporting"]:
            self.data["dataset"]["chunk_knowledge_map"].append({"chunk_id": self.chunk()["id"],
                "knowledge_unit_id": self.data["catalog"]["knowledge_units"][0]["id"], "role": role, "confidence": "high"})
        self.reject("Duplicate chunk KU")

    def test_duplicate_chunk_is_rejected(self):
        self.data["dataset"]["rag_chunks"].append(deepcopy(self.chunk()))
        self.reject("Duplicate chunk")

    def test_missing_source_fk_is_rejected(self):
        self.chunk()["source_document_id"] = str(uuid4())
        self.reject("Missing source FK")

    def test_wrong_source_checksum_is_rejected(self):
        self.data["dataset"]["source_documents"][0]["file_checksum"] = "0" * 64
        self.reject("Source checksum mismatch")

    def test_wrong_content_hash_is_rejected(self):
        self.chunk()["content"] += " changed"
        self.reject("Content hash mismatch")

    def test_metadata_grade_and_topic_must_match_reviewed_manifest(self):
        self.chunk()["metadata"]["grade_level"] = 4
        self.reject("grade_level mismatch")
        self.chunk()["metadata"]["grade_level"] = 3
        self.chunk()["metadata"]["topic_code"] = "A2"
        self.reject("topic_code mismatch")

    def test_source_sequence_collision_is_rejected(self):
        first, second = self.data["dataset"]["rag_chunks"][:2]
        second["sequence_no"] = first["sequence_no"]
        self.reject("duplicate source sequence")

    def test_solution_cannot_link_to_another_question(self):
        solution = next(c for c in self.data["dataset"]["rag_chunks"] if c["content_type"] == "solution")
        solution["parent_question_id"] = self.chunk()["id"]
        self.reject("Wrong solution parent")

    def test_context_cannot_link_to_solution(self):
        question = next(c for c in self.data["dataset"]["rag_chunks"]
                        if c["content_type"] == "question" and c["metadata"]["context_question_ids"])
        question["metadata"]["context_question_ids"][0] = next(c["id"] for c in self.data["dataset"]["rag_chunks"] if c["content_type"] == "solution")
        self.reject("Context ID mismatch")

    def test_cycle_in_otherwise_consistent_context_is_rejected(self):
        question = self.chunk("vbt-cd3-A1-B1-A1", "question")
        key = question["metadata"]["unit_key"]
        next(u for u in self.data["reviewed"]["units"] if u["key"] == key)["context_unit_keys"] = [key]
        for c in self.data["dataset"]["rag_chunks"]:
            if c["metadata"]["unit_key"] == key:
                c["metadata"]["context_unit_keys"] = [key]
                c["metadata"]["context_question_ids"] = [question["id"]]
        self.reject("Cyclic question context")

    def test_sgk_support_is_not_a_ku_and_cannot_cross_book(self):
        self.data["mvp"]["questions"][0]["support_theory_keys"] = ["ctst3-b1-weather"]
        self.reject("cross-book SGK support")

    def test_existing_catalog_source_requires_reconciliation(self):
        self.data["catalog"]["source_documents"][0]["file_checksum"] = self.data["dataset"]["source_documents"][0]["file_checksum"]
        self.reject("Source catalog ID/checksum reconciliation")

    def test_catalog_fk_must_exist(self):
        self.data["catalog"]["lessons"][0]["curriculum_topic_id"] = str(uuid4())
        self.reject("Catalog FK missing")

    def test_nullable_lesson_is_not_reported_as_not_null_error(self):
        errors = audit_module.audit(self.data)["as_is_import_errors"]
        self.assertEqual(len(errors), 10)
        self.assertTrue(all(e["table"] == "source_documents" and e["column"] == "textbook_edition_id" for e in errors))

    def test_deterministic_and_does_not_mutate_inputs_or_open_network(self):
        before = deepcopy(self.data)
        with patch.object(socket, "socket", side_effect=AssertionError("Network forbidden")):
            first = audit_module.audit(self.data)
            second = audit_module.audit(self.data)
        self.assertEqual(first, second)
        self.assertEqual(self.data, before)
        self.assertFalse(first["database_accessed"])
        self.assertFalse(first["import_performed"])


class FileAndParserTests(unittest.TestCase):
    def copy_root(self, folder):
        root = Path(folder)
        for relative in audit_module.INPUTS.values():
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / relative).read_bytes())
        return root

    def run_cli(self, root, write=False):
        output = io.StringIO()
        with redirect_stdout(output), patch.object(socket, "socket", side_effect=AssertionError("Network forbidden")):
            code = audit_module.main(["--root", str(root)] + (["--write-reports"] if write else []))
        return code, json.loads(output.getvalue())

    def test_literal_parser_preserves_quoted_punctuation(self):
        values = audit_module.sql_values("'a,b; it''s (literal)', 3, NULL, TRUE);", 0)
        self.assertEqual(list(map(audit_module.sql_literal, values)), ["a,b; it's (literal)", 3, None, True])
        self.assertEqual(audit_module.sql_literal("'{\"value\": \"a,b;\"}'::jsonb"), {"value": "a,b;"})

    def test_sql_expression_and_multirow_are_rejected(self):
        for sql in ["gen_random_uuid());", "'a'), ('b');"]:
            with self.subTest(sql=sql), self.assertRaises(audit_module.AuditError):
                audit_module.sql_values(sql, 0)

    def test_schema_change_is_not_silently_accepted(self):
        text = (ROOT / audit_module.INPUTS["schema"]).read_text(encoding="utf-8")
        with self.assertRaisesRegex(audit_module.AuditError, "Schema contract changed"):
            audit_module.read_schema(text.replace("source_document_id UUID NOT NULL", "source_document_id UUID"))
        with self.assertRaisesRegex(audit_module.AuditError, "Unsupported schema column type"):
            audit_module.read_schema(text.replace("content TEXT NOT NULL", "content BYTEA NOT NULL"))

    def test_default_cli_is_read_only_and_report_run_is_reproducible(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_root(folder)
            before = {p: (root / p).read_bytes() for p in audit_module.INPUTS.values()}
            code, result = self.run_cli(root)
            self.assertEqual(code, 0)
            self.assertEqual(result["status"], "needs_review")
            self.assertFalse((root / "backend/rag/week5").exists())
            self.assertEqual(self.run_cli(root, write=True)[0], 0)
            files = {p.name: p.read_bytes() for p in (root / "backend/rag/week5").iterdir()}
            self.assertEqual(set(files), {"mapping_audit.json", "mapping_audit.md"})
            self.assertEqual(self.run_cli(root, write=True)[0], 0)
            self.assertEqual(files, {p.name: p.read_bytes() for p in (root / "backend/rag/week5").iterdir()})
            self.assertEqual(before, {p: (root / p).read_bytes() for p in audit_module.INPUTS.values()})

    def test_stale_dataset_invalidates_previous_success_report(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_root(folder)
            self.run_cli(root, write=True)
            path = root / audit_module.INPUTS["dataset"]
            path.write_bytes(path.read_bytes() + b"\n")
            code, result = self.run_cli(root, write=True)
            self.assertEqual(code, 1)
            self.assertEqual(result["status"], "invalid_input")
            report = json.loads((root / "backend/rag/week5/mapping_audit.json").read_text(encoding="utf-8"))
            self.assertEqual(report["integrity_status"], "failed")
            self.assertNotIn("summary", report)

    def test_stale_manifest_or_failed_validation_is_rejected(self):
        for name in ["manifest", "reviewed", "mvp", "validation"]:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as folder:
                root = self.copy_root(folder)
                path = root / audit_module.INPUTS[name]
                if name == "validation":
                    doc = json.loads(path.read_bytes())
                    doc["status"] = "failed"
                    path.write_text(json.dumps(doc), encoding="utf-8")
                else:
                    path.write_bytes(path.read_bytes() + b"\n")
                self.assertEqual(self.run_cli(root)[0], 1)

    def test_seed_must_already_agree_with_f1_repair(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_root(folder)
            seed = root / audit_module.INPUTS["seed"]
            text = seed.read_text(encoding="utf-8").replace("Thực hiện công việc theo các bước", "Changed topic")
            seed.write_text(text, encoding="utf-8")
            with self.assertRaisesRegex(audit_module.AuditError, "migration 002 topic"):
                audit_module.load_inputs(root)


if __name__ == "__main__":
    unittest.main()
