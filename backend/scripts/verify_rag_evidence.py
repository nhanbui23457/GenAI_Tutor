"""Stage 2 only: verify local source bytes, full content and review evidence.

The mapping CLI uses only validate_content_metadata (stdlib). The optional local
inspection CLI uses the already available pypdf/Pillow; it never installs them.
ZIP members are read in memory, never extracted. No source or DB writes.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import io
import json
from pathlib import Path
import platform
import tempfile
from zipfile import BadZipFile, ZipFile

import audit_rag_mapping as audit
from prepare_corpus import (DEFAULT_SOURCE_ROOT, check_context_links, check_references,
    clean_text, read_docx_with_images, restored_figure_reference, safe_local_path, strip_part_label)
from build_rag_dataset import split_content

FOLDER = "backend/rag/week5/"
FINDINGS = FOLDER + "content_review_findings.json"
OUTPUTS = ("evidence_recheck.json", "evidence_recheck.md")
require = audit.require
VERIFICATION_CONTRACT = 2


class UnsupportedImageEvidence(ValueError):
    """A PDF image profile needs a separate verifier, not an automatic PASS."""


def runtime_versions():
    import PIL
    import pypdf
    from PIL import features
    return {"python": platform.python_version(), "pypdf": pypdf.__version__, "Pillow": PIL.__version__,
            "jpeg": features.version_codec("jpg"), "libjpeg_turbo": features.version_feature("libjpeg_turbo")}


def validate_content_metadata(data):
    """Compare full text/metadata to the reviewed units, beyond self-consistent hashes."""
    _, chunks, units = audit.validate_dataset(data)
    docs = {d["key"]: d for d in data["manifest"]["documents"]}
    check_context_links(data["reviewed"]["units"])
    grouped = defaultdict(list)
    for c in chunks.values():
        meta, kind = c["metadata"], c["content_type"]
        unit = units[meta["unit_key"]]
        check_references(meta["reference_checks"], docs)
        require(meta["review_notes"] == unit.get("review_notes", []) and
                meta["supplemental_evidence"] == unit.get("supplemental_evidence", []), "Review metadata changed")
        require(c["title"] == unit["title"] and c["source_question_code"] == unit.get("question_code"), "Unit title/question code changed")
        if kind in {"question", "solution"}:
            spec = unit[kind]
            require(c["content"] == strip_part_label(spec["expected_text"], kind), f"Full content differs from reviewed text: {c['id']}")
            require(meta["docx_paragraphs"] == spec["paragraphs"] and meta["images"] == spec["images"], "Paragraph/image metadata differs")
            require(c["solution_type"] == ("worked_solution" if kind == "solution" else None), "Solution type differs")
        else:
            require(kind == unit["content_type"] and meta["docx_paragraphs"] == [] and meta["images"] == [], "Theory metadata differs")
            grouped[unit["key"]].append(c)
        require(c["has_image"] == bool(meta["images"]) and meta["requires_image_review"] == bool(meta["images"]), "Image flag differs")
        pages = [p for ref in meta["reference_checks"] if ref["document_key"] == unit["document_key"] for p in ref["pdf_pages"]]
        require((c["page_start"], c["page_end"]) == ((min(pages), max(pages)) if pages else (None, None)), "Chunk PDF page range differs")
        locator = ("Original DOCX paragraphs " + ", ".join(map(str, meta["docx_paragraphs"])) if meta["docx_paragraphs"] else
                   "PDF pages " + ", ".join(str(p) for ref in meta["reference_checks"] for p in ref["pdf_pages"]))
        require(c["source_locator"] == locator, "Source locator differs")
    for uk, rows in grouped.items():
        # The existing Week 3 builder uses 1200 characters. Reuse its exact split.
        require([r["content"] for r in sorted(rows, key=lambda r: r["sequence_no"])] ==
                split_content(clean_text(units[uk]["content"]), 1200), f"Full theory content differs: {uk}")
    return {"full_content_chunks": len(chunks), "question_solution_pairs": sum(c["content_type"] == "question" for c in chunks.values()),
            "context_questions": sum(c["content_type"] == "question" and bool(c["metadata"]["context_question_ids"]) for c in chunks.values())}


def load_local_sources(source_root, documents):
    """Prefer exact manifest paths. Missing paths may use exact SHA matches in ZIPs."""
    result, blobs, pending = [], {}, {}
    for doc in documents:
        path = safe_local_path(source_root, doc["relative_path"])
        if path.is_file():
            require(path.stat().st_size <= 100_000_000, "Source too large")
            blob = path.read_bytes()
            require(audit.sha256(blob) == doc["sha256"], f"Local source checksum mismatch: {doc['key']}")
            blobs[doc["key"]] = blob
            result.append({"document_key": doc["key"], "sha256": doc["sha256"], "status": "bytes_verified",
                           "storage": "file", "path": doc["relative_path"]})
        else:
            pending[doc["sha256"]] = doc
    # Only inspect archives inside the explicitly selected source directory.
    for archive in sorted(source_root.rglob("*.zip")) if pending else []:
        require(archive.resolve().is_relative_to(source_root.resolve()), "Archive escapes source root")
        with ZipFile(archive) as z:
            require(len(z.namelist()) == len(set(z.namelist())), "Duplicate ZIP member name")
            for info in z.infolist():
                if not info.filename.lower().endswith((".pdf", ".docx")):
                    continue
                require(info.file_size <= 100_000_000, "Source ZIP member too large")
                blob = z.read(info)
                doc = pending.get(audit.sha256(blob))
                if doc is not None and doc["key"] not in blobs:
                    blobs[doc["key"]] = blob
                    result.append({"document_key": doc["key"], "sha256": doc["sha256"], "status": "bytes_verified",
                        "storage": "zip_member", "path": archive.relative_to(source_root).as_posix(),
                        "archive_sha256": audit.sha256(archive.read_bytes()), "member": info.filename})
    for doc in documents:
        if doc["key"] not in blobs:
            result.append({"document_key": doc["key"], "sha256": doc["sha256"], "status": "missing_local_source", "path": doc["relative_path"]})
    return sorted(result, key=lambda r: r["document_key"]), blobs


def verify_docx_lineage(data, blobs):
    """Replay existing corrections/relocations in memory; never create a DOCX."""
    paragraphs, original_images = {}, {}
    for doc in data["manifest"]["documents"]:
        if doc["role"] == "clean_input" and doc["key"] in blobs:
            paragraphs[doc["key"]], images = read_docx_with_images(blobs[doc["key"]])
            original_images.update(images)
    for change in data["reviewed"]["corrections"]:
        if change["document_key"] not in paragraphs:
            continue
        p = paragraphs[change["document_key"]][change["paragraph"] - 1]
        require(p["text"] == change["before"], "Original DOCX correction mismatch")
        p["text"] = change["after"]
    for move in data["reviewed"].get("image_relocations", []):
        if move["document_key"] not in paragraphs:
            continue
        ps = paragraphs[move["document_key"]]
        a, b = ps[move["from_paragraph"] - 1], ps[move["to_paragraph"] - 1]
        require(a["images"] == move["expected_images"] and not b["images"] and not a["text"].strip() and not b["text"].strip(), "Original image relocation mismatch")
        b["images"], a["images"] = a["images"], []
    docs = {d["key"]: d for d in data["manifest"]["documents"]}
    restorations = {(r["unit_key"], r["part"]): r for r in data["reviewed"].get("figure_restorations", [])}
    selected = {c["metadata"]["unit_key"] for c in data["dataset"]["rag_chunks"] if c["content_type"] == "question"}
    checked = []
    for unit in data["reviewed"]["units"]:
        if unit["key"] not in selected or unit["document_key"] not in paragraphs:
            continue
        for kind in ("question", "solution"):
            spec = unit[kind]
            ps = [paragraphs[unit["document_key"]][n - 1] for n in spec["paragraphs"]]
            require("\n".join(p["text"] for p in ps) == spec["expected_text"], "Original DOCX full text lineage mismatch")
            images = [{**i, "paragraph": p["paragraph"]} for p in ps for i in p["images"]]
            if (unit["key"], kind) in restorations:
                restoration = restorations[(unit["key"], kind)]
                require(images == restoration["replaces_images"], "Original replaced images differ")
                retained = restoration.get("retained_images", [])
                require(all(i in images for i in retained), "Retained image is not from the original part")
                images = [restored_figure_reference(restoration, docs), *retained]
            require(images == spec["images"], "Original DOCX image lineage mismatch")
        checked.append(unit["key"])
    return checked, original_images


def verify_pdf_image(reader, img, blob):
    """Bind source/page/XObject, then replay JPEG with the saved encoding parameters.

    page.images[].data is a library-generated serialization, not a stable source
    anchor. Read the embedded DCT stream directly. No perceptual threshold: decoded
    pixels must equal either the original JPEG or its parameter-matched replay.
    Unsupported PDF transforms fail closed as insufficient evidence.
    """
    from PIL import Image, JpegImagePlugin
    stream = reader.stream
    position = stream.tell()
    try:
        stream.seek(0)
        require(audit.sha256(stream.read()) == img["source_sha256"], "PDF source checksum mismatch for restored image")
    finally:
        stream.seek(position)
    require(1 <= img["pdf_page"] <= len(reader.pages), "Restored image PDF page out of range")
    page = reader.pages[img["pdf_page"] - 1]
    matches = []

    def visit(resources, prefix=(), ancestors=frozenset()):
        resources = resources.get_object() if hasattr(resources, "get_object") else resources
        xobjects = resources.get("/XObject", {})
        xobjects = xobjects.get_object() if hasattr(xobjects, "get_object") else xobjects
        for name, ref in xobjects.items():
            obj = ref.get_object()
            path = (*prefix, str(name))
            if obj.get("/Subtype") == "/Image" and str(name)[1:] == Path(img["pdf_image_name"]).stem:
                matches.append((path, obj))
            elif obj.get("/Subtype") == "/Form":
                require(id(obj) not in ancestors, "Cyclic PDF image resources")
                visit(obj.get("/Resources", {}), path, ancestors | {id(obj)})

    visit(page.get("/Resources", {}))
    require(len(matches) == 1, "Restored image PDF object missing or ambiguous")
    resource_path, obj = matches[0]
    filters = obj.get("/Filter")
    supported = (filters == "/DCTDecode" or filters == ["/DCTDecode"])
    supported = supported and obj.get("/BitsPerComponent") == 8 and obj.get("/ColorSpace") in ("/DeviceRGB", "/DeviceGray")
    supported = supported and not any(k in obj for k in ("/SMask", "/Mask", "/Decode", "/DecodeParms")) and not obj.get("/ImageMask")
    if not supported:
        raise UnsupportedImageEvidence("Unsupported PDF image filter/colorspace/mask/decode; explicit review required")
    require(img["pdf_image_name"].endswith(".jpg"), "Restored JPEG object name differs")
    raw = obj.get_data()
    with Image.open(io.BytesIO(raw)) as source, Image.open(io.BytesIO(blob)) as saved:
        source.load()
        saved.load()
        require(source.format == saved.format == "JPEG", "Restored image is not a valid JPEG")
        expected_mode = "RGB" if obj["/ColorSpace"] == "/DeviceRGB" else "L"
        require(source.mode == saved.mode == expected_mode, "Restored image mode differs from PDF")
        require(source.size == saved.size == (obj["/Width"], obj["/Height"]), "Restored image dimensions differ from PDF")
        source_pixels, saved_pixels = source.tobytes(), saved.tobytes()
        method = "embedded_jpeg_exact_pixels"
        if source_pixels != saved_pixels:
            # The saved JPEG declares its quantization and subsampling. Replaying
            # these avoids both pypdf's version-specific default quality and a
            # permissive pixel-error threshold. Metadata/entropy encoding may vary.
            output = io.BytesIO()
            source.save(output, format="JPEG", qtables=saved.quantization,
                        subsampling=JpegImagePlugin.get_sampling(saved))
            with Image.open(io.BytesIO(output.getvalue())) as replay:
                replay.load()
                require(replay.mode == saved.mode and replay.size == saved.size and replay.tobytes() == saved_pixels,
                        "Restored image pixels differ from original PDF JPEG replay")
            method = "jpeg_parameter_replay_exact_pixels"
        ref = getattr(obj, "indirect_reference", None)
        return {"method": method, "source_document_key": img["source_document_key"], "source_sha256": img["source_sha256"],
                "pdf_page": img["pdf_page"], "resource_path": list(resource_path),
                "object_reference": [ref.idnum, ref.generation] if ref is not None else None,
                "embedded_stream_sha256": audit.sha256(raw), "source_pixel_sha256": audit.sha256(source_pixels),
                "saved_pixel_sha256": audit.sha256(saved_pixels), "mode": saved.mode, "size": list(saved.size),
                "jpeg_subsampling": JpegImagePlugin.get_sampling(saved),
                "jpeg_quantization_sha256": audit.sha256(json.dumps(saved.quantization, sort_keys=True).encode())}


def verify_assets(root, data, original_images, readers):
    from PIL import Image
    unique, references = {}, 0
    for c in data["dataset"]["rag_chunks"]:
        for img in c["metadata"]["images"]:
            references += 1
            path = safe_local_path(root / "backend/rag/week3/output", img["path"])
            blob = path.read_bytes()
            require(audit.sha256(blob) == img["sha256"], f"Asset checksum mismatch: {img['path']}")
            with Image.open(io.BytesIO(blob)) as image:
                image.verify()
            with Image.open(io.BytesIO(blob)) as image:
                image.load()  # verify() alone need not decode all pixels.
            provenance = "unavailable"
            evidence = {"reason": "Required original source unavailable"}
            if img.get("origin") == "reference_pdf":
                anchors = [r for r in data["reviewed"]["figure_restorations"]
                           if (r["unit_key"], r["part"]) == (c["metadata"]["unit_key"], c["content_type"])]
                docs = {d["key"]: d for d in data["manifest"]["documents"]}
                require(len(anchors) == 1 and restored_figure_reference(anchors[0], docs) == img,
                        "Restored image metadata differs from reviewed source/page/object/hash anchor")
                if img["source_document_key"] in readers:
                    try:
                        evidence = verify_pdf_image(readers[img["source_document_key"]], img, blob)
                        provenance = "original_pdf_embedded_image_verified"
                    except UnsupportedImageEvidence as exc:
                        evidence = {"reason": str(exc)}
            elif img.get("origin") != "reference_pdf" and img["path"] in original_images:
                require(original_images[img["path"]] == blob, "Image differs from original DOCX")
                provenance = "original_docx_image_verified"
                evidence = {"method": "original_docx_exact_bytes"}
            candidate = {"path": img["path"], "sha256": img["sha256"], "provenance": provenance, "evidence": evidence}
            row = unique.setdefault(img["path"], candidate | {"chunk_ids": []})
            require(all(row[k] == value for k, value in candidate.items()), "Conflicting provenance for shared asset")
            row["chunk_ids"].append(c["id"])
    return {"references": references, "unique_assets": len(unique), "assets": sorted(unique.values(), key=lambda r: r["path"])}


def content_packets(data, plan):
    """Group reading by existing SGK support unit; explicitly NOT shared KU assignment."""
    chunks = data["dataset"]["rag_chunks"]
    by_unit = defaultdict(list)
    for c in chunks:
        by_unit[c["metadata"]["unit_key"]].append(c["id"])
    units = {u["key"]: u for u in data["reviewed"]["theory_units"]}
    links = defaultdict(list)
    for q in data["mvp"]["questions"]:
        for uk in q["support_theory_keys"]:
            links[uk].extend(by_unit[q["unit_key"]])
    return [{"packet_id": "CONTENT-" + uk, "support_unit_key": uk, "title": units[uk]["title"],
        "full_support_content": units[uk]["content"], "reference_checks": units[uk]["reference_checks"],
        "support_chunk_ids": sorted(by_unit[uk]), "related_question_solution_ids": sorted(set(ids)),
        "applies_to_chunk_ids": sorted(set(by_unit[uk] + ids)), "decision": "needs_review", "selected_ku_id": None,
        "shared_basis": "Same MVP SGK support pointer; shared reading only, no common KU assumption. Packets overlap."}
        for uk, ids in sorted(links.items())]


def validate_findings(findings, data, plan):
    chunks = {c["id"]: c for c in data["dataset"]["rag_chunks"]}
    kus = {k["id"]: k for k in data["catalog"]["knowledge_units"]}
    candidates = {r["chunk_id"]: r for r in plan["chunks"] if r["knowledge_units"]["candidates"]}
    require({r["chunk_id"] for r in findings["ku_content_reviews"]} == set(candidates), "Content review candidate coverage changed")
    for r in findings["ku_content_reviews"]:
        c, ku = chunks[r["chunk_id"]], kus[r["knowledge_unit_id"]]
        require(r["content_sha256"] == c["content_hash"], "Stale full-content review hash")
        require(r["full_content"] == c["content"] and r["unit_key"] == c["metadata"]["unit_key"], "Content review full text differs")
        require(r["grade_level"] == c["metadata"]["grade_level"] and r["lesson_code"] == c["metadata"]["lesson_code"], "Content review scope differs")
        require(r["ku_code"] == ku["code"] and r["learning_objective"] == ku["learning_objective"], "Stale KU objective")
        require(ku["grade_level"] == c["metadata"]["grade_level"] and ku["is_active"], "Content review KU grade/activity differs")
        require(r["knowledge_unit_id"] in {k["knowledge_unit_id"] for k in candidates[c["id"]]["knowledge_units"]["candidates"]}, "Content review is not an evidence candidate")
        require(r["proposed_role"] in {"primary", "supporting"} and r["decision"] == "needs_review", "Content review cannot approve mapping")
        require(r["reference_checks"] == c["metadata"]["reference_checks"], "Stale content review page locator")
    docs = {d["key"]: d for d in data["manifest"]["documents"]}
    for r in findings["source_observations"]:
        require(r["source_sha256"] == docs[r["document_key"]]["sha256"], "Stale visual source review hash")
        require(1 <= r["inspected_pdf_page"] <= docs[r["document_key"]]["page_count"], "Invalid visual page")
        require(r["decision"] == "needs_review", "Source observation cannot approve mapping")


def decision_groups(plan, findings):
    by_ku = defaultdict(list)
    for row in findings["ku_content_reviews"]:
        by_ku[row["knowledge_unit_id"]].append(row)
    ku_groups = [{"knowledge_unit_id": kid, "ku_code": rows[0]["ku_code"],
        "learning_objective": rows[0]["learning_objective"], "decision": "needs_review",
        "proposed_role": "primary", "selected_role": None,
        "applies_to_chunk_ids": sorted(r["chunk_id"] for r in rows),
        "content_sha256_by_chunk": {r["chunk_id"]: r["content_sha256"] for r in rows},
        "shared_basis": "Each listed full text was reviewed against this objective; no other lesson chunks included."}
        for kid, rows in sorted(by_ku.items())]
    editions = [{"source_document_id": s["source_document_id"], "document_key": s["document_key"],
        "grade_level": s["grade_level"], "series_code": s["series_code"], "decision": "needs_review",
        "edition_evidence": s["edition"], "applies_to_chunk_ids": sorted(r["chunk_id"] for r in plan["chunks"]
            if r["source_document_id"] == s["source_document_id"]),
        "scope": "Source-to-edition identity only; does not approve any chunk KU/content."}
        for s in plan["sources"] if s["edition"]["status"] != "confirmed"]
    return ku_groups, editions


def inspect(root, source_root, data, plan, findings):
    from pypdf import PdfReader
    validate_findings(findings, data, plan)
    checks = validate_content_metadata(data)
    locations, blobs = load_local_sources(source_root, data["manifest"]["documents"])
    readers = {}
    for doc in data["manifest"]["documents"]:
        if doc["role"] == "reference_pdf" and doc["key"] in blobs:
            reader = PdfReader(io.BytesIO(blobs[doc["key"]]))
            require(len(reader.pages) == doc["page_count"], f"PDF page count mismatch: {doc['key']}")
            readers[doc["key"]] = reader
    checked, images = verify_docx_lineage(data, blobs)
    assets = verify_assets(root, data, images, readers)
    conflicts = []
    for observation in findings["source_observations"]:
        ids = [r["chunk_id"] for r in plan["chunks"] if r["issues"] and any(
            ref["document_key"] == observation["document_key"] for ref in
            next(c for c in data["dataset"]["rag_chunks"] if c["id"] == r["chunk_id"])["metadata"]["reference_checks"])]
        conflicts.append(observation | {"applies_to_chunk_ids": sorted(ids), "local_bytes_verified": observation["document_key"] in blobs})
    require({cid for group in conflicts for cid in group["applies_to_chunk_ids"]} ==
            {r["chunk_id"] for r in plan["chunks"] if r["issues"]}, "Source review does not cover all conflict chunks")
    checks.update(source_files_verified=len(blobs), source_files_expected=len(locations), pdf_page_counts_verified=len(readers),
        source_storage_counts=dict(Counter(r.get("storage", "missing") for r in locations)),
        docx_question_solution_pairs_verified=len(checked), asset_references=assets["references"], unique_assets=assets["unique_assets"],
        asset_provenance_counts=dict(Counter(r["provenance"] for r in assets["assets"])))
    checks["technical_checks_complete"] = (len(blobs) == len(locations) and len(checked) == checks["question_solution_pairs"]
                                            and all(a["provenance"] != "unavailable" for a in assets["assets"]))
    expected_units = {c["metadata"]["unit_key"] for c in data["dataset"]["rag_chunks"] if c["content_type"] == "question"}
    missing = {"sources": [r for r in locations if r["status"] != "bytes_verified"],
               "docx_unit_keys": sorted(expected_units - set(checked)),
               "assets": [r for r in assets["assets"] if r["provenance"] == "unavailable"]}
    inputs = dict(data["input_sha256"])
    for relative in (FINDINGS, FOLDER + "mapping_plan.json", FOLDER + "manual_review.json", FOLDER + "catalog_proposals.json"):
        inputs[relative] = audit.sha256((root / relative).read_bytes())
    ku_groups, edition_groups = decision_groups(plan, findings)
    return {"stage": "week5_stage2_recheck", "verification_contract": VERIFICATION_CONTRACT,
        "integrity_status": "passed" if checks["technical_checks_complete"] else "incomplete",
        "status": "needs_review", "ready_for_import": False, "runtime": runtime_versions(), "missing_evidence": missing,
        "database_accessed": False, "source_root": str(source_root.resolve()), "input_sha256": inputs,
        "checks": checks, "local_sources": locations, "assets": assets["assets"], "source_decision_groups": conflicts,
        "ku_content_reviews": findings["ku_content_reviews"], "content_review_packets": content_packets(data, plan),
        "ku_decision_groups": ku_groups, "edition_decision_groups": edition_groups,
        "limitations": ["Full text lineage checks compare reviewed corrections, not independent semantic review of all 653 chunks.",
            "Human-visible inspection covered the seven conflict PDF page 2s and SGK CD3 PDF pages 7, 18, 19.",
            "PDF image verification supports 8-bit DeviceRGB/DeviceGray DCT JPEGs without masks/decode transforms; other profiles remain incomplete.",
            "Exact pixel replay uses the installed Pillow/JPEG codec. It removes pypdf serialization defaults, not every possible codec difference; no fuzzy threshold is used.",
            "The embedded PDF stream and saved asset hashes are separate identities. A different serialization still must match its reviewed asset hash.",
            "A correct local checksum does not certify an official publisher edition or approve source reliability.",
            "All decisions and mapping flags remain needs_review; no import or KU assignment is performed."]}


def markdown(report):
    if report["integrity_status"] == "failed":
        return "# Kiểm tra lại Chặng 2 thất bại\n\nKhông dùng kết quả cũ. " + report["error"] + "\n"
    s = report["checks"]
    if report["integrity_status"] == "incomplete":
        lines = ["# Chưa đủ bằng chứng xác minh Chặng 2", "",
                 "integrity_status=incomplete; exit 2; technical_checks_complete=false. Không dùng lần chạy passed cũ.",
                 "Mapping vẫn needs_review, ready_for_import=false.", "",
                 f"Checksum nguồn: {s['source_files_verified']}/{s['source_files_expected']}; DOCX: {s['docx_question_solution_pairs_verified']}/{s['question_solution_pairs']}; metadata toàn văn: {s['full_content_chunks']} chunk.",
                 "", "Nguồn còn thiếu:", ""]
        lines += [f"- {r['document_key']}: {r['path']}" for r in report["missing_evidence"]["sources"]]
        lines += ["", f"Còn {len(report['missing_evidence']['docx_unit_keys'])} unit chưa đối chiếu DOCX và {len(report['missing_evidence']['assets'])} ảnh chưa đủ provenance. JSON ghi đủ unit, đường dẫn ảnh, chunk ID và lý do.", ""]
        return "\n".join(lines)
    lines = ["# Rà soát kỹ thuật và hồ sơ duyệt Chặng 2", "",
        "Kiểm tra nguồn local, đầy đủ content và ảnh; không truy cập DB, không thay cờ kiểm duyệt. " +
        ("Phần kỹ thuật chuẩn bị hồ sơ đã hoàn tất; phê duyệt mapping chưa hoàn tất." if s["technical_checks_complete"] else "Còn thiếu nguồn/bằng chứng local; chưa hoàn tất kiểm tra kỹ thuật."), "",
        f"Đã xác minh {s['source_files_verified']}/{s['source_files_expected']} checksum nguồn; {s['pdf_page_counts_verified']} số trang PDF; {s['docx_question_solution_pairs_verified']} cặp câu hỏi/đáp án đối chiếu DOCX và corrections trong bộ nhớ.",
        f"Đối chiếu toàn văn {s['full_content_chunks']} chunk với reviewed selection. Có {s['context_questions']} câu phụ thuộc ngữ cảnh. {s['asset_references']} lượt dùng / {s['unique_assets']} ảnh duy nhất: hash, giải mã và nguồn ảnh đều đã kiểm tra.",
        "", "## 78 cảnh báo nguồn: 39 cặp, 7 nhóm PDF Cánh Diều lớp 3", "",
        "Cả 7 trang PDF số 2 đã được xem trực tiếp: đây là bản in website loigiaihay.com. Tiêu đề/breadcrumb và URL ghi Cánh Diều, nhưng lời dẫn dưới mã câu ghi Chân trời sáng tạo. Đây là bằng chứng mâu thuẫn nhãn của trang web; có cơ sở nghi lỗi mẫu lời dẫn, chưa đủ kết luận bản VBT xuất bản chính thức đã được xác thực hoặc chọn sai bộ sách thật.",
        "", "| PDF | Chunk áp dụng | Phương án cần duyệt |", "|---|---:|---|"]
    lines += [f"| {r['document_key']} | {len(r['applies_to_chunk_ids'])} | Giữ cảnh báo; người phụ trách chọn đối chiếu VBT chính thức hoặc chấp nhận nguồn lời giải web có giới hạn |" for r in report["source_decision_groups"]]
    lines += ["", "Danh sách UUID cụ thể nằm trong evidence_recheck.json/source_decision_groups. Mỗi quyết định chỉ áp dụng danh sách đó; SGK CD3 không phải nguồn gây nhãn mâu thuẫn dù được dùng hỗ trợ.",
        "", "## 5 ứng viên KU sau khi đọc toàn văn", "", "| Chunk ID | KU | Vai trò đề xuất | Kết luận nội dung |", "|---|---|---|---|"]
    lines += [f"| {r['chunk_id']} | {r['ku_code']} | {r['proposed_role']} (chưa duyệt) | {r['assessment']} |" for r in report["ku_content_reviews"]]
    lines += ["", "Hai chunk thành phần/chức năng khớp G3_A_04; ba chunk thông tin/quyết định/hành động khớp G3_A_01. Đã kiểm tra mã, ID, lớp 3, bài A1-B1/A2-B1, nguồn SGK và trang PDF 7/18/19 (trang in 6/17/18). Đây là đề xuất nội dung có căn cứ, không phải quyết định approved. Không gán KU cho các câu VBT hay chunk còn lại của bài.",
        "Hai nhóm ku_decision_groups ghi đúng 5 UUID/hash áp dụng; 9 edition_decision_groups ghi UUID toàn bộ chunk thuộc từng nguồn còn chờ edition. Duyệt edition không đồng thời duyệt nội dung hoặc KU.",
        "", "## Giảm công việc duyệt KU còn thiếu", "",
        f"Có {len(report['content_review_packets'])} gói đọc theo từng trích đoạn SGK đã có trong MVP. Mỗi gói ghi toàn văn SGK, trang, chunk SGK và các UUID câu hỏi/đáp án được support_theory_keys trỏ tới. Bao phủ 653 chunk; gói có thể giao nhau. Đây không phải đề xuất tạo 153 KU và không tự coi các chunk trong gói cùng KU.",
        "", "## Catalog và điều kiện trước chặng sau", "",
        "95 đề xuất vẫn là thiếu trong seed: 2 bộ sách, 4 phạm vi edition, 21 chủ đề, 58 bài và 10 source. Chưa biết DB thật có thiếu các hàng này hay không. Không tạo UUID; edition_year nullable, không tự điền năm.",
        "Catalog proposals đã bổ sung các cột bắt buộc thực sự theo schema (không có DEFAULT) và FK phụ thuộc cho đủ 95 mục. Cần tên bộ sách; edition gắn book_series/grade/title; chủ đề gắn edition/code/title; bài gắn chủ đề/code/title; source gắn edition/type/title/file_name. Các UUID catalog và mục tiêu KU mới cần căn cứ riêng.",
        "Nguồn/edition/bài xác nhận định danh vẫn 653/33/6 chunk; edition CD3 ID và 2 lesson ID trong mapping_plan. KU được duyệt vẫn 0, đủ chuỗi vẫn 0. Cần người phụ trách duyệt 9 source–edition, 95 đề xuất catalog và KU theo nội dung/ID/role/hash; ghi người duyệt/căn cứ riêng. Sau đó kiểm tra snapshot PostgreSQL thử nghiệm được phép và chuẩn bị import ở chặng sau khi có đồng ý.",
        "", "## Phạm vi kiểm tra và bản sửa", "",
        "- Sửa phân loại nhiều edition ứng viên thành conflict; không chọn bản ghi đầu tiên.",
        "- Bổ sung cổng toàn văn với reviewed selection, page bounds, context cùng nguồn/justification, metadata ảnh, source locator và vai trò KU pilot hợp lệ.",
        "- Hồ sơ duyệt ghi đầy đủ content, ảnh, cảnh báo; giữ excerpt để tiện xem nhanh.",
        "- Kiểm tra trực tiếp nguồn file/ZIP, DOCX corrections/ảnh trong bộ nhớ. Ảnh PDF gắn đúng SHA nguồn/trang/XObject, đọc JPEG stream gốc; so pixel tuyệt đối với bản gốc hoặc replay theo bảng lượng tử/subsampling của ảnh đã lưu. Không so byte tái mã hóa page.images và không dùng ngưỡng sai số; không sửa dữ liệu Tuần 3.",
        "- Các bằng chứng và checksum chi tiết ở evidence_recheck.json; nhận định đọc nội dung ở content_review_findings.json. Không thay needs_review/ready_for_import.", ""]
    lines += ["## Điều kiện nghiệm thu kỹ thuật", "",
        "Exit 0 / passed chỉ khi mọi kiểm tra bắt buộc hoàn tất; exit 2 / incomplete khi thiếu nguồn/provenance; exit 1 / failed khi checksum, cấu trúc hoặc nội dung sai. Cả ba không phê duyệt mapping.",
        "Runtime của lần chạy: " + json.dumps(report["runtime"], ensure_ascii=False) + ".",
        "PDF verifier hiện hỗ trợ DCT JPEG 8-bit DeviceRGB/DeviceGray không mask/Decode. Profile khác được đánh dấu incomplete. Replay còn phụ thuộc Pillow/JPEG codec; khác codec gây sai pixel phải được điều tra, không nới ngưỡng để PASS. Kiểm thử mô phỏng cách mã hóa khác không thay cho chạy thực tế trên mọi phiên bản pypdf.", ""]
    return "\n".join(lines)


def write_reports(root, report):
    folder = root / FOLDER
    require(folder.resolve().is_relative_to(root.resolve()), "Report path escapes project")
    for name, text in ((OUTPUTS[0], json.dumps(report, ensure_ascii=False, indent=2) + "\n"), (OUTPUTS[1], markdown(report))):
        target = folder / name
        require(not target.is_symlink(), "Refuse symlink report target")
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=folder, delete=False) as handle:
            tmp = Path(handle.name)
            handle.write(text)
        try:
            tmp.replace(target)
        finally:
            tmp.unlink(missing_ok=True)


def main(argv=None):
    import prepare_rag_mapping as mapping
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=audit.ROOT)
    parser.add_argument("--source-root", type=Path, default=DEFAULT_SOURCE_ROOT)
    parser.add_argument("--write-reports", action="store_true")
    args = parser.parse_args(argv)
    plan = None
    try:
        data = mapping.load_inputs(args.root)
        plan = mapping.prepare(data)
        # Validate every generated artifact semantically, not merely its hash.
        for name, text in mapping.output_payloads(plan).items():
            require((args.root / FOLDER / name).read_bytes() == text.encode("utf-8"), f"Stale stage 2 output: {name}")
        manifest = json.loads((args.root / FOLDER / "handoff_manifest.json").read_bytes())
        require(manifest["integrity_status"] == "passed", "Invalid handoff status")
        expected_files = set(mapping.HANDOFF_FILES) | {FOLDER + n for n in OUTPUTS if (args.root / FOLDER / n).is_file()}
        require(set(manifest["files"]) == expected_files and manifest["artifact_count_excluding_this_manifest"] == len(expected_files),
                "Handoff file coverage mismatch")
        for path, expected in manifest["files"].items():
            blob = safe_local_path(args.root, path).read_bytes()
            require(audit.sha256(blob) == expected["sha256"] and len(blob) == expected["bytes"], f"Handoff checksum mismatch: {path}")
        findings = json.loads((args.root / FINDINGS).read_bytes())
        report = inspect(args.root, args.source_root, data, plan, findings)
        require(all(audit.sha256((args.root / p).read_bytes()) == h for p, h in report["input_sha256"].items()), "Inputs changed during local inspection")
    except (ValueError, KeyError, TypeError, IndexError, OSError, ImportError, BadZipFile) as exc:
        report = {"stage": "week5_stage2_recheck", "verification_contract": VERIFICATION_CONTRACT,
                  "integrity_status": "failed", "status": "needs_review", "database_accessed": False,
                  "checks": {"technical_checks_complete": False}, "ready_for_import": False, "error": str(exc)}
    if args.write_reports:
        write_reports(args.root, report)
        # Refresh the shared handoff including these two supplemental reports.
        mapping.write_reports(args.root, plan if plan is not None else report | {"stage": "week5_stage2"})
    print(json.dumps({k: report.get(k) for k in ("integrity_status", "status", "ready_for_import", "checks", "missing_evidence", "error")}, ensure_ascii=False, indent=2))
    return {"passed": 0, "failed": 1, "incomplete": 2}[report["integrity_status"]]


if __name__ == "__main__":
    raise SystemExit(main())
