"""Batch the unreviewed Word corpus without promoting structural checks to source review.

Reuses Corpus_Prepared.json (including reviewed corrections and original assets).
Writes a separate staging dataset, resumable batches and a deterministic quality report.
No network, OCR/LLM API, database or changes to review_selection.json.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from difflib import SequenceMatcher
import io
import json
from pathlib import Path
import re
import time
import unicodedata
from uuid import NAMESPACE_URL, uuid5
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from prepare_corpus import (DEFAULT_SOURCE_ROOT, WORD_NS, clean_text, digest, read_json,
                            require, safe_local_path, strip_part_label)
from corpus_inventory import question_inventory

BASE = Path(__file__).resolve().parents[1] / 'rag/week3'
VERSION = '1'
SCOPE = {'vbt-cd3': (3,'CD'), 'vbt-ctst3': (3,'CTST'), 'vbt-kntt3': (3,'KNTT'),
         'vbt-cd4': (4,'CD'), 'vbt-cd5': (5,'CD')}
GROUPS = {'CD': 'Cánh diều', 'CTST': 'Chân trời sáng tạo', 'KNTT': 'Kết nối tri thức'}
QUESTION_LABEL = re.compile(r'^(?:[•*\-]\s*)?Câu hỏi\s*:', re.I)
SOLUTION_LABEL = re.compile(r'^(?:[•*\-]\s*)?Lời giải(?: chi tiết)?\s*:', re.I)
BOUNDARY = re.compile(r'^(?:CHỦ ĐỀ\b|Bài\s+(?:\d+[A-Z]?|học)\s*[:.]|B\d+[A-Z]?\s*:)', re.I)
NOISE = re.compile(r'^(?:Xem thêm tại\s*:|Xem thêm các bài|Tham khảo lời giải|'
                   r'Xem thêm các tài liệu|Bài tiếp theo\s*$|Đánh giá\s*:)', re.I)
PLACEHOLDER = re.compile(r'không (?:hiển thị|đọc được)|thiếu (?:hình|nội dung)|'
                         r'\[(?:phần câu hỏi|cần bổ sung)|học sinh (?:tự |thực hiện )?nối|'
                         r'các em quan sát.*ví dụ|theo (?:hình ảnh|bảng).*trong vở', re.I)
CONTEXT = re.compile(r'(?:ở|trong|tại|theo|của|với|từ)\s+(?:bài tập\s+)?câu\s+([A-Z]*\d+)',re.I)
IMPLICIT_CONTEXT = re.compile(r'(?:câu|bài tập)\s+(?:trước|trên)|tình huống (?:ở )?(?:trên|trước)',re.I)


def canonical(value) -> bytes:
    return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf-8')


def write_changed(path: Path, value) -> bool:
    data = value if isinstance(value,bytes) else canonical(value)
    if path.exists() and path.read_bytes() == data:
        return False
    path.parent.mkdir(parents=True,exist_ok=True)
    pending = path.with_name(path.name+'.tmp')
    pending.write_bytes(data)
    pending.replace(path)
    return True


def fold(text: str) -> str:
    text = unicodedata.normalize('NFD',text.casefold().replace('đ','d'))
    return re.sub(r'[^a-z0-9]+',' ', ''.join(c for c in text if not unicodedata.combining(c))).strip()


def lesson_title(text: str) -> str:
    return fold(re.sub(r'^(?:Bài\s*\d+[A-Z]?|B\d+[A-Z]?)[\s_:.-]*','',text,flags=re.I))


def local_id(name: str) -> str:
    return str(uuid5(NAMESPACE_URL,'week3-staging:'+name))


def docx_layout(blob: bytes) -> dict:
    """Preserve table geometry/list references without changing existing paragraph locators."""
    with ZipFile(io.BytesIO(blob)) as archive:
        root = ET.fromstring(archive.read('word/document.xml'))
    nodes = root.findall('.//w:p',WORD_NS)
    numbers = {id(p):n for n,p in enumerate(nodes,1)}
    tables=[]
    for number,table in enumerate(root.findall('.//w:tbl',WORD_NS),1):
        rows=[]
        for row in table.findall('w:tr',WORD_NS):
            cells=[]
            for cell in row.findall('w:tc',WORD_NS):
                properties=cell.find('w:tcPr',WORD_NS)
                cells.append(dict(paragraphs=[numbers[id(p)] for p in cell.findall('.//w:p',WORD_NS)],
                                  properties_xml=ET.tostring(properties,encoding='unicode') if properties is not None else None))
            rows.append(cells)
        tables.append(dict(table_index=number,rows=rows))
    lists=[]
    for n,p in enumerate(nodes,1):
        numbering=p.find('w:pPr/w:numPr',WORD_NS)
        if numbering is not None:
            lists.append(dict(paragraph=n,numbering_xml=ET.tostring(numbering,encoding='unicode')))
    return dict(tables=tables,numbered_paragraphs=lists,
                note='Original Word layout references; table cells and list numbering require review before use.')


def candidate_references(row: dict, source: dict, catalog: list) -> list:
    title=lesson_title(row['lesson_heading'])
    if not title: return []
    options=[]
    for doc in catalog:
        if (doc['grade_level'],doc['series_code']) != (source['grade_level'],source['series_code']): continue
        target=lesson_title(Path(doc['relative_path']).stem)
        score=SequenceMatcher(None,title,target).ratio()
        if title==target or score>=0.70:
            options.append(dict(relative_path=doc['relative_path'],sha256=doc['sha256'],
                page_count=doc['page_count'],match_score=round(score,4),
                match_method='normalized_title' if title==target else 'title_similarity',
                status='candidate_only',pdf_pages=[],printed_pages=[]))
    return sorted(options,key=lambda d:(-d['match_score'],d['relative_path']))[:3]


def add_issue(unit: dict, code: str, severity: str, detail: str):
    if not any(i['code']==code for i in unit['issues']):
        unit['issues'].append(dict(code=code,severity=severity,detail=detail))


def classify(unit: dict):
    levels={i['severity'] for i in unit['issues']}
    unit['quality_group']='C' if 'error' in levels else 'B' if 'review' in levels else 'A'
    unit['structural_status']='failed' if 'error' in levels else 'passed'


def parse_question(row: dict, paragraphs: list, source: dict, catalog: list, layout: dict) -> dict:
    key=f"{row['document_key']}:p{row['heading_paragraph']}"
    unit=dict(key=key,id=local_id(key),document_key=row['document_key'],
              grade_level=source['grade_level'],series_code=source['series_code'],
              source_sha256=source['sha256'],source_relative_path=source['relative_path'],
              heading_paragraph=row['heading_paragraph'],end_paragraph=row['end_paragraph'],
              question_code=row['question_code'],topic_heading=row['topic_heading'],
              lesson_heading=row['lesson_heading'],topic_code=None,lesson_code=None,
              metadata_status='raw_word_headings_not_verified',processed_automatically=True,
              content_verification='not_verified',accepted_into_verified_dataset=False,
              source_alignment='not_checked',reference_candidates=candidate_references(row,source,catalog),
              context_candidates=[],issues=[],excluded_paragraphs=[],source_records=[],
              question=dict(content='',paragraphs=[],images=[]),solution=dict(content='',paragraphs=[],images=[]))
    preceding=paragraphs[:row['heading_paragraph']-1]
    section_start=next((i+1 for i in range(len(preceding)-1,-1,-1)
                        if BOUNDARY.match(preceding[i]['text'].strip())),0)
    preface=[]
    for p in preceding[section_start:]:
        if re.fullmatch(r'Câu\s+[A-Z]*\d+\s*[:.]?',p['text'].strip()): break
        if p['text'].strip() or p['images']: preface.append(deepcopy(p))
    unit['lesson_context']=preface
    if preface:
        add_issue(unit,'lesson_preface_context','review','Text/images before the first question are preserved as possible shared context, not assumed to be unrelated boilerplate.')
    spans=paragraphs[row['heading_paragraph']:row['end_paragraph']]
    part='question'; after_boundary=False; solution_markers=0; texts={'question':[],'solution':[]}
    seen={'question':set(),'solution':set()}
    for p in spans:
        n=p['paragraph']; raw=p['text']; stripped=raw.strip()
        unit['source_records'].append(deepcopy(p))
        if BOUNDARY.match(stripped): after_boundary=True
        reason=None
        if after_boundary: reason='next_section_heading_or_preface'
        elif NOISE.match(stripped) and not p['images']: reason='standalone_website_navigation'
        if reason:
            unit['excluded_paragraphs'].append(dict(paragraph=n,reason=reason)); continue
        if SOLUTION_LABEL.match(stripped):
            part='solution'; solution_markers+=1
            stripped=SOLUTION_LABEL.sub('',stripped,count=1).strip()
        elif QUESTION_LABEL.match(stripped):
            if part=='solution': add_issue(unit,'question_after_solution','error','A new question label appears after the answer boundary.')
            stripped=QUESTION_LABEL.sub('',stripped,count=1).strip()
        try: text=clean_text(stripped)
        except ValueError:
            text=stripped
            add_issue(unit,'invalid_control_character','error',f'Paragraph {n} contains unsupported control characters.')
        if text and text in seen[part] and not p['images']:
            unit['excluded_paragraphs'].append(dict(paragraph=n,reason='exact_repeated_paragraph_in_same_part'))
            continue
        unit[part]['paragraphs'].append(n)
        if text: texts[part].append(text); seen[part].add(text)
        unit[part]['images'].extend({**i,'paragraph':n} for i in p['images'])
    for kind in ['question','solution']:
        unit[kind]['content']='\n'.join(texts[kind])
        if not texts[kind] and not unit[kind]['images']:
            add_issue(unit,f'missing_{kind}','error',f'No {kind} text or image could be recovered from its source span.')
        if len(unit[kind]['content'])>1200:
            add_issue(unit,f'long_{kind}','review','Kept whole; needs semantic segmentation rather than character truncation.')
    if solution_markers!=1:
        add_issue(unit,'solution_boundary_count','error' if solution_markers==0 else 'review',f'Found {solution_markers} solution labels.')
    all_text=unit['question']['content']+'\n'+unit['solution']['content']
    if PLACEHOLDER.search(all_text):
        add_issue(unit,'placeholder_or_incomplete_text','review','Source contains a placeholder or generic instruction; check the actual exercise/answer.')
        if re.search(r'không (?:hiển thị|đọc được)|\[(?:phần câu hỏi|cần bổ sung)',all_text,re.I):
            add_issue(unit,'explicit_missing_content','error','Source explicitly reports unavailable content; do not chunk as a complete exercise.')
    if re.search(r'đáp án đúng là|lời giải chi tiết|[☑✔✓].*(?:đúng|sai)',unit['question']['content'],re.I):
        add_issue(unit,'possible_answer_in_question','review','Question contains answer-like text or marks; cannot certify no answer leakage.')
    if unit['question']['images'] or unit['solution']['images']:
        add_issue(unit,'image_content_and_placement','review','Bytes and anchors preserved; content, completeness and answer placement need visual review.')
    if re.search(r'\b(?:hình|bảng)\s+(?:dưới|sau|bên|[0-9])',unit['question']['content'],re.I) and not unit['question']['images']:
        add_issue(unit,'possible_missing_question_figure','review','Question references a figure/table but has no image anchor; check text table and PDF.')
    if re.search(r'(?:nào|gì) sau đây|các (?:lựa chọn|phương án) sau',unit['question']['content'],re.I) and not unit['question']['images']:
        if len(re.findall(r'(?:^|\s)(?:[A-Da-d][.)]|[1-9][.)]|[□☐])',unit['question']['content']))<2:
            add_issue(unit,'possible_missing_choices','review','A choice question has fewer than two detectable options; source review required.')
    if not unit['lesson_heading']:
        add_issue(unit,'missing_lesson','review','No lesson heading was found; lesson code remains null.')
    if not unit['reference_candidates']:
        add_issue(unit,'no_reference_candidate','review','No sufficiently similar PDF title in the same grade/series.')
    elif len(unit['reference_candidates'])>1 and unit['reference_candidates'][0]['match_score']==unit['reference_candidates'][1]['match_score']:
        add_issue(unit,'ambiguous_reference','review','Multiple equally matching PDF titles; none is treated as verified.')
    # Detect corruption, not normal Vietnamese accent variants. Never auto-replace these patterns.
    if re.search(r'�|[¦¬]|\b(?:trói|phôi|mòn hình|móy|chuội|còng|cóc|nút trỏi)\b|[|_]{2,}',all_text,re.I):
        add_issue(unit,'suspected_ocr','review','Known corruption pattern detected; no factual text replacement applied.')
    if re.search(r'loigiaihay\.com|Đánh giá\s*:',all_text,re.I):
        add_issue(unit,'inline_website_noise','review','Website text mixed with content was retained to avoid dropping meaningful text.')
    foreign=[name for code,name in GROUPS.items() if code!=source['series_code'] and fold(name) in fold(all_text)]
    if foreign: add_issue(unit,'conflicting_series_label','review','Another book series is named inside this source span.')
    if CONTEXT.search(all_text) or IMPLICIT_CONTEXT.search(all_text):
        add_issue(unit,'context_reference','review','A possible dependency must be resolved within this lesson before acceptance.')
    used=set(unit['question']['paragraphs']+unit['solution']['paragraphs'])
    unit['table_references']=[deepcopy(t) for t in layout['tables'] if any(
        used.intersection(cell['paragraphs']) for row_ in t['rows'] for cell in row_)]
    unit['list_references']=[deepcopy(p) for p in layout['numbered_paragraphs'] if p['paragraph'] in used]
    if unit['table_references'] or unit['list_references']:
        add_issue(unit,'table_or_list_layout','review','Original cell geometry/numbering preserved; verify logical reading order.')
    classify(unit)
    return unit


def resolve_dependencies(units: list, inventory: dict):
    by_lesson=defaultdict(list)
    for row in inventory['questions']:
        by_lesson[(row['document_key'],row['topic_heading'],row['lesson_heading'])].append(row)
    for u in units:
        text=u['question']['content']+'\n'+u['solution']['content']
        codes=sorted(set(m.upper() for m in CONTEXT.findall(text)))
        rows=by_lesson[(u['document_key'],u['topic_heading'],u['lesson_heading'])]
        for code in codes:
            targets=[r for r in rows if r['question_code'].upper()==code and r['heading_paragraph']!=u['heading_paragraph']]
            u['context_candidates'].append(dict(question_code=code,status='candidate_only' if len(targets)==1 else 'unresolved',
                targets=[dict(candidate_key=f"{r['document_key']}:p{r['heading_paragraph']}",
                              reviewed_unit_key=r['unit_key']) for r in targets]))
        if IMPLICIT_CONTEXT.search(text) or any(c['status']=='unresolved' for c in u['context_candidates']):
            add_issue(u,'unresolved_context','review','Do not use this question independently until its shared context is confirmed.')
        classify(u)


def duplicate_groups(units: list) -> list:
    groups=defaultdict(list)
    for u in units:
        content=[(kind,u[kind]['content'],[i['sha256'] for i in u[kind]['images']]) for kind in ['question','solution']]
        groups[digest(canonical(content))].append(u)
    duplicates=[]
    for checksum,group in sorted(groups.items()):
        if len(group)<2: continue
        duplicates.append(dict(fingerprint=checksum,unit_keys=[u['key'] for u in group],resolution='review_before_deduplication'))
        for u in group:
            add_issue(u,'duplicate_question_solution','review','Identical text and image hashes occur in another unit; retained with separate provenance.')
            classify(u)
    return duplicates


def make_chunks(units: list) -> list:
    chunks=[]
    for u in units:
        if u['quality_group']=='C': continue
        qid=local_id(u['key']+':question')
        for kind in ['question','solution']:
            chunks.append(dict(id=local_id(u['key']+':'+kind),source_document_id=local_id(u['document_key']),
                content_type=kind,content=u[kind]['content'],parent_question_id=qid if kind=='solution' else None,
                source_locator=dict(relative_path=u['source_relative_path'],sha256=u['source_sha256'],
                                    docx_paragraphs=u[kind]['paragraphs'],pdf_pages=[],printed_pages=[]),
                content_hash=digest(u[kind]['content'].encode('utf-8')),images=u[kind]['images'],
                metadata=dict(unit_key=u['key'],grade_level=u['grade_level'],series_code=u['series_code'],
                    topic_heading=u['topic_heading'],lesson_heading=u['lesson_heading'],question_code=u['question_code'],
                    topic_code=None,lesson_code=None,knowledge_unit_id=None,quality_group=u['quality_group'],
                    content_verification='not_verified',structural_status=u['structural_status'],
                    context_candidates=u['context_candidates'],lesson_context=u['lesson_context'],
                    ready_for_import=False,ready_for_retrieval=False),
                verification_status='needs_review',embedding=None))
    return chunks


def validate_staging(units: list, chunks: list, prepared: dict, inventory: dict, catalog: list,
                     layouts: dict | None=None) -> list:
    checks=[]
    def check(name,value): require(value,name); checks.append(name)
    unit_keys={u['key'] for u in units}; by_key={u['key']:u for u in units}; by_id={c['id']:c for c in chunks}
    expected={f"{r['document_key']}:p{r['heading_paragraph']}" for r in inventory['questions'] if r['review_status']=='not_reviewed'}
    check('all_unreviewed_headings_accounted',unit_keys==expected and len(unit_keys)==len(units))
    check('unique_nonempty_ids',len(by_id)==len(chunks) and all(c['id'] for c in chunks)
          and len({u['id'] for u in units})==len(units))
    check('scope_and_metadata',all(SCOPE[u['document_key']]==(u['grade_level'],u['series_code'])
          and u['lesson_code'] is None and u['topic_code'] is None for u in units))
    check('no_false_content_verification',all(not u['accepted_into_verified_dataset'] and u['content_verification']=='not_verified' for u in units)
          and all(c['verification_status']=='needs_review' and not c['metadata']['ready_for_retrieval']
                  and not c['metadata']['ready_for_import'] for c in chunks))
    asset_map={a['path']:a['sha256'] for a in prepared['assets']}
    for u in units:
        records={p['paragraph']:p for p in u['source_records']}
        originals=prepared['documents'][u['document_key']][u['heading_paragraph']:u['end_paragraph']]
        require(u['source_records']==originals,'Source records altered or truncated')
        require(all(p==prepared['documents'][u['document_key']][p['paragraph']-1] for p in u['lesson_context']),
                'Shared lesson context was altered')
        q=set(u['question']['paragraphs']);s=set(u['solution']['paragraphs']);ex={p['paragraph'] for p in u['excluded_paragraphs']}
        require(not (q&s or q&ex or s&ex) and q|s|ex==set(records),'Lost or overlapping paragraph assignment')
        for kind in ['question','solution']:
            expected_images=[{**i,'paragraph':n} for n in u[kind]['paragraphs'] for i in records[n]['images']]
            require(u[kind]['images']==expected_images,'Lost or mislinked image anchor')
            require(all(asset_map.get(i['path'])==i['sha256'] for i in expected_images),'Unresolved image asset')
            expected_lines=[]
            for n in u[kind]['paragraphs']:
                raw=records[n]['text'].strip()
                raw=QUESTION_LABEL.sub('',SOLUTION_LABEL.sub('',raw,count=1),count=1).strip()
                try: normalized=clean_text(raw)
                except ValueError: normalized=raw
                if normalized: expected_lines.append(normalized)
            require(u[kind]['content']=='\n'.join(expected_lines),'Content differs from its source paragraphs')
        first_boundary=next((p['paragraph'] for p in originals if BOUNDARY.match(p['text'].strip())),None)
        for omitted in u['excluded_paragraphs']:
            p=records[omitted['paragraph']];reason=omitted['reason']
            valid=False
            if reason=='next_section_heading_or_preface':
                valid=first_boundary is not None and p['paragraph']>=first_boundary
            elif reason=='standalone_website_navigation':
                valid=bool(NOISE.match(p['text'].strip())) and not p['images']
            elif reason=='exact_repeated_paragraph_in_same_part':
                text=QUESTION_LABEL.sub('',SOLUTION_LABEL.sub('',p['text'].strip(),count=1),count=1).strip()
                part='solution' if any(SOLUTION_LABEL.match(r['text'].strip()) for r in originals if r['paragraph']<=p['paragraph']) else 'question'
                valid=not p['images'] and any(clean_text(records[n]['text'].strip())==clean_text(p['text'].strip())
                    or clean_text(QUESTION_LABEL.sub('',SOLUTION_LABEL.sub('',records[n]['text'].strip(),count=1),count=1))==clean_text(text)
                    for n in u[part]['paragraphs'] if n<p['paragraph'])
            require(valid,'Unjustified paragraph exclusion')
        require(not u['question']['content'].strip().startswith('Lời giải'),'Solution boundary leaked into question')
        if layouts is not None:
            layout=layouts[u['document_key']];used=q|s
            require(u['table_references']==[t for t in layout['tables'] if any(
                used.intersection(cell['paragraphs']) for row_ in t['rows'] for cell in row_)], 'Table geometry reference changed')
            require(u['list_references']==[p for p in layout['numbered_paragraphs'] if p['paragraph'] in used],
                    'List numbering reference changed')
        for ref_ in u['reference_candidates']:
            matching=[d for d in catalog if d['relative_path']==ref_['relative_path'] and d['sha256']==ref_['sha256']]
            require(len(matching)==1 and (matching[0]['grade_level'],matching[0]['series_code'])==
                    (u['grade_level'],u['series_code']),'Cross-book reference candidate')
        for c in u['context_candidates']:
            for target in c['targets']:
                match=[r for r in inventory['questions'] if f"{r['document_key']}:p{r['heading_paragraph']}"==target['candidate_key']]
                require(len(match)==1 and all(match[0][k]==u[k] for k in ['document_key','topic_heading','lesson_heading']),
                        'Cross-lesson context candidate')
    checks.extend(['source_records_unchanged','all_paragraphs_accounted','question_solution_disjoint',
                   'part_text_matches_source','exclusions_have_valid_reasons',
                   'shared_context_source_matches',
                   'all_image_anchors_preserved','image_assets_resolve','reference_candidate_scope','context_candidate_scope'])
    eligible={u['key'] for u in units if u['quality_group']!='C'}
    check('exactly_one_question_and_solution_per_eligible_unit',all(
          Counter(c['content_type'] for c in chunks if c['metadata']['unit_key']==key)=={'question':1,'solution':1}
          for key in eligible) and {c['metadata']['unit_key'] for c in chunks}==eligible)
    check('solutions_link_to_same_question',all(c['parent_question_id'] in by_id and
          by_id[c['parent_question_id']]['content_type']=='question' and
          by_id[c['parent_question_id']]['metadata']['unit_key']==c['metadata']['unit_key']
          for c in chunks if c['content_type']=='solution'))
    check('whole_parts_without_truncation',all(c['content']==by_key[c['metadata']['unit_key']][c['content_type']]['content']
          and (c['content'] or c['images']) and c['content_hash']==digest(c['content'].encode('utf-8')) for c in chunks))
    check('chunk_provenance_metadata_context_and_images_match_unit',all(
          all(c['metadata'][field]==by_key[c['metadata']['unit_key']][field]
              for field in ['grade_level','series_code','topic_heading','lesson_heading','question_code',
                            'context_candidates','lesson_context','quality_group'])
          and c['metadata']['lesson_code'] is None and c['metadata']['knowledge_unit_id'] is None
          and c['source_locator']['relative_path']==by_key[c['metadata']['unit_key']]['source_relative_path']
          and c['source_locator']['sha256']==by_key[c['metadata']['unit_key']]['source_sha256']
          and c['source_locator']['docx_paragraphs']==by_key[c['metadata']['unit_key']][c['content_type']]['paragraphs']
          and c['source_locator']['pdf_pages']==[] and c['source_locator']['printed_pages']==[]
          and c['images']==by_key[c['metadata']['unit_key']][c['content_type']]['images'] for c in chunks))
    check('known_answer_risks_are_flagged',all(not re.search(r'đáp án đúng là|lời giải chi tiết',u['question']['content'],re.I)
          or any(i['code']=='possible_answer_in_question' for i in u['issues']) for u in units))
    return checks


def reference_catalog(source_root: Path, inventory_path: Path) -> list:
    """Bind the existing scoped PDF inventory to actual files, without claiming page review."""
    previous=read_json(inventory_path)
    catalog=[]
    for doc in previous['raw_pdfs']:
        relative='VBT/'+doc['relative_path']
        series=next((code for code,name in GROUPS.items() if doc['relative_path'].startswith(name+'/')),None)
        match=re.search(r'Lớp\s+([345])',doc['relative_path'])
        require(series is not None and match is not None,'Unknown source inventory group')
        grade=int(match.group(1))
        require(grade==3 or series=='CD','Reference outside the five-book scope')
        file=safe_local_path(source_root,relative)
        require(file.is_file() and digest(file.read_bytes())==doc['sha256'],f'Reference missing or changed: {relative}')
        catalog.append(dict(relative_path=relative,sha256=doc['sha256'],grade_level=grade,series_code=series,
            page_count=doc['pdf_page_count'],title=Path(relative).stem,
            content_verification='not_verified_by_batch',
            previous_text_probe=dict(pdf_page=doc.get('text_sample_pdf_page'),characters=doc.get('text_sample_chars'),
                                     inventory_date=previous['review_date'])))
    return catalog


def report_markdown(report: dict) -> str:
    lines=['# Kết quả xử lý tự động theo lô','',
        'Dữ liệu ứng viên để rà, không nhập chung vào Dataset_Cleaned.json. Nhóm A chỉ đạt các quy tắc cấu trúc đã kiểm tra; chưa xác minh nội dung với PDF/SGK.', '',
        '| Sách | Inventory Word | Đã đối chiếu và xuất | Đã rà nhưng giữ lại | Xử lý tự động mới | A | B | C | Tỷ lệ đã đối chiếu và xuất |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for b in report['books']:
        lines.append(f"| {b['document_key']} | {b['inventory_headings']} | {b['verified_exported_pairs']} | {b['reviewed_pending']} | {b['automatically_processed']} | {b['quality_groups'].get('A',0)} | {b['quality_groups'].get('B',0)} | {b['quality_groups'].get('C',0)} | {b['verified_inventory_percent']}% |")
    lines.extend(['','Tỷ lệ trên chỉ so với tiêu đề Word, không chứng minh đủ SGK/VBT gốc.','',
                  '## Dấu hiệu cần rà','', '| Mã | Số mục |','|---|---:|'])
    for code,count in sorted(report['issue_counts'].items()): lines.append(f'| {code} | {count} |')
    lines.extend(['','## Giới hạn','',*[f'- {item}' for item in report['limitations']],
                  '',f"Validation dữ liệu: {len(report['validation_checks'])} kiểm tra đạt; chưa xác nhận độ đúng kiến thức.",
                  'Thời gian thực thi và cache nằm trong batch_run_metrics.json; các số thời gian không thuộc dữ liệu xác định.',''])
    return '\n'.join(lines)


def batch_markdown(number: int, units: list) -> str:
    lines=[f'# Lô {number}: ứng viên chưa xác minh','',
           'A/B/C là kết quả phân loại tự động. Không dùng tài liệu này như dataset đã đối chiếu.','']
    for u in units:
        lines.extend([f"## {u['key']} — nhóm {u['quality_group']}",'',
                      f"{u['topic_heading']} / {u['lesson_heading']} / Câu {u['question_code']}",'',
                      f"Nguồn Word: `{u['source_relative_path']}`, đoạn {u['heading_paragraph']}–{u['end_paragraph']}.",''])
        for ref_ in u['reference_candidates']:
            lines.append(f"PDF cần đối chiếu (chưa xác minh trang): `{ref_['relative_path']}`.")
        for issue in u['issues']:lines.append(f"- {issue['code']}: {issue['detail']}")
        if u['lesson_context']:
            lines.extend(['','### Ngữ cảnh trước câu đầu bài — cần xác minh',''])
            for p in u['lesson_context']:lines.extend([f"Đoạn {p['paragraph']}: {p['text']}",''])
        for kind,label in [('question','Đề bài'),('solution','Lời giải')]:
            lines.extend(['',f'### {label}','',u[kind]['content'],''])
            for img in u[kind]['images']:
                lines.extend([f"![Ảnh gốc đoạn {img['paragraph']}](../../{img['path']})",''])
    return '\n'.join(lines)+'\n'


def run(base: Path=BASE, source_root: Path=DEFAULT_SOURCE_ROOT, batch_size: int=75,
        inventory_path: Path | None=None) -> dict:
    started=time.perf_counter(); timings={}; written=0; cache_hits=0; cache_misses=0
    require(1<=batch_size<=100,'Batch size must be between 1 and 100')
    manifest_path=base/'source_manifest.json'; selection_path=base/'review_selection.json'; output=base/'output'
    prepared_path=output/'Corpus_Prepared.json'; dataset_path=output/'Dataset_Cleaned.json'
    manifest=read_json(manifest_path);selection=read_json(selection_path);prepared=read_json(prepared_path)
    verified_dataset_hash=digest(dataset_path.read_bytes()); verified_dataset=read_json(dataset_path)
    require(prepared['manifest_sha256']==digest(manifest_path.read_bytes()) and
            prepared['selection_sha256']==digest(selection_path.read_bytes()),'Prepared corpus is stale; run prepare first')
    require(prepared['source_checksums']=={d['key']:d['sha256'] for d in manifest['documents']},'Manifest checksums differ')
    inventory=question_inventory(prepared['documents'],manifest,selection['units'])
    require(inventory==prepared['question_inventory'],'Question inventory differs from prepared corpus')
    require({d['key'] for d in manifest['documents'] if d['role']=='clean_input'}==set(SCOPE),'Expected exactly five Word inputs')
    inputs={}
    for doc in manifest['documents']:
        blob=safe_local_path(source_root,doc['relative_path']).read_bytes()
        require(digest(blob)==doc['sha256'],f"Source changed: {doc['relative_path']}")
        if doc['role']=='clean_input': inputs[doc['key']]=blob
    for asset in prepared['assets']:
        blob=safe_local_path(output,asset['path']).read_bytes()
        require(len(blob)==asset['size_bytes'] and digest(blob)==asset['sha256'],'Asset missing or changed')
    inventory_path=inventory_path or base.parent/'review_2026_10_15/source_inventory.json'
    catalog=reference_catalog(source_root,inventory_path)
    timings['verify_sources_and_assets_seconds']=round(time.perf_counter()-started,6)
    stage=output/'batch'; cache=stage/'cache'; stage.mkdir(parents=True,exist_ok=True)
    engine_hash=digest(Path(__file__).read_bytes()+Path(__file__).with_name('prepare_corpus.py').read_bytes()
                       +Path(__file__).with_name('corpus_inventory.py').read_bytes())
    all_units=[]; layouts={}; parse_start=time.perf_counter()
    for source in (d for d in manifest['documents'] if d['role']=='clean_input'):
        key=source['key'];rows=[r for r in inventory['questions'] if r['document_key']==key and r['review_status']=='not_reviewed']
        fingerprint=digest(canonical(dict(source=source,paragraphs=prepared['documents'][key],rows=rows,
                                          catalog=catalog,engine_hash=engine_hash,version=VERSION)))
        cache_path=cache/f'{key}.json'; cached=None
        if cache_path.exists():
            try:
                candidate=read_json(cache_path)
                if candidate['fingerprint']==fingerprint and candidate['payload_hash']==digest(canonical(candidate['payload'])):
                    cached=candidate['payload']
            except (ValueError,KeyError,TypeError): pass
        if cached is not None:
            cache_hits+=1; layout=cached['layout']; units=cached['units']
        else:
            cache_misses+=1;layout=docx_layout(inputs[key])
            units=[parse_question(row,prepared['documents'][key],source,catalog,layout) for row in rows]
            payload=dict(layout=layout,units=units)
            written+=write_changed(cache_path,dict(fingerprint=fingerprint,payload_hash=digest(canonical(payload)),payload=payload))
        layouts[key]=layout;all_units.extend(units)
    all_units.sort(key=lambda u:(u['grade_level'],list(SCOPE).index(u['document_key']),u['heading_paragraph']))
    resolve_dependencies(all_units,inventory);duplicates=duplicate_groups(all_units)
    chunks=make_chunks(all_units)
    timings['parse_classify_chunk_seconds']=round(time.perf_counter()-parse_start,6)
    checks=validate_staging(all_units,chunks,prepared,inventory,catalog,layouts)
    batches=[];batch_metrics=[]
    # Checkpoints contain whole exercises with explicit paired chunks; one bad item stays quarantined.
    for start in range(0,len(all_units),batch_size):
        checkpoint_started=time.perf_counter()
        units=all_units[start:start+batch_size];keys={u['key'] for u in units}
        subset=[c for c in chunks if c['metadata']['unit_key'] in keys]
        number=len(batches)+1;file=f'batches/batch_{number:03d}.json'
        # Reuse the same validator with a restricted inventory; source records and context remain full.
        partial=deepcopy(inventory)
        for row in partial['questions']:
            if row['review_status']=='not_reviewed' and f"{row['document_key']}:p{row['heading_paragraph']}" not in keys:
                row['review_status']='not_in_this_batch'
        batch_checks=validate_staging(units,subset,prepared,partial,catalog,layouts)
        payload=dict(batch_number=number,purpose='unverified_review_candidates',units=units,chunks=subset,
                     quality_groups=dict(sorted(Counter(u['quality_group'] for u in units).items())),validation_checks=batch_checks)
        encoded=canonical(payload);written+=write_changed(stage/file,encoded)
        markdown_file=file.replace('.json','.md')
        written+=write_changed(stage/markdown_file,batch_markdown(number,units).encode('utf-8'))
        batches.append(dict(batch_number=number,file=file,sha256=digest(encoded),units=len(units),
                            markdown_file=markdown_file,quality_groups=payload['quality_groups'],
                            checks_passed=len(batch_checks),checks_failed=0))
        batch_metrics.append(dict(batch_number=number,items=len(units),
                                  validation_and_checkpoint_seconds=round(time.perf_counter()-checkpoint_started,6)))
    exported=Counter(c['metadata']['grade_level'].__str__()+':'+c['metadata']['series_code']
                     for c in verified_dataset['rag_chunks'] if c['content_type']=='question')
    books=[]
    for b in inventory['books']:
        key=b['document_key']; own=[u for u in all_units if u['document_key']==key]
        accepted=exported[f"{b['grade_level']}:{b['series_code']}"]
        books.append(dict(document_key=key,inventory_headings=b['question_headings'],
            previously_selected=b['selected_questions'],verified_exported_pairs=accepted,
            reviewed_pending=b['needs_review_questions'],automatically_processed=len(own),
            quality_groups=dict(sorted(Counter(u['quality_group'] for u in own).items())),
            awaiting_content_verification=len(own)+b['needs_review_questions'],
            verified_inventory_percent=round(accepted/b['question_headings']*100,2),complete_book=False))
    report=dict(schema_version=1,corpus_id=manifest['corpus_id'],status='partial_content_review',
        summary=dict(inventory_headings=sum(b['question_headings'] for b in inventory['books']),
            automatically_processed_new=len(all_units),previously_selected=len(selection['units']),
            verified_exported_pairs=sum(exported.values()),reviewed_pending=sum(b['needs_review_questions'] for b in inventory['books']),
            awaiting_content_verification=len(all_units)+sum(b['needs_review_questions'] for b in inventory['books']),
            quality_groups=dict(sorted(Counter(u['quality_group'] for u in all_units).items())),
            candidate_chunks=len(chunks),verified_dataset_chunks=len(verified_dataset['rag_chunks']),
            verified_content_types=verified_dataset['summary']['content_types'],new_content_verified_by_batch=0,
            permanent_rejections=0,duplicate_groups=len(duplicates)),
        definitions=dict(A='No anomaly detected by implemented structural rules; content remains unverified.',
                         B='Potential content, OCR, figure, reference, dependency or layout issue requires review.',
                         C='Cannot form a complete reliable question/solution pair; quarantined, not chunked.'),
        books=books,issue_counts=dict(sorted(Counter(i['code'] for u in all_units for i in u['issues']).items())),
        batches=batches,validation_checks=checks,source_catalog=catalog,duplicate_groups=duplicates,
        reviewed_pending=[dict(key=u['key'],reason=u['defer_reason']) for u in selection['units'] if u['review_status']=='needs_review'],
        input_hashes=dict(manifest=digest(manifest_path.read_bytes()),selection=digest(selection_path.read_bytes()),
                          prepared=digest(prepared_path.read_bytes()),verified_dataset=verified_dataset_hash,engine=engine_hash),
        limitations=['A/B/C classifies implemented checks, not factual correctness or source authenticity.',
                     'All new candidates remain outside Dataset_Cleaned.json; no automatic approval.',
                     'PDF title matches are candidates only. No PDF/printed page or lesson code is invented.',
                     'Original images/tables/list anchors are retained; visual answer leakage remains a review task.',
                     'Existing SGK excerpts are unchanged; remaining SGK theory still needs source transcription/review.',
                     'Inventory counts are Word headings, not proof of complete original books.',
                     'No database changes, embeddings, retrieval, paid APIs or Word rendering.'])
    candidate_dataset=dict(schema_version=1,corpus_id=manifest['corpus_id'],purpose='unverified_review_candidates',
        verification_status='needs_review',ready_for_import=False,ready_for_retrieval=False,
        source_documents=[d for d in manifest['documents'] if d['role']=='clean_input'],
        chunks=chunks,chunk_knowledge_map=[],original_layout=layouts,
        asset_base_relative_path='..',asset_note='Image paths resolve relative to the parent output directory.',
        summary=report['summary'])
    written+=write_changed(stage/'Dataset_Candidates.json',candidate_dataset)
    written+=write_changed(stage/'quality_report.json',report)
    written+=write_changed(stage/'QUALITY_REPORT.md',report_markdown(report).encode('utf-8'))
    batch_for_key={u['key']:batches[index//batch_size]['file'] for index,u in enumerate(all_units)}
    queue=dict(purpose='review_queue_only',entries=[dict(key=u['key'],quality_group=u['quality_group'],
        document_key=u['document_key'],heading_paragraph=u['heading_paragraph'],question_code=u['question_code'],
        topic_heading=u['topic_heading'],lesson_heading=u['lesson_heading'],issues=u['issues'],
        reference_candidates=u['reference_candidates'],context_candidates=u['context_candidates'],
        batch_file=batch_for_key[u['key']])
        for u in sorted(all_units,key=lambda u:('ABC'.index(u['quality_group']),u['grade_level'],u['document_key'],u['heading_paragraph']))])
    written+=write_changed(stage/'review_queue.json',queue)
    require(digest(dataset_path.read_bytes())==verified_dataset_hash,'Verified dataset changed during staging')
    timings['total_seconds']=round(time.perf_counter()-started,6)
    metrics=dict(status='passed',timings=timings,cache_hits=cache_hits,cache_misses=cache_misses,
                 deterministic_files_written=written,batches=len(batches),items=len(all_units),
                 batch_metrics=batch_metrics,verified_dataset_unchanged=True,checks_passed=len(checks),checks_failed=0)
    write_changed(stage/'batch_run_metrics.json',metrics)
    print(json.dumps(dict(summary=report['summary'],metrics=metrics),ensure_ascii=False))
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',type=Path,default=BASE)
    parser.add_argument('--source-root',type=Path,default=DEFAULT_SOURCE_ROOT)
    parser.add_argument('--batch-size',type=int,default=75)
    parser.add_argument('--source-inventory',type=Path)
    args=parser.parse_args()
    try:
        run(args.base,args.source_root,args.batch_size,args.source_inventory)
    except (ValueError,OSError,KeyError,TypeError) as exc:
        write_changed(args.base/'output/batch/batch_run_metrics.json',dict(status='failed',error=str(exc)))
        raise


if __name__=='__main__': main()
