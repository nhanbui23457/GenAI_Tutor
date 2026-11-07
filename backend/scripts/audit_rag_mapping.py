"""Week 5 stage 1: inspect local RAG identity/mapping evidence; never connect to a DB.

Only Python's standard library is used. SQL is parsed as data, never executed.
The seed is a declared catalog snapshot, NOT evidence of live database contents.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile
from uuid import NAMESPACE_URL, UUID, uuid5


ROOT = Path(__file__).resolve().parents[2]
INPUTS = {
    "schema": "backend/db/migrations/001_initial_schema.sql",
    "seed": "backend/db/seeds/001_vertical_slice.sql",
    "repair": "backend/db/migrations/002_fix_f1_topic_mapping.sql",
    "dataset": "backend/rag/week3/output/Dataset_MVP_Cleaned.json",
    "validation": "backend/rag/week3/output/mvp_validation_report.json",
    "manifest": "backend/rag/week3/source_manifest.json",
    "reviewed": "backend/rag/week3/review_selection.json",
    "mvp": "backend/rag/week3/mvp_selection.json",
    "pilot": "backend/rag/pilot/source_manifest.json",
    "exporter": "backend/scripts/build_mvp_dataset.py",
    "chunk_builder": "backend/scripts/build_rag_dataset.py",
    "auditor": "backend/scripts/audit_rag_mapping.py",
}
CATALOG_TABLES = (
    "book_series", "textbook_editions", "curriculum_topics", "lessons",
    "knowledge_concepts", "knowledge_units", "lesson_knowledge_map",
    "source_documents", "rag_chunks", "chunk_knowledge_map",
)


class AuditError(ValueError):
    """Input is inconsistent or outside the supported offline inspection format."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AuditError(message)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def unique(rows: list[dict], key: str, label: str) -> dict:
    result = {}
    for row in rows:
        value = row[key]
        require(value not in result, f"Duplicate {label}: {value}")
        result[value] = row
    return result


def sql_values(text: str, start: int) -> list[str]:
    """Read ONE literal VALUES tuple, respecting commas/semicolons/escaped quotes."""
    values, current, quoted = [], [], False
    i = start
    while i < len(text):
        char = text[i]
        if char == "'":
            current.append(char)
            if quoted and i + 1 < len(text) and text[i + 1] == "'":
                current.append("'")
                i += 2
                continue
            quoted = not quoted
        elif not quoted and char in ",)":
            values.append("".join(current).strip())
            current = []
            if char == ")":
                # Multiple rows/expressions are intentionally unsupported, not silently ignored.
                require(re.match(r"\s*(?:ON\s+CONFLICT\b|;)", text[i + 1:], re.I) is not None,
                        "Unsupported seed INSERT suffix or multiple VALUES rows")
                return values
        elif not quoted and char in "(;":
            raise AuditError("Unsupported SQL expression in seed VALUES")
        else:
            current.append(char)
        i += 1
    raise AuditError("Unterminated seed VALUES tuple")


def sql_literal(token: str):
    match = re.fullmatch(r"('(?:[^']|'')*')(?:\s*::\s*(uuid|jsonb))?", token, re.I | re.S)
    if match:
        value = match[1][1:-1].replace("''", "'")
        if match[2] and match[2].lower() == "jsonb":
            return json.loads(value)
        if match[2] and match[2].lower() == "uuid":
            require(str(UUID(value)) == value, "Noncanonical catalog UUID")
        return value
    if token.upper() == "NULL":
        return None
    if token.upper() in {"TRUE", "FALSE"}:
        return token.upper() == "TRUE"
    if re.fullmatch(r"-?\d+", token):
        return int(token)
    raise AuditError(f"Unsupported SQL literal: {token[:80]}")


def read_seed(text: str) -> dict:
    catalog = {table: [] for table in CATALOG_TABLES}
    inserts = re.compile(r"^INSERT\s+INTO\s+public\.(\w+)\s*", re.M | re.I)
    for start in inserts.finditer(text):
        table = start[1].lower()
        if table not in catalog:
            continue
        header = re.match(r"\(([^)]+)\)\s*VALUES\s*\(", text[start.end():], re.I)
        require(header is not None, f"Unsupported INSERT format: {table}")
        columns = [c.strip() for c in header[1].split(",")]
        require(len(set(columns)) == len(columns), f"Duplicate INSERT column: {table}")
        values = sql_values(text, start.end() + header.end())
        require(len(values) == len(columns), f"Column/value count differs: {table}")
        catalog[table].append(dict(zip(columns, map(sql_literal, values))))
    for table, rows in catalog.items():
        require(rows, f"Seed catalog table missing: {table}")
        if "id" in rows[0]:
            unique(rows, "id", table)
    return catalog


