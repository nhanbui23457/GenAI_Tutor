"""Validate and present explicit Stage 2 editorial judgments; never infer roles."""
from collections import Counter
from copy import deepcopy
from itertools import combinations

from prepare_rag_mapping import require
from audit_rag_mapping import sha256

QUALITY_INPUT = 'backend/rag/week5/mapping_quality_review.json'
DECISIONS_INPUT = 'backend/rag/week5/stage2_review_decisions.json'


def index_unique(rows, key, label):
    result = {r[key]:r for r in rows}
    require(len(result) == len(rows), f'Duplicate {label}')
    return result


def assert_pending(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key == 'selected_role':
                require(item is None, 'Quality review cannot select an approved role')
            if key == 'decision':
                require(item == 'needs_review', 'Quality review cannot approve a decision')
            if key == 'applied':
                require(item is False, 'Quality decisions must remain unapplied')
            if key == 'review_status':
                require(item == 'needs_review', 'Mapping review status must remain needs_review')
            if key == 'ready_for_import':
                require(item is False, 'Quality review cannot authorize import')
            assert_pending(item)
    elif isinstance(value, list):
        for item in value:
            assert_pending(item)


def validate_owner_decisions(record, rows, groups, quality, data):
    """Policy/wording approval is deliberately separate from mapping approval."""
    require(record and record['version'] == 1, 'Owner decision record is required')
    assert_pending(record)
    require(record['status'] == 'needs_review' and record['mapping_status'] == 'mapping_not_approved',
            'Owner policy decisions cannot approve mappings')
    require(record['dataset_sha256'] == data['input_sha256']['backend/rag/week3/output/Dataset_MVP_Cleaned.json'],
            'Decision dataset snapshot changed')
    definitions = {g['proposal_key']:g for g in groups}
    by_id = {r['chunk_id']:r for r in rows}
    require(set(record['prior_definition_keys']) == set(definitions), 'Decision KU inventory changed')
    require(set(record['prior_chunk_candidates']) == set(by_id) == set(record['prior_roles']),
            'Decision baseline must cover all 653 chunks')
    decisions = index_unique(record['definition_decisions'], 'proposal_key', 'owner KU decision')
    require(len(decisions) == 12, 'Expected twelve owner KU decisions')
    replacements = {k:d for k,d in decisions.items() if d['proposal_definition_updated']}
    require(set(replacements) == {'g3-desktop','g3-human-processing','g4-slides'}, 'Only three definition replacements authorized')
    for key, d in decisions.items():
        require(d['classification'] == ('approved_definition' if key in replacements else 'approved_policy'),
                'Invalid owner definition classification')
        require(d['mapping_status'] == 'mapping_not_approved' and d['database_changed'] is False,
                'Definition approval cannot change database or approve mappings')
        require(d['effective_objective'] == definitions[key]['learning_objective'], 'Owner objective differs from proposal')
        if key not in replacements:
            require(d['previous_objective'] == d['effective_objective'], 'Retained definition was changed')
        require(set(d['affected_chunk_ids']) == set(definitions[key]['applies_to_chunk_ids']), 'Owner definition scope changed')
    require(decisions['g3-slides']['resolution'] == 'retain_separate_ku_cancel_merge' and
            decisions['g3-slides']['merge_cancelled'] is True, 'Cancelled merge must remain cancelled')
    require(decisions['g5-organize']['resolution'] == 'retain_draft_pending_evidence' and
            decisions['g5-organize']['evidence_status'] == 'pending_evidence', 'Organize evidence must stay pending')
    policy = record['role_policy']
    require(policy['classification'] == 'approved_policy' and policy['primary_required'] is False and
            policy['question_solution_independent'] is True and policy['role_proposals_are_mapping_approval'] is False,
            'Role policy cannot force primary, inherit roles or approve mappings')
    for field, target in [('primary','primary'),('supporting','supporting'),('null','null_policy')]:
        require(policy[field] == quality['role_policy'][target], 'Role policy text differs from owner record')
    generic = record['generic_solution_policy']
    ids = {c['chunk_id'] for c in quality['unmapped_chunk_cases'] if c['new_evidence'] is None}
    require(set(generic['chunk_ids']) == ids and len(ids) == 6 and generic['classification'] == 'approved_policy',
            'Generic solution policy scope changed')
    require(generic['preserve_source_and_parent'] is True and generic['independent_ku_allowed'] is False and
            generic['standalone_student_guidance_allowed'] is False and generic['retrieval_implemented'] is False,
            'Generic solution policy cannot create standalone guidance or retrieval')
    require(all(not by_id[cid]['proposed_keys'] and by_id[cid]['parent_question_id'] in by_id[cid]['context_chunk_ids']
                for cid in ids), 'Generic solution KU/parent changed')
    handling = record['content_handling']
    require(handling['classification'] == 'approved_policy' and handling['source_edits_allowed'] is False,
            'Content policy cannot edit source')
    require(len(handling['groups']) == 10, 'Expected ten cautious handling groups')
    cases = index_unique([c for g in handling['groups'] for c in g['cases']], 'chunk_id', 'content handling case')
    require(set(cases) == {h['chunk_id'] for h in quality['additional_content_holds']} and len(cases) == 12,
            'Twelve content holds must remain explicitly scoped')
    for cid, case in cases.items():
        require(case['content_sha256'] == by_id[cid]['content_sha256'] and
                case['parent_question_id'] == by_id[cid]['parent_question_id'], 'Content handling snapshot changed')
    caps = record['caps_shift']
    require(caps['classification'] == 'pending_evidence' and caps['content_objective_classification'] == 'approved_definition' and
            caps['ku_creation_authorized'] is False and caps['mapping_authorized'] is False,
            'Caps/Shift objective agreement cannot create KU or mapping')
    require(set(caps['chunk_ids']) == {c['chunk_id'] for c in quality['unmapped_chunk_cases'] if c['new_evidence']},
            'Caps/Shift scope changed')
    require(all(not by_id[cid]['proposed_keys'] for cid in caps['chunk_ids']), 'Caps/Shift must remain unmapped')
    evidence = index_unique(caps['evidence'], 'evidence_id', 'Shift evidence')
    require({key:e['document_key'] for key,e in evidence.items()} ==
            {'SHIFT-SGK-3':'sgk-ctst3','CAPS-SGK-4':'sgk-cd4','SHIFT-VBT-WEB-4':'pdf-cd4-e-b2xxx'},
            'Shift evidence must distinguish selected grade-3 SGK, grade-4 SGK and VBT web solution')
    docs = {d['key']:d for d in data['manifest']['documents']}
    for e in caps['evidence']:
        doc, row = docs[e['document_key']], by_id[e['chunk_id']]
        require(e['source_sha256'] == doc['sha256'] and e['content_sha256'] == row['content_sha256'], 'Shift evidence checksum mismatch')
        require(e['source_type'] == ('sgk' if e['document_key'].startswith('sgk-') else 'printed_web_solution_page'),
                'Shift evidence cannot relabel a VBT web solution as SGK')
        require(e['visually_checked'] is True and all(1 <= page <= doc['page_count'] for page in e['pdf_pages']),
                'Shift evidence visual/page scope invalid')
        pages = {page for ref in row['reference_checks'] if ref['document_key']==e['document_key'] for page in ref['pdf_pages']}
        # Page 32 repeats Caps Lock on the following SGK page, already in the visual evidence record.
        if e['evidence_id'] == 'CAPS-SGK-4': pages.update(quality['caps_lock_evidence']['pdf_pages'])
        require(set(e['pdf_pages']) <= pages, 'Shift evidence is outside reviewed source pages')


def apply_review(rows, groups, quality, data, owner_decisions):
    """Attach per-KU roles from a pinned editorial input, failing closed on drift.

    Candidate counts, content_type and question roles are never role evidence.
    Missing/stale individual assessments produce null roles with a reason.
    Malformed/approved assessments and broken SGK evidence reject the report.
    """
    require(quality and quality['version'] == 1, 'Current quality review input is required')
    require(quality['decision'] == 'needs_review' and quality['ready_for_import'] is False,
            'Quality review cannot authorize import')
    assert_pending(quality)
    validate_owner_decisions(owner_decisions, rows, groups, quality, data)
    reviewed = index_unique(quality['role_reviews'], 'chunk_id', 'role review')
    definitions = {g['proposal_key']:g for g in groups}
    by_id = {r['chunk_id']:r for r in rows}
    source_chunks = {c['id']:c for c in data['dataset']['rag_chunks']}
    require(set(reviewed) <= set(by_id), 'Role review includes non-MVP chunks')
    def_reviews = index_unique(quality['definition_reviews'], 'proposal_key', 'definition review')
    owner_definitions = {d['proposal_key']:d for d in owner_decisions['definition_decisions']}
    require(set(def_reviews) == set(definitions), 'Quality review must cover 56 new and 3 seed KUs')
    for key, d in def_reviews.items():
        require(d['current_objective'] == definitions[key]['learning_objective'], 'Stale definition quality review')
        require(set(d['affected_chunk_ids']) == set(definitions[key]['applies_to_chunk_ids']),
                'Definition quality scope changed')
        require(d['action_proposal'] in ('keep','merge','revise_definition','definition_updated','needs_review'), 'Invalid KU resolution')
        require(d['catalog_id_changed'] is False, 'Quality review cannot change catalog identity')
        if key in owner_definitions:
            expected = 'definition_updated' if owner_definitions[key]['proposal_definition_updated'] else 'keep'
            require(d['action_proposal'] == expected and d['merge_into_existing_key'] is None and d['draft_objective'] is None,
                    'Quality resolution contradicts owner definition decision or revives cancelled merge')
        if d['action_proposal'] == 'merge':
            require(d['merge_into_existing_key'] in definitions, 'Unknown merge target')
    findings = index_unique(quality['definition_findings'], 'finding_id', 'definition finding')
    require({k for f in findings.values() for k in f['proposal_keys']} == set(definitions),
            'Comparison families must cover all KUs')
    for f in findings.values():
        require(set(f['affected_chunk_ids']) == {cid for key in f['proposal_keys']
                                               for cid in definitions[key]['applies_to_chunk_ids']},
                'Finding chunk scope mismatch')
        require(set(f['example_chunk_ids']) <= set(f['affected_chunk_ids']), 'Unscoped finding example')
        require(all(cid in source_chunks and source_chunks[cid]['content_type'] not in ('question','solution')
                    for cid in f['sgk_anchor_chunk_ids']), 'Finding must cite selected SGK chunks')

    for row in rows:
        assessment = reviewed.get(row['chunk_id'])
        # The old scalar is intentionally always null: a role belongs to a
        # chunk-KU link, not to an entire multi-objective chunk.
        row['role_proposal'] = None
        row['selected_role'] = None
        row['review_status'] = 'needs_review'
        row['knowledge_unit_roles'] = []
        current = assessment is not None
        if assessment:
            require(assessment['inherited_from_pair'] is False, 'Roles cannot be inherited from question/solution')
            require(bool(assessment['independent_review_note'].strip()), 'Role review needs independent reasoning')
            links = index_unique(assessment['links'], 'proposal_key', 'role link')
            require(set(links) == set(assessment['reviewed_proposed_keys']), 'Reviewed role link coverage mismatch')
            require(all(l['role_proposal'] in (None,'primary','supporting') for l in links.values()), 'Invalid role proposal')
            require(sum(l['role_proposal']=='primary' for l in links.values()) <= 1, 'At most one primary KU per chunk')
            if assessment['context_dependence'] in ('answer_code_requires_context','practice_instruction_requires_question'):
                require(all(l['role_proposal'] is None for l in links.values()), 'Answer codes/practice instructions have no independent role evidence')
            current = (assessment['content_sha256'] == row['content_sha256'] and
                       assessment['chunk_id'] == row['chunk_id'] and assessment['unit_key'] == row['unit_key'] and
                       assessment['content_type'] == row['content_type'] and
                       assessment['own_evidence_quote'] == row['full_content'] and
                       assessment['reviewed_proposed_keys'] == row['proposed_keys'])
            context = index_unique(assessment['context_evidence'], 'chunk_id', 'context evidence')
            current = current and set(context) == set(row['context_chunk_ids'])
            current = current and all(cid in by_id and e['content_sha256'] == by_id[cid]['content_sha256']
                                      for cid,e in context.items())
            current = current and assessment['image_evidence'] == [
                {'owner_chunk_id':im['owner_chunk_id'],'sha256':im['sha256']} for im in row['images_including_context']]
            for key, link in links.items():
                require(key in definitions and bool(link['reason'].strip()), 'Role needs a known KU and rationale')
                require(link['sgk_evidence'], 'Role needs SGK evidence, not candidate cardinality')
                current = current and link['objective_sha256'] == sha256(definitions[key]['learning_objective'].encode())
                for anchor in link['sgk_evidence']:
                    c = source_chunks.get(anchor['chunk_id'])
                    require(c is not None and c['content_type'] not in ('question','solution') and
                            c['metadata']['grade_level'] == row['grade_level'], 'Role SGK anchor type/grade mismatch')
                    require(anchor['content_sha256'] == sha256(c['content'].encode()) and
                            anchor['reference_checks'] == c['metadata']['reference_checks'], 'Stale role SGK evidence')
                if link['role_proposal'] == 'supporting':
                    require(any(l['role_proposal']=='primary' for l in links.values()),
                            'Supporting proposal needs an explicit main objective in this review policy')
        if current:
            row['knowledge_unit_roles'] = deepcopy(assessment['links'])
            row['role_review_status'] = 'evidence_checked_editorial_proposal'
            row['role_review_reason'] = assessment['independent_review_note']
            row['context_dependence'] = assessment['context_dependence']
        else:
            reason = ('Chưa có đánh giá vai trò riêng cho chunk này.' if assessment is None else
                      'Đánh giá vai trò đã lỗi thời do nội dung, ứng viên KU, objective, ảnh hoặc ngữ cảnh thay đổi; cần đọc lại.')
            row['knowledge_unit_roles'] = [{'proposal_key':key,'role_proposal':None,'selected_role':None,
                                           'reason':reason,'decision':'needs_review','review_status':'needs_review'} for key in row['proposed_keys']]
            row['role_review_status'] = 'missing_review' if assessment is None else 'stale_review'
            row['role_review_reason'] = reason
            row['context_dependence'] = 'undetermined'
        row['context_dependent'] = row['context_dependence'] not in ('self_contained_target','objective_gap','boundary_pending')

    cases = index_unique(quality['unmapped_chunk_cases'], 'chunk_id', 'unmapped case')
    require(set(cases) == {r['chunk_id'] for r in rows if not r['proposed_keys']}, 'Quality review must cover all eight unmapped chunks')
    for cid, case in cases.items():
        row = by_id[cid]
        require(case['content_sha256'] == row['content_sha256'] and
                case['parent_question_id'] == row['parent_question_id'] and
                case['context_chunk_ids'] == row['context_chunk_ids'], 'Unmapped case evidence changed')
        require(case['proposed_ku_key'] is None and case['role_proposal'] is None, 'Unmapped cases cannot invent a KU/role')
        row['quality_resolution'] = deepcopy(case)
        if case['new_evidence']:
            row['previous_no_ku_reason'] = row['no_ku_reason']
            row['no_ku_reason'] = 'caps_shift_objective_agreed_ku_mapping_not_authorized'
    caps = quality['caps_lock_evidence']
    book = next(d for d in data['manifest']['documents'] if d['key']==caps['document_key'])
    require(caps['document_key']=='sgk-cd4' and caps['source_sha256']==book['sha256'] and
            caps['pdf_pages']==[31,32] and caps['printed_pages']==[30,31], 'Caps Lock evidence source/page mismatch')
    require(caps['caps_lock_supported'] is True and caps['shift_supported_on_these_pages'] is False,
            'Current visual evidence supports Caps Lock but not Shift on PDF 31-32')
    for hold in quality['additional_content_holds']:
        require(hold['chunk_id'] in by_id and not any(l['role_proposal'] for l in by_id[hold['chunk_id']]['knowledge_unit_roles']),
                'Content hold cannot carry a role proposal')

    has_role = lambda row, role: any(l['role_proposal']==role for l in row['knowledge_unit_roles'])
    summary = {'chunks_reviewed':len(reviewed), 'primary_chunks':sum(has_role(r,'primary') for r in rows),
               'supporting_chunks':sum(has_role(r,'supporting') for r in rows),
               'supporting_links':sum(l['role_proposal']=='supporting' for r in rows for l in r['knowledge_unit_roles']),
               'chunks_without_role_proposal':sum(not any(l['role_proposal'] for l in r['knowledge_unit_roles']) for r in rows),
               'partially_unresolved_chunks':sum(any(l['role_proposal'] for l in r['knowledge_unit_roles']) and
                                                 any(l['role_proposal'] is None for l in r['knowledge_unit_roles']) for r in rows),
               'context_dependent_chunks':sum(r['context_dependent'] for r in rows),
               'code_only_solution_chunks':sum(r['context_dependence']=='answer_code_requires_context' for r in rows),
               'missing_or_stale_role_reviews':sum(r['role_review_status']!='evidence_checked_editorial_proposal' for r in rows),
               'new_ku_definitions_reviewed':sum('existing_catalog_record' not in g for g in groups),
               'seed_ku_definitions_reviewed':sum('existing_catalog_record' in g for g in groups),
               'definition_actions':dict(Counter(d['action_proposal'] for d in def_reviews.values())),
               'approved_roles':0}
    for g in groups:
        links = [l for r in rows for l in r['knowledge_unit_roles'] if l['proposal_key']==g['proposal_key']]
        g['role_proposal_counts'] = {role:sum(l['role_proposal']==role for l in links) for role in ('primary','supporting',None)}
        # JSON object keys must remain strings, including the unresolved bucket.
        g['role_proposal_counts']['unresolved'] = g['role_proposal_counts'].pop(None)
        g['quality_recommendation'] = deepcopy(def_reviews[g['proposal_key']])

    overlaps=[]
    exact=[]
    for a,b in combinations(groups,2):
        shared=sorted(set(a['applies_to_chunk_ids']) & set(b['applies_to_chunk_ids']))
        if shared: overlaps.append({'keys':[a['proposal_key'],b['proposal_key']],'shared_chunk_ids':shared})
        if ' '.join(a['learning_objective'].casefold().split()) == ' '.join(b['learning_objective'].casefold().split()):
            exact.append([a['proposal_key'],b['proposal_key']])
    after = {'primary_chunks':summary['primary_chunks'], 'supporting_chunks':summary['supporting_chunks'],
             'null_chunks':summary['chunks_without_role_proposal'],
             'null_links':sum(l['role_proposal'] is None for r in rows for l in r['knowledge_unit_roles']),
             'multi_ku_chunks':sum(len(r['proposed_keys'])>1 for r in rows),
             'unmapped_chunks':sum(not r['proposed_keys'] for r in rows)}
    changes = []
    for row in rows:
        for link in row['knowledge_unit_roles']:
            previous = owner_decisions['prior_roles'][row['chunk_id']].get(link['proposal_key'])
            if previous != link['role_proposal']:
                changes.append({'chunk_id':row['chunk_id'],'proposal_key':link['proposal_key'],
                                'before':previous,'after':link['role_proposal'],'reason':link['reason']})
    return {'version':quality['version'],'decision':'needs_review','ready_for_import':False,
            'owner_decisions':deepcopy(owner_decisions),
            'mapping_comparison':{'before':owner_decisions['before_counts'],'after':after,'role_changes':changes,
                                  'candidate_sets_unchanged':all(r['proposed_keys']==owner_decisions['prior_chunk_candidates'][r['chunk_id']] for r in rows)},
            'method':quality['method'],'role_policy':quality['role_policy'],'summary':summary,
            'programmatic_checks':{'objective_pairs_compared':len(groups)*(len(groups)-1)//2,
                                   'exact_text_objective_duplicates':exact,'shared_chunk_pairs':overlaps,
                                   'meaning':'String equality and shared IDs are triage signals, not semantic duplicate judgments.'},
            'definition_findings':deepcopy(list(findings.values())), 'definition_reviews':deepcopy(list(def_reviews.values())),
            'unmapped_chunk_cases':deepcopy(list(cases.values())), 'caps_lock_evidence':deepcopy(caps),
            'additional_content_holds':deepcopy(quality['additional_content_holds']),
            'review_limits':['Chương trình kiểm tra ID/hash, snapshot objective/SGK/context/ảnh, tối đa một primary và trạng thái chờ duyệt.',
                             'Chính sách và ba định nghĩa đã được chủ nội dung duyệt; từng liên kết KU–chunk, vai trò và catalog vẫn chưa phê duyệt.',
                             'Lượt cập nhật chỉ rà 44 chunk chịu ảnh hưởng của ba objective và một ví dụ hủy gộp; xem trực quan trang SGK/VBT liên quan Shift, không tuyên bố rà lại mọi PDF.',
                             'Không dùng KU V1 hoặc NotebookLM cũ; những trích dẫn lịch sử trong hồ sơ cũ không phải căn cứ của đánh giá chất lượng này.']}


def markdown(report):
    if 'quality_review' not in report:
        return '# Chất lượng mapping Chặng 2\n\nKiểm tra chưa đạt: '+str(report.get('error',report.get('integrity_status')))+'\n'
    q=report['quality_review']; s=q['summary']; owner=q['owner_decisions']; comparison=q['mapping_comparison']
    lines=['# Chất lượng mapping — Tuần 5 Chặng 2', '',
           'Ngày 24/10/2026. 653 chunk / 5 nhóm MVP giữ nguyên. **needs_review; ready_for_import=false; dừng Chặng 2.**', '',
           '## Logic vai trò đã sửa', '',
           'Bỏ suy luận một ứng viên = primary. Vai trò nằm ở từng `knowledge_unit_roles[]`, đọc từ đánh giá riêng có hash/nội dung, objective, căn cứ SGK và ngữ cảnh. '
           '`role_proposal` ở cấp chunk luôn null; mọi `selected_role` vẫn null. Thiếu hoặc lỗi thời đánh giá → null kèm lý do; không kế thừa question → solution.',
           'Schema chỉ quy định tối đa một primary/chunk và nhiều supporting, không bắt mọi chunk có KU. '
           'Chính sách đã được chủ nội dung duyệt: primary là mục tiêu chính chunk trực tiếp dạy/kiểm tra; supporting là kiến thức hỗ trợ; '
           'null khi thiếu bằng chứng, không phù hợp hoặc chưa xác định mục tiêu nổi trội. Không ép primary. '
           'Chấp thuận chính sách không phê duyệt bất kỳ liên kết KU–chunk nào.', '',
           '| Kết quả đề xuất | Số chunk |', '|---|---:|',
           f"| Có primary có căn cứ | {s['primary_chunks']} |",
           f"| Có supporting có căn cứ (giao với hàng primary) | {s['supporting_chunks']} |",
           f"| Chưa đủ căn cứ đề xuất bất kỳ vai trò nào | {s['chunks_without_role_proposal']} |",
           f"| Có vai trò nhưng còn liên kết KU chưa phân hạng | {s['partially_unresolved_chunks']} |",
           f"| Solution chỉ mã ghép/nhãn Đ–S/vị trí, phụ thuộc ngữ cảnh | {s['code_only_solution_chunks']} |",
           f"| Đã phê duyệt | {s['approved_roles']} |", '',
           'Primary/supporting không biểu thị độ đúng của lời giải. Lời giải giải thích rõ có thể là primary; '
           'mã đáp án và lời nhắc tự thực hành không nhận vai trò độc lập. Nhóm đa mục tiêu ngang nhau giữ null.', '',
           '## Rà 56 KU mới và 3 KU seed', '',
           'Không phát hiện mục tiêu trùng nguyên văn bằng kiểm tra chuỗi. Điều này không chứng minh hết trùng nghĩa. '
           '18 nhóm so sánh chuyên môn dưới đây bao phủ cả 59 định nghĩa; không thay catalog hoặc mã/UUID.',
           f"Hồ sơ hiện hành: {s['definition_actions'].get('keep',0)} giữ, {s['definition_actions'].get('definition_updated',0)} đã thay định nghĩa ở tầng đề xuất, "
           f"{s['definition_actions'].get('merge',0)} phương án gộp. 47/11/1 là mốc lịch sử; không áp dụng cho phiên bản này.", '',
           '## 12 quyết định KU đã phản ánh', '',
           '| KU | Quyết định của chủ nội dung | Phê duyệt mapping |', '|---|---|---|']
    labels={'replace_proposal_definition':'Thay đúng nguyên văn định nghĩa đã duyệt trong hồ sơ đề xuất',
            'retain_current_objective':'Giữ nguyên current_objective, không áp dụng bản chỉnh cũ',
            'retain_draft_pending_evidence':'Giữ định nghĩa cũ ở mức dự thảo; Move to/Copy to/Delete chờ chứng cứ',
            'retain_separate_ku_cancel_merge':'Giữ KU riêng; hủy phương án gộp vào G3_F_01'}
    for decision in owner['definition_decisions']:
        lines.append(f"| `{decision['proposal_key']}` | {labels[decision['resolution']]} | Chưa duyệt |")
    lines += ['', 'Ba định nghĩa thay thế:', '']
    for decision in owner['definition_decisions']:
        if decision['proposal_definition_updated']:
            lines.append(f"- **{decision['proposal_key']}**: {decision['effective_objective']}")
    lines += ['', '## Mapping trước/sau', '', '| Số lượng | Trước | Sau |', '|---|---:|---:|']
    for key,label in [('primary_chunks','Chunk có primary'),('supporting_chunks','Chunk có supporting (giao primary)'),
                      ('null_chunks','Chunk chưa có vai trò'),('null_links','Liên kết KU có vai trò null'),
                      ('multi_ku_chunks','Chunk nhiều KU'),('unmapped_chunks','Chunk chưa có KU')]:
        lines.append(f"| {label} | {comparison['before'][key]} | {comparison['after'][key]} |")
    lines += ['', 'Đã rà riêng 44 chunk chịu ảnh hưởng của ba định nghĩa; mọi objective hash được cập nhật sau đối chiếu nội dung/SGK. '
              'Danh sách KU ứng viên, nội dung nguồn và parent/context không thay đổi. Các thay đổi vai trò:', '']
    for change in comparison['role_changes']:
        lines.append(f"- `{change['chunk_id']}` / `{change['proposal_key']}`: {change['before'] or 'null'} → {change['after'] or 'null'}. {change['reason']}")
    lines += ['', '## So sánh ranh giới KU hiện hành', '', '| Nhóm | Vấn đề | Phương án ngắn |', '|---|---|---|']
    for f in q['definition_findings']:
        lines.append(f"| {f['finding_id']} | {f['title']} | {f['recommendation'].split('. ')[0]}. |")
    lines += ['', '**Phương án gộp đã hủy:** giữ `g3-slides` riêng; chunk `4adae84f-25c8-518b-836b-638fbb496297` vẫn có cùng KU ứng viên. '
              'Primary mới là nhận định chuyên môn sau đọc riêng ví dụ mở/nhập/lưu/F5, chưa phải mapping được duyệt.',
              '**Không gộp xuyên lớp chỉ vì thao tác giống:** bàn phím, Font, phần cứng, web, cây thư mục và tuần tự có yêu cầu/ngữ cảnh khác; '
              'một số câu lớp 4–5 chỉ ôn tập, không mặc định khó hơn lớp 3.', '',
              '## Tám chunk chưa có KU', '',
              'SGK Cánh Diều 4 PDF 31 (trang in 30) hướng dẫn Caps Lock; PDF 32 (trang in 31) nhắc lại trong Ghi nhớ. '
              'Hai trang không nêu Shift. Objective dự kiến đã được đồng ý về nội dung nhưng chưa cho phép tạo KU hoặc gán mapping; không gán vào Font chỉ vì cùng bài.', '',
              '| Chunk ID | Loại | Phương án |', '|---|---|---|']
    for c in q['unmapped_chunk_cases']:
        action='Chưa cho phép tạo KU/mapping; xem chứng cứ Shift và giới hạn liên lớp bên dưới.' if c['new_evidence'] else 'Chính sách đã duyệt: giữ nguyên với parent, không KU độc lập, không dùng riêng làm hướng dẫn; chưa triển khai RAG.'
        lines.append(f"| `{c['chunk_id']}` | {c['content_type']} / {c['unit_key']} | {action} |")
    lines += ['', '## Xác minh Shift từ nguồn MVP', '', owner['caps_shift']['verification_result'],
              'Objective được đồng ý về nội dung: '+owner['caps_shift']['intended_objective'], '',
              '| Nguồn | Trang PDF / trang in | Bằng chứng và giới hạn |', '|---|---|---|']
    for evidence in owner['caps_shift']['evidence']:
        lines.append(f"| {evidence['document_key']} ({evidence['source_type']}) | {evidence['pdf_pages']} / {evidence['printed_pages']} | {evidence['observation']} {evidence['scope_limit']} Chunk `{evidence['chunk_id']}`. |")
    lines += ['', owner['caps_shift']['search_limit'], '', owner['caps_shift']['pending_decision'], '',
              '## 10 hướng xử lý đã duyệt cho 12 chunk bất thường', '',
              owner['content_handling']['source_location_note'], '',
              'Chỉ phương án bảo toàn/xử lý thận trọng được duyệt. Không sửa lời giải, không duyệt KU hoặc role; lời giải thiếu ngữ cảnh vẫn phải đi kèm parent.', '',
              '| Nhóm / nội dung | Chunk ID | Vấn đề hoặc bằng chứng còn thiếu; xử lý |', '|---|---|---|']
    for group in owner['content_handling']['groups']:
        for case in group['cases']:
            lines.append(f"| {group['group_id']} — {group['title']} | `{case['chunk_id']}` | {case['issue_and_handling']} |")
    lines += ['', '## Quyết định còn cần người phụ trách', '',
              '1. **Mapping theo ID:** chính sách và 12 lựa chọn KU đã phản ánh; từng primary/supporting/null vẫn chưa phê duyệt. '
              'Các nhóm ID bên dưới và JSON chứa lý do/hash/SGK; không duyệt cả bài hoặc mặc định duyệt 653 chunk.',
              '2. **Cặp chữ hoa:** quyết định chấp nhận chứng cứ SGK lớp 3 cho ngữ cảnh lớp 4 hay yêu cầu chứng cứ cùng lớp; '
              'hai ID trong bảng tám chunk vẫn chưa được phép tạo KU/mapping.',
              '3. **12 chunk bất thường:** giữ hướng xử lý đã duyệt; các khoảng trống chứng cứ/ranh giới ở bảng trên vẫn chặn phê duyệt mapping. '
              'Không yêu cầu duyệt lại chính sách bảo toàn nội dung.',
              '4. **Hai ghi nhớ bộ não:** `8c144683-e9bf-5b65-8540-805d2bc92b9a`, `9eb890ae-abec-5ef9-8f55-779144b311ad` '
              'thiếu tình huống cụ thể theo định nghĩa mới; đề xuất giữ null và chỉ xem cùng ví dụ. Chưa thay context nguồn.',
              '5. **Catalog/nguồn còn treo từ trước:** danh tính phiên bản sách/nguồn lời giải web, mã/concept/scope/FK chưa được quyết định trong lượt này; '
              'giữ nguyên catalog_proposals.json và 78 cảnh báo nguồn.', '',
              '**Mức sẵn sàng:** đủ hồ sơ để trình duyệt mapping theo phạm vi và ID có căn cứ; chưa đủ để duyệt toàn bộ 653 chunk hoặc import. '
              'Sáu lời giải chung chung không bắt buộc phải có KU độc lập; bằng chứng còn thiếu được tách rõ, không ép bao phủ.', '',
              '## Phân biệt kiểm tra và đánh giá', '']
    lines += ['- '+item for item in q['review_limits']]
    lines += ['', 'Tái chạy: `python -B -X utf8 backend/scripts/propose_rag_mapping.py`; '
              'kiểm thử: `python -B -X utf8 backend/scripts/test_week5_offline.py`. '
              'Manifest bổ sung băm đúng đầu vào biên tập và các báo cáo; checksum không phải phê duyệt.', '']
    groups=[('Có primary',lambda c:any(l['role_proposal']=='primary' for l in c['knowledge_unit_roles'])),
            ('Có supporting',lambda c:any(l['role_proposal']=='supporting' for l in c['knowledge_unit_roles'])),
            ('Chưa có vai trò',lambda c:not any(l['role_proposal'] for l in c['knowledge_unit_roles']))]
    for name,predicate in groups:
        selected=[c for c in report['chunks'] if predicate(c)]
        lines += ['<details>',f'<summary>{name}: {len(selected)} chunk — danh sách ID để duyệt theo phạm vi</summary>', '',
                  ', '.join('`'+c['chunk_id']+'`' for c in selected), '', '</details>', '']
    for f in q['definition_findings']:
        lines += ['<details>',f"<summary>{f['finding_id']} — căn cứ quyết định và ID liên quan</summary>", '',
                  'KU: '+', '.join('`'+k+'`' for k in f['proposal_keys']), '',f['risk'], '',f['recommendation'], '',
                  'Chunk ID áp dụng: '+', '.join('`'+cid+'`' for cid in f['affected_chunk_ids']), '', '</details>', '']
    lines += ['<details>','<summary>Các trường hợp nội dung cần giữ lại để duyệt</summary>', '']
    for hold in q['additional_content_holds']:
        lines.append(f"- `{hold['chunk_id']}`: {hold['reason']}")
    lines += ['', '</details>', '']
    return '\n'.join(lines)
