"""Regression checks for stage 2 gaps found by reviewing real source evidence."""
from copy import deepcopy
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import socket
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "backend/scripts"))
import audit_rag_mapping as audit
import prepare_rag_mapping as mapping
import verify_rag_evidence as verify


class FullEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = mapping.load_inputs(ROOT)
        cls.plan = mapping.prepare(cls.inputs)
        cls.findings = json.loads((ROOT / verify.FINDINGS).read_bytes())

    def setUp(self):
        self.data = deepcopy(self.inputs)

    def test_full_text_validation_does_not_trust_recomputed_content_hash(self):
        c = next(c for c in self.data["dataset"]["rag_chunks"] if c["content_type"] == "question")
        c["content"] += " altered tail"
        c["content_hash"] = audit.sha256(c["content"].encode())
        audit.validate_dataset(self.data)  # Original check passed this altered full text.
        with self.assertRaisesRegex(ValueError, "Full content differs"):
            verify.validate_content_metadata(self.data)

    def test_full_theory_validation(self):
        c = next(c for c in self.data["dataset"]["rag_chunks"] if c["content_type"] == "theory")
        c["content"] = "Unrelated text with a consistent hash"
        c["content_hash"] = audit.sha256(c["content"].encode())
        with self.assertRaisesRegex(ValueError, "Full theory content differs"):
            verify.validate_content_metadata(self.data)

    def test_reference_page_outside_source_is_rejected(self):
        uk = self.data["reviewed"]["units"][0]["key"]
        unit = next(u for u in self.data["reviewed"]["units"] if u["key"] == uk)
        unit["reference_checks"][0]["pdf_pages"] = [999]
        for c in self.data["dataset"]["rag_chunks"]:
            if c["metadata"]["unit_key"] == uk:
                c["metadata"]["reference_checks"] = deepcopy(unit["reference_checks"])
        with self.assertRaisesRegex(ValueError, "page out of range"):
            verify.validate_content_metadata(self.data)

    def test_cross_source_context_is_rejected_even_with_valid_question_id(self):
        questions = [c for c in self.data["dataset"]["rag_chunks"] if c["content_type"] == "question"]
        c = questions[0]
        other = next(q for q in questions if q["source_document_id"] != c["source_document_id"])
        uk, target = c["metadata"]["unit_key"], other["metadata"]["unit_key"]
        next(u for u in self.data["reviewed"]["units"] if u["key"] == uk)["context_unit_keys"] = [target]
        for row in self.data["dataset"]["rag_chunks"]:
            if row["metadata"]["unit_key"] == uk:
                row["metadata"]["context_unit_keys"] = [target]
                row["metadata"]["context_question_ids"] = [other["id"]]
        with self.assertRaisesRegex(ValueError, "same source"):
            verify.validate_content_metadata(self.data)

    def test_image_flag_and_paragraph_mismatch_rejected(self):
        c = next(c for c in self.data["dataset"]["rag_chunks"] if c["has_image"])
        c["has_image"] = False
        with self.assertRaisesRegex(ValueError, "Image flag"):
            verify.validate_content_metadata(self.data)
        c["has_image"] = True
        c["metadata"]["docx_paragraphs"] = [999]
        with self.assertRaisesRegex(ValueError, "Paragraph/image metadata"):
            verify.validate_content_metadata(self.data)

    def test_manual_queue_contains_full_content_images_and_all_95_catalog_contracts(self):
        chunks = {c["id"]: c for c in self.data["dataset"]["rag_chunks"]}
        for g in self.plan["review_groups"]:
            for s in g["unit_subsets"]:
                for c in s["chunks"]:
                    self.assertEqual(c["full_content"], chunks[c["chunk_id"]]["content"])
                    self.assertEqual(c["images"], chunks[c["chunk_id"]]["metadata"]["images"])
        self.assertEqual(len(self.plan["catalog_proposals"]), 95)
        for p in self.plan["catalog_proposals"]:
            self.assertEqual(p["database_presence"], "not_checked")
            self.assertIn("foreign_key_dependencies", p)
            self.assertTrue(p["required_schema_columns"])

    def test_pilot_invalid_role_is_not_accepted_as_candidate(self):
        pu = next(u for u in self.data["pilot_selection"]["units"] if u.get("knowledge_unit_code"))
        pu["mapping_role"] = "approved"
        with self.assertRaisesRegex(ValueError, "Invalid pilot KU role"):
            mapping.prepare(self.data)

    def test_findings_validate_full_text_scope_hash_and_pending_decision(self):
        verify.validate_findings(self.findings, self.data, self.plan)
        for key, value in (("content_sha256", "0" * 64), ("full_content", "short misleading excerpt"),
                           ("decision", "approved"), ("grade_level", 5), ("learning_objective", "changed")):
            findings = deepcopy(self.findings)
            findings["ku_content_reviews"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify.validate_findings(findings, self.data, self.plan)

    def test_packets_cover_all_chunks_and_do_not_assign_ku(self):
        packets = verify.content_packets(self.data, self.plan)
        self.assertEqual(len(packets), 153)
        self.assertEqual({cid for p in packets for cid in p["applies_to_chunk_ids"]},
                         {c["id"] for c in self.data["dataset"]["rag_chunks"]})
        self.assertTrue(all(p["decision"] == "needs_review" and p["selected_ku_id"] is None for p in packets))
        kus, editions = verify.decision_groups(self.plan, self.findings)
        self.assertEqual(sorted(len(g["applies_to_chunk_ids"]) for g in kus), [2, 3])
        self.assertEqual(len(editions), 9)
        self.assertEqual(len({cid for g in editions for cid in g["applies_to_chunk_ids"]}), 620)
        self.assertTrue(all(g["decision"] == "needs_review" for g in kus + editions))


class LocalSourceTests(unittest.TestCase):
    def doc(self, blob=b"%PDF-test", relative="book.pdf"):
        return {"key": "book", "relative_path": relative, "sha256": audit.sha256(blob)}

    def test_nested_zip_source_found_by_hash_without_extraction_or_mutation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "local.zip"
            with ZipFile(path, "w") as z:
                z.writestr("different/name.pdf", b"%PDF-test")
            before = path.read_bytes()
            rows, blobs = verify.load_local_sources(root, [self.doc()])
            self.assertEqual(rows[0]["storage"], "zip_member")
            self.assertEqual(blobs["book"], b"%PDF-test")
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(list(root.iterdir()), [path])

    def test_wrong_direct_checksum_never_hidden_by_archive_match(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "book.pdf").write_bytes(b"wrong")
            with ZipFile(root / "local.zip", "w") as z:
                z.writestr("book.pdf", b"%PDF-test")
            with self.assertRaisesRegex(ValueError, "Local source checksum mismatch"):
                verify.load_local_sources(root, [self.doc()])

    def test_missing_sources_stay_missing_and_path_escape_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rows, blobs = verify.load_local_sources(root, [self.doc()])
            self.assertEqual(rows[0]["status"], "missing_local_source")
            self.assertEqual(blobs, {})
            with self.assertRaises(ValueError):
                verify.load_local_sources(root, [self.doc(relative="../outside.pdf")])

    def test_asset_tampering_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "backend/rag/week3/output/assets/image.png"
            target.parent.mkdir(parents=True)
            target.write_bytes(b"altered")
            data = {"dataset": {"rag_chunks": [{"id": "chunk", "metadata": {"images": [
                {"path": "assets/image.png", "sha256": "0" * 64}]}}]}}
            with self.assertRaisesRegex(ValueError, "Asset checksum mismatch"):
                verify.verify_assets(root, data, {}, {})

    def test_visual_source_observation_is_invalidated_when_checksum_changes(self):
        findings = json.loads((ROOT / verify.FINDINGS).read_bytes())
        data = mapping.load_inputs(ROOT)
        plan = mapping.prepare(data)
        findings["source_observations"][0]["source_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Stale visual source review hash"):
            verify.validate_findings(findings, data, plan)


class PdfImageTests(unittest.TestCase):
    """Real in-memory PDF/JPEG fixtures, independent of private local SGK files."""
    def setUp(self):
        from PIL import Image
        from pypdf import PdfReader, PdfWriter
        from pypdf.generic import DictionaryObject, NameObject, NumberObject, EncodedStreamObject
        self.source = Image.new("RGB", (32, 24))
        self.source.putdata([((x * 13) % 256, (y * 17) % 256, (x * y * 3) % 256)
                             for y in range(24) for x in range(32)])
        output = io.BytesIO()
        self.source.save(output, format="JPEG", quality=91, subsampling=0)
        self.raw = output.getvalue()
        writer = PdfWriter()
        for blob in (self.raw, self.encode(Image.new("RGB", (32, 24), "red"))):
            page = writer.add_blank_page(width=32, height=24)
            obj = EncodedStreamObject()
            obj._data = blob  # PDF fixture construction, not production extraction.
            obj.update({NameObject("/Type"): NameObject("/XObject"), NameObject("/Subtype"): NameObject("/Image"),
                        NameObject("/Filter"): NameObject("/DCTDecode"), NameObject("/ColorSpace"): NameObject("/DeviceRGB"),
                        NameObject("/BitsPerComponent"): NumberObject(8), NameObject("/Width"): NumberObject(32),
                        NameObject("/Height"): NumberObject(24)})
            page[NameObject("/Resources")] = DictionaryObject({NameObject("/XObject"): DictionaryObject({
                NameObject("/Im0"): writer._add_object(obj)})})
        output = io.BytesIO()
        writer.write(output)
        self.pdf = output.getvalue()
        self.reader = PdfReader(io.BytesIO(self.pdf))
        self.img = {"source_sha256": audit.sha256(self.pdf), "source_document_key": "pdf-fixture",
                    "pdf_page": 1, "pdf_image_name": "Im0.jpg"}

    @staticmethod
    def encode(image, **options):
        output = io.BytesIO()
        image.save(output, format="JPEG", **options)
        return output.getvalue()

    def test_original_embedded_jpeg_content_and_stable_object_evidence(self):
        result = verify.verify_pdf_image(self.reader, self.img, self.raw)
        self.assertEqual(result["method"], "embedded_jpeg_exact_pixels")
        self.assertEqual(result["embedded_stream_sha256"], audit.sha256(self.raw))
        self.assertEqual(result["resource_path"], ["/Im0"])
        self.assertIsNotNone(result["object_reference"])

    def test_reencoding_different_quality_and_entropy_encoding_is_valid(self):
        from PIL import Image
        source = Image.open(io.BytesIO(self.raw))
        for options in ({"quality": 75}, {"quality": "keep"}, {"quality": 75, "optimize": True},
                        {"quality": 85, "progressive": True}):
            with self.subTest(options=options):
                blob = self.encode(source, **options)
                self.assertNotEqual(blob, self.raw)
                result = verify.verify_pdf_image(self.reader, self.img, blob)
                self.assertEqual(result["method"], "jpeg_parameter_replay_exact_pixels")

    def test_altered_pixels_with_recomputed_asset_hash_are_rejected(self):
        from PIL import Image
        image = Image.open(io.BytesIO(self.raw))
        image.paste((255, 255, 255), (0, 0, 12, 12))
        with self.assertRaisesRegex(ValueError, "pixels differ"):
            verify.verify_pdf_image(self.reader, self.img, self.encode(image, quality=75))

    def test_wrong_pdf_checksum_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "PDF source checksum"):
            verify.verify_pdf_image(self.reader, self.img | {"source_sha256": "0" * 64}, self.raw)

    def test_valid_pdf_inside_nested_zip_keeps_original_image_provenance(self):
        from pypdf import PdfReader
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "nested").mkdir()
            with ZipFile(root / "nested/sources.zip", "w") as archive:
                archive.writestr("renamed/book.pdf", self.pdf)
            rows, blobs = verify.load_local_sources(root, [{"key": "pdf-fixture", "relative_path": "missing.pdf",
                                                           "sha256": audit.sha256(self.pdf)}])
            self.assertEqual(rows[0]["storage"], "zip_member")
            result = verify.verify_pdf_image(PdfReader(io.BytesIO(blobs["pdf-fixture"])), self.img, self.raw)
            self.assertEqual(result["source_sha256"], audit.sha256(self.pdf))
            self.assertEqual([p.name for p in root.rglob("*") if p.is_file()], ["sources.zip"])

    def test_wrong_page_and_missing_object_rejected(self):
        for change in ({"pdf_page": 2}, {"pdf_page": 3}, {"pdf_image_name": "Wrong.jpg"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify.verify_pdf_image(self.reader, self.img | change, self.raw)

    def test_corrupt_jpeg_cannot_be_decoded(self):
        with self.assertRaises((OSError, ValueError)):
            verify.verify_pdf_image(self.reader, self.img, b"not a JPEG")

    def test_unsupported_pdf_transform_is_insufficient_evidence(self):
        from pypdf.generic import NameObject, ArrayObject, NumberObject
        obj = self.reader.pages[0]["/Resources"]["/XObject"]["/Im0"]
        obj[NameObject("/Decode")] = ArrayObject([NumberObject(1), NumberObject(0)] * 3)
        with self.assertRaises(verify.UnsupportedImageEvidence):
            verify.verify_pdf_image(self.reader, self.img, self.raw)

    def test_same_name_on_multiple_objects_is_ambiguous(self):
        from pypdf.generic import NameObject, DictionaryObject
        resources = self.reader.pages[0]["/Resources"]
        resources["/XObject"][NameObject("/Form0")] = DictionaryObject({
            NameObject("/Subtype"): NameObject("/Form"), NameObject("/Resources"): DictionaryObject({
                NameObject("/XObject"): DictionaryObject({NameObject("/Im0"): resources["/XObject"]["/Im0"]})})})
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            verify.verify_pdf_image(self.reader, self.img, self.raw)


class EvidenceAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = mapping.load_inputs(ROOT)
        cls.plan = mapping.prepare(cls.data)
        cls.findings = json.loads((ROOT / verify.FINDINGS).read_bytes())

    def copy_root(self, folder):
        root = Path(folder)
        paths = set(audit.INPUTS.values()) | set(mapping.EXTRA_INPUTS.values()) | set(mapping.HANDOFF_FILES)
        paths |= {"backend/rag/week3/output/" + i["path"] for c in self.data["dataset"]["rag_chunks"] for i in c["metadata"]["images"]}
        for relative in paths - {mapping.FOLDER + n for n in mapping.OUTPUTS}:
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / relative).read_bytes())
        mapping.write_reports(root, mapping.prepare(mapping.load_inputs(root)))
        return root

    def cli(self, root, sources, write=True):
        output = io.StringIO()
        with redirect_stdout(output), patch.object(socket, "socket", side_effect=AssertionError("Network forbidden")):
            code = verify.main(["--root", str(root), "--source-root", str(sources)] + (["--write-reports"] if write else []))
        return code, json.loads(output.getvalue())

    def assert_handoff(self, root, status, complete):
        manifest = json.loads((root / mapping.FOLDER / "handoff_manifest.json").read_bytes())
        expected = set(mapping.HANDOFF_FILES) | {mapping.FOLDER + n for n in verify.OUTPUTS}
        # 17 base artifacts + the two evidence reports; never hash the manifest.
        self.assertEqual(len(expected), 19)
        self.assertEqual(set(manifest["files"]), expected)
        self.assertEqual(manifest["artifact_count_excluding_this_manifest"], 19)
        self.assertEqual(manifest["supplemental_recheck_status"], status)
        self.assertEqual(manifest["technical_checks_complete"], complete)
        self.assertNotIn(mapping.FOLDER + "handoff_manifest.json", expected)
        for path, value in manifest["files"].items():
            blob = (root / path).read_bytes()
            self.assertEqual(value, {"sha256": audit.sha256(blob), "bytes": len(blob)})

    def test_empty_source_cli_cannot_pass_even_when_all_metadata_passes(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as sources:
            root = self.copy_root(folder)
            code, result = self.cli(root, sources)
            self.assertEqual((code, result["integrity_status"]), (2, "incomplete"))
            self.assertEqual(result["checks"]["full_content_chunks"], 653)
            self.assertEqual(result["checks"]["source_files_verified"], 0)
            self.assertEqual(len(result["missing_evidence"]["sources"]), 73)
            self.assertEqual(len(result["missing_evidence"]["assets"]), 163)
            self.assertFalse(result["checks"]["technical_checks_complete"])
            self.assertEqual(result["status"], "needs_review")
            self.assertFalse(result["ready_for_import"])
            self.assert_handoff(root, "incomplete", False)
            self.assertIn("incomplete", (root / mapping.FOLDER / "evidence_recheck.md").read_text(encoding="utf-8"))

    def gate_fixture(self, root, sources, missing=(), unavailable_asset=False):
        """Control only expensive raw-source stages to isolate mandatory acceptance.

        Real metadata validation and inspect aggregation execute. Source loader,
        PDF/JPEG and DOCX lineage are exercised separately, including the full
        unmocked CLI run recorded in HANDOFF. No private raw files needed by tests.
        """
        docs = self.data["manifest"]["documents"]
        rows = [{"document_key": d["key"], "path": d["relative_path"], "sha256": d["sha256"],
                 "status": "missing_local_source" if d["key"] in missing else "bytes_verified", "storage": "file"} for d in docs]
        # Distinct byte keys let the PDF stub supply each manifest's page count.
        blobs = {d["key"]: d["key"].encode() for d in docs if d["key"] not in missing}
        counts = {d["key"].encode(): d.get("page_count", 0) for d in docs}
        units = [u["metadata"]["unit_key"] for u in self.data["dataset"]["rag_chunks"] if u["content_type"] == "question"]
        assets = {"references": 164, "unique_assets": 163, "assets": [{"path": "fixture.jpg", "chunk_ids": ["fixture"],
                  "provenance": "unavailable" if unavailable_asset else "original_pdf_embedded_image_verified"}]}
        from types import SimpleNamespace
        with patch.object(verify, "load_local_sources", return_value=(rows, blobs)), \
             patch("pypdf.PdfReader", side_effect=lambda b: SimpleNamespace(pages=[None] * counts[b.getvalue()])), \
             patch.object(verify, "verify_docx_lineage", return_value=(units, {})), \
             patch.object(verify, "verify_assets", return_value=assets):
            data = mapping.load_inputs(root)
            return verify.inspect(root, sources, data, mapping.prepare(data), self.findings)

    def test_partial_72_of_73_sources_is_incomplete_despite_valid_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_root(folder)
            key = self.data["manifest"]["documents"][-1]["key"]
            report = self.gate_fixture(root, root, missing=[key])
            self.assertEqual(report["integrity_status"], "incomplete")
            self.assertEqual(report["checks"]["source_files_verified"], 72)
            self.assertEqual(report["checks"]["full_content_chunks"], 653)
            self.assertEqual([r["document_key"] for r in report["missing_evidence"]["sources"]], [key])

    def test_all_sources_with_missing_asset_provenance_is_incomplete(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_root(folder)
            report = self.gate_fixture(root, root, unavailable_asset=True)
            self.assertEqual(report["integrity_status"], "incomplete")
            self.assertEqual(report["checks"]["source_files_verified"], 73)
            self.assertFalse(report["checks"]["technical_checks_complete"])

    def test_pass_then_missing_then_corrupt_then_recovery_updates_all_reports(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as sources:
            root, source_root = self.copy_root(folder), Path(sources)
            complete = self.gate_fixture(root, source_root)
            self.assertEqual(complete["integrity_status"], "passed")
            with patch.object(verify, "inspect", return_value=complete):
                self.assertEqual(self.cli(root, sources)[0], 0)
            self.assert_handoff(root, "passed", True)
            self.assertEqual(self.cli(root, sources)[0], 2)
            self.assert_handoff(root, "incomplete", False)
            doc = self.data["manifest"]["documents"][0]
            corrupt = source_root / doc["relative_path"]
            corrupt.parent.mkdir(parents=True, exist_ok=True)
            corrupt.write_bytes(b"wrong source checksum")
            code, result = self.cli(root, sources)
            self.assertEqual((code, result["integrity_status"]), (1, "failed"))
            self.assertIn("Local source checksum mismatch", result["error"])
            saved = json.loads((root / mapping.FOLDER / "evidence_recheck.json").read_bytes())
            self.assertEqual(saved["integrity_status"], "failed")
            self.assertNotIn("assets", saved)
            self.assertIn("thất bại", (root / mapping.FOLDER / "evidence_recheck.md").read_text(encoding="utf-8"))
            self.assert_handoff(root, "failed", False)
            with patch.object(verify, "inspect", return_value=complete):
                self.assertEqual(self.cli(root, sources)[0], 0)
            self.assert_handoff(root, "passed", True)

    def test_legacy_false_pass_cannot_pass_handoff_acceptance(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_root(folder)
            complete = self.gate_fixture(root, root)
            for change in ({"verification_contract": 1}, {"checks": complete["checks"] | {"technical_checks_complete": False}}):
                verify.write_reports(root, complete | change)
                mapping.write_reports(root, mapping.prepare(mapping.load_inputs(root)))
                self.assert_handoff(root, "stale", False)

    def test_mapping_input_failure_also_replaces_prior_handoff_success(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_root(folder)
            complete = self.gate_fixture(root, root)
            with patch.object(verify, "inspect", return_value=complete):
                self.assertEqual(self.cli(root, root)[0], 0)
            path = root / mapping.EXTRA_INPUTS["pilot_selection"]
            path.write_bytes(path.read_bytes() + b"\n")
            code, result = self.cli(root, root)
            self.assertEqual((code, result["integrity_status"]), (1, "failed"))
            self.assert_handoff(root, "failed", False)
            for name in ("mapping_plan.json", "evidence_recheck.json"):
                self.assertEqual(json.loads((root / mapping.FOLDER / name).read_bytes())["integrity_status"], "failed")

    def test_omitted_manifest_entry_fails_before_inspection(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_root(folder)
            path = root / mapping.FOLDER / "handoff_manifest.json"
            manifest = json.loads(path.read_bytes())
            del manifest["files"][mapping.HANDOFF_FILES[0]]
            path.write_text(json.dumps(manifest), encoding="utf-8")
            code, result = self.cli(root, root, write=False)
            self.assertEqual(code, 1)
            self.assertIn("coverage mismatch", result["error"])

    def test_restored_image_metadata_cannot_override_reviewed_page_object_source(self):
        original = next(c for c in self.data["dataset"]["rag_chunks"]
                        if any(i.get("origin") == "reference_pdf" for i in c["metadata"]["images"]))
        for change in ({"pdf_page": 1}, {"pdf_image_name": "Wrong.jpg"}, {"source_document_key": "other"}, {"source_sha256": "0" * 64}):
            c = deepcopy(original)
            i = next(i for i in c["metadata"]["images"] if i.get("origin") == "reference_pdf")
            i.update(change)
            data = self.data | {"dataset": {"rag_chunks": [c]}}
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "reviewed source/page/object/hash anchor"):
                verify.verify_assets(ROOT, data, {}, {})


if __name__ == "__main__":
    unittest.main()