def read_schema(text: str) -> dict:
    result = {}
    for table in CATALOG_TABLES:
        match = re.search(r"CREATE TABLE public\." + table + r" \((.*?)\n\);", text, re.S)
        require(match is not None, f"Missing schema table: {table}")
        body = match[1]
        declarations = list(re.finditer(
            r"^    (\w+) (UUID|TEXT|SMALLINT|INTEGER|BOOLEAN|JSONB|TIMESTAMPTZ|extensions\.vector)\b",
            body, re.M))
        require({d[1] for d in declarations} == set(re.findall(r"^    ([a-z_]\w*)\s+", body, re.M)),
                f"Unsupported schema column type: {table}")
        columns = {}
        for i, declaration in enumerate(declarations):
            end = declarations[i + 1].start() if i + 1 < len(declarations) else len(body)
            segment = body[declaration.start():end]
            first_line = segment.splitlines()[0]
            reference = re.search(r"REFERENCES public\.(\w+)\((\w+)\)", segment)
            columns[declaration[1]] = {
                "type": declaration[2],
                "nullable": "NOT NULL" not in first_line and "PRIMARY KEY" not in first_line,
                "has_default": "DEFAULT" in first_line,
                "references": f"{reference[1]}.{reference[2]}" if reference else None,
            }
        result[table] = columns
    expected = {
        ("source_documents", "textbook_edition_id"): (False, "textbook_editions.id"),
        ("rag_chunks", "source_document_id"): (False, "source_documents.id"),
        ("rag_chunks", "lesson_id"): (True, "lessons.id"),
        ("rag_chunks", "parent_question_id"): (True, "rag_chunks.id"),
        ("chunk_knowledge_map", "chunk_id"): (False, "rag_chunks.id"),
        ("chunk_knowledge_map", "knowledge_unit_id"): (False, "knowledge_units.id"),
    }
    for (table, column), (nullable, reference) in expected.items():
        definition = result[table].get(column, {})
        require(definition.get("nullable") == nullable and definition.get("references") == reference,
                f"Schema contract changed; review auditor: {table}.{column}")
    require(result["rag_chunks"]["embedding"]["type"] == "extensions.vector", "Vector schema changed")
    return result


def load_inputs(root: Path) -> dict:
    blobs = {key: (root / path).read_bytes() for key, path in INPUTS.items()}
    data = {key: json.loads(blob) for key, blob in blobs.items() if INPUTS[key].endswith(".json")}
    data["catalog"] = read_seed(blobs["seed"].decode("utf-8"))
    data["schema"] = read_schema(blobs["schema"].decode("utf-8"))
    data["input_sha256"] = {INPUTS[k]: sha256(v) for k, v in blobs.items()}
    validation = data["validation"]
    require(validation.get("status") == "passed" and validation.get("complete") is True,
            "MVP validation is not passed/complete")
    for key, field in (("dataset", "mvp_sha256"), ("mvp", "selection_sha256"), ("exporter", "exporter_sha256")):
        require(sha256(blobs[key]) == validation[field], f"Stale validation checksum: {key}")
    for key, field in (("manifest", "manifest"), ("reviewed", "selection")):
        require(sha256(blobs[key]) == data["dataset"]["input_checksums"][field],
                f"Dataset input checksum differs: {key}")
    # 002 is not executed: the current seed must already declare its F1 correction.
    repair = read_seed_repair(blobs["repair"].decode("utf-8"))
    topics = unique(data["catalog"]["curriculum_topics"], "id", "topic")
    lessons = unique(data["catalog"]["lessons"], "id", "lesson")
    for row in repair["topics"]:
        require(topics.get(row["id"]) == row, "Seed and migration 002 topic definitions disagree")
    require(lessons.get(repair["lesson_id"], {}).get("curriculum_topic_id") == repair["topic_id"],
            "Seed and migration 002 lesson mapping disagree")
    return data


def read_seed_repair(text: str) -> dict:
    """Inspect only the declared F1 repair; never simulate SQL/DO block execution."""
    topics = []
    pattern = r"INSERT INTO public\.curriculum_topics\s*\(([^)]+)\)\s*VALUES\s*\("
    for match in re.finditer(pattern, text):
        columns = [s.strip() for s in match[1].split(",")]
        topics.append(dict(zip(columns, map(sql_literal, sql_values(text, match.end())))))
    update = re.search(r"UPDATE public\.lessons\s+SET curriculum_topic_id = '([^']+)'::uuid\s+"
                       r"WHERE id = '([^']+)'::uuid", text)
    require(len(topics) == 2 and update is not None, "Migration 002 format changed; review manually")
    return {"topics": topics, "topic_id": update[1], "lesson_id": update[2]}


