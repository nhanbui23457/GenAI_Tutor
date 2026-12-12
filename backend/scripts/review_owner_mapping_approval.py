"""Validate the separately recorded owner approvals; never create or apply approvals.

Offline Stage 2 only. Default is read-only. --write-reports regenerates only this
approval record's audit reports and manifest, never the record or prior dossiers.
"""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile

import review_owner_mapping_scope as scope

ROOT, FOLDER = scope.ROOT, scope.FOLDER
DECISIONS = FOLDER + 'stage2_mapping_owner_decisions.json'
JSON_REPORT = FOLDER + 'owner_mapping_approval_review.json'
MD_REPORT = FOLDER + 'owner_mapping_approval_review.md'
MANIFEST = FOLDER + 'owner_mapping_approval_manifest.json'
SCRIPT = 'backend/scripts/review_owner_mapping_approval.py'
TEST = 'tests/backend/modules/retrieval/test_review_owner_mapping_approval.py'
PACKET_SHA256 = 'da3c6e8dfaf28bea6f7bf39c21af85a68e5743f9f5bf9668bfa7ed49d39d59e7'
HELD_SOFTWARE = (
    '3da838d0-8dd8-571a-8095-4c01cc75c767', '75c8e39b-8e49-587a-9ef0-34f53179762a')
HELD_ORGANIZE = (
    '03104267-0fe9-5163-8687-54e1b571cef4', '118067e8-dd3d-585a-831a-a1b18be160a1',
    '4fe4273e-7763-5ef5-aa84-3a8ed81c595e', '5298a7cb-0007-5210-80bc-594e838a7c24',
    '5d717333-e97a-57a6-b48f-3472a21e6693', 'a6cb5eef-f4f2-5b4b-9b5f-92dd9fa50e03',
    'f57203b4-ffac-5f88-8352-919fd5450a7c')
HELD = frozenset(HELD_SOFTWARE + HELD_ORGANIZE)
NULL_LINK = ('e2ab7527-d94e-58cd-8dbb-3920742c9bf9', 'g3-types')
INPUT_PATHS = (scope.PACKET, scope.proposal.MVP_DATASET, FOLDER+'mapping_proposals.json',
               FOLDER+'proposal_handoff_manifest.json', scope.MANIFEST, scope.DECISIONS)
FALSE_CONTROLS = ('ready_for_import', 'database_accessed', 'database_import_authorized',
                  'stage3_authorized', 'dataset_edits_authorized', 'proposal_edits_authorized',
                  'ku_definition_edits_authorized', 'source_warning_removal_authorized')
require, sha = scope.require, scope.sha


