"""Prepare local, source-checked text and DOCX images; never access the DB/network."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import unicodedata
import xml.etree.ElementTree as ET
from xml.dom import minidom
from zipfile import BadZipFile, ZipFile

from corpus_inventory import question_inventory

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SHARED_SOURCE_ROOT = REPOSITORY_ROOT / "Các tệp quan trọng và sgk, vbt phải đọc của cả nhóm"
DEFAULT_SOURCE_ROOT = SHARED_SOURCE_ROOT if SHARED_SOURCE_ROOT.is_dir() else REPOSITORY_ROOT
PILOT_DIR = REPOSITORY_ROOT / "backend/rag/pilot"
WORD_NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
W_NS = WORD_NS["w"]
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
V_NS = "urn:schemas-microsoft-com:vml"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def clean_text(value: str) -> str:
    """Normalize Unicode/spacing without rewriting facts or removing book labels."""
    require(isinstance(value, str), "Content must be a string")
    value = unicodedata.normalize("NFC", value).replace("\r\n", "\n").replace("\r", "\n")
    require(not any(unicodedata.category(c) == "Cc" and c not in "\n\t" for c in value),
            "Unsupported control character in content")
    lines = [re.sub(r"[^\S\n]+", " ", line).strip() for line in value.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def read_json(file: Path) -> dict:
    return json.loads(file.read_text(encoding="utf-8"))


def write_json(file: Path, value: dict) -> None:
    file.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_docx_paragraphs(data: bytes) -> list[str]:
    with ZipFile(io.BytesIO(data)) as docx:
        info = docx.getinfo("word/document.xml")
        require(info.file_size < 10_000_000, "DOCX XML exceeds pilot limit")
        root = ET.fromstring(docx.read(info))
    # Include empty paragraphs and paragraphs inside tables for stable locators.
    return ["".join(t.text or "" for t in p.findall(".//w:t", WORD_NS))
            for p in root.findall(".//w:p", WORD_NS)]


def prepare(archive: Path, manifest_path: Path, selection_path: Path) -> dict:
    manifest, selection = read_json(manifest_path), read_json(selection_path)
    require(manifest["schema_version"] == selection["schema_version"] == 1, "Unsupported schema version")
    require(manifest["pilot_id"] == selection["pilot_id"], "Pilot identity mismatch")
    documents = manifest["documents"]
    require(len({d["key"] for d in documents}) == len(documents), "Duplicate document key")
    notebooklm = [d for d in documents if d["role"] == "clean_input"]
    require(len(notebooklm) == 1, "Expected exactly one NotebookLM input")
    checksums, input_bytes = {}, None
    # Validate all five source files before writing outputs. No ZIP paths are extracted.
    with ZipFile(archive) as source:
        for document in documents:
            member = document["archive_member"]
            matches = [i for i in source.infolist() if i.filename == member]
            require(len(matches) == 1, f"Expected one archive member: {member}")
            info = matches[0]
            require(info.file_size == document["byte_size"] and info.file_size <= 100_000_000,
                    f"Unexpected size: {member}")
            data = source.read(info)
            require(digest(data) == document["sha256"], f"Checksum mismatch: {member}")
            checksums[document["key"]] = digest(data)
            if document["role"] == "clean_input":
                input_bytes = data
            else:
                require(document["role"] == "reference_pdf" and data.startswith(b"%PDF-"),
                        f"Expected reference PDF: {member}")
    require(input_bytes is not None, "NotebookLM input missing")
    paragraphs = read_docx_paragraphs(input_bytes)
    entries = []
    require(len({u["key"] for u in selection["units"]}) == len(selection["units"]), "Duplicate unit key")
    for unit in selection["units"]:
        refs = unit["paragraphs"]
        require(bool(refs) and all(type(p) is int and 1 <= p <= len(paragraphs) for p in refs),
                f"{unit['key']}: invalid DOCX paragraph locator")
        text = "\n".join(paragraphs[p - 1] for p in refs)
        require(text == unit["expected_text"], f"{unit['key']}: source paragraph differs from reviewed selection")
        entries.append({**unit, "content": clean_text(text)})
    return {"schema_version": 1, "pilot_id": manifest["pilot_id"],
            "input_kind": "notebooklm_output", "manifest_sha256": digest(manifest_path.read_bytes()),
            "selection_sha256": digest(selection_path.read_bytes()), "source_checksums": checksums,
            "paragraph_numbering": "word/document.xml w:p, 1-based, includes empty/table paragraphs",
            "entries": entries}


def safe_local_path(root: Path, relative: str) -> Path:
    """Resolve manifest paths under the caller's explicit source directory."""
    require(isinstance(relative, str) and bool(relative), "Missing relative source path")
    rel = PurePosixPath(relative)
    require(not rel.is_absolute() and ".." not in rel.parts and ":" not in relative
            and "\\" not in relative, f"Unsafe path: {relative}")
    candidate = (root / relative).resolve()
    require(candidate.is_relative_to(root.resolve()), f"Path escapes root: {relative}")
    return candidate


