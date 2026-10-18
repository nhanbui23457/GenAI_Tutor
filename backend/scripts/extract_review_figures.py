"""Reproduce reviewed PDF figures (requires pypdf); never edit the source PDFs."""
from __future__ import annotations

import argparse
from pathlib import Path

from prepare_corpus import DEFAULT_SOURCE_ROOT, digest, read_json, require, restored_figure_reference, safe_local_path


def extract(source_root: Path, manifest_path: Path, selection_path: Path, verify_only: bool = False) -> int:
    from pypdf import PdfReader

    documents = {d["key"]: d for d in read_json(manifest_path)["documents"]}
    readers, pending = {}, []
    for figure in read_json(selection_path).get("figure_restorations", []):
        restored_figure_reference(figure, documents)
        key = figure["source_document_key"]
        if key not in readers:
            source = safe_local_path(source_root, documents[key]["relative_path"])
            require(digest(source.read_bytes()) == documents[key]["sha256"], "Figure source checksum mismatch")
            readers[key] = PdfReader(source)
        page = readers[key].pages[figure["pdf_page"] - 1]
        matches = [img for img in page.images if img.name == figure["pdf_image_name"]]
        require(len(matches) == 1, "Expected one embedded PDF image")
        blob = matches[0].data
        require(digest(blob) == figure["sha256"], "Extracted figure differs from reviewed bytes")
        target = safe_local_path(selection_path.parent, figure["relative_path"])
        if verify_only or target.exists():
            require(target.read_bytes() == blob, "Stored figure differs from embedded PDF image")
        pending.append((target, blob))
    # Validate all figures before writing any new file.
    if not verify_only:
        for target, blob in pending:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(blob)
    return len(pending)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=DEFAULT_SOURCE_ROOT,
                        help="Directory containing VBT/ and sgk/ (default: shared source folder)")
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--selection", required=True, type=Path)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    count = extract(args.source_root, args.manifest, args.selection, args.verify_only)
    print(f"Verified {count} embedded PDF figures.")


if __name__ == "__main__":
    main()