def validate_dataset(data: dict) -> tuple[dict, dict, dict]:
    dataset, manifest, review, mvp = (data[k] for k in ("dataset", "manifest", "reviewed", "mvp"))
    require(dataset["corpus_id"] == manifest["corpus_id"] == review["corpus_id"], "Corpus identity differs")
    docs = unique(manifest["documents"], "key", "manifest document")
    sources = unique(dataset["source_documents"], "id", "source")
    chunks = unique(dataset["rag_chunks"], "id", "chunk")
    units = unique(review["units"] + review["theory_units"], "key", "reviewed unit")
    source_docs = {}
    for sid, source in sources.items():
        matches = [d for d in docs.values() if sid == str(uuid5(NAMESPACE_URL, f"{dataset['corpus_id']}:source:{d['key']}"))]
        require(len(matches) == 1, f"Source UUID has no unique manifest identity: {sid}")
        doc = matches[0]
        require(source["file_checksum"] == doc["sha256"], f"Source checksum mismatch: {sid}")
        for field in ("document_type", "source_origin", "title"):
            require(source[field] == doc[field], f"Source {field} differs: {sid}")
        require(source["file_name"] == PurePosixPath(doc["relative_path"]).name, f"Source file name differs: {sid}")
        source_docs[sid] = doc
    used_sequences, by_unit = set(), defaultdict(list)
    questions = {}
    for cid, chunk in chunks.items():
        meta = chunk["metadata"]
        require(chunk["source_document_id"] in source_docs, f"Missing source FK: {cid}")
        doc = source_docs[chunk["source_document_id"]]
        require(meta["unit_key"] in units, f"Unknown reviewed unit: {cid}")
        unit = units[meta["unit_key"]]
        require(unit["document_key"] == doc["key"], f"Unit source mismatch: {cid}")
        require(unit["review_status"] == meta["text_review_status"] == "source_checked", f"Unreviewed text: {cid}")
        for field in ("grade_level", "series_code"):
            require(meta[field] == doc[field], f"Metadata {field} mismatch: {cid}")
        for field in ("lesson_code", "topic_code"):
            require(meta[field] == unit[field], f"Metadata {field} mismatch: {cid}")
        require(meta["source_sha256"] == doc["sha256"], f"Chunk source checksum mismatch: {cid}")
        require(meta["reference_checks"] == unit["reference_checks"], f"Reference evidence differs: {cid}")
        for ref in meta["reference_checks"]:
            target = docs.get(ref["document_key"])
            require(target is not None and ref["status"] == "source_page_checked", f"Invalid reference: {cid}")
            require((target["grade_level"], target["series_code"]) == (doc["grade_level"], doc["series_code"]),
                    f"Cross-grade/series reference: {cid}")
        require(sha256(chunk["content"].encode("utf-8")) == chunk["content_hash"], f"Content hash mismatch: {cid}")
        sequence = (chunk["source_document_id"], chunk["sequence_no"])
        require(type(sequence[1]) is int and sequence[1] >= 0 and sequence not in used_sequences,
                f"Invalid/duplicate source sequence: {cid}")
        used_sequences.add(sequence)
        require(chunk["content_type"] in {"theory", "summary", "example", "question", "solution"}, f"Invalid content type: {cid}")
        by_unit[(meta["unit_key"], chunk["content_type"])].append(chunk)
        if chunk["content_type"] == "question":
            require(meta["unit_key"] not in questions, "Duplicate question unit")
            questions[meta["unit_key"]] = cid
    for rows in by_unit.values():
        for part, chunk in enumerate(sorted(rows, key=lambda c: c["sequence_no"])):
            expected = str(uuid5(UUID(chunk["source_document_id"]), f"{chunk['metadata']['unit_key']}:{chunk['content_type']}:{part}"))
            require(chunk["id"] == expected, f"Chunk UUID identity mismatch: {chunk['id']}")
    selected = unique(mvp["questions"], "unit_key", "MVP question")
    require(set(questions) == set(selected), "MVP question membership differs")
    support = set()
    for key, row in selected.items():
        unit = units[key]
        require(row["status"] == "source_checked" and row["document_key"] == unit["document_key"]
                and row["lesson_code"] == unit["lesson_code"] and row["question_code"] == unit["question_code"],
                f"MVP selection identity differs: {key}")
        require(row["support_theory_keys"], f"Missing SGK support: {key}")
        for theory in row["support_theory_keys"]:
            require(theory in units and units[theory]["document_key"] == unit["document_key"].replace("vbt-", "sgk-"),
                    f"Invalid/cross-book SGK support: {key}")
            support.add(theory)
    require(support == {c["metadata"]["unit_key"] for c in chunks.values() if c["content_type"] not in {"question", "solution"}},
            "SGK support membership differs")
    solution_parents = Counter()
    graph = {}
    for cid, chunk in chunks.items():
        meta, kind = chunk["metadata"], chunk["content_type"]
        unit = units[meta["unit_key"]]
        context_keys = unit.get("context_unit_keys", [])
        require(meta["context_unit_keys"] == context_keys and all(k in questions for k in context_keys), f"Missing context key: {cid}")
        require(meta["context_question_ids"] == [questions[k] for k in context_keys], f"Context ID mismatch: {cid}")
        if kind == "question":
            graph[cid] = meta["context_question_ids"]
        if kind == "solution":
            parent = questions.get(meta["unit_key"])
            require(parent is not None and chunk["parent_question_id"] == parent, f"Wrong solution parent: {cid}")
            solution_parents[parent] += 1
        else:
            require(chunk["parent_question_id"] is None and chunk["solution_type"] is None, f"Unexpected solution fields: {cid}")
    require(all(solution_parents[cid] == 1 for cid in questions.values()), "Question/solution pairing is not one-to-one")
    visited, visiting = set(), set()
    def visit(cid):
        require(cid not in visiting, "Cyclic question context")
        if cid not in visited:
            visiting.add(cid)
            for parent in graph[cid]:
                visit(parent)
            visiting.remove(cid)
            visited.add(cid)
    for cid in graph:
        visit(cid)
    require(len(chunks) == data["validation"]["total_chunks"], "MVP chunk count differs from validation")
    require(len(questions) == data["validation"]["accepted_questions"], "MVP question count differs from validation")
    require(Counter(units[k]["document_key"] for k in questions) == Counter(mvp["targets"]), "Per-book MVP counts differ")
    return source_docs, chunks, units


