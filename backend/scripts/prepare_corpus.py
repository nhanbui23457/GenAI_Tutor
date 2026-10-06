"""Prepare selected NotebookLM DOCX paragraphs locally; PDFs are references only."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import unicodedata
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile

PILOT_DIR = Path(__file__).resolve().parents[1] / "rag/pilot"
WORD_NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--manifest", type=Path, default=PILOT_DIR / "source_manifest.json")
    parser.add_argument("--selection", type=Path, default=PILOT_DIR / "selection.json")
    parser.add_argument("--output", type=Path, default=PILOT_DIR)
    args = parser.parse_args()
    try:
        prepared = prepare(args.archive, args.manifest, args.selection)
    except (OSError, ValueError, KeyError, TypeError, BadZipFile, ET.ParseError) as exc:
        parser.exit(1, f"Corpus preparation failed: {exc}\n")
    args.output.mkdir(parents=True, exist_ok=True)
    write_json(args.output / "NotebookLM_Cleaned.json", prepared)
    print(f"Verified {len(prepared['source_checksums'])} files; prepared {len(prepared['entries'])} NotebookLM units.")


if __name__ == "__main__":
    main()