def read_docx_with_images(data: bytes) -> tuple[list[dict], dict[str, bytes]]:
    """Read both DrawingML and legacy VML images, preserving original bytes."""
    with ZipFile(io.BytesIO(data)) as docx:
        require(len(docx.namelist()) == len(set(docx.namelist())), "Duplicate DOCX ZIP members")
        require(docx.getinfo("word/document.xml").file_size < 10_000_000, "DOCX XML too large")
        root = ET.fromstring(docx.read("word/document.xml"))
        rels = ET.fromstring(docx.read("word/_rels/document.xml.rels"))
        relationships = {r.attrib["Id"]: r.attrib for r in rels}
        paragraphs, assets = [], {}
        for number, p in enumerate(root.findall(".//w:p", WORD_NS), 1):
            refs = []
            images = list(p.iter(f"{{{V_NS}}}imagedata")) + list(p.iter(f"{{{A_NS}}}blip"))
            for img in images:
                rid = img.get(f"{{{R_NS}}}id") or img.get(f"{{{R_NS}}}embed")
                require(rid in relationships, f"Paragraph {number}: missing image relationship")
                rel = relationships[rid]
                require(rel.get("TargetMode") != "External", "External image is not a local corpus asset")
                target = posixpath.normpath(posixpath.join("word", rel["Target"]))
                require(target.startswith("word/media/") and "\\" not in target,
                        f"Unsafe image relationship: {target}")
                info = docx.getinfo(target)
                require(info.file_size <= 32_000_000, "Image exceeds 32 MB limit")
                blob = docx.read(info)
                extension = PurePosixPath(target).suffix.lower()
                require(extension in {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".emf", ".wmf", ".svg"},
                        f"Unsupported image extension: {extension}")
                asset_path = f"assets/{digest(blob)}{extension}"
                assets[asset_path] = blob
                refs.append({"path": asset_path, "sha256": digest(blob),
                             "docx_member": target, "relationship_id": rid})
            paragraphs.append({"paragraph": number,
                               "text": "".join(t.text or "" for t in p.findall(".//w:t", WORD_NS)),
                               "images": refs})
    return paragraphs, assets


def check_references(checks: list, documents: dict) -> None:
    require(bool(checks), "A reviewed item needs source/page evidence")
    for check in checks:
        ref = documents.get(check["document_key"])
        require(ref is not None and ref["role"] == "reference_pdf", "Unknown reference PDF")
        require(check["status"] in {"source_page_checked", "partial", "conflict"}, "Invalid check status")
        pages = check["pdf_pages"]
        require(bool(pages) and all(type(p) is int and 1 <= p <= ref["page_count"] for p in pages),
                "Reference PDF page out of range")
        require(all(type(p) is int and p > 0 for p in check.get("printed_pages", [])), "Invalid printed page")