def mapping(status: str, reason: str, ids=(), evidence=()) -> dict:
    return {"status": status, "reason": reason, "candidate_ids": sorted(ids), "evidence": list(evidence)}


def audit(data: dict) -> dict:
    source_docs, chunks, _ = validate_dataset(data)
    catalog, pilot, dataset = data["catalog"], data["pilot"], data["dataset"]
    indexes = {t: unique(rows, "id", t) for t, rows in catalog.items() if "id" in rows[0]}
    # Validate all declared catalog FKs before using them as evidence.
    for table, rows in catalog.items():
        for row in rows:
            for column, definition in data["schema"][table].items():
                if definition["references"] and row.get(column) is not None:
                    target, _ = definition["references"].split(".")
                    require(row[column] in indexes[target], f"Catalog FK missing: {table}.{column}")
    series = indexes["book_series"]
    editions = indexes["textbook_editions"]
    topics = indexes["curriculum_topics"]
    kus = indexes["knowledge_units"]
    explicit_ku = defaultdict(list)
    for link in dataset["chunk_knowledge_map"]:
        require(link["chunk_id"] in chunks and link["knowledge_unit_id"] in kus, "Chunk/KU FK missing")
        require(link["role"] in {"primary", "supporting"}, "Invalid KU role")
        explicit_ku[link["chunk_id"]].append(link)
    source_results = {}
    for source in dataset["source_documents"]:
        sid = source["id"]
        doc = source_docs[sid]
        candidates = [e for e in editions.values() if e["grade_level"] == doc["grade_level"]
                      and series[e["book_series_id"]]["code"] == doc["series_code"] and e["subject_code"] == "TIN_HOC"]
        ids = [e["id"] for e in candidates]
        # Exact source SHA and explicitly scoped pilot edition; never infer edition from a title or code alone.
        anchors = [d for d in pilot["documents"] if d.get("sha256") == doc["sha256"]]
        identity = (doc["grade_level"], doc["series_code"]) == (pilot["grade_level"], pilot["series_code"])
        confirmed = len(candidates) == 1 and len(anchors) == 1 and identity and ids[0] == pilot["textbook_edition_id"]
        evidence = [f"pilot.documents[{a['key']}].sha256={doc['sha256']}" for a in anchors] if confirmed else []
        edition = mapping("confirmed" if confirmed else "needs_review",
                          "exact_source_checksum_and_explicit_pilot_edition" if confirmed else
                          "edition_identity_not_proven" if candidates else "edition_absent_from_seed", ids, evidence)
        require(source["textbook_edition_id"] is None or
                (confirmed and source["textbook_edition_id"] == ids[0]), f"Conflicting source edition: {sid}")
        require(source["lesson_id"] is None, f"Document-level lesson needs explicit review: {sid}")
        existing = [s for s in catalog["source_documents"] if s["id"] == sid or
                    (s.get("file_checksum") is not None and s["file_checksum"] == source["file_checksum"])]
        require(not existing, f"Source catalog ID/checksum reconciliation required: {sid}")
        source_results[sid] = {"source_document_id": sid, "document_key": doc["key"],
            "grade_level": doc["grade_level"], "series_code": doc["series_code"],
            "file_checksum": doc["sha256"], "chunk_count": sum(c["source_document_id"] == sid for c in chunks.values()),
            "identity": mapping("confirmed", "manifest_uuid5_and_checksum", [sid], [f"manifest.documents[{doc['key']}]"]),
            "catalog_presence": "absent_from_seed", "textbook_edition": edition,
            "stored_textbook_edition_id": source["textbook_edition_id"]}
    records, groups = [], {}
    for cid, chunk in chunks.items():
        meta = chunk["metadata"]
        source = source_results[chunk["source_document_id"]]
        key = (meta["grade_level"], meta["series_code"], meta["topic_code"], meta["lesson_code"])
        candidates = []
        for lesson in catalog["lessons"]:
            topic = topics[lesson["curriculum_topic_id"]]
            edition = editions[topic["textbook_edition_id"]]
            book = series[edition["book_series_id"]]
            if (edition["grade_level"], book["code"], topic["code"], lesson["code"]) == key and edition["subject_code"] == "TIN_HOC":
                candidates.append(lesson)
        ids = [l["id"] for l in candidates]
        confirmed = len(candidates) == 1 and source["textbook_edition"]["status"] == "confirmed"
        lesson_map = mapping("confirmed" if confirmed else "needs_review",
                             "confirmed_edition_and_unique_topic_lesson_key" if confirmed else
                             "lesson_candidate_requires_edition_confirmation" if candidates else "lesson_absent_from_seed", ids,
                             ["seed: editions -> topics -> lessons; complete compound key"] if candidates else [])
        require(chunk["lesson_id"] is None or (confirmed and chunk["lesson_id"] == ids[0]), f"Conflicting chunk lesson: {cid}")
        ku_candidates = [m for m in catalog["lesson_knowledge_map"] if m["lesson_id"] in ids]
        links = explicit_ku[cid]
        require(len({m['knowledge_unit_id'] for m in links}) == len(links), "Duplicate chunk KU mapping")
        require(sum(m["role"] == "primary" for m in links) <= 1, "Multiple primary KUs")
        accepted = bool(links) and confirmed and all(
            m.get("confidence") == "high" and kus[m["knowledge_unit_id"]]["is_active"]
            and kus[m["knowledge_unit_id"]]["grade_level"] == meta["grade_level"]
            and any(k["knowledge_unit_id"] == m["knowledge_unit_id"] for k in ku_candidates) for m in links)
        ku_map = mapping("confirmed" if accepted else "needs_review",
                         "explicit_chunk_ku_link_checked_against_catalog" if accepted else
                         "no_explicit_chunk_ku_evidence" if not links else "explicit_chunk_ku_requires_review",
                         [m["knowledge_unit_id"] for m in links] if links else {m["knowledge_unit_id"] for m in ku_candidates},
                         ["lesson_knowledge_map is a review candidate, not chunk-level evidence"] if not accepted and ku_candidates else [])
        full = confirmed and accepted
        records.append({"chunk_id": cid, "unit_key": meta["unit_key"], "content_type": chunk["content_type"],
                        "source_document_id": chunk["source_document_id"], "grade_level": key[0], "series_code": key[1],
                        "topic_code": key[2], "lesson_code": key[3], "source_identity_status": "confirmed",
                        "textbook_edition_status": source["textbook_edition"]["status"], "lesson": lesson_map,
                        "knowledge_units": ku_map, "mapping_status": "confirmed" if full else "needs_review",
                        "stored_review_flags": {"verification_status": chunk["verification_status"],
                            "mapping_status": chunk["mapping_status"], "ready_for_import": meta["ready_for_import"],
                            "ready_for_retrieval": meta["ready_for_retrieval"]}})
        group = groups.setdefault(key, {"grade_level": key[0], "series_code": key[1], "topic_code": key[2],
            "lesson_code": key[3], "chunks": 0, "confirmed_lesson_chunks": 0, "lesson_candidate_ids": ids,
            "ku_candidate_ids": sorted({m["knowledge_unit_id"] for m in ku_candidates}),
            "catalog_status": "present_in_seed" if candidates else "absent_from_seed"})
        group["chunks"] += 1
        group["confirmed_lesson_chunks"] += confirmed
    as_is_errors = []
    for table in ("source_documents", "rag_chunks", "chunk_knowledge_map"):
        for row in dataset[table]:
            for column, definition in data["schema"][table].items():
                if not definition["nullable"] and row.get(column) is None and (column in row or not definition["has_default"]):
                    as_is_errors.append({"table": table, "id": row.get("id", row.get("chunk_id")), "column": column, "reason": "NOT_NULL"})
    scope_counts = Counter((r["grade_level"], r["series_code"]) for r in records)
    scope_rows = []
    for (grade, book), count in sorted(scope_counts.items()):
        candidate_editions = [e["id"] for e in editions.values() if e["grade_level"] == grade and
                              series[e["book_series_id"]]["code"] == book and e["subject_code"] == "TIN_HOC"]
        scope_rows.append({"grade_level": grade, "series_code": book, "chunks": count,
                           "lesson_groups": sum(k[:2] == (grade, book) for k in groups),
                           "edition_candidate_ids": candidate_editions})
    missing_topics = sorted({k[:3] for k in groups if not any(
        (editions[t["textbook_edition_id"]]["grade_level"],
         series[editions[t["textbook_edition_id"]]["book_series_id"]]["code"], t["code"]) == k[:3]
        for t in topics.values())})
    summary = {
        "chunks": len(records), "source_documents": len(source_results), "lesson_groups": len(groups),
        "source_identity_confirmed_chunks": len(records),
        "edition_confirmed_sources": sum(s["textbook_edition"]["status"] == "confirmed" for s in source_results.values()),
        "edition_confirmed_chunks": sum(r["textbook_edition_status"] == "confirmed" for r in records),
        "lesson_confirmed_chunks": sum(r["lesson"]["status"] == "confirmed" for r in records),
        "lesson_candidate_only_chunks": sum(r["lesson"]["status"] != "confirmed" and bool(r["lesson"]["candidate_ids"]) for r in records),
        "lesson_missing_from_seed_chunks": sum(not r["lesson"]["candidate_ids"] for r in records),
        "ku_confirmed_chunks": sum(r["knowledge_units"]["status"] == "confirmed" for r in records),
        "full_mapping_confirmed_chunks": sum(r["mapping_status"] == "confirmed" for r in records),
        "needs_review_chunks": sum(r["mapping_status"] != "confirmed" for r in records),
        "missing_lesson_groups": sum(g["catalog_status"] == "absent_from_seed" for g in groups.values()),
        "as_is_not_null_errors": len(as_is_errors),
    }
    return {
        "report_version": 1, "stage": "week5_stage1", "status": "needs_review" if summary["needs_review_chunks"] else "mapping_confirmed",
        "integrity_status": "passed", "database_accessed": False, "import_performed": False, "ready_for_import": False,
        "catalog_scope": "Declared INSERT values in repository seed; not a live DB inventory. Migration 002 agreement checked, not executed.",
        "input_sha256": data["input_sha256"], "summary": summary, "catalog_counts": {k: len(v) for k, v in catalog.items()},
        "scope_inventory": scope_rows, "source_mappings": sorted(source_results.values(), key=lambda s: s["document_key"]),
        "lesson_inventory": [groups[k] for k in sorted(groups)], "chunk_mappings": sorted(records, key=lambda r: r["chunk_id"]),
        "catalog_gaps": {
            "book_series_codes": sorted({k[1] for k in scope_counts} - {b["code"] for b in series.values()}),
            "edition_scopes": [s for s in scope_rows if not s["edition_candidate_ids"]],
            "topic_keys": [{"grade_level": k[0], "series_code": k[1], "topic_code": k[2]} for k in missing_topics],
            "lesson_keys": [groups[k] for k in sorted(groups) if groups[k]["catalog_status"] == "absent_from_seed"],
            "source_document_ids": sorted(source_results),
            "knowledge_units": "All chunks need explicit chunk-level KU review; do not create one KU per lesson or propagate a lesson KU automatically.",
        },
        "schema_fields": data["schema"], "as_is_import_errors": as_is_errors,
        "field_mapping": {
            "source_document_id": "rag_chunks.source_document_id -> source_documents.id; UUID5(corpus_id, manifest document key), checksum checked",
            "grade_level": "metadata.grade_level -> textbook_editions.grade_level, via source_document and edition identity",
            "series_code": "metadata.series_code -> book_series.code -> textbook_editions.book_series_id",
            "topic_code": "metadata.topic_code -> curriculum_topics.code scoped by textbook_edition_id",
            "lesson_code": "metadata.lesson_code -> lessons.code scoped by curriculum_topic_id; never code alone",
            "knowledge_unit": "Explicit chunk_knowledge_map(chunk_id, knowledge_unit_id, role, confidence); lesson mapping only supplies candidates",
            "parent_question_id": "solution -> question UUID in the same reviewed unit/source",
            "context_question_ids": "metadata JSON references, not SQL FKs; checked against reviewed context_unit_keys and cycle detection",
            "support_theory_keys": "mvp_selection references reviewed SGK unit keys; not database KU IDs",
            "page_start/page_end": "PDF pages; printed pages and DOCX paragraphs remain in source metadata, not invented pagination",
        },
        "limitations": [
            "Confirmed means offline identity evidence only, never approval of content or a live FK.",
            "Only an exact source SHA bound to the explicit pilot edition confirms an edition; unique grade/series alone is a candidate.",
            "Unknown edition years are not inferred. Same lesson codes in different grades/books/topics are distinct.",
            "The historical pilot supplies identity anchors, not replacement content or automatic KU assignments.",
            "All original dataset review flags and import blockers remain unchanged; this script cannot authorize import.",
            "Source bytes outside Git, runtime DB contents, images and embedding readiness are not re-certified by this mapping audit.",
        ],
    }