def canonical_sha(value):
    return sha(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8'))


def load(root):
    baseline = scope.load(root)
    scope.validate(baseline)
    require(baseline['packet_sha256'] == PACKET_SHA256, 'Wrong approved packet identity')
    manifest = scope.read(root, scope.MANIFEST)
    require(manifest['integrity_status'] == 'passed' and len(manifest['files']) == 42,
            'Scope baseline manifest changed')
    for path, meta in manifest['files'].items():
        blob = (root/path).read_bytes()
        require(sha(blob) == meta['sha256'] and len(blob) == meta['bytes'], 'Scope baseline checksum mismatch: '+path)
    return {'baseline': baseline, 'record': scope.read(root, DECISIONS),
            'input_sha256': {p: sha((root/p).read_bytes()) for p in INPUT_PATHS},
            'record_sha256': sha((root/DECISIONS).read_bytes())}


def validate(data):
    baseline, record = data['baseline'], data['record']
    scope.validate(baseline)
    packet = baseline['packet']
    entries = {e['chunk_id']: e for e in packet['entries']}
    require(set(record) == {'version', 'record_id', 'kind', 'stage', 'authority', 'status', 'review_status',
            'ready_for_import', 'input_sha256', 'scope', 'controls', 'pending_groups', 'source_warnings', 'link_decisions'},
            'Unexpected decision fields; additional approval containers are forbidden')
    require(record['version'] == 1 and record['record_id'] == 'owner-stage2-mapping-approval-01' and
            record['kind'] == 'OWNER_MAPPING_LINK_DECISIONS' and record['stage'] == 'week5_stage2',
            'Unexpected decision record identity')
    require(record['authority']['type'] == 'explicit_project_owner_decision' and
            record['authority']['confirmed_ninth_hold_id'] == HELD_ORGANIZE[-1] and
            record['authority']['approval_scope'] == 'specified_mapping_links_only', 'Owner authority differs')
    require(record['status'] == 'owner_decision_recorded' and record['review_status'] == 'partially_approved' and
            record['ready_for_import'] is False,
            'Record must distinguish partial mapping approval from readiness')
    require(set(record['controls']) == set(FALSE_CONTROLS) and
            all(record['controls'][key] is False for key in FALSE_CONTROLS), 'Forbidden execution or edit authorization')
    require(record['input_sha256'] == data['input_sha256'] and
            record['input_sha256'][scope.PACKET] == PACKET_SHA256, 'Decision input checksum mismatch')
    require(record['scope']['rule'] == 'packet_entries_minus_explicit_nine_holds' and
            record['scope']['packet_count'] == 458 and record['scope']['approved_primary_count'] == 449 and
            record['scope']['approved_supporting_count'] == 11, 'Owner scope counts/rule changed')
    require(record['scope']['held_software_ids'] == list(HELD_SOFTWARE) and
            record['scope']['held_organize_ids'] == list(HELD_ORGANIZE), 'Exact nine held IDs changed')
    require({e['chunk_id'] for e in entries.values() if e['primary_proposal'] == 'g5-organize'} == set(HELD_ORGANIZE),
            'Draft organize scope differs from owner decision')
    require(all(entries[cid]['primary_proposal'] == 'g5-software' for cid in HELD_SOFTWARE), 'Software hold KU differs')

    pending = {'held_software': list(HELD_SOFTWARE), 'held_organize': list(HELD_ORGANIZE), **packet['exclusions']}
    require(set(record['pending_groups']) == set(pending), 'Pending group names changed')
    all_pending = []
    for key, ids in pending.items():
        item = record['pending_groups'][key]
        require(item['chunk_ids'] == ids and item['review_status'] == 'needs_review' and
                item['selected_role'] is None and item['ready_for_import'] is False,
                'Pending group must remain unapproved: '+key)
        all_pending.extend(ids)
    approved_ids = set(entries) - HELD
    all_ids = {row['chunk_id'] for row in baseline['report']['chunks']}
    require(len(all_pending) == len(set(all_pending)) == 204 and not (set(all_pending) & approved_ids) and
            set(all_pending) | approved_ids == all_ids, 'Approved/pending partition must cover exactly 653 chunks')
    source = baseline['owner']['source_policy_A']
    warnings = record['source_warnings']
    require(warnings['count'] == 78 and warnings['chunk_ids'] == source['warning_chunk_ids'] and
            warnings['assessments_sha256'] == canonical_sha(baseline['report']['warning_assessments']) and
            warnings['policy_sha256'] == canonical_sha(source) and warnings['removal_authorized'] is False,
            'All 78 source warnings and policy must remain unchanged')
    require(not (set(warnings['chunk_ids']) & approved_ids), 'Warned chunk cannot enter approved scope')

    decisions = record['link_decisions']
    actual = {(d['chunk_id'], d['proposal_key']): d for d in decisions}
    expected = {(e['chunk_id'], link['proposal_key']): (e, link) for e in packet['entries'] for link in e['role_links']}
    require(len(actual) == len(decisions) == len(expected) == 470 and set(actual) == set(expected),
            'Decision links must match exactly the 470 packet links; no duplicate, missing or new link')
    primary, supporting, pending_links = [], [], []
    for key, (entry, link) in expected.items():
        d = actual[key]
        require(set(d) == {'chunk_id', 'proposal_key', 'content_sha256', 'packet_link_sha256', 'role_proposal',
                          'ready_for_import', 'review_status', 'selected_role', 'decision_basis'}, 'Unexpected link decision fields')
        require(d['content_sha256'] == entry['content_sha256'] and
                d['packet_link_sha256'] == canonical_sha(link) and d['role_proposal'] == link['role_proposal'],
                'Link snapshot differs: '+str(key))
        require(d['ready_for_import'] is False, 'Link cannot authorize import')
        role = link['role_proposal']
        if key[0] in HELD:
            status, selected, basis = 'needs_review', None, 'explicit_owner_hold'
        elif key == NULL_LINK:
            require(role is None, 'The g3-types link must remain null in the packet')
            status, selected, basis = 'needs_review', None, 'explicit_null_link_not_approved'
        elif role == 'primary':
            require(link['proposal_key'] == entry['primary_proposal'], 'Primary KU differs from packet')
            status, selected, basis = 'approved', 'primary', 'owner_primary_449'
            primary.append(key)
        elif role == 'supporting':
            require(entry['owner_review_bucket'] == 'D_MULTI' and link['proposal_key'] in entry['supporting_proposals'],
                    'Supporting must be an independently specified D_MULTI link')
            status, selected, basis = 'approved', 'supporting', 'owner_supporting_11'
            supporting.append(key)
        else:
            raise scope.proposal.legacy.stage1.AuditError('Unexpected unapproved link outside the explicit null exception')
        require(d['review_status'] == status and d['selected_role'] == selected and d['decision_basis'] == basis,
                'Unauthorized role or decision: '+str(key))
        if status != 'approved':
            pending_links.append(key)
    require({cid for cid, _ in primary} == approved_ids and len(primary) == 449, 'Expected exactly 449 approved primary links')
    require(len(supporting) == len({cid for cid, _ in supporting}) == 11 and
            {cid for cid, _ in supporting} == {e['chunk_id'] for e in packet['entries'] if e['owner_review_bucket'] == 'D_MULTI'},
            'Expected exactly 11 separately approved supporting links')
    require(set(pending_links) == {(cid, entries[cid]['primary_proposal']) for cid in HELD} | {NULL_LINK},
            'Only nine held primary links and one explicit null link remain pending inside packet')
    return primary, supporting, pending_links


def build(data):
    primary, supporting, pending = validate(data)
    record = data['record']
    approved_ids = {cid for cid, _ in primary}
    return {'version': 1, 'stage': 'week5_stage2_owner_mapping_approval_review', 'integrity_status': 'passed',
            'review_status': 'partially_approved', 'ready_for_import': False,
            'authority': deepcopy(record['authority']), 'decision_record': DECISIONS,
            'decision_record_sha256': data['record_sha256'], 'input_sha256': deepcopy(data['input_sha256']),
            'summary': {'packet_chunks': 458, 'approved_primary_links': len(primary),
                        'approved_supporting_links': len(supporting), 'approved_links_total': len(primary)+len(supporting),
                        'approved_primary_chunks': 449, 'fully_approved_packet_chunks': 448,
                        'partially_approved_packet_chunks': 1, 'pending_packet_links': len(pending),
                        'pending_primary_chunks': 204, 'source_warning_chunks_preserved': 78},
            'approved_primary_chunk_ids': [e['chunk_id'] for e in data['baseline']['packet']['entries'] if e['chunk_id'] in approved_ids],
            'approved_supporting_links': [{'chunk_id': cid, 'proposal_key': key, 'selected_role': 'supporting'} for cid, key in supporting],
            'partially_approved_chunks': [{'chunk_id': NULL_LINK[0], 'unapproved_proposal_key': NULL_LINK[1],
                                         'selected_role': None, 'link_review_status': 'needs_review'}],
            'pending_groups': deepcopy(record['pending_groups']), 'source_warnings': deepcopy(record['source_warnings']),
            'controls': deepcopy(record['controls']), 'baseline_files_unchanged': True,
            'verification_scope': 'Programmatic identity, exact link authorization, checksums and pending states only; owner decision is the approval authority, not this validator.'}


def markdown(report):
    if report['integrity_status'] != 'passed':
        return '# Kiểm tra quyết định mapping Chặng 2\n\n'+report['integrity_status']+': '+report['error']+'\n\nKhông xác nhận phê duyệt từ lần kiểm tra này; ready_for_import=false.\n'
    lines = ['# Quyết định mapping của người phụ trách — Tuần 5, Chặng 2', '',
             '**Đã ghi nhận 449 primary và 11 supporting được người phụ trách phê duyệt. `ready_for_import=false`.**', '',
             'Hồ sơ chính thức: `stage2_mapping_owner_decisions.json`. Mỗi bản ghi trong `link_decisions` gắn chunk_id, proposal_key, '
             'vai trò đề xuất, vai trò được chọn, trạng thái và hash liên kết gốc. Tổng 470 liên kết trong packet: 460 được duyệt, 10 chưa duyệt.', '',
             '## Phạm vi và các trường hợp giữ lại', '',
             '- 449 ID lấy đúng từ 458 ID packet trừ 9 ID tạm giữ; chỉ phê duyệt primary theo KU đã đề xuất.',
             '- 11 supporting của 11 chunk D_MULTI được ghi riêng từng KU; không kế thừa vai trò primary.',
             f'- `{NULL_LINK[0]}`: primary được duyệt, nhưng liên kết `{NULL_LINK[1]}` vẫn null / needs_review. '
             'Vì vậy 448 chunk có toàn bộ liên kết trong packet được duyệt, 1 chunk được duyệt một phần.',
             '- 204 chunk chưa được duyệt primary: 2 g5-software + 7 g5-organize + 58 cảnh báo nguồn + 8 ngoại lệ + 129 chưa có primary.',
             '- Giữ nguyên 78 cảnh báo nguồn; chính sách nguồn A không xác thực xuất bản và không gỡ cảnh báo.', '',
             '| Nhóm chờ duyệt | Số chunk |', '|---|---:|']
    for key, item in report['pending_groups'].items():
        lines.append(f"| {key} | {len(item['chunk_ids'])} |")
    lines += ['', 'Chín ID tạm giữ trong packet:']
    for key in ('held_software', 'held_organize'):
        for cid in report['pending_groups'][key]['chunk_ids']:
            lines.append(f'- `{cid}` — {key}.')
    lines += ['', '## Tính toàn vẹn và thứ tự hồ sơ', '',
              'Packet, dataset Tuần 3, hồ sơ đề xuất phiên bản 3 và hồ sơ chốt phạm vi trước đó giữ nguyên byte. '
              'Các hồ sơ cũ mô tả trạng thái tại thời điểm lập; quyết định mới bổ sung phê duyệt đúng các liên kết được nêu trong hồ sơ riêng này. '
              'Không ghi đè đề xuất hoặc sửa định nghĩa KU. Không nhập DB, không Chặng 3, không API/mạng.',
              'SHA-256 của quyết định: `'+report['decision_record_sha256']+'`.',
              'SHA-256 packet: `'+report['input_sha256'][scope.PACKET]+'`.',
              'SHA-256 dataset: `'+report['input_sha256'][scope.proposal.MVP_DATASET]+'`.', '',
              '## Tái lập offline', '',
              '`python -B -X utf8 backend/scripts/review_owner_mapping_approval.py` kiểm tra mà không ghi. '
              'Thêm `--write-reports` chỉ tái tạo báo cáo JSON/Markdown và manifest bổ sung; không tạo hoặc sửa quyết định phê duyệt.',
              '`python -B -X utf8 backend/scripts/test_week5_offline.py` chạy toàn bộ kiểm thử trong workspace.',
              'Manifest bổ sung bao gồm toàn bộ 43 file của hồ sơ phạm vi trước đó và 5 file quyết định/kiểm tra/báo cáo mới (48 checksum, chưa tính chính manifest).', '',
              'Kiểm tra chương trình chứng minh ID, KU, vai trò, hash và phạm vi khớp quyết định. '
              'Thẩm quyền phê duyệt chuyên môn là quyết định của người phụ trách; kiểm thử không tự phê duyệt hoặc đánh giá lại nội dung.', '']
    return '\n'.join(lines)+'\n'


def write_reports(root, report):
    root = root.resolve()
    baseline = scope.read(root, scope.MANIFEST)
    paths = set(baseline['files']) | {scope.MANIFEST, DECISIONS, SCRIPT, TEST, JSON_REPORT, MD_REPORT}
    payloads = {JSON_REPORT: json.dumps(report, ensure_ascii=False, indent=2)+'\n', MD_REPORT: markdown(report)}
    hashes, missing = {}, []
    for relative in sorted(paths):
        path = (root/relative).resolve()
        require(path.is_relative_to(root), 'Manifest input escapes workspace')
        if relative in payloads:
            blob = payloads[relative].encode('utf-8')
        elif path.is_file():
            blob = path.read_bytes()
        else:
            missing.append(relative)
            continue
        hashes[relative] = {'sha256': sha(blob), 'bytes': len(blob)}
    require(not missing or report['integrity_status'] != 'passed', 'Cannot publish passed manifest with missing artifacts')
    payloads[MANIFEST] = json.dumps({'version': 1, 'kind': 'OWNER_MAPPING_APPROVAL_AUDIT_MANIFEST',
        'integrity_status': report['integrity_status'], 'review_status': report.get('review_status', 'needs_review'),
        'ready_for_import': False, 'artifact_count_excluding_this_manifest': len(hashes),
        'missing_artifacts': missing, 'files': hashes}, ensure_ascii=False, indent=2)+'\n'
    for relative, content in payloads.items():
        target = (root/relative).resolve()
        require(target.is_relative_to(root), 'Report output escapes workspace')
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix='.owner-approval-', suffix='.tmp', delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(content.encode('utf-8'))
        try:
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write-reports', action='store_true')
    args = parser.parse_args(argv)
    try:
        result = build(load(args.root))
    except (scope.proposal.legacy.stage1.AuditError, KeyError, TypeError, ValueError, OSError) as exc:
        result = {'integrity_status': 'incomplete' if isinstance(exc, FileNotFoundError) else 'failed',
                  'review_status': 'needs_review', 'ready_for_import': False, 'error': str(exc)}
    if args.write_reports:
        write_reports(args.root, result)
    print(json.dumps({key: result.get(key) for key in ('integrity_status', 'review_status', 'ready_for_import', 'summary', 'error')}, ensure_ascii=False, indent=2))
    return {'passed': 0, 'failed': 1, 'incomplete': 2}[result['integrity_status']]


if __name__ == '__main__':
    sys.exit(main())
