"""Build local review artifacts from NotebookLM output; no DB, embeddings or retrieval."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import re
from uuid import UUID, uuid5

from prepare_corpus import PILOT_DIR, clean_text, digest, read_json, require, write_json

CONTENT_KINDS = {"knowledge_statement", "example", "chunk_outline", "assessment_outline"}
CONTENT_TYPES = {"theory", "example", "summary", "question", "solution", "question / solution"}
WEB_NOISE = ("loigiaihay.com", "đọc sách tại hoc10.vn", "lựa chọn câu để xem lời giải")


def split_content(text: str, max_chars: int) -> list[str]:
    """Split at paragraphs/sentences; do not cut words or infer an embedding tokenizer."""
    pieces = []
    for paragraph in text.split("\n\n"):
        pieces.extend([paragraph] if len(paragraph) <= max_chars else re.split(r"(?<=[.!?])\s+", paragraph))
    chunks, current = [], ""
    for piece in pieces:
        require(len(piece) <= max_chars, "Sentence exceeds chunk limit; review segmentation manually")
        candidate = f"{current}\n\n{piece}" if current else piece
        if len(candidate) > max_chars:
            chunks.append(current)
            current = piece
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def build_dataset(prepared: dict, manifest: dict, selection: dict, max_chars: int = 1200) -> tuple[dict, dict]:
    require(max_chars >= 100, "max_chars must be at least 100")
    require(prepared["schema_version"] == manifest["schema_version"] == selection["schema_version"] == 1,
            "Unsupported schema version")
    require(prepared["pilot_id"] == manifest["pilot_id"] == selection["pilot_id"], "Pilot identity mismatch")
    require(prepared["input_kind"] == "notebooklm_output", "Only NotebookLM input is allowed in this pilot")
    require(manifest["grade_level"] == 3 and manifest["series_code"] == "CD",
            "This pilot is limited to Canh Dieu grade 3")
    require(bool(prepared["entries"]), "Input cannot be empty")
    require(prepared["entries"] == [{**u, "content": clean_text(u["expected_text"])} for u in selection["units"]],
            "Prepared content or provenance differs from selection; run prepare_corpus again")
    require(prepared["source_checksums"] == {d["key"]: d["sha256"] for d in manifest["documents"]},
            "Source checksums differ from manifest")
    docs = {d["key"]: d for d in manifest["documents"]}
    lessons = {l["code"]: l for l in manifest["lessons"]}
    require(len(docs) == len(manifest["documents"]), "Duplicate source key")
    require(len(lessons) == len(manifest["lessons"]), "Duplicate lesson code")
    require(len({u["key"] for u in prepared["entries"]}) == len(prepared["entries"]), "Duplicate unit key")
    require(len({l["id"] for l in lessons.values()}) == len(lessons), "Duplicate lesson ID")
    input_docs = [d for d in docs.values() if d["role"] == "clean_input"]
    require(len(input_docs) == 1, "Expected one NotebookLM source")
    source = input_docs[0]
    UUID(source["id"])
    UUID(manifest["textbook_edition_id"])
    for lesson in lessons.values():
        UUID(lesson["id"])
        UUID(lesson["knowledge_unit_id"])
    for doc in docs.values():
        require(bool(re.fullmatch(r"[0-9a-f]{64}", doc["sha256"])), "Invalid checksum")
        if doc["role"] == "reference_pdf":
            require(type(doc["page_count"]) is int and doc["page_count"] > 0, "Invalid PDF page count")

    chunks, mappings, deferred = [], [], []
    for unit in prepared["entries"]:
        key = unit["key"]
        require(unit["lesson_code"] in lessons, f"{key}: unknown lesson")
        lesson = lessons[unit["lesson_code"]]
        require(unit["content_kind"] in CONTENT_KINDS and unit["content_type"] in CONTENT_TYPES,
                f"{key}: invalid content classification")
        require(bool(unit["content"]), f"{key}: empty content")
        require(bool(unit["paragraphs"]) and all(type(p) is int and p > 0 for p in unit["paragraphs"]),
                f"{key}: invalid DOCX locator")
        if unit["knowledge_unit_code"] is not None:
            require(unit["knowledge_unit_code"] == lesson["knowledge_unit_code"], f"{key}: KU/lesson mismatch")
            require(unit["mapping_role"] in {"primary", "supporting"}, f"{key}: invalid mapping role")
        else:
            require(unit["mapping_role"] is None, f"{key}: role without KU")
        for check in unit["reference_checks"]:
            require(check["document_key"] in docs, f"{key}: unknown reference")
            ref = docs[check["document_key"]]
            require(ref["role"] == "reference_pdf", f"{key}: reference must be a PDF")
            require(ref.get("lesson_code") in {None, unit["lesson_code"]}, f"{key}: cross-lesson reference")
            pages = check["pdf_pages"]
            require(all(type(p) is int and 1 <= p <= ref["page_count"] for p in pages), f"{key}: invalid PDF page")
            require(check["status"] in {"source_page_checked", "partial", "conflict", "unverified"},
                    f"{key}: invalid reference status")
            require(bool(pages) or check["status"] == "unverified", f"{key}: checked reference needs pages")
        if unit["content_kind"] in {"chunk_outline", "assessment_outline"}:
            require(bool(unit.get("defer_reason", "").strip()), f"{key}: deferred content needs a reason")
            deferred.append({"unit_key": key, "lesson_code": unit["lesson_code"],
                             "content": unit["content"], "paragraphs": unit["paragraphs"],
                             "reason": unit["defer_reason"], "reference_checks": unit["reference_checks"]})
            continue
        require(unit["content_type"] in {"theory", "example", "summary"},
                f"{key}: question/solution export requires complete separated source text; unsupported in this pilot")
        require(not any(noise in unit["content"].casefold() for noise in WEB_NOISE), f"{key}: web boilerplate remains")
        require("chân trời sáng tạo" not in unit["content"].casefold(), f"{key}: conflicting series label")
        require(not any(marker in unit["content"].casefold() for marker in
                        ("đáp án đúng là", "lời giải chi tiết", "tách riêng chunk")),
                f"{key}: answer or processing instruction in teaching content")
        require(bool(unit["reference_checks"]), f"{key}: missing source/page check")
        for part, content in enumerate(split_content(unit["content"], max_chars)):
            chunk_id = str(uuid5(UUID(source["id"]), f"{key}:{part}"))
            chunks.append({
                "id": chunk_id, "source_document_id": source["id"], "lesson_id": lesson["id"],
                "content_type": unit["content_type"], "title": unit["title"], "content": content,
                "sequence_no": len(chunks), "page_start": None, "page_end": None,
                "source_locator": "NotebookLM DOCX; paragraph(s) " + ", ".join(map(str, unit["paragraphs"])),
                "source_question_code": None, "parent_question_id": None, "solution_type": None,
                "has_image": False, "verification_status": "needs_review",
                "mapping_status": "needs_review" if unit["knowledge_unit_code"] else "unmapped_context",
                "token_count": None,
                "metadata": {"pilot_id": manifest["pilot_id"], "unit_key": key, "part_index": part,
                             "input_kind": "notebooklm_output", "content_kind": unit["content_kind"],
                             "notebooklm_key": unit["notebooklm_key"], "docx_paragraphs": unit["paragraphs"],
                             "grade_level": 3, "series_code": "CD", "lesson_code": unit["lesson_code"],
                             "source_sha256": source["sha256"], "reference_checks": unit["reference_checks"],
                             "review_notes": unit["review_notes"], "ready_for_import": False,
                             "ready_for_retrieval": False},
                "content_hash": digest(content.encode("utf-8")), "embedding_status": "pending",
                "embedding": None, "embedding_dimensions": None, "embedding_model": None, "embedding_version": None,
            })
            if unit["knowledge_unit_code"]:
                mappings.append({"chunk_id": chunk_id, "knowledge_unit_id": lesson["knowledge_unit_id"],
                                 "role": unit["mapping_role"], "confidence": "needs_review"})
    coverage = [{"lesson_code": code, "selected_units": sum(u["lesson_code"] == code for u in prepared["entries"]),
                 "exported_chunks": sum(c["lesson_id"] == lesson["id"] for c in chunks),
                 "deferred_units": sum(u["lesson_code"] == code for u in deferred),
                 "complete_lesson": False} for code, lesson in lessons.items()]
    report = {"pilot_id": manifest["pilot_id"], "status": "needs_review",
              "summary": {"selected_units": len(prepared["entries"]), "exported_chunks": len(chunks),
                          "deferred_units": len(deferred), "ready_for_import": 0,
                          "content_types": dict(Counter(c["content_type"] for c in chunks))},
              "coverage": coverage, "deferred_units": deferred,
              "source_issues": manifest["source_issues"]}
    source_document = {"id": source["id"], "textbook_edition_id": manifest["textbook_edition_id"],
                       "lesson_id": None, "document_type": "other", "title": source["title"],
                       "file_name": Path(source["archive_member"]).name, "storage_path": None,
                       "file_checksum": source["sha256"], "source_origin": "user_provided",
                       "verification_status": "needs_review", "page_count": None,
                       "notes": "NotebookLM output; not verbatim SGK/VBT. DOCX pagination unverified."}
    dataset = {"schema_version": 1, "pilot_id": manifest["pilot_id"], "purpose": "local_review_only",
               "source_documents": [source_document], "rag_chunks": chunks, "chunk_knowledge_map": mappings,
               "summary": report["summary"]}
    return dataset, report


def render_markdown(dataset: dict, report: dict) -> str:
    lines = ["# Dataset thử từ output NotebookLM", "", "Chưa nạp DB; mọi chunk cần duyệt; không phải bản chép nguyên văn SGK/VBT.", "",
             "| Bài | Đoạn đầu vào | Chunk xuất | Đoạn cần bổ sung |", "|---|---:|---:|---:|"]
    for row in report["coverage"]:
        lines.append(f"| {row['lesson_code']} | {row['selected_units']} | {row['exported_chunks']} | {row['deferred_units']} |")
    for chunk in dataset["rag_chunks"]:
        lines.extend(["", f"## {chunk['metadata']['unit_key']}", "", chunk["source_locator"], "", chunk["content"], ""])
        for ref in chunk["metadata"]["reference_checks"]:
            lines.append(f"Đối chiếu {ref['document_key']}: PDF {ref['pdf_pages']}; trang in {ref['printed_pages']}; {ref['status']}.")
        lines.append("Cần duyệt: " + " ".join(chunk["metadata"]["review_notes"]))
    lines.extend(["", "## Nội dung chưa đủ để xuất chunk", ""])
    for item in report["deferred_units"]:
        lines.extend([f"- {item['unit_key']}: {item['reason']}"])
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=PILOT_DIR / "NotebookLM_Cleaned.json")
    parser.add_argument("--manifest", type=Path, default=PILOT_DIR / "source_manifest.json")
    parser.add_argument("--selection", type=Path, default=PILOT_DIR / "selection.json")
    parser.add_argument("--output", type=Path, default=PILOT_DIR)
    parser.add_argument("--max-chars", type=int, default=1200)
    args = parser.parse_args()
    try:
        prepared = read_json(args.input)
        require(prepared["manifest_sha256"] == digest(args.manifest.read_bytes()), "Manifest changed; re-prepare input")
        require(prepared["selection_sha256"] == digest(args.selection.read_bytes()), "Selection changed; re-prepare input")
        dataset, report = build_dataset(prepared, read_json(args.manifest), read_json(args.selection), args.max_chars)
        dataset["input_checksums"] = {"prepared_input": digest(args.input.read_bytes()),
                                      "manifest": prepared["manifest_sha256"], "selection": prepared["selection_sha256"]}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Dataset validation failed: {exc}\n")
    args.output.mkdir(parents=True, exist_ok=True)
    write_json(args.output / "Dataset_Cleaned.json", dataset)
    write_json(args.output / "review_report.json", report)
    (args.output / "Dataset_Cleaned.md").write_text(render_markdown(dataset, report), encoding="utf-8")
    print(report["summary"])


if __name__ == "__main__":
    main()