def markdown(report: dict) -> str:
    if report["integrity_status"] != "passed":
        return "# Kiểm kê mapping RAG Tuần 5 Chặng 1\n\nKiểm tra thất bại. Không sử dụng kết quả mapping cũ.\n\n" + report["error"] + "\n"
    s = report["summary"]
    lines = ["# Kiểm kê mapping RAG Tuần 5 Chặng 1", "",
        "Báo cáo offline từ dataset, manifest và catalog khai báo trong seed. Không kết nối hoặc ghi Database.",
        "`confirmed` chỉ xác nhận định danh trong repository; không phải phê duyệt nội dung, xác nhận DB thật hay cho phép import.", "",
        "## Kết quả", "", "| Chỉ tiêu | Số lượng |", "|---|---:|"]
    labels = {
        "chunks": "Chunk MVP", "source_documents": "Source documents", "lesson_groups": "Tổ hợp lớp/bộ sách/chủ đề/bài",
        "source_identity_confirmed_chunks": "Chunk xác nhận nguồn trong manifest", "edition_confirmed_sources": "Nguồn xác nhận edition",
        "edition_confirmed_chunks": "Chunk xác nhận edition", "lesson_confirmed_chunks": "Chunk xác nhận lesson",
        "lesson_candidate_only_chunks": "Chunk chỉ có ứng viên lesson, còn thiếu căn cứ edition",
        "lesson_missing_from_seed_chunks": "Chunk chưa có lesson tương ứng trong seed",
        "ku_confirmed_chunks": "Chunk xác nhận KU", "full_mapping_confirmed_chunks": "Chunk xác nhận đầy đủ chuỗi mapping",
        "needs_review_chunks": "Chunk cần duyệt mapping", "missing_lesson_groups": "Tổ hợp bài chưa có trong seed",
        "as_is_not_null_errors": "Vi phạm NOT NULL nếu nhập nguyên trạng",
    }
    lines += [f"| {label} | {s[key]} |" for key, label in labels.items()]
    lines += ["", "## Phạm vi dữ liệu", "", "| Lớp | Bộ sách | Chunk | Nhóm bài |", "|---|---|---:|---:|"]
    lines += [f"| {r['grade_level']} | {r['series_code']} | {r['chunks']} | {r['lesson_groups']} |" for r in report["scope_inventory"]]
    lines += ["", "## Đối chiếu nguồn và edition", "", "| Nguồn | Chunk | Edition | Căn cứ hoặc trở ngại |", "|---|---:|---|---|"]
    lines += [f"| {r['document_key']} | {r['chunk_count']} | {r['textbook_edition']['status']} | {r['textbook_edition']['reason']} |" for r in report["source_mappings"]]
    lines += ["", "SGK CD3 có SHA-256 trùng tài liệu trong manifest pilot, được ràng buộc với edition ID đã khai báo trong seed. "
              "VBT CD3 khác file/checksum: cùng lớp và bộ sách chỉ tạo ứng viên, không tự kế thừa edition của SGK. "
              "Không suy ra năm xuất bản. Mười source UUID của MVP chưa có trong seed; không thay bằng nguồn NotebookLM hoặc fixture.",
              "", "## Đối chiếu bài học", "", "| Lớp | Bộ | Chủ đề | Bài | Chunk | Xác nhận lesson | Catalog seed |", "|---|---|---|---|---:|---:|---|"]
    lines += [f"| {r['grade_level']} | {r['series_code']} | {r['topic_code']} | {r['lesson_code']} | {r['chunks']} | {r['confirmed_lesson_chunks']} | {r['catalog_status']} |" for r in report["lesson_inventory"]]
    gaps = report["catalog_gaps"]
    lines += ["", "## Việc cần hoàn tất trước khi nhập DB", "",
        f"- Đối chiếu catalog thật ở một bước được cho phép riêng. Các mục thiếu dưới đây chỉ là thiếu trong seed: {len(gaps['book_series_codes'])} bộ sách, "
        f"{len(gaps['edition_scopes'])} phạm vi edition, {len(gaps['topic_keys'])} khóa chủ đề, {len(gaps['lesson_keys'])} khóa bài; không phải lệnh tự tạo dữ liệu.",
        "- Duyệt định danh edition cho các nguồn còn thiếu, bổ sung danh mục có căn cứ; không đặt năm xuất bản hoặc UUID thay thế theo suy đoán.",
        "- Đối chiếu từng chunk với KU. lesson_knowledge_map chỉ cho ứng viên: không chứng minh mọi đoạn trong bài thuộc KU đó. "
        "Không sao chép mapping của chunk NotebookLM sang chunk MVP dựa trên tiêu đề giống nhau.",
        "- source_documents.textbook_edition_id là NOT NULL: cả 10 giá trị trong dataset đang NULL. "
        "rag_chunks.lesson_id là nullable; thiếu lesson/KU là thiếu mapping nghiệp vụ, không tự gọi đó là vi phạm NOT NULL.",
        "- Giữ nguyên source_document_id, parent_question_id và context_question_ids. source_documents.lesson_id có thể NULL vì một nguồn chứa nhiều bài.",
        "- metadata.grade_level/series_code phải khớp edition; topic_code/lesson_code phải khớp đủ chuỗi edition → topic → lesson. "
        "Không ghép chỉ bằng mã bài. Bảng nối KU yêu cầu ID có thật và tối đa một primary.",
        "- Nội dung source_checked chưa thay thế verification_status/mapping_status. Không nâng cờ kiểm duyệt trong artifact gốc. "
        "Chưa tạo embedding; embeddings không phải điều kiện NOT NULL để lưu bản ghi pending.",
        "", "Chi tiết 653 chunk, UUID ứng viên, căn cứ, danh sách catalog thiếu, schema và checksum đầu vào nằm trong [mapping_audit.json](mapping_audit.json).",
        "", "## Giới hạn", ""]
    lines += [f"- {item}" for item in report["limitations"]]
    return "\n".join(lines) + "\n"