def check_context_links(units: list[dict]) -> None:
    """Keep context in the same book; reviewed projects may span lessons in a topic."""
    by_key = {u['key']: u for u in units}
    require(len(by_key) == len(units), 'Duplicate review unit')
    for unit in units:
        keys = unit.get('context_unit_keys', [])
        require(isinstance(keys, list) and all(isinstance(k, str) for k in keys)
                and len(keys) == len(set(keys)), 'Invalid question context list')
        for key in keys:
            require(key in by_key and key != unit['key'], 'Unknown or self-referencing question context')
            target = by_key[key]
            require(target['document_key'] == unit['document_key'],
                    'Question context must be in the same source')
            if target['lesson_code'] != unit['lesson_code']:
                justification = unit.get('context_cross_lesson_justification', '')
                require(isinstance(justification, str) and bool(justification.strip())
                        and target['topic_code'] == unit['topic_code']
                        and target['review_status'] == unit['review_status'] == 'source_checked',
                        'Cross-lesson context requires reviewed same-topic source justification')
    visiting, complete = set(), set()

    def visit(key):
        require(key not in visiting, 'Cyclic question context')
        if key in complete:
            return
        visiting.add(key)
        for other in by_key[key].get('context_unit_keys', []):
            visit(other)
        visiting.remove(key)
        complete.add(key)

    for key in by_key:
        visit(key)


def strip_part_label(text: str, kind: str) -> str:
    label = r"(?:•\s*)?Câu hỏi:\s*" if kind == "question" else r"(?:•\s*)?Lời giải chi tiết:\s*"
    return re.sub(r"^" + label, "", clean_text(text), count=1)


def restored_figure_reference(restoration: dict, documents: dict) -> dict:
    """Describe a reviewed PDF image without pretending it came from the DOCX."""
    checks = restoration["reference_checks"]
    check_references(checks, documents)
    require(all(c["status"] == "source_page_checked" for c in checks), "Unreviewed restored figure")
    key = restoration["source_document_key"]
    require(key in documents and documents[key]["role"] == "reference_pdf", "Figure requires a PDF source")
    require(restoration["source_sha256"] == documents[key]["sha256"], "Figure PDF checksum differs")
    require(type(restoration["pdf_page"]) is int and any(
        c["document_key"] == key and restoration["pdf_page"] in c["pdf_pages"] for c in checks),
        "Figure page lacks reviewed evidence")
    require(restoration["extraction_method"] == "pdf_embedded_image"
            and bool(restoration["pdf_image_name"]) and bool(restoration["reason"]), "Invalid figure provenance")
    checksum = restoration["sha256"]
    require(isinstance(checksum, str) and re.fullmatch(r"[0-9a-f]{64}", checksum), "Invalid figure checksum")
    extension = PurePosixPath(restoration["relative_path"]).suffix.lower()
    require(extension in {".jpg", ".jpeg", ".png"}, "Unsupported restored figure format")
    return {"path": f"assets/{checksum}{extension}", "sha256": checksum,
            "origin": "reference_pdf", "source_document_key": key,
            "source_sha256": restoration["source_sha256"], "pdf_page": restoration["pdf_page"],
            "pdf_image_name": restoration["pdf_image_name"],
            "extraction_method": restoration["extraction_method"],
            "reference_checks": checks, "caption": restoration["caption"]}


def make_corrected_docx(data: bytes, corrections: list[dict], image_relocations: list[dict]) -> bytes:
    """Change reviewed text only; keep media, relationships and all other parts byte-identical."""
    with ZipFile(io.BytesIO(data)) as source:
        dom = minidom.parseString(source.read("word/document.xml"))
        ps = dom.getElementsByTagNameNS(W_NS, "p")
        for correction in corrections:
            paragraph = ps[correction["paragraph"] - 1]
            texts = paragraph.getElementsByTagNameNS(W_NS, "t")
            old = "".join(n.data for t in texts for n in t.childNodes if n.nodeType == n.TEXT_NODE)
            require(old == correction["before"], "DOCX correction no longer matches source")
            if not texts:
                require(not paragraph.getElementsByTagNameNS(V_NS, "imagedata")
                        and not paragraph.getElementsByTagNameNS(A_NS, "blip"),
                        "Do not replace an image-only paragraph with a heading")
                run = dom.createElementNS(W_NS, "w:r")
                first = dom.createElementNS(W_NS, "w:t")
                run.appendChild(first)
                paragraph.appendChild(run)
                texts = [first]
            for t in texts:
                for child in list(t.childNodes):
                    t.removeChild(child)
            texts[0].setAttribute("xml:space", "preserve")
            texts[0].appendChild(dom.createTextNode(correction["after"]))
        for move in image_relocations:
            origin, destination = ps[move["from_paragraph"] - 1], ps[move["to_paragraph"] - 1]
            for child in list(origin.childNodes):
                if child.nodeType == child.ELEMENT_NODE and child.namespaceURI == W_NS and child.localName == "pPr":
                    continue
                destination.appendChild(child)
        result = io.BytesIO()
        with ZipFile(result, "w") as target:
            for info in source.infolist():
                target.writestr(info, dom.toxml(encoding="utf-8") if info.filename == "word/document.xml"
                                else source.read(info.filename))
    return result.getvalue()


