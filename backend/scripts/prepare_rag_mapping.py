"""Week 5 stage 2: evidence sidecars and review queue; stdlib, offline, never import.

Reuses the stage 1 SQL parser, integrity checks, inventory and mapping audit.
No app/config/environment/network/DB imports. Default invocation writes nothing.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import tempfile

import audit_rag_mapping as stage1
from verify_rag_evidence import VERIFICATION_CONTRACT, validate_content_metadata


ROOT = stage1.ROOT
FOLDER = "backend/rag/week5/"
EXTRA_INPUTS = {
    "baseline": FOLDER + "mapping_audit.json",
    "pilot_selection": "backend/rag/pilot/selection.json",
    "policy": FOLDER + "evidence_policy.json",
    "preparer": "backend/scripts/prepare_rag_mapping.py",
    "evidence_verifier": "backend/scripts/verify_rag_evidence.py",
    "corpus_preparer": "backend/scripts/prepare_corpus.py",
    "corpus_inventory": "backend/scripts/corpus_inventory.py",
}
OUTPUTS = ("mapping_plan.json", "catalog_proposals.json", "manual_review.json",
           "stage2_report.md", "manual_review.md")
HANDOFF_FILES = (
    "backend/scripts/audit_rag_mapping.py", "tests/backend/modules/retrieval/test_audit_rag_mapping.py",
    FOLDER + "README.md", FOLDER + "mapping_audit.json", FOLDER + "mapping_audit.md",
    EXTRA_INPUTS["preparer"], "tests/backend/modules/retrieval/test_prepare_rag_mapping.py",
    EXTRA_INPUTS["policy"], FOLDER + "HANDOFF.md",
    EXTRA_INPUTS["evidence_verifier"], "tests/backend/modules/retrieval/test_verify_rag_evidence.py",
    FOLDER + "content_review_findings.json",
) + tuple(FOLDER + name for name in OUTPUTS)
require = stage1.require


def load_inputs(root: Path) -> dict:
    data = stage1.load_inputs(root)
    for key, path in EXTRA_INPUTS.items():
        blob = (root / path).read_bytes()
        data["input_sha256"][path] = stage1.sha256(blob)
        if path.endswith(".json"):
            data[key] = json.loads(blob)
    policy = data["policy"]
    require(policy["version"] == 1, "Unsupported evidence policy")
    require(set(policy["pinned_sha256"]) == {EXTRA_INPUTS["baseline"], EXTRA_INPUTS["pilot_selection"]},
            "Missing pinned evidence checksum")
    for path, digest in policy["pinned_sha256"].items():
        require(len(digest) == 64 and data["input_sha256"].get(path) == digest,
                f"Evidence checksum invalid: {path}")
    return data


def pointer_value(value, pointer):
    for part in pointer.split("/")[1:]:
        part = part.replace("~1", "/").replace("~0", "~")
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


class Evidence:
    """Deduplicated, reproducible source citations with hashes and exact values."""

    def __init__(self, data):
        self.data, self.rows, self.index = data, {}, {}

    def add(self, file, locator, value):
        row = {"file": file, "file_sha256": self.data["input_sha256"][file],
               "locator": locator, "value": value}
        fingerprint = json.dumps(row, sort_keys=True, ensure_ascii=False)
        if fingerprint not in self.index:
            eid = f"EV{len(self.rows) + 1:05d}"
            self.index[fingerprint], self.rows[eid] = eid, row
        return self.index[fingerprint]

    def json(self, key, pointer):
        file = (stage1.INPUTS | EXTRA_INPUTS)[key]
        return self.add(file, {"json_pointer": pointer}, pointer_value(self.data[key], pointer))

    def item(self, key, array, field, value):
        matches = [i for i, row in enumerate(self.data[key][array]) if row.get(field) == value]
        require(len(matches) == 1, f"Ambiguous evidence locator: {key}/{array}/{value}")
        return self.json(key, f"/{array}/{matches[0]}")

    def seed(self, table, row):
        require(row in self.data["catalog"][table], f"Unknown seed evidence: {table}")
        return self.add(stage1.INPUTS["seed"], {"table": table, "match": {"id": row["id"]}}, row)


def layer(status, reason, candidates=(), evidence=()):
    ids = sorted(set(candidates))
    require(status != "confirmed" or len(ids) == 1, "Confirmed identity must be unique")
    return {"status": status, "reason": reason, "selected_id": ids[0] if status == "confirmed" else None,
            "candidate_ids": ids, "evidence": sorted(set(evidence))}


def key_of(row):
    return tuple(row[k] for k in ("grade_level", "series_code", "topic_code", "lesson_code"))


def group_id(key):
    return "G" + "-".join(map(str, key))


def prepare(data: dict) -> dict:
    # Recompute rather than trust a stale successful report. Stage 1's original hashes
    # exclude stage 2 inputs so that the original artifact remains byte-for-byte intact.
    legacy_data = dict(data, input_sha256={p: data["input_sha256"][p] for p in stage1.INPUTS.values()})
    baseline = stage1.audit(legacy_data)
    require(baseline == data["baseline"], "Stage 1 report is stale; reconcile inputs before stage 2")
    source_docs, chunks, units = stage1.validate_dataset(data)
    content_checks = validate_content_metadata(data)
    require(data["pilot_selection"]["pilot_id"] == data["pilot"]["pilot_id"], "Pilot selection identity differs")
    stage1.unique(data["pilot_selection"]["units"], "key", "pilot selection unit")
    evidence = Evidence(data)
    catalog, pilot = data["catalog"], data["pilot"]
    indexes = {t: stage1.unique(rows, "id", t) for t, rows in catalog.items() if "id" in rows[0]}
    docs = stage1.unique(data["manifest"]["documents"], "key", "manifest document")
    pilot_docs = stage1.unique(pilot["documents"], "key", "pilot document")
    pilot_issues = stage1.unique(pilot["source_issues"], "code", "pilot issue")
    ku_by_code = defaultdict(list)
    for ku in catalog["knowledge_units"]:
        ku_by_code[ku["code"]].append(ku)

    def seed_chain(lesson_id):
        lesson = indexes["lessons"][lesson_id]
        topic = indexes["curriculum_topics"][lesson["curriculum_topic_id"]]
        edition = indexes["textbook_editions"][topic["textbook_edition_id"]]
        book = indexes["book_series"][edition["book_series_id"]]
        return lesson, topic, edition, book

    def chain_evidence(lesson_id):
        return [evidence.seed(t, row) for t, row in zip(
            ("lessons", "curriculum_topics", "textbook_editions", "book_series"), seed_chain(lesson_id))]

    conflicts_by_sha = defaultdict(list)
    for i, rule in enumerate(data["policy"]["pilot_conflicts"]):
        issue = pilot_issues.get(rule["issue_code"])
        require(issue is not None and issue["detail"] == rule["expected_detail"], "Stale pilot conflict policy")
        refs = [evidence.item("pilot", "source_issues", "code", rule["issue_code"]),
                evidence.json("policy", f"/pilot_conflicts/{i}")]
        for doc_key in rule["document_keys"]:
            require(doc_key in pilot_docs, "Conflict scope references unknown pilot source")
            conflicts_by_sha[pilot_docs[doc_key]["sha256"]].extend(refs)
    notes = data["policy"]["unresolved_identity_notes"]
    all_notes = {note for u in units.values() for note in u.get("review_notes", [])}
    require(all(note in all_notes for note in notes), "Stale unresolved note policy")
    baseline_sources = {r["source_document_id"]: r for r in baseline["source_mappings"]}
    sources = {}
    for sid, doc in sorted(source_docs.items()):
        old = baseline_sources[sid]
        refs = [evidence.item("manifest", "documents", "key", doc["key"]),
                evidence.item("dataset", "source_documents", "id", sid),
                evidence.json("manifest", "/corpus_id"), evidence.json("dataset", "/corpus_id")]
        ed = old["textbook_edition"]
        ed_refs = list(refs)
        for eid in ed["candidate_ids"]:
            edition = indexes["textbook_editions"][eid]
            ed_refs += [evidence.seed("textbook_editions", edition),
                        evidence.seed("book_series", indexes["book_series"][edition["book_series_id"]])]
        anchors = [p for p in pilot["documents"] if p.get("sha256") == doc["sha256"]]
        for anchor in anchors:
            ed_refs += [evidence.item("pilot", "documents", "key", anchor["key"]),
                        evidence.json("pilot", "/textbook_edition_id"),
                        evidence.json("pilot", "/grade_level"), evidence.json("pilot", "/series_code")]
        status = "confirmed" if ed["status"] == "confirmed" else "candidate" if ed["candidate_ids"] else "missing"
        if len(ed["candidate_ids"]) > 1:
            status = "conflict"
        conflicts = conflicts_by_sha.get(doc["sha256"], [])
        if conflicts:
            status = "conflict"
        sources[sid] = {"source_document_id": sid, "document_key": doc["key"],
            "grade_level": doc["grade_level"], "series_code": doc["series_code"], "chunk_count": old["chunk_count"],
            "identity": layer("confirmed", "manifest_uuid5_and_checksum", [sid], refs),
            "edition": layer(status, "unresolved_source_label" if conflicts else
                             "ambiguous_edition_candidates" if len(ed["candidate_ids"]) > 1 else ed["reason"], ed["candidate_ids"], ed_refs + conflicts),
            "catalog_presence": "absent_from_seed"}

    records = []
    for old in baseline["chunk_mappings"]:
        cid, key = old["chunk_id"], key_of(old)
        chunk, source = chunks[cid], sources[old["source_document_id"]]
        unit = units[old["unit_key"]]
        array = "units" if chunk["content_type"] in {"question", "solution"} else "theory_units"
        unit_ev = evidence.item("reviewed", array, "key", unit["key"])
        chunk_ev = evidence.item("dataset", "rag_chunks", "id", cid)
        ref_evs = [evidence.item("manifest", "documents", "key", ref["document_key"]) for ref in unit["reference_checks"]]
        issues = []
        conflict_refs = []
        for ref in unit["reference_checks"]:
            conflict_refs += conflicts_by_sha.get(docs[ref["document_key"]]["sha256"], [])
        for note in unit.get("review_notes", []):
            if note in notes:
                conflict_refs += [evidence.json("policy", f"/unresolved_identity_notes/{notes.index(note)}"), unit_ev]
        if conflict_refs:
            issues.append({"code": "source_series_label_conflict", "evidence": sorted(set(conflict_refs + ref_evs + [unit_ev]))})
        lesson_ids = old["lesson"]["candidate_ids"]
        lesson_refs = [unit_ev, chunk_ev] + source["edition"]["evidence"]
        for lid in lesson_ids:
            lesson_refs += chain_evidence(lid)
        # A matched reference PDF is evidence for the unit, not an edition assignment
        # for its aggregate DOCX source. The known label conflict is retained.
        for ref in unit["reference_checks"]:
            matches = [p for p in pilot["documents"] if p.get("sha256") == docs[ref["document_key"]]["sha256"]
                       and p.get("lesson_code") == key[3]
                       and (pilot["grade_level"], pilot["series_code"]) == key[:2]]
            lesson_refs += [evidence.item("pilot", "documents", "key", p["key"]) for p in matches]
        status = "missing" if not lesson_ids else "candidate"
        if len(lesson_ids) > 1:
            status = "conflict"
        elif lesson_ids and source["edition"]["status"] == "confirmed":
            _, _, edition, _ = seed_chain(lesson_ids[0])
            if edition["id"] == source["edition"]["selected_id"]:
                status = "confirmed"
        if conflict_refs:
            status = "conflict"
        lesson = layer(status, "unresolved_source_label" if conflict_refs else
                       "duplicate_compound_lesson_key" if len(lesson_ids) > 1 else old["lesson"]["reason"],
                       lesson_ids, lesson_refs + conflict_refs)

        # Historical pilot units can suggest KU only with the same full catalog key
        # and the same reference checksum + checked PDF page. Even this is NOT
        # proof that two independently chunked texts share a learning objective.
        candidates = defaultdict(list)
        for pi, pu in enumerate(data["pilot_selection"]["units"]):
            code = pu.get("knowledge_unit_code")
            require(not code or pu.get("mapping_role") in {"primary", "supporting"}, "Invalid pilot KU role")
            if not code or pu["lesson_code"] != key[3] or (pilot["grade_level"], pilot["series_code"]) != key[:2]:
                continue
            ku_rows = ku_by_code[code]
            if len(ku_rows) != 1 or not ku_rows[0]["is_active"] or ku_rows[0]["grade_level"] != key[0]:
                continue
            ku = ku_rows[0]
            anchors = [l for l in pilot["lessons"] if l["code"] == key[3] and l["id"] in lesson_ids
                       and l["knowledge_unit_id"] == ku["id"] and l["knowledge_unit_code"] == code]
            if len(anchors) != 1 or seed_chain(anchors[0]["id"])[2]["id"] != pilot["textbook_edition_id"]:
                continue
            if not any(m["lesson_id"] == anchors[0]["id"] and m["knowledge_unit_id"] == ku["id"]
                       for m in catalog["lesson_knowledge_map"]):
                continue
            for pr in pu["reference_checks"]:
                pd = pilot_docs.get(pr["document_key"])
                if not pd or pr["status"] != "source_page_checked":
                    continue
                for ref in unit["reference_checks"]:
                    overlap = sorted(set(pr["pdf_pages"]) & set(ref["pdf_pages"]))
                    if pd["sha256"] == docs[ref["document_key"]]["sha256"] and overlap:
                        candidates[ku["id"]].append({"pilot_unit_key": pu["key"], "pdf_pages": overlap,
                            "pilot_proposed_role": pu["mapping_role"], "role_approved": False,
                            "reason": "same_reference_sha_and_checked_page_only",
                            "evidence": [unit_ev, evidence.json("pilot_selection", f"/units/{pi}"),
                                evidence.item("pilot", "documents", "key", pd["key"]),
                                evidence.item("pilot", "lessons", "id", anchors[0]["id"]),
                                evidence.item("manifest", "documents", "key", ref["document_key"]),
                                evidence.seed("knowledge_units", ku)]})
        ku_candidates = [{"knowledge_unit_id": kid, "code": indexes["knowledge_units"][kid]["code"],
                          "evidence_matches": matches} for kid, matches in sorted(candidates.items())]
        ku_status = "candidate" if ku_candidates else "missing"
        if len(ku_candidates) > 1:
            ku_status = "conflict"
        ku_map = {"status": ku_status, "selected_ids": [], "candidates": ku_candidates,
                  "reason": "pilot_page_overlap_requires_content_review" if candidates else "no_chunk_level_KU_evidence",
                  "lesson_context_candidate_ids": old["knowledge_units"]["candidate_ids"],
                  "context_only_warning": "Lesson links are context, never inherited by chunks."}
        records.append({k: old[k] for k in ("chunk_id", "unit_key", "content_type", "source_document_id",
                       "grade_level", "series_code", "topic_code", "lesson_code", "stored_review_flags")} | {
            "content_sha256": chunk["content_hash"], "chunk_evidence": chunk_ev,
            "source_identity": source["identity"], "edition": source["edition"], "lesson": lesson,
            "knowledge_units": ku_map, "issues": issues, "mapping_status": "needs_review",
            "ready_for_import": False, "review_group_id": group_id(key)})

    groups = []
    grouped = defaultdict(list)
    for record in records:
        grouped[key_of(record)].append(record)
    selected = {r["unit_key"]: r for r in data["mvp"]["questions"]}
    for key, rows in sorted(grouped.items()):
        by_unit = defaultdict(list)
        for row in rows:
            by_unit[row["unit_key"]].append(row)
        subsets = []
        for uk, subset in sorted(by_unit.items()):
            unit = units[uk]
            subsets.append({"unit_key": uk, "title": unit["title"], "decision": "needs_review",
                "shared_basis": "same_reviewed_unit; question/solution paired where present; KU must be checked per listed chunk",
                "reference_checks": unit["reference_checks"], "review_notes": unit.get("review_notes", []),
                "support_theory_keys": selected.get(uk, {}).get("support_theory_keys", []),
                "chunks": [{"chunk_id": r["chunk_id"], "content_type": r["content_type"],
                    "content_excerpt": chunks[r["chunk_id"]]["content"][:360], "content_sha256": r["content_sha256"],
                    "full_content": chunks[r["chunk_id"]]["content"],
                    "has_image": chunks[r["chunk_id"]]["has_image"],
                    "images": chunks[r["chunk_id"]]["metadata"]["images"],
                    "docx_paragraphs": chunks[r["chunk_id"]]["metadata"]["docx_paragraphs"], "issues": r["issues"],
                    "evidence": r["chunk_evidence"], "ku_status": r["knowledge_units"]["status"],
                    "ku_candidates": r["knowledge_units"]["candidates"],
                    "context_question_ids": chunks[r["chunk_id"]]["metadata"]["context_question_ids"],
                    "parent_question_id": chunks[r["chunk_id"]]["parent_question_id"]} for r in subset]})
        groups.append({"group_id": group_id(key), **dict(zip(("grade_level", "series_code", "topic_code", "lesson_code"), key)),
            "decision": "needs_review", "chunk_count": len(rows), "source_document_ids": sorted({r["source_document_id"] for r in rows}),
            "lesson_status_counts": dict(sorted(Counter(r["lesson"]["status"] for r in rows).items())),
            "lesson_candidate_ids": sorted({lid for r in rows for lid in r["lesson"]["candidate_ids"]}),
            "ku_status_counts": dict(sorted(Counter(r["knowledge_units"]["status"] for r in rows).items())),
            "conflict_chunk_ids": [r["chunk_id"] for r in rows if r["issues"]], "unit_subsets": subsets})

    proposals = build_proposals(data, baseline, groups, source_docs, sources, evidence)
    confirmed = {"source_identity": sum(r["source_identity"]["status"] == "confirmed" for r in records),
        "edition": sum(r["edition"]["status"] == "confirmed" for r in records),
        "lesson": sum(r["lesson"]["status"] == "confirmed" for r in records), "knowledge_unit": 0, "full_chain": 0}
    before = {"source_identity": {r["chunk_id"] for r in baseline["chunk_mappings"] if r["source_identity_status"] == "confirmed"},
        "edition": {r["chunk_id"] for r in baseline["chunk_mappings"] if r["textbook_edition_status"] == "confirmed"},
        "lesson": {r["chunk_id"] for r in baseline["chunk_mappings"] if r["lesson"]["status"] == "confirmed"},
        "knowledge_unit": {r["chunk_id"] for r in baseline["chunk_mappings"] if r["knowledge_units"]["status"] == "confirmed"},
        "full_chain": {r["chunk_id"] for r in baseline["chunk_mappings"] if r["mapping_status"] == "confirmed"}}
    after = {k: {r["chunk_id"] for r in records if r[k]["status"] == "confirmed"}
             for k in ("source_identity", "edition", "lesson")}
    after.update(knowledge_unit=set(), full_chain=set())
    summary = {"chunks": len(records), "sources": len(sources), "lesson_groups": len(groups),
        "confirmed_chunks": confirmed, "new_confirmed_chunks": {k: len(after[k] - before[k]) for k in confirmed},
        "withheld_prior_confirmations": {k: len(before[k] - after[k]) for k in confirmed},
        "confirmed_edition_sources": sum(s["edition"]["status"] == "confirmed" for s in sources.values()),
        "ku_candidate_chunks": sum(bool(r["knowledge_units"]["candidates"]) for r in records),
        "source_label_conflict_chunks": sum(bool(r["issues"]) for r in records), "needs_review_chunks": len(records),
        "lesson_status_counts": dict(sorted(Counter(r["lesson"]["status"] for r in records).items())),
        "catalog_proposals": dict(sorted(Counter(p["table"] for p in proposals).items()))}
    return {"report_version": 1, "stage": "week5_stage2", "integrity_status": "passed", "status": "needs_review",
        "database_accessed": False, "import_performed": False, "ready_for_import": False,
        "input_sha256": data["input_sha256"], "summary": summary, "sources": list(sources.values()), "chunks": records,
        "content_checks": content_checks,
        "evidence": evidence.rows, "catalog_proposals": proposals, "review_groups": groups,
        "pilot_source_issues": pilot["source_issues"], "as_is_import_errors": baseline["as_is_import_errors"],
        "limitations": ["Seed is a declared offline snapshot, not the live DB catalog.",
            "No raw PDF/DOCX/image bytes re-certified. Checksums establish agreement of repository manifests only.",
            "No pilot page overlap, lesson KU link, title similarity or SGK support key can approve a chunk KU.",
            "Generated sidecars are review evidence, not import payloads or human approval records."]}


def build_proposals(data, baseline, groups, source_docs, sources, evidence):
    """Propose only observed natural keys; leave unknown catalog attributes/IDs unset."""
    proposals = []
    gaps = baseline["catalog_gaps"]
    definitions = [("book_series", {"series_code": code}) for code in gaps["book_series_codes"]]
    definitions += [("textbook_editions", {k: r[k] for k in ("grade_level", "series_code")}) for r in gaps["edition_scopes"]]
    definitions += [("curriculum_topics", r) for r in gaps["topic_keys"]]
    definitions += [("lessons", {k: r[k] for k in ("grade_level", "series_code", "topic_code", "lesson_code")}) for r in gaps["lesson_keys"]]
    for table, natural_key in definitions:
        matching = [g for g in groups if all(g[k] == v for k, v in natural_key.items())]
        refs, source_ids = [], sorted({sid for g in matching for sid in g["source_document_ids"]})
        for sid in source_ids:
            refs.append(evidence.item("manifest", "documents", "key", source_docs[sid]["key"]))
        if table in {"lessons", "curriculum_topics"}:
            for g in matching:
                for unit in g["unit_subsets"]:
                    array = "units" if any(c["content_type"] == "question" for c in unit["chunks"]) else "theory_units"
                    refs.append(evidence.item("reviewed", array, "key", unit["unit_key"]))
        proposals.append({"proposal_id": f"CAT{len(proposals) + 1:03d}", "table": table,
            "status": "needs_review", "catalog_presence": "absent_from_seed", "natural_key": natural_key,
            "proposed_id": None, "affected_groups": [g["group_id"] for g in matching],
            "evidence": sorted(set(refs)), "evidence_scope": "Observed dataset key, not a verified publication/catalog definition.",
            "unresolved_fields": {
                "book_series": ["name", "id"],
                "textbook_editions": ["book_series_id", "title", "edition_identity", "edition_year_if_known", "id"],
                "curriculum_topics": ["textbook_edition_id", "title", "parent_id_if_applicable", "sort_order", "id"],
                "lessons": ["curriculum_topic_id", "title", "lesson_number", "sort_order", "id"],
            }[table], "required_schema_columns": [name for name, col in data["schema"][table].items()
                                                  if not col["nullable"] and not col["has_default"]]})
    for sid, doc in sorted(source_docs.items()):
        proposals.append({"proposal_id": f"CAT{len(proposals) + 1:03d}", "table": "source_documents",
            "status": "needs_review", "catalog_presence": "absent_from_seed",
            "natural_key": {"document_key": doc["key"], "file_checksum": doc["sha256"]},
            "proposed_id": sid, "identity_status": "confirmed_existing_dataset_uuid",
            "edition": sources[sid]["edition"], "document_lesson_id": None,
            "evidence": sources[sid]["identity"]["evidence"],
            "unresolved_fields": ["textbook_edition_id"] if sources[sid]["edition"]["status"] != "confirmed" else [],
            "note": "Reuse dataset UUID; multi-lesson source keeps lesson_id NULL. No INSERT generated."})
    for proposal in proposals:
        columns = data["schema"][proposal["table"]]
        proposal["required_schema_columns"] = [name for name, col in columns.items() if not col["nullable"] and not col["has_default"]]
        proposal["foreign_key_dependencies"] = {name: col["references"] for name, col in columns.items() if col["references"]}
        proposal["database_presence"] = "not_checked"
    return proposals


def markdown(report):
    if report["integrity_status"] != "passed":
        return "# Chặng 2: kiểm tra thất bại\n\nKhông sử dụng báo cáo cũ để import.\n\n" + report["error"] + "\n"
    s = report["summary"]
    lines = ["# Tuần 5 Chặng 2 — Mapping có bằng chứng", "", "Chỉ đọc catalog seed và dữ liệu repository; không truy cập DB. `confirmed` là định danh offline, không phải approved.", "",
        f"{s['chunks']} chunk / {s['sources']} nguồn / {s['lesson_groups']} tổ hợp bài. Tất cả vẫn needs_review; ready_for_import=false.", "",
        "| Cấp mapping | Xác nhận tổng (chunk) | Xác nhận mới |", "|---|---:|---:|"]
    lines += [f"| {k} | {v} | {s['new_confirmed_chunks'][k]} |" for k, v in s["confirmed_chunks"].items()]
    lines += ["", f"Có {s['ku_candidate_chunks']} chunk có ứng viên KU dựa trên cùng SHA nguồn và trang PDF với pilot; chưa phải cùng nội dung/mục tiêu học tập đã duyệt.",
        f"Có {s['source_label_conflict_chunks']} chunk mang bằng chứng mâu thuẫn nhãn bộ sách chưa giải quyết. Xem danh sách cụ thể trong manual_review.json.", "",
        "## Catalog cần đối chiếu/bổ sung", "", "| Bảng | Đề xuất thiếu trong seed |", "|---|---:|"]
    lines += [f"| {k} | {v} |" for k, v in s["catalog_proposals"].items()]
    lines += ["", "Đây là khóa quan sát được trong manifest/selection, chưa phải catalog chính thức. Mỗi đề xuất ghi evidence, trường chưa biết và nhóm bị ảnh hưởng. Không tự đặt UUID, tên/năm edition hay sinh KU từ tên bài. 10 source giữ UUID của dataset; chưa có trong seed.",
        "", "## Mâu thuẫn và giới hạn", "",
        "- Pilot VBT A1-B1/A2-B1 khớp checksum tài liệu tham chiếu, nhưng có vbt_series_label_conflict. Không chuyển 18 chunk VBT này thành lesson confirmed; không suy edition cho DOCX tổng hợp từ PDF tham chiếu.",
        "- Các ghi chú mâu thuẫn chưa giải quyết trong review_selection được trích nguyên văn. Ghi chú đã mô tả xử lý theo SGK vẫn được giữ cho người duyệt; không phân loại mâu thuẫn bằng tìm từ khóa tùy ý.",
        "- Pilot còn cảnh báo nội dung NotebookLM thiếu, số trang A2 chưa xác minh và cách dùng 'thường'/'luôn' ở A1. Đó là cảnh báo lịch sử; chưa kết luận mọi chunk MVP gặp cùng lỗi. Không dùng pilot làm nội dung thay thế.",
        "- Seed chỉ có 3 KU. Chưa đủ bằng chứng xác định cần thêm chính xác bao nhiêu KU; 60 nhóm phải đối chiếu mục tiêu kiến thức. lesson_knowledge_map là ngữ cảnh tham khảo, không phải chunk_knowledge_map.",
        "- Script mapping kiểm tra toàn văn và metadata với reviewed selection. Xác minh bytes nguồn/ZIP/ảnh và nhận định nội dung được bàn giao riêng ở [evidence_recheck.md](evidence_recheck.md); checksum nguồn không chứng minh nhà xuất bản chính thức.",
        "", "## Điều kiện trước DB thử nghiệm", "",
        "1. Người phụ trách duyệt edition cho 9 nguồn chưa xác nhận và giải quyết mâu thuẫn nhãn; giữ edition_year NULL nếu chưa có căn cứ (schema cho phép).",
        "2. Duyệt catalog đề xuất theo phụ thuộc bộ sách → edition → chủ đề → bài; đối chiếu snapshot DB thử nghiệm được phép để tránh trùng UUID/khóa. Không giả định seed là toàn bộ DB thật.",
        "3. Duyệt KU theo tập chunk ghi rõ ID + content hash + nguồn/trang + mục tiêu học tập + vai trò. Quyết định chung chỉ áp dụng đúng danh sách chunk được duyệt; không lan sang cả bài hoặc từ câu hỏi sang đáp án.",
        "4. Ghi người duyệt, căn cứ, ngày duyệt và checksum snapshot trong sidecar riêng; không sửa cờ dataset Tuần 3. Chạy lại kiểm tra checksum, FK, lớp/bộ sách, vai trò KU và ngữ cảnh.",
        "5. Chuẩn bị payload/import dry-run riêng sau khi được đồng ý: source_documents.textbook_edition_id là NOT NULL (10 NULL trong bản gốc). lesson_id nullable; thiếu KU/lesson là điều kiện nghiệp vụ, không phải NOT NULL của SQL. Bảo toàn parent/context và chứng minh ảnh cần thiết sẵn có.",
        "6. Chỉ nhập phạm vi đã duyệt vào PostgreSQL thử nghiệm khi người dùng cho phép chặng tiếp theo. Chặng này không có importer, migration, embedding hoặc kết nối DB.",
        "", "## Hồ sơ bàn giao", "",
        "- [mapping_plan.json](mapping_plan.json): 653 mapping và registry evidence (đường dẫn, SHA-256, JSON pointer hoặc SQL row selector, giá trị gốc).",
        "- [catalog_proposals.json](catalog_proposals.json): đề xuất catalog chưa duyệt, không có SQL.",
        "- [manual_review.md](manual_review.md), [manual_review.json](manual_review.json): nhóm duyệt và các tập chunk cụ thể.",
        "- [HANDOFF.md](HANDOFF.md), [handoff_manifest.json](handoff_manifest.json): đủ artifact Chặng 1/2 và checksum; giải thích Git/View changes."]
    return "\n".join(lines) + "\n"


def review_markdown(report):
    lines = ["# Danh sách cần duyệt Chặng 2", "", "Đọc trước stage2_report.md. Mọi quyết định vẫn needs_review. Đây là danh sách sinh tự động, không phải nơi lưu quyết định đã ký duyệt.",
        "Evidence ID tra trong mapping_plan.json; mỗi ID dẫn tới file + checksum + JSON pointer/SQL selector + giá trị gốc.", "",
        "## 1. Edition của nguồn", "", "| Nguồn | Lớp / Bộ | Chunk | Edition | Evidence |", "|---|---|---:|---|---|"]
    for s in report["sources"]:
        lines.append(f"| {s['document_key']} | {s['grade_level']} / {s['series_code']} | {s['chunk_count']} | {s['edition']['status']}: {s['edition']['reason']} | {', '.join(s['edition']['evidence'])} |")
    lines += ["", "## 2. Ưu tiên kiểm tra ứng viên KU", "", "Cùng trang chỉ tạo ứng viên. Cần đọc nội dung chunk đối chiếu learning_objective; chưa gán role/primary.", "",
        "| Unit | Chunk ID | KU ứng viên | Căn cứ |", "|---|---|---|---|"]
    for r in report["chunks"]:
        for c in r["knowledge_units"]["candidates"]:
            refs = sorted({e for m in c["evidence_matches"] for e in m["evidence"]})
            lines.append(f"| {r['unit_key']} | {r['chunk_id']} | {c['code']} | {', '.join(refs)} |")
    lines += ["", "## 3. Đủ 60 nhóm bài theo lớp/bộ sách", "",
        "Mỗi nhóm có unit_subsets trong manual_review.json: câu hỏi/đáp án ghép theo unit, các chunk SGK giữ riêng; ghi full_content đầy đủ (excerpt chỉ để xem nhanh), content hash, ảnh, trang, cảnh báo và context. Các nhóm chỉ giúp duyệt cùng lúc, không chứng minh chung KU. Xem evidence_recheck.json để duyệt theo nguồn và các gói nội dung SGK dùng chung.", "",
        "`conflict` ưu tiên hơn `missing` nếu cả hai cùng xảy ra; xem catalog_proposals để biết bài thiếu. KU cần đối chiếu ở tất cả các nhóm, không tự đề xuất một KU mới cho mỗi bài.", "",
        "| Nhóm | Chunk | Tập unit | Lesson | KU có ứng viên / thiếu | Chunk có mâu thuẫn nguồn |", "|---|---:|---:|---|---|---:|"]
    for g in report["review_groups"]:
        lesson = ", ".join(f"{k}:{v}" for k, v in g["lesson_status_counts"].items())
        ku = ", ".join(f"{k}:{v}" for k, v in g["ku_status_counts"].items())
        lines.append(f"| {g['group_id']} | {g['chunk_count']} | {len(g['unit_subsets'])} | {lesson} | {ku} | {len(g['conflict_chunk_ids'])} |")
    lines += ["", "## 4. Cách trả quyết định ở bước sau", "",
        "Với catalog: chỉ rõ proposal_id, định danh/tên chính thức, nguồn chứng minh, các FK phụ thuộc. Với mapping KU: liệt kê group_id, unit_key, chunk_id, content_sha256, KU ID/code, vai trò, căn cứ trang/nội dung và người duyệt/ngày duyệt. Cho phép duyệt một tập chunk đã liệt kê khi có căn cứ chung; không mặc định áp dụng cho toàn bộ group.",
        "Nếu thiếu hoặc mâu thuẫn: giữ needs_review, nêu tài liệu cần bổ sung. Không sửa Dataset_MVP_Cleaned.json, không tự thay needs_review thành approved. Chương trình này chưa nhận hoặc thực thi quyết định duyệt."]
    return "\n".join(lines) + "\n"


def output_payloads(report):
    if report["integrity_status"] != "passed":
        return {name: json.dumps(report, ensure_ascii=False, indent=2) + "\n" if name.endswith(".json") else markdown(report)
                for name in OUTPUTS}
    common = {k: report[k] for k in ("report_version", "stage", "integrity_status", "status", "ready_for_import", "input_sha256")}
    plan = {k: v for k, v in report.items() if k not in {"catalog_proposals", "review_groups"}}
    catalog = common | {"evidence_registry": "mapping_plan.json#/evidence", "proposals": report["catalog_proposals"],
                        "ku_definition_review_groups": [g["group_id"] for g in report["review_groups"]]}
    review = common | {"evidence_registry": "mapping_plan.json#/evidence", "sources": report["sources"], "groups": report["review_groups"]}
    return {"mapping_plan.json": json.dumps(plan, ensure_ascii=False, indent=2) + "\n",
            "catalog_proposals.json": json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
            "manual_review.json": json.dumps(review, ensure_ascii=False, indent=2) + "\n",
            "stage2_report.md": markdown(report), "manual_review.md": review_markdown(report)}


def write_reports(root, report):
    folder = root / FOLDER
    require(folder.resolve().is_relative_to(root.resolve()), "Report path escapes project root")
    folder.mkdir(parents=True, exist_ok=True)
    payloads = output_payloads(report)
    # Build handoff before writing, with hashes of the exact bytes about to be saved.
    hashes = {}
    for path in HANDOFF_FILES:
        blob = payloads[path[len(FOLDER):]].encode("utf-8") if path.startswith(FOLDER) and path[len(FOLDER):] in payloads else (root / path).read_bytes()
        hashes[path] = {"sha256": stage1.sha256(blob), "bytes": len(blob)}
    recheck_status = "not_generated"
    for name in ("evidence_recheck.json", "evidence_recheck.md"):
        path = FOLDER + name
        if (root / path).is_file():
            blob = (root / path).read_bytes()
            hashes[path] = {"sha256": stage1.sha256(blob), "bytes": len(blob)}
    if FOLDER + "evidence_recheck.json" in hashes:
        extra = json.loads((root / FOLDER / "evidence_recheck.json").read_bytes())
        recheck_status = extra.get("integrity_status", "invalid")
        if recheck_status == "passed" and (extra.get("verification_contract") != VERIFICATION_CONTRACT or
                extra.get("checks", {}).get("technical_checks_complete") is not True):
            recheck_status = "stale"
        if recheck_status == "passed":
            for path, expected in extra["input_sha256"].items():
                actual = hashes[path]["sha256"] if path in hashes else stage1.sha256((root / path).read_bytes())
                if expected != actual:
                    recheck_status = "stale"
                    break
        if FOLDER + "evidence_recheck.md" not in hashes:
            recheck_status = "incomplete"
    payloads["handoff_manifest.json"] = json.dumps({"stage": "week5_stage2", "integrity_status": report["integrity_status"],
        "integrity_scope": "Mapping preparation and artifact hashes only; local evidence acceptance is separate.",
        "ready_for_import": False, "supplemental_recheck_status": recheck_status,
        "technical_checks_complete": report["integrity_status"] == "passed" and recheck_status == "passed",
        "artifact_count_excluding_this_manifest": len(hashes), "files": hashes,
        "note": "No self-hash. Verify all listed hashes before handoff; this is not an approval or a Git staging operation."}, ensure_ascii=False, indent=2) + "\n"
    for name in payloads:
        require(not (folder / name).is_symlink(), "Refuse symlink report target")
    # Manifest is replaced last. Interrupted writes can be detected via its hashes.
    for name, text in payloads.items():
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=folder, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(text)
        try:
            temporary.replace(folder / name)
        finally:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root; isolated snapshots allowed for tests")
    parser.add_argument("--write-reports", action="store_true", help="Write stage 2 sidecars and handoff manifest only")
    args = parser.parse_args(argv)
    try:
        data = load_inputs(args.root)
        report = prepare(data)
        require(all(stage1.sha256((args.root / p).read_bytes()) == h for p, h in data["input_sha256"].items()), "Inputs changed during preparation")
    except (stage1.AuditError, KeyError, TypeError, ValueError, OSError) as exc:
        report = {"stage": "week5_stage2", "integrity_status": "failed", "status": "invalid_input",
                  "database_accessed": False, "import_performed": False, "ready_for_import": False, "error": str(exc)}
    if args.write_reports:
        write_reports(args.root, report)
    print(json.dumps({k: report.get(k) for k in ("integrity_status", "status", "ready_for_import", "summary", "error")}, ensure_ascii=False, indent=2))
    return 0 if report["integrity_status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