def write_reports(root: Path, report: dict) -> None:
    folder = root / "backend/rag/week5"
    require(folder.resolve().is_relative_to(root.resolve()), "Report path escapes project root")
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in (("mapping_audit.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n"),
                          ("mapping_audit.md", markdown(report))):
        target = folder / name
        require(not target.is_symlink(), "Refuse symlink report target")
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=folder, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(content)
        try:
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root; tests may use an isolated copy")
    parser.add_argument("--write-reports", action="store_true", help="Write only backend/rag/week5/mapping_audit.{json,md}")
    args = parser.parse_args(argv)
    try:
        inputs = load_inputs(args.root)
        report = audit(inputs)
        require(all(sha256((args.root / p).read_bytes()) == digest for p, digest in inputs["input_sha256"].items()),
                "Inputs changed during audit")
    except (AuditError, KeyError, TypeError, ValueError, OSError) as exc:
        report = {"report_version": 1, "stage": "week5_stage1", "status": "invalid_input", "integrity_status": "failed",
                  "database_accessed": False, "import_performed": False, "ready_for_import": False, "error": str(exc)}
    if args.write_reports:
        write_reports(args.root, report)
    print(json.dumps({k: report[k] for k in ("status", "integrity_status", "ready_for_import")}
                     | {"summary": report.get("summary"), "error": report.get("error")}, ensure_ascii=False, indent=2))
    return 0 if report["integrity_status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