def prepare_reviewed(source_root: Path, manifest_path: Path, selection_path: Path,
                     output: Path, write_docx: bool = False) -> dict:
    """Schema 2 is a local review corpus, separate from the original NotebookLM pilot."""
    manifest, selection = read_json(manifest_path), read_json(selection_path)
    require(manifest["schema_version"] == selection["schema_version"] == 2, "Unsupported review schema")
    require(manifest["corpus_id"] == selection["corpus_id"], "Corpus identity mismatch")
    check_context_links(selection['units'])
    documents = {d["key"]: d for d in manifest["documents"]}
    require(len(documents) == len(manifest["documents"]), "Duplicate document key")
    loaded, paragraphs, assets = {}, {}, {}
    # Verify every source before creating any artifacts.
    for key, doc in documents.items():
        require(doc["grade_level"] in {3, 4, 5} and doc["series_code"] in {"CD", "CTST", "KNTT"},
                "Unknown grade/series")
        require(doc["grade_level"] == 3 or doc["series_code"] == "CD", "Grades 4/5 are CD only")
        file = safe_local_path(source_root, doc["relative_path"])
        require(file.stat().st_size <= 100_000_000, "Source exceeds 100 MB limit")
        data = file.read_bytes()
        require(digest(data) == doc["sha256"], f"Checksum mismatch: {doc['relative_path']}")
        loaded[key] = data
        if doc["role"] == "clean_input":
            require(doc["input_kind"] == "ocr_cleaned_docx", "Expected OCR-cleaned DOCX")
            paragraphs[key], images = read_docx_with_images(data)
            assets.update(images)
        else:
            require(doc["role"] == "reference_pdf" and data.startswith(b"%PDF-"), "Expected reference PDF")
            require(type(doc["page_count"]) is int and doc["page_count"] > 0, "Invalid PDF page count")
    touched = set()
    for change in selection["corrections"]:
        key, number = change["document_key"], change["paragraph"]
        require(key in paragraphs and type(number) is int and 1 <= number <= len(paragraphs[key]),
                "Invalid correction locator")
        require((key, number) not in touched, "Duplicate correction for a paragraph")
        touched.add((key, number))
        p = paragraphs[key][number - 1]
        require(p["text"] == change["before"], f"Correction source differs: {key}, paragraph {number}")
        require(bool(change["reason"]) and isinstance(change["after"], str), "Invalid correction")
        check_references(change["reference_checks"], documents)
        p["original_text"] = p["text"]
        p["text"] = change["after"]
    moved = set()
    for move in selection.get("image_relocations", []):
        key, start, end = move["document_key"], move["from_paragraph"], move["to_paragraph"]
        require(key in paragraphs and type(start) is int and type(end) is int
                and 1 <= start <= len(paragraphs[key]) and 1 <= end <= len(paragraphs[key]) and start != end,
                "Invalid image relocation")
        require(not moved.intersection({(key, start), (key, end)}), "Overlapping image relocations")
        moved.update({(key, start), (key, end)})
        origin, destination = paragraphs[key][start - 1], paragraphs[key][end - 1]
        require(not origin["text"].strip() and not destination["text"].strip(),
                "Image relocation requires two text-empty paragraphs")
        require(bool(origin["images"]) and origin["images"] == move["expected_images"]
                and not destination["images"], "Image relocation no longer matches source")
        require(bool(move["reason"]), "Image relocation needs a reason")
        check_references(move["reference_checks"], documents)
        destination["images"], origin["images"] = origin["images"], []
    restorations = {}
    units_by_key = {u["key"]: u for u in selection["units"]}
    for restoration in selection.get("figure_restorations", []):
        target = (restoration["unit_key"], restoration["part"])
        require(target[0] in units_by_key and target[1] in {"question", "solution"}, "Unknown figure target")
        require(target not in restorations, "Duplicate figure restoration target")
        unit = units_by_key[target[0]]
        ref = restored_figure_reference(restoration, documents)
        source, reference = documents[unit["document_key"]], documents[ref["source_document_key"]]
        require(all(source[k] == reference[k] for k in ("grade_level", "series_code")),
                "Cross-grade/series restored figure")
        require(all(c in unit["reference_checks"] for c in restoration["reference_checks"]),
                "Figure evidence differs from unit evidence")
        file = safe_local_path(selection_path.parent, restoration["relative_path"])
        require(file.stat().st_size <= 32_000_000, "Restored figure exceeds 32 MB limit")
        blob = file.read_bytes()
        require(digest(blob) == restoration["sha256"], "Restored figure checksum mismatch")
        require(blob.startswith(b"\x89PNG\r\n\x1a\n") if file.suffix.lower() == ".png"
                else blob.startswith(b"\xff\xd8\xff"), "Restored figure format mismatch")
        assets[ref["path"]] = blob
        restorations[target] = (restoration, ref)
    entries, keys = [], set()
    for unit in selection["units"]:
        require(unit["key"] not in keys, "Duplicate review unit")
        keys.add(unit["key"])
        key = unit["document_key"]
        require(key in paragraphs, "Review unit must refer to a DOCX input")
        require(unit["review_status"] in {"source_checked", "needs_review"}, "Invalid review status")
        check_references(unit["reference_checks"], documents)
        used, parts = set(), {}
        for kind in ("question", "solution"):
            spec = unit[kind]
            refs = spec["paragraphs"]
            require(bool(refs) and len(set(refs)) == len(refs)
                    and all(type(p) is int and 1 <= p <= len(paragraphs[key]) for p in refs), "Invalid part locator")
            require(not used.intersection(refs), "Question and solution overlap")
            used.update(refs)
            selected = [paragraphs[key][p - 1] for p in refs]
            raw = "\n".join(p["text"] for p in selected)
            require(raw == spec["expected_text"], f"Reviewed text differs: {unit['key']}/{kind}")
            images = [{**img, "paragraph": p["paragraph"]} for p in selected for img in p["images"]]
            if (unit["key"], kind) in restorations:
                restoration, ref = restorations[(unit["key"], kind)]
                require(images == restoration["replaces_images"], "Restored figure no longer matches DOCX images")
                retained = restoration.get("retained_images", [])
                require(all(img in images for img in retained)
                        and len({img["path"] for img in retained}) == len(retained),
                        "Retained figure must be a unique image from the selected DOCX part")
                images = [ref, *retained]
            require(images == spec["images"], "Reviewed images differ from selected source images")
            content = strip_part_label(raw, kind)
            require(bool(content) or bool(images), "Empty question/solution")
            parts[kind] = {"content": content, "paragraphs": refs, "images": images}
        entries.append({**{k: v for k, v in unit.items() if k not in {"question", "solution"}}, **parts})
    for unit in selection["theory_units"]:
        require(unit["key"] not in keys, "Duplicate theory unit")
        keys.add(unit["key"])
        require(documents[unit["document_key"]]["role"] == "reference_pdf", "Theory requires a PDF source")
        require(unit["extraction_method"] == "manual_transcription", "Declare how SGK text was prepared")
        require(unit["content_type"] in {"theory", "summary", "example"} and bool(clean_text(unit["content"])),
                "Invalid theory content")
        check_references(unit["reference_checks"], documents)
    result = {"schema_version": 2, "corpus_id": manifest["corpus_id"], "purpose": "local_review_only",
              "input_kind": "reviewed_ocr_docx_and_sgk_transcription",
              "manifest_sha256": digest(manifest_path.read_bytes()),
              "selection_sha256": digest(selection_path.read_bytes()),
              "source_checksums": {k: d["sha256"] for k, d in documents.items()},
              "paragraph_numbering": "original word/document.xml w:p, 1-based, including empty paragraphs",
              "documents": paragraphs, "entries": entries, "theory_units": selection["theory_units"],
              "corrections": selection["corrections"],
              "image_relocations": selection.get("image_relocations", []),
              "figure_restorations": selection.get("figure_restorations", []),
              "assets": [{"path": name, "sha256": digest(blob), "size_bytes": len(blob)}
                         for name, blob in sorted(assets.items())],
              "limitations": selection["limitations"], "ready_for_import": False, "ready_for_retrieval": False}
    result['question_inventory'] = question_inventory(paragraphs, manifest, selection['units'])
    output.mkdir(parents=True, exist_ok=True)
    for name, blob in assets.items():
        destination = safe_local_path(output, name)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(blob)
    if write_docx:
        drafts = output / "word_drafts"
        drafts.mkdir(exist_ok=True)
        for key, ps in paragraphs.items():
            changes = [c for c in selection["corrections"] if c["document_key"] == key]
            moves = [m for m in selection.get("image_relocations", []) if m["document_key"] == key]
            if not changes and not moves:
                continue
            target = drafts / (Path(documents[key]["relative_path"]).stem + "_review_draft.docx")
            require(target.resolve() != safe_local_path(source_root, documents[key]["relative_path"]),
                    "Cannot overwrite original Word")
            blob = make_corrected_docx(loaded[key], changes, moves)
            reread, _ = read_docx_with_images(blob)
            require([p["text"] for p in reread] == [p["text"] for p in ps], "Draft text differs from corrections")
            require([p["images"] for p in reread] == [p["images"] for p in ps], "Draft image relationships changed")
            target.write_bytes(blob)
        result["word_draft_status"] = "text_and_media_checked; layout_not_verified"
    result["word_figure_restorations_applied"] = False
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--source-root", type=Path, default=DEFAULT_SOURCE_ROOT,
                        help="Directory containing VBT/ and sgk/ (default: shared source folder, or repository root for older checkouts)")
    parser.add_argument("--write-docx", action="store_true", help="Write separate corrected drafts, requiring render QA")
    parser.add_argument("--manifest", type=Path, default=PILOT_DIR / "source_manifest.json")
    parser.add_argument("--selection", type=Path, default=PILOT_DIR / "selection.json")
    parser.add_argument("--output", type=Path, default=PILOT_DIR)
    args = parser.parse_args()
    try:
        if read_json(args.manifest)["schema_version"] == 2:
            require(args.output.resolve() != PILOT_DIR.resolve(), "Choose a separate --output for schema 2")
            prepared = prepare_reviewed(args.source_root, args.manifest, args.selection, args.output, args.write_docx)
            output_name = "Corpus_Prepared.json"
        else:
            require(args.archive is not None, "--archive is required for the original pilot")
            require(not args.write_docx, "DOCX drafts are supported only in schema 2")
            prepared = prepare(args.archive, args.manifest, args.selection)
            output_name = "NotebookLM_Cleaned.json"
    except (OSError, ValueError, KeyError, TypeError, BadZipFile, ET.ParseError) as exc:
        parser.exit(1, f"Corpus preparation failed: {exc}\n")
    args.output.mkdir(parents=True, exist_ok=True)
    write_json(args.output / output_name, prepared)
    if prepared["schema_version"] == 2:
        write_json(args.output / "correction_log.json", {"corpus_id": prepared["corpus_id"],
                   "corrections": prepared["corrections"], "image_relocations": prepared["image_relocations"],
                   "figure_restorations": prepared["figure_restorations"],
                   "word_figure_restorations_applied": prepared["word_figure_restorations_applied"],
                   "word_draft_status": prepared.get("word_draft_status", "not_written")})
        write_json(args.output / "SGK_Cleaned.json", {"corpus_id": prepared["corpus_id"],
                   "scope": "selected theory excerpts, not complete books", "units": prepared["theory_units"]})
        write_json(args.output / "question_inventory.json", prepared['question_inventory'])
    print(f"Verified {len(prepared['source_checksums'])} files; prepared {len(prepared['entries'])} review units.")


if __name__ == "__main__":
    main()
