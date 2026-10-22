"""Build local review chunks with source, question/solution and image links; no DB/network."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path, PurePath
import re
from uuid import UUID, uuid5, NAMESPACE_URL

from prepare_corpus import (PILOT_DIR, check_references, clean_text, digest, read_json,
                            require, safe_local_path, strip_part_label, write_json)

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


def build_reviewed_dataset(prepared: dict, manifest: dict, selection: dict,
                           artifact_root: Path, max_chars: int = 1200) -> tuple[dict, dict]:
    """Export only explicitly checked units; retain unresolved items in the review queue."""
    require(max_chars >= 100, "max_chars must be at least 100")
    require(prepared["schema_version"] == manifest["schema_version"] == selection["schema_version"] == 2,
            "Review schema mismatch")
    require(prepared["corpus_id"] == manifest["corpus_id"] == selection["corpus_id"], "Corpus identity mismatch")
    require(prepared["input_kind"] == "reviewed_ocr_docx_and_sgk_transcription", "Unexpected input kind")
    docs = {d["key"]: d for d in manifest["documents"]}
    from prepare_corpus import check_context_links
    from corpus_inventory import question_inventory
    check_context_links(selection['units'])
    inventory = question_inventory(prepared['documents'], manifest, selection['units'])
    require(prepared.get('question_inventory') == inventory, 'Question inventory differs from prepared sources')
    require(len(docs) == len(manifest["documents"]), "Duplicate document key")
    require(prepared["source_checksums"] == {k: d["sha256"] for k, d in docs.items()}, "Source checksums changed")
    require(prepared["corrections"] == selection["corrections"], "Correction log differs from reviewed selection")
    require(prepared.get("image_relocations", []) == selection.get("image_relocations", []),
            "Image relocation log differs from reviewed selection")
    require(prepared.get("figure_restorations", []) == selection.get("figure_restorations", []),
            "Figure restoration log differs from reviewed selection")
    require(prepared["theory_units"] == selection["theory_units"], "SGK text differs from reviewed transcription")
    selected = {u["key"]: u for u in selection["units"]}
    require(len(selected) == len(selection["units"]), "Duplicate selected unit")
    require(len(prepared["entries"]) == len(selected), "Review unit count mismatch")
    require({u["key"] for u in prepared["entries"]} == set(selected), "Review unit identity mismatch")
    assets = {a["path"]: a for a in prepared["assets"]}
    require(len(assets) == len(prepared["assets"]), "Duplicate asset path")
    for name, asset in assets.items():
        data = safe_local_path(artifact_root, name).read_bytes()
        require(len(data) == asset["size_bytes"] and digest(data) == asset["sha256"], "Image checksum mismatch")
    for unit in prepared["entries"]:
        chosen = selected[unit["key"]]
        require({k: v for k, v in unit.items() if k not in {"question", "solution"}}
                == {k: v for k, v in chosen.items() if k not in {"question", "solution"}},
                "Unit metadata differs from reviewed selection")
        for kind in ("question", "solution"):
            part, expected = unit[kind], chosen[kind]
            require(part["content"] == strip_part_label(expected["expected_text"], kind)
                    and part["paragraphs"] == expected["paragraphs"], "Prepared question/solution was altered")
            # Bind the complete image list to the reviewed selection, including VML.
            require(part["images"] == expected["images"], "Question/solution images differ from selection")
            for img in part["images"]:
                require(img["path"] in assets and assets[img["path"]]["sha256"] == img["sha256"],
                        "Unresolved image reference")
    source_ids = {k: str(uuid5(NAMESPACE_URL, f"{manifest['corpus_id']}:source:{k}")) for k in docs}
    chunks, deferred, sequences = [], [], Counter()
    eligible = {u['key'] for u in prepared['entries'] if u['review_status'] == 'source_checked'
                and all(len(u[k]['content']) <= max_chars for k in ('question', 'solution'))}
    # A pending/oversized prerequisite also blocks its dependants, including chains.
    while True:
        blocked = {k for k in eligible if not set(selected[k].get('context_unit_keys', [])).issubset(eligible)}
        if not blocked:
            break
        eligible.difference_update(blocked)

    def append_chunk(unit: dict, kind: str, content: str, *, paragraphs=None,
                     images=None, parent=None, part_index=0) -> str:
        key = unit["document_key"]
        source = docs[key]
        checks = unit["reference_checks"]
        check_references(checks, docs)
        require(all(docs[c["document_key"]]["grade_level"] == source["grade_level"]
                    and docs[c["document_key"]]["series_code"] == source["series_code"] for c in checks),
                "Cross-grade/series source reference")
        cid = str(uuid5(UUID(source_ids[key]), f"{unit['key']}:{kind}:{part_index}"))
        images = images or []
        paragraphs = paragraphs or []
        locator = ("Original DOCX paragraphs " + ", ".join(map(str, paragraphs)) if paragraphs else
                   "PDF pages " + ", ".join(str(p) for c in checks for p in c["pdf_pages"]))
        # PDF and printed page numbering are separate; DOCX has no verified pagination.
        pdf_pages = [p for c in checks if c["document_key"] == key for p in c["pdf_pages"]]
        chunks.append({"id": cid, "source_document_id": source_ids[key], "lesson_id": None,
                       "content_type": kind, "title": unit["title"], "content": content,
                       "sequence_no": sequences[key], "page_start": min(pdf_pages) if pdf_pages else None,
                       "page_end": max(pdf_pages) if pdf_pages else None, "source_locator": locator,
                       "source_question_code": unit.get("question_code"), "parent_question_id": parent,
                       "solution_type": "worked_solution" if kind == "solution" else None,
                       "has_image": bool(images), "verification_status": "needs_review",
                       "mapping_status": "needs_review", "token_count": None,
                       "metadata": {"corpus_id": manifest["corpus_id"], "unit_key": unit["key"],
                                    "grade_level": source["grade_level"], "series_code": source["series_code"],
                                    "topic_code": unit["topic_code"], "lesson_code": unit["lesson_code"],
                                    "input_kind": source.get("input_kind", "manual_transcription"),
                                    "source_sha256": source["sha256"], "docx_paragraphs": paragraphs,
                                    "reference_checks": checks, "images": images,
                                    "text_review_status": "source_checked",
                                    "review_notes": unit.get("review_notes", []),
                                    "supplemental_evidence": unit.get("supplemental_evidence", []),
                                    "context_unit_keys": unit.get("context_unit_keys", []),
                                    "context_question_ids": [],
                                    "requires_image_review": bool(images),
                                    "ready_for_import": False, "ready_for_retrieval": False},
                       "content_hash": digest(content.encode("utf-8")), "embedding_status": "pending",
                       "embedding": None, "embedding_dimensions": None, "embedding_model": None,
                       "embedding_version": None})
        sequences[key] += 1
        return cid

    for unit in prepared["entries"]:
        check_references(unit["reference_checks"], docs)
        if unit["review_status"] != "source_checked":
            require(bool(unit.get("defer_reason")), "Unreviewed unit needs a reason")
            deferred.append({"unit_key": unit["key"], "reason": unit["defer_reason"], "unit": unit})
            continue
        require(all(c["status"] == "source_page_checked" for c in unit["reference_checks"]),
                "Unresolved source check cannot be exported")
        if any(len(unit[k]["content"]) > max_chars for k in ("question", "solution")):
            deferred.append({"unit_key": unit["key"], "reason": "Question/solution exceeds limit; review as a whole", "unit": unit})
            continue
        if unit['key'] not in eligible:
            deferred.append({'unit_key': unit['key'], 'reason': 'Required question context is not exportable', 'unit': unit})
            continue
        question = append_chunk(unit, "question", unit["question"]["content"],
                                paragraphs=unit["question"]["paragraphs"], images=unit["question"]["images"])
        append_chunk(unit, "solution", unit["solution"]["content"], parent=question,
                     paragraphs=unit["solution"]["paragraphs"], images=unit["solution"]["images"])
    for unit in prepared["theory_units"]:
        require(unit["review_status"] == "source_checked"
                and all(c["status"] == "source_page_checked" for c in unit["reference_checks"]),
                "Theory text requires resolved source checks")
        for i, part in enumerate(split_content(clean_text(unit["content"]), max_chars)):
            append_chunk(unit, unit["content_type"], part, part_index=i)
    question_ids = {c['metadata']['unit_key']: c['id'] for c in chunks if c['content_type'] == 'question'}
    for chunk in chunks:
        chunk['metadata']['context_question_ids'] = [question_ids[k] for k in chunk['metadata']['context_unit_keys']]
    used_sources = {c["source_document_id"] for c in chunks}
    source_documents = [{"id": source_ids[k], "textbook_edition_id": None, "lesson_id": None,
                         "document_type": d["document_type"], "title": d["title"],
                         "file_name": PurePath(d["relative_path"]).name, "storage_path": None,
                         "file_checksum": d["sha256"], "source_origin": d["source_origin"],
                         "verification_status": "needs_review", "page_count": d.get("page_count"),
                         "notes": "Local review only; edition/lesson/KU mapping and final validation pending."}
                        for k, d in docs.items() if source_ids[k] in used_sources]
    coverage = []
    for key, doc in docs.items():
        if doc["role"] != "clean_input":
            continue
        units = [u for u in prepared["entries"] if u["document_key"] == key]
        book_inventory = next(b for b in inventory['books'] if b['document_key'] == key)
        coverage.append({"document_key": key, "selected_questions": len(units),
                         "source_question_headings": book_inventory['question_headings'],
                         "not_reviewed_questions": book_inventory['not_reviewed_questions'],
                         "exported_question_pairs": sum(c["source_document_id"] == source_ids[key]
                                                        and c["content_type"] == "question" for c in chunks),
                         "complete_book": False, "remaining_content": "not_reviewed"})
    summary = {"exported_chunks": len(chunks), "deferred_units": len(deferred),
               "content_types": dict(Counter(c["content_type"] for c in chunks)), "ready_for_import": 0}
    dataset = {"schema_version": 2, "corpus_id": manifest["corpus_id"], "purpose": "local_review_only",
               "source_documents": source_documents, "rag_chunks": chunks, "chunk_knowledge_map": [],
               "assets": prepared["assets"], "summary": summary,
               "import_blockers": ["Unverified edition/lesson/KU database mappings", "Final content and image review pending"]}
    report = {"corpus_id": manifest["corpus_id"], "status": "partial_review", "summary": summary,
              "coverage": coverage, "deferred_units": deferred, "limitations": prepared["limitations"]}
    return dataset, report


def render_reviewed_markdown(dataset: dict, report: dict) -> str:
    lines = ["# Dữ liệu lớp 3 đã đối chiếu bước đầu", "",
             "Chỉ gồm các đơn vị được chọn và kiểm tra nguồn; chưa hoàn tất sách, chưa nạp DB hoặc dùng retrieval.", "",
             "Đáp án được tách khỏi đề và liên kết bằng parent_question_id. Hình giữ từ Word hoặc bổ sung từ ảnh nhúng PDF đã đối chiếu; từng hình ghi rõ nguồn.", ""]
    for c in dataset["rag_chunks"]:
        meta = c["metadata"]
        lines.extend([f"## {meta['series_code']} lớp {meta['grade_level']} {meta['lesson_code']} — {c['content_type']} — {meta['unit_key']}",
                      "", c["content"], "", f"Nguồn: {c['source_locator']}"])
        for check in meta["reference_checks"]:
            lines.append(f"Đối chiếu {check['document_key']}: PDF {check['pdf_pages']}; trang in {check.get('printed_pages', [])}.")
        for evidence in meta.get('supplemental_evidence', []):
            lines.append(f"Bổ sung từ trang gốc: {evidence['url']} ({evidence['section']}, kiểm ngày {evidence['checked_on']}).")
        if meta.get('context_unit_keys'):
            lines.append('Cần đọc kèm tình huống: ' + ', '.join(meta['context_unit_keys']))
        for img in meta["images"]:
            label = (f"{img['caption']} — {img['source_document_key']}, PDF {img['pdf_page']}"
                     if img.get("origin") == "reference_pdf" else f"Hình từ Word đoạn {img['paragraph']}")
            lines.extend(["", f"![{label}]({img['path']})", ""])
        if c["parent_question_id"]:
            lines.append(f"Câu hỏi liên quan: {c['parent_question_id']}")
        lines.append("")
    lines.extend(["## Nội dung còn cần kiểm tra", ""])
    for unit in report["deferred_units"]:
        lines.append(f"- {unit['unit_key']}: {unit['reason']}")
    lines.extend(["", *[f"- {item}" for item in report["limitations"]], ""])
    return "\n".join(lines)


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
        if prepared["schema_version"] == 2:
            require(args.output.resolve() == args.input.parent.resolve(),
                    "Schema 2 output must share its prepared input directory so asset links stay valid")
            dataset, report = build_reviewed_dataset(prepared, read_json(args.manifest), read_json(args.selection),
                                                      args.input.parent, args.max_chars)
        else:
            dataset, report = build_dataset(prepared, read_json(args.manifest), read_json(args.selection), args.max_chars)
        dataset["input_checksums"] = {"prepared_input": digest(args.input.read_bytes()),
                                      "manifest": prepared["manifest_sha256"], "selection": prepared["selection_sha256"]}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Dataset validation failed: {exc}\n")
    args.output.mkdir(parents=True, exist_ok=True)
    write_json(args.output / "Dataset_Cleaned.json", dataset)
    write_json(args.output / "review_report.json", report)
    markdown = render_reviewed_markdown(dataset, report) if prepared["schema_version"] == 2 else render_markdown(dataset, report)
    (args.output / "Dataset_Cleaned.md").write_text(markdown, encoding="utf-8")
    print(report["summary"])


if __name__ == "__main__":
    main()
