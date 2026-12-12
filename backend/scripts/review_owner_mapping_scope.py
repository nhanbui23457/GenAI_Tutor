"""Validate the owner's explicit Stage-2 scope without inferring IDs or approving mappings.

The immutable version-3 dossier remains the source of role proposals. This is an
additive, offline review report; it never edits that dossier, the dataset or DB.
"""
from collections import Counter
from copy import deepcopy
import argparse
import json
from pathlib import Path
import sys
import tempfile

import propose_rag_mapping as proposal

ROOT = proposal.ROOT
FOLDER = proposal.FOLDER
PACKET = FOLDER + 'owner_mapping_review_packet.json'
DECISIONS = FOLDER + 'stage2_scope_owner_decisions.json'
JSON_REPORT = FOLDER + 'owner_mapping_scope_review.json'
MD_REPORT = FOLDER + 'owner_mapping_scope_review.md'
MANIFEST = FOLDER + 'owner_mapping_scope_manifest.json'
SCRIPT = 'backend/scripts/review_owner_mapping_scope.py'
TEST = 'tests/backend/modules/retrieval/test_review_owner_mapping_scope.py'
BUCKETS = {'A_STANDARD_TEXT':249, 'B_STANDARD_VISUAL':117, 'C_BOUNDARY':74, 'D_MULTI':11, 'E_DRAFT_ORGANIZE':7}
EXCLUSIONS = {'58_source_primary_ids':58, '8_context_primary_ids':8, '129_null_ids':129}
DIRECT_SOURCES = {'mapping_proposals.json','proposal_annotations.json','stage2_review_decisions.json','proposal_handoff_manifest.json'}
AUXILIARY_SOURCES = {'week5_stage2_final_mapping_recommendations.json','week5_stage2_47_ku_definition_review.json'}
require, sha = proposal.require, proposal.sha


def read(root, relative):
    path = (root / relative).resolve()
    require(path.is_relative_to(root.resolve()), 'Input path escapes workspace')
    if not path.is_file():
        raise FileNotFoundError(f'Required input missing: {relative}; no fallback or inferred replacement')
    return json.loads(path.read_bytes())


def unique(items, key, label):
    result = {item[key]:item for item in items}
    require(len(result)==len(items), f'Duplicate {label}')
    return result


def assert_unapproved(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ('selected_role','owner_selected_role'):
                require(item is None, 'Scope review cannot select a role')
            if key in ('review_status','mapping_review_status'):
                require(item == 'needs_review', 'Scope review cannot approve mapping status')
            if key == 'mapping_status':
                require(item in ('needs_review','mapping_not_approved'), 'Scope review cannot approve mappings')
            if key in ('ready_for_import','owner_mapping_approved','mapping_approval_entire_batch',
                       'database_import_authorized','stage3_authorized','scope_is_mapping_approval','mapping_approval_granted'):
                require(item is False, 'Scope review cannot authorize mapping approval or import')
            assert_unapproved(item)
    elif isinstance(value, list):
        for item in value:
            assert_unapproved(item)


def load(root):
    # Missing canonical packet is an explicit stop. Never rebuild IDs by subtraction.
    packet = read(root, PACKET)
    owner = read(root, DECISIONS)
    digest = sha((root/PACKET).read_bytes())
    require(digest == owner['packet_provenance']['sha256'], 'Packet bytes differ from owner intake')
    require(owner['packet_provenance']['copy_method']=='exact_bytes' and
            owner['packet_provenance']['repository_copy']==PACKET, 'Packet provenance changed')
    require(set(packet['source_files_sha256'])==DIRECT_SOURCES|AUXILIARY_SOURCES, 'Unexpected packet provenance files')
    checks = []
    for name, expected in packet['source_files_sha256'].items():
        candidates = [root/FOLDER/name]
        if name in AUXILIARY_SOURCES:
            candidates += [root/'tmp/week5_owner_input'/name, root/'backend/rag/week5_owner_input'/name]
        existing = [path for path in candidates if path.is_file()]
        if not existing:
            require(name in AUXILIARY_SOURCES, f'Required version-3 source missing: {name}')
            checks.append({'file':name,'expected_sha256':expected,'status':'unavailable_auxiliary_provenance',
                           'reconstructed':False,'required_for_direct_scope_validation':False})
            continue
        for path in existing:
            require(sha(path.read_bytes())==expected, f'Packet source checksum mismatch: {name}')
        checks.append({'file':name,'expected_sha256':expected,'status':'checksum_verified',
                       'paths':[path.relative_to(root).as_posix() for path in existing]})
    proposal.check_pins(root, {FOLDER+name:digest for name,digest in owner['baseline_sha256'].items()})
    manifest = read(root, FOLDER+'proposal_handoff_manifest.json')
    require(manifest['artifact_version']==3 and manifest['integrity_status']=='passed', 'Expected intact version-3 dossier')
    proposal.check_pins(root, {path:meta['sha256'] for path,meta in manifest['files'].items()})
    require(sha((root/proposal.MVP_DATASET).read_bytes())==proposal.MVP_DATASET_SHA256, 'Week-3 dataset changed')
    report = read(root, FOLDER+'mapping_proposals.json')
    rebuilt = proposal.build(*proposal.load(root))
    require(all(report.get(key)==value for key,value in rebuilt.items()), 'Version-3 proposals no longer reproduce')
    proposal.check_pins(root, report['input_sha256'])
    return {'packet':packet,'owner':owner,'report':report,
            'annotations':read(root, proposal.ANNOTATIONS),
            'prior':read(root, proposal.quality_review.DECISIONS_INPUT),
            'packet_sha256':digest,'provenance_checks':checks,'base_manifest':manifest}


def validate(data):
    packet, owner, report = data['packet'], data['owner'], data['report']
    assert_unapproved(packet); assert_unapproved(owner); assert_unapproved(report)
    require(packet['kind']=='EXACT_458_ID_OWNER_MAPPING_REVIEW_PACKET_NOT_APPROVAL', 'Unexpected packet kind')
    require(owner['status']=='needs_review' and owner['version']==1, 'Invalid owner intake status/version')
    require(packet['approval_controls']['no_auto_approval'] is True and packet['approval_controls']['no_dataset_edits'] is True and
            packet['approval_controls']['codex_execution_authorized'] is False, 'Packet safety controls changed')
    require(report['artifact_version']==3 and report['status']=='needs_review', 'Invalid baseline status/version')
    require(packet['dataset_sha256_verified_from_backend_zip']==owner['dataset_sha256']==proposal.MVP_DATASET_SHA256,
            'Packet/decision dataset checksum differs')
    require(packet['counts']['mapping_link_roles_confirmed_by_owner']==0, 'Packet cannot confirm mapping roles')
    require(packet['counts']['all_chunks']==653 and packet['counts']['candidate_scope_exact']==458, 'Invalid total counts')
    rows = unique(report['chunks'],'chunk_id','baseline chunk')
    entries = unique(packet['entries'],'chunk_id','packet chunk ID')
    require(len(rows)==653 and len(entries)==458, 'Packet must contain exactly 458 distinct IDs')
    require(set(entries)<=set(rows), 'Packet contains ID outside the selected MVP')
    require(owner['scope_policy']['expected_bucket_counts']==BUCKETS and
            packet['counts']['approval_buckets']==BUCKETS, 'Declared five bucket counts changed')
    bucket_counts = dict(Counter(e['owner_review_bucket'] for e in entries.values()))
    require(bucket_counts==BUCKETS, 'Actual five bucket counts differ')
    require(owner['scope_policy']['role_proposals_must_remain_unchanged'] is True, 'Role preservation policy changed')
    warning_ids = {cid for w in report['warning_assessments'] for cid in w['applies_to_chunk_ids']}
    primary_ids = {cid for cid,row in rows.items() if any(l['role_proposal']=='primary' for l in row['knowledge_unit_roles'])}
    null_ids = {cid for cid,row in rows.items() if not any(l['role_proposal'] for l in row['knowledge_unit_roles'])}
    excluded = {}
    require(set(packet['exclusions'])==set(EXCLUSIONS) and owner['scope_policy']['expected_exclusions']==EXCLUSIONS,
            'Exclusion group contract changed')
    require((packet['counts']['source_held_primary'],packet['counts']['exception_held_primary'],packet['counts']['null_without_primary'])==(58,8,129),
            'Exclusion summary changed')
    seen = set(entries)
    for key, expected in EXCLUSIONS.items():
        ids = packet['exclusions'][key]
        require(len(ids)==len(set(ids))==expected, f'Invalid exclusion count or duplicate: {key}')
        require(set(ids)<=set(rows) and not (set(ids)&seen), 'Scope/exclusions overlap or contain unknown IDs')
        excluded[key]=set(ids); seen.update(ids)
    require(seen==set(rows), 'Scope and exclusions do not partition all 653 chunks')
    require(excluded['58_source_primary_ids']==warning_ids&primary_ids, 'Source-held IDs differ from warned primary chunks')
    require(excluded['129_null_ids']==null_ids, 'Null exclusion IDs differ from current roles')
    require(excluded['8_context_primary_ids']<=primary_ids, 'Context exclusions must retain current primary proposals')
    fields = ('unit_key','grade_level','series_code','content_type','full_content','content_sha256',
              'requires_visual_context','context_dependence','parent_question_id','context_chunk_ids')
    for cid, entry in entries.items():
        row = rows[cid]
        require(all(entry[field]==row[field] for field in fields), f'Packet content/context metadata differs: {cid}')
        require(entry['content_sha256']==sha(entry['full_content'].encode()), 'Packet text/hash mismatch')
        require(entry['source_proposal_sha256']==packet['source_files_sha256']['mapping_proposals.json'], 'Entry source proposal pin differs')
        require(entry['source_warning'] is False and cid not in warning_ids, 'Warned chunk entered the 458 scope')
        require(entry['images_sha256']==[im['sha256'] for im in row['images_including_context']], 'Packet image evidence differs')
        links = unique(entry['role_links'],'proposal_key','packet role link')
        current = {link['proposal_key']:link for link in row['knowledge_unit_roles']}
        require({key:l['role_proposal'] for key,l in links.items()}=={key:l['role_proposal'] for key,l in current.items()},
                f'Packet role proposal differs: {cid}')
        require([key for key,l in links.items() if l['role_proposal']=='primary']==[entry['primary_proposal']], 'Primary field differs from role links')
        require(set(entry['supporting_proposals'])=={key for key,l in links.items() if l['role_proposal']=='supporting'} and
                len(entry['supporting_proposals'])==len(set(entry['supporting_proposals'])), 'Supporting field differs from role links')
        require(set(entry['other_ku_candidates_with_null'])=={key for key,l in links.items() if l['role_proposal'] is None}, 'Null candidates differ from role links')
        for key, link in links.items():
            source = current[key]
            pages = {f"{ref['document_key']} PDF {','.join(map(str,ref['pdf_pages']))}"
                     for anchor in source['sgk_evidence'] for ref in anchor['reference_checks']}
            require(link['reason']==source['reason'] and set(link['sgk_evidence_pages'])==pages, 'Packet role rationale/SGK pages differ')
        # Validate declared labels' simple technical properties; do not reclassify.
        if entry['owner_review_bucket']=='A_STANDARD_TEXT': require(not entry['requires_visual_context'], 'Text bucket contains a visual entry')
        if entry['owner_review_bucket']=='B_STANDARD_VISUAL': require(entry['requires_visual_context'], 'Visual bucket has no visual context')
        if entry['owner_review_bucket']=='D_MULTI': require(entry['supporting_proposals'], 'Multi bucket needs supporting proposal')
        if entry['owner_review_bucket']=='E_DRAFT_ORGANIZE': require(entry['primary_proposal']=='g5-organize', 'Draft bucket changed KU')
    per_grade = dict(Counter(f"L{e['grade_level']}-{e['series_code']}" for e in entries.values()))
    require(per_grade==packet['counts']['per_grade_series'], 'Grade/series counts differ')
    counts = Counter(l['role_proposal'] for e in entries.values() for l in e['role_links'])
    require((counts['primary'],counts['supporting'],counts[None])==(458,11,1), 'Scope role totals differ')
    require((packet['counts']['primary_links_proposed'],packet['counts']['supporting_links_proposed'],packet['counts']['null_links_inside_458'])==(458,11,1),
            'Declared scope role totals differ')
    definitions = {d['proposal_key']:d for d in data['annotations']['definitions']}
    ku_groups = unique(packet['by_primary_ku'],'proposal_key','packet primary KU')
    require(set(ku_groups)==set(definitions) and len(ku_groups)==59, 'Packet must cover the 59 known KUs')
    for key, group in ku_groups.items():
        members = [e for e in entries.values() if e['primary_proposal']==key]
        require(group['learning_objective']==definitions[key]['learning_objective'] and group['grade_level']==definitions[key]['grade_level'], 'Packet KU definition differs')
        require(len(group['chunk_ids'])==len(set(group['chunk_ids']))==group['count']==len(members) and
                set(group['chunk_ids'])=={e['chunk_id'] for e in members}, 'By-KU IDs/count differ from explicit entries')
        require(group['bucket_counts']==dict(Counter(e['owner_review_bucket'] for e in members)), 'By-KU bucket counts differ')
    decision = owner['definition_decisions']
    prior_keys = {d['proposal_key'] for d in data['prior']['definition_decisions']}
    remaining = unique(decision['remaining_47'],'proposal_key','remaining definition decision')
    require(decision['total']==59 and set(decision['previous_12_keys'])==prior_keys and len(prior_keys)==12 and
            set(remaining)==set(definitions)-prior_keys and len(remaining)==decision['remaining_47_count']==47,
            'Owner definition decisions do not cover exactly 12 + 47 KUs')
    require(sum(d['seed_objective'] for d in remaining.values())==decision['remaining_47_seed_count']==3 and decision['remaining_47_new_draft_count']==44,
            'Remaining seed/new counts changed')
    for key, d in remaining.items():
        source = definitions[key]
        require(d['current_objective']==source['learning_objective'] and d['objective_sha256']==sha(source['learning_objective'].encode()) and
                d['grade_level']==source['grade_level'] and d['seed_objective']==('existing_catalog_record' in source), 'Retained owner objective snapshot differs')
        require(d['owner_resolution']=='retain_current_wording' and d['approval_scope']=='definition_wording_only' and
                d['mapping_status']=='mapping_not_approved' and d['database_changed'] is False, 'Definition confirmation cannot approve mappings')
    require(decision['g5_organize']['owner_resolution']=='retain_draft_pending_evidence' and
            decision['g3_slides']['owner_resolution']=='retain_separate_ku_cancel_merge', 'Pending organize/separate slides decision changed')
    source = owner['source_policy_A']
    require(source['approval_scope']=='policy_only' and source['publisher_authenticity_confirmed'] is False and
            source['source_warning_removal_authorized'] is False and source['warnings_to_preserve']==78 and
            len(source['warning_chunk_ids'])==78 and set(source['warning_chunk_ids'])==warning_ids,
            'Reference-use policy must preserve 78 warnings and unverified publisher identity')
    policies = unique(owner['exception_policies'],'policy_id','exception policy')
    require({key:len(p['chunk_ids']) for key,p in policies.items()}=={'CONTEXT':2,'SCHOOL_WEBSITE':2,'UI_VERSION':3,'TEXTBOOK_IMAGE':1},
            'Exception policies must cover 2/2/3/1 chunks')
    ids = [cid for policy in policies.values() for cid in policy['chunk_ids']]
    require(len(ids)==len(set(ids))==8 and set(ids)==excluded['8_context_primary_ids'], 'Exception policy IDs differ from the packet')
    for policy in policies.values():
        require(policy['approval_scope']=='policy_only' and policy['mapping_status']=='mapping_not_approved' and
                policy['runtime_implemented'] is False and policy['approved_rule_text'].strip(), 'Exception handling is policy-only')
        require(set(policy['content_sha256'])==set(policy['chunk_ids']), 'Exception policy hash coverage differs')
        for cid in policy['chunk_ids']:
            require(policy['content_sha256'][cid]==rows[cid]['content_sha256'], 'Exception policy content snapshot changed')
            if policy['policy_id']=='CONTEXT': require(rows[cid]['context_chunk_ids'], 'Context rule requires existing context links')
            if policy['policy_id']=='TEXTBOOK_IMAGE': require(not rows[cid]['images_including_context'], 'Image-gap snapshot changed; reassess policy')
    return rows, entries, policies, per_grade


def build(data):
    rows, entries, policies, per_grade = validate(data)
    packet, owner, base = data['packet'], data['owner'], data['report']
    groups = [{'bucket':key,'description':packet['review_bucket_descriptions'][key],'count':count,
               'chunk_ids':[e['chunk_id'] for e in packet['entries'] if e['owner_review_bucket']==key]}
              for key,count in BUCKETS.items()]
    exceptions = [{'chunk_id':cid,'unit_key':rows[cid]['unit_key'],'policy_id':policy['policy_id'],
                   'rule':policy['approved_rule_text'],'content_sha256':rows[cid]['content_sha256'],
                   'existing_context_dependence':rows[cid]['context_dependence'],
                   'context_chunk_ids':rows[cid]['context_chunk_ids'],
                   'review_status':'needs_review','mapping_status':'mapping_not_approved'}
                  for policy in policies.values() for cid in policy['chunk_ids']]
    null_links = [{'chunk_id':e['chunk_id'],'proposal_key':link['proposal_key']} for e in packet['entries']
                  for link in e['role_links'] if link['role_proposal'] is None]
    return {'version':1,'stage':'week5_stage2_owner_scope_review','integrity_status':'passed',
            'status':'needs_review','review_status':'needs_review','ready_for_import':False,
            'mapping_status':'mapping_not_approved','baseline_artifact_version':3,
            'packet_sha256':data['packet_sha256'],'dataset_sha256':owner['dataset_sha256'],
            'source_provenance_checks':data['provenance_checks'],
            'packet_sufficient_for_exact_scope_validation':True,
            'provenance_limit':'Two auxiliary histories may be unavailable. Explicit packet IDs, text/hashes, roles, context/images, KU objectives and four available version-3 pins are independently checked. Missing histories are not reconstructed.',
            'definition_decisions':deepcopy(owner['definition_decisions']),
            'source_policy_A':deepcopy(owner['source_policy_A']),
            'exception_policies':deepcopy(owner['exception_policies']),
            'review_scope':{'count':458,'chunk_ids':[e['chunk_id'] for e in packet['entries']], 'groups':groups,
                            'per_grade_series':per_grade,'primary_links_proposed':458,'supporting_links_proposed':11,
                            'null_links_inside_scope':null_links,'mapping_approval_granted':False},
            'exclusions':deepcopy(packet['exclusions']),'exception_cases':exceptions,
            'global_roles_unchanged':{'primary_chunks':base['quality_review']['summary']['primary_chunks'],
                                      'supporting_chunks':base['quality_review']['summary']['supporting_chunks'],
                                      'chunks_without_role':base['quality_review']['summary']['chunks_without_role_proposal']},
            'readiness':{'exact_scope_ready_to_present':True,'all_458_links_evidence_complete':False,
                         'note':'458 entries can be presented for scoped human review, not blanket approval. Boundary/visual/multiple-KU groups need scoped checks; seven g5-organize entries remain draft and one link remains null. The 58/8/129 exclusions stay separate.',
                         'mapping_approval_granted':False,'database_import_authorized':False},
            'role_proposals_changed':False,'dataset_changed':False,'database_accessed':False,'stage3_authorized':False}


def markdown(report):
    if report['integrity_status']!='passed':
        return '# Kiểm tra phạm vi duyệt Chặng 2\n\n'+report['integrity_status']+': '+report['error']+'\n\nneeds_review; ready_for_import=false. Không suy danh sách thay thế.\n'
    lines=['# Hồ sơ phạm vi 458 ứng viên — Tuần 5 Chặng 2', '',
           '**Chỉ chốt phạm vi để trình duyệt. Chưa phê duyệt mapping; needs_review; ready_for_import=false.**', '',
           '## Đầu vào và mức kiểm chứng', '',
           'Đã đọc đúng packet ở `tmp/week5_owner_input/week5_stage2_458_mapping_owner_review_PACKET.json` sau khi file xuất hiện; '
           'bản bàn giao `owner_mapping_review_packet.json` giữ nguyên từng byte. Không suy hoặc thay thế danh sách ID.',
           f"Packet SHA-256: `{report['packet_sha256']}`.",
           'Packet đủ để kiểm tra trực tiếp: 458 ID duy nhất, nội dung/hash, vai trò từng KU, lý do/trang SGK, context/parent, ảnh và định nghĩa của 59 KU đều khớp hồ sơ phiên bản 3. '
           'Bốn checksum nguồn trực tiếp khớp; hai JSON lịch sử dẫn chiếu chưa có không được tự tạo lại.', '',
           '| File dẫn chiếu | Kết quả |', '|---|---|']
    for item in report['source_provenance_checks']:
        lines.append(f"| {item['file']} | {item['status']} |")
    lines += ['', 'Thiếu hai file lịch sử không làm thiếu ID hay trường đối chiếu của packet; không thể kiểm chứng nội dung/lịch sử tạo hai file đó. '
              'Nhãn nhóm được giữ nguyên từ packet, không tái tạo thuật toán phân nhóm của file thiếu.', '',
              '## Năm nhóm trong phạm vi đã chốt', '', '| Nhóm | Số ID | Điều kiện trước khi duyệt mapping |', '|---|---:|---|']
    conditions={'A_STANDARD_TEXT':'Văn bản có bằng chứng để trình duyệt từng liên kết.',
                'B_STANDARD_VISUAL':'Trình duyệt kèm ảnh/ngữ cảnh đã có; hash ảnh không thay cho duyệt nội dung ảnh.',
                'C_BOUNDARY':'Duyệt theo ranh giới objective, không mở rộng KU vì cùng bài.',
                'D_MULTI':'Duyệt primary/supporting riêng từng KU; không phê duyệt cả chunk như một vai trò.',
                'E_DRAFT_ORGANIZE':'7 ứng viên vẫn dùng định nghĩa dự thảo; trình duyệt riêng theo thao tác thực sự có chứng cứ, không coi phạm vi này là chốt toàn bộ các lệnh.'}
    for group in report['review_scope']['groups']:
        lines.append(f"| {group['bucket']} — {group['description']} | {group['count']} | {conditions[group['bucket']]} |")
    lines += ['', '**Tổng 458 ID**, gồm 458 liên kết primary đề xuất, 11 supporting đề xuất và 1 liên kết KU còn null. '
              'Số lượng không phải phê duyệt. Các nhóm A/B/C/D/E không phải năm nhóm lớp/bộ sách.',
              'Theo lớp/bộ: '+', '.join(f'{key}: {count}' for key,count in report['review_scope']['per_grade_series'].items())+'.', '',
              '## Quyết định đã ghi nhận', '',
              '- 59 quyết định định nghĩa: giữ 12 quyết định trước; 47 định nghĩa còn lại giữ nguyên (44 KU dự thảo mới + 3 seed). Không đổi objective, seed, code, UUID hoặc role.',
              '- `g5-organize` vẫn dự thảo chờ chứng cứ; `g3-slides` giữ riêng, phương án merge vẫn hủy.',
              '- Chính sách nguồn A: được tiếp tục đánh giá học liệu VBT tổng hợp web như tài liệu tham khảo; chưa xác thực xuất bản. Giữ nguyên 78 cảnh báo, không nâng trạng thái nguồn hoặc mapping.',
              '- Bốn quy tắc ngoại lệ được lưu nguyên văn. Chỉ chính sách được duyệt; chưa triển khai RAG, chưa duyệt mapping của 8 chunk.', '',
              '## Những nhóm được giữ riêng', '',
              '- **58 primary có cảnh báo nguồn:** nằm ngoài 458; chính sách nguồn A không tự gỡ cảnh báo.',
              '- **8 ngoại lệ:** nằm ngoài 458; giữ nguyên role và needs_review.',
              '- **129 chunk chưa có vai trò:** nằm ngoài 458; không tự thêm primary. Bao gồm các trường hợp thiếu KU/kiến thức độc lập/chứng cứ đã nêu trong hồ sơ chất lượng.',
              '- Bốn tập 458 + 58 + 8 + 129 không trùng nhau và phủ đúng 653 chunk. Trong 78 cảnh báo có 58 chunk primary và 20 chunk thuộc nhóm chưa có vai trò.',
              '- Toàn bộ vai trò giữ nguyên: **524 primary, 15 supporting, 129 chunk chưa có vai trò**; supporting giao với primary.', '',
              '## Bốn quy tắc cho tám ngoại lệ', '']
    for policy in report['exception_policies']:
        lines += [f"### {policy['title']} — {len(policy['chunk_ids'])} chunk", '', policy['approved_rule_text'], '',
                  'ID: '+', '.join('`'+cid+'`' for cid in policy['chunk_ids'])+'.', '']
    lines += ['Hai câu hỏi tham chiếu Câu 1/Câu 8 có liên kết context trong hồ sơ gốc nhưng nhãn `context_dependence` cũ vẫn là `self_contained_target`. '
              'Bản bổ sung ghi chính sách bắt buộc dùng context; không âm thầm sửa nhãn/role của phiên bản 3. '
              'Chunk nhắc Hình 1 vẫn thiếu ảnh trong metadata: phải đối chiếu ảnh gốc trước khi cho AI giải thích hình.', '',
              '## Các khoảng trống cần chủ nội dung xem xét', '',
              '1. Duyệt từng liên kết trong phạm vi đã chốt; không xem 458 là mapping đã được duyệt.',
              '2. Bảy ứng viên g5-organize giữ dự thảo, không suy rằng đủ chứng cứ cho mọi thao tác chỉ vì thuộc phạm vi.',
              '3. Giữ null cho liên kết sau, không biến phê duyệt primary thành phê duyệt mọi KU của chunk:']
    for item in report['review_scope']['null_links_inside_scope']:
        lines.append(f"   - `{item['chunk_id']}` / `{item['proposal_key']}`.")
    lines += ['4. Các nhóm 58/8/129 tiếp tục chờ xử lý riêng; quy tắc ngoại lệ là yêu cầu sử dụng trong tương lai, chưa triển khai runtime.',
              '5. Hai JSON dẫn chiếu chưa có: có thể bổ sung để kiểm toán lịch sử; không cần dựng lại để đối chiếu packet với phiên bản 3.', '',
              '## Tái lập offline và giới hạn', '',
              '`python -B -X utf8 backend/scripts/review_owner_mapping_scope.py` kiểm tra, không ghi. '
              'Thêm `--write-reports` chỉ xuất JSON/Markdown/manifest bổ sung này. '
              '`python -B -X utf8 backend/scripts/test_week5_offline.py` chạy toàn bộ kiểm thử trong workspace.',
              'Đường chạy dùng bản packet nguyên byte và hồ sơ quyết định trong repository; không phụ thuộc thư mục tmp. '
              'Thiếu đầu vào bắt buộc hoặc sai hash/ID dừng kiểm tra, không tự dựng danh sách. '
              'Hai file lịch sử chỉ được đánh dấu chưa có; nếu được cung cấp thì checksum phải khớp.',
              'Manifest bổ sung băm cả 36 artifact phiên bản 3 và các file mới. Manifest/báo cáo phiên bản 3 giữ nguyên để đối chiếu đúng checksum packet. '
              'Không cần chạy lại script biên tập tạm. Không gọi API/mạng/DB; không import, không Chặng 3.',
              f"Dataset SHA-256: `{report['dataset_sha256']}`.",
              'Kiểm tra chương trình xác nhận phạm vi, snapshot và tính nhất quán; không chứng minh mọi nhận định chuyên môn đã đúng hoặc đã được người phụ trách duyệt.', '']
    for group in report['review_scope']['groups']:
        lines += ['<details>',f"<summary>{group['bucket']}: {group['count']} ID nguyên từ packet</summary>", '',
                  ', '.join('`'+cid+'`' for cid in group['chunk_ids']), '', '</details>', '']
    for key, ids in report['exclusions'].items():
        lines += ['<details>',f'<summary>{key}: {len(ids)} ID giữ riêng</summary>', '',
                  ', '.join('`'+cid+'`' for cid in ids), '', '</details>', '']
    return '\n'.join(lines)+'\n'


def write_reports(root, report):
    base = read(root, FOLDER+'proposal_handoff_manifest.json')
    paths = set(base['files']) | {FOLDER+'proposal_handoff_manifest.json',PACKET,DECISIONS,SCRIPT,TEST,JSON_REPORT,MD_REPORT}
    payloads = {JSON_REPORT:json.dumps(report,ensure_ascii=False,indent=2)+'\n', MD_REPORT:markdown(report)}
    hashes = {}
    for relative in sorted(paths):
        blob = payloads[relative].encode() if relative in payloads else (root/relative).read_bytes()
        hashes[relative] = {'sha256':sha(blob),'bytes':len(blob)}
    payloads[MANIFEST] = json.dumps({'version':1,'stage':report['stage'],'baseline_artifact_version':3,
        'integrity_status':report['integrity_status'],'review_status':'needs_review','ready_for_import':False,
        'artifact_count_excluding_this_manifest':len(hashes),'files':hashes,
        'note':'Additive scope review; version-3 dossier and proposed roles are unchanged. Hash verification is not mapping approval.'},ensure_ascii=False,indent=2)+'\n'
    for relative, content in payloads.items():
        target = (root/relative).resolve()
        require(target.is_relative_to(root.resolve()), 'Output path escapes workspace')
        with tempfile.NamedTemporaryFile(dir=target.parent,prefix='.owner-scope-',suffix='.tmp',delete=False) as handle:
            temporary = Path(handle.name);handle.write(content.encode())
        try:
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--write-reports',action='store_true')
    args = parser.parse_args(argv)
    try:
        result = build(load(args.root))
    except (proposal.legacy.stage1.AuditError,KeyError,TypeError,ValueError,OSError) as exc:
        result = {'version':1,'stage':'week5_stage2_owner_scope_review',
                  'integrity_status':'incomplete' if isinstance(exc,FileNotFoundError) else 'failed',
                  'status':'needs_review','review_status':'needs_review','ready_for_import':False,
                  'mapping_status':'mapping_not_approved','error':str(exc)}
    if args.write_reports:
        # A missing required input must not leave a stale passed scope report.
        try:
            write_reports(args.root,result)
        except OSError as exc:
            result['integrity_status']='incomplete';result['error']=str(exc)
            for relative in (JSON_REPORT,MD_REPORT,MANIFEST):
                path=args.root/relative
                if path.is_file():
                    failure={'integrity_status':'incomplete','status':'needs_review','ready_for_import':False,'error':str(exc)}
                    path.write_text(markdown(failure) if path.suffix=='.md' else json.dumps(failure,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({key:result.get(key) for key in ('integrity_status','review_status','ready_for_import','packet_sufficient_for_exact_scope_validation','error')},ensure_ascii=False,indent=2))
    return {'passed':0,'failed':1,'incomplete':2}[result['integrity_status']]


if __name__=='__main__':
    sys.exit(main())
