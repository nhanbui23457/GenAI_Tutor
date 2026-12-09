"""Explicit scope IDs and policy approval must never turn into approved mappings."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import shutil
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'backend/scripts'))
import review_owner_mapping_scope as scope


class OwnerScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.loaded=scope.load(ROOT)
        cls.result=scope.build(cls.loaded)

    def setUp(self):
        self.data=deepcopy(self.loaded)
        self.packet=self.data['packet'];self.owner=self.data['owner']

    def invalid(self,message):
        with self.assertRaisesRegex(scope.proposal.legacy.stage1.AuditError,message):scope.build(self.data)

    def test_exact_packet_order_partition_and_role_counts_are_preserved(self):
        before=deepcopy(self.data);result=scope.build(self.data)
        self.assertEqual(self.data,before)
        self.assertEqual(result['review_scope']['chunk_ids'],[e['chunk_id'] for e in self.packet['entries']])
        self.assertEqual({g['bucket']:g['count'] for g in result['review_scope']['groups']},scope.BUCKETS)
        all_ids=result['review_scope']['chunk_ids']+[cid for ids in result['exclusions'].values() for cid in ids]
        self.assertEqual((len(all_ids),len(set(all_ids))),(653,653))
        self.assertEqual(result['global_roles_unchanged'],{'primary_chunks':524,'supporting_chunks':15,'chunks_without_role':129})
        self.assertEqual(len(result['review_scope']['null_links_inside_scope']),1)
        self.assertFalse(result['readiness']['all_458_links_evidence_complete'])

    def test_missing_entry_is_not_reconstructed_from_exclusions(self):
        self.packet['entries'].pop()
        self.invalid('exactly 458 distinct IDs')

    def test_duplicate_id_is_rejected_even_if_count_stays_458(self):
        self.packet['entries'][-1]=deepcopy(self.packet['entries'][0])
        self.invalid('Duplicate packet chunk ID')

    def test_unknown_id_cannot_replace_an_entry(self):
        self.packet['entries'][0]['chunk_id']='00000000-0000-0000-0000-000000000000'
        self.invalid('outside the selected MVP')

    def test_source_held_id_cannot_be_swapped_into_scope(self):
        held=self.packet['exclusions']['58_source_primary_ids'][0]
        self.packet['entries'][0]['chunk_id']=held
        self.invalid('overlap')

    def test_same_total_with_different_bucket_counts_fails(self):
        self.packet['entries'][0]['owner_review_bucket']='A_STANDARD_TEXT'
        self.invalid('Actual five bucket counts differ')

    def test_visual_text_swap_does_not_pass_unchanged_counts(self):
        a=next(e for e in self.packet['entries'] if e['owner_review_bucket']=='A_STANDARD_TEXT')
        b=next(e for e in self.packet['entries'] if e['owner_review_bucket']=='B_STANDARD_VISUAL')
        a['owner_review_bucket'],b['owner_review_bucket']=b['owner_review_bucket'],a['owner_review_bucket']
        self.invalid('bucket')

    def test_role_change_is_rejected_without_copying_roles_to_current_proposals(self):
        self.packet['entries'][0]['role_links'][0]['role_proposal']=None
        self.invalid('role proposal differs')

    def test_owner_selection_or_status_cannot_approve_mapping(self):
        original=deepcopy(self.packet)
        for mutation in ('entry_role','link_role','status','import','ku_approval'):
            with self.subTest(mutation=mutation):
                self.packet.clear();self.packet.update(deepcopy(original))
                if mutation=='entry_role':self.packet['entries'][0]['owner_selected_role']='primary'
                elif mutation=='link_role':self.packet['entries'][0]['role_links'][0]['owner_selected_role']='primary'
                elif mutation=='status':self.packet['entries'][0]['mapping_review_status']='approved'
                elif mutation=='import':self.packet['approval_controls']['ready_for_import']=True
                else:self.packet['by_primary_ku'][0]['owner_mapping_approved']=True
                self.invalid('cannot')

    def test_rehashed_changed_text_is_still_rejected(self):
        e=self.packet['entries'][0];e['full_content']='Nội dung khác';e['content_sha256']=scope.sha(e['full_content'].encode())
        self.invalid('content/context metadata differs')

    def test_context_or_image_evidence_cannot_be_dropped(self):
        original=deepcopy(self.packet)
        e=next(e for e in self.packet['entries'] if e['context_chunk_ids']);e['context_chunk_ids']=[]
        self.invalid('content/context metadata differs')
        self.packet.clear();self.packet.update(original)
        e=next(e for e in self.packet['entries'] if e['images_sha256']);e['images_sha256']=[]
        self.invalid('image evidence differs')

    def test_sgk_pages_and_reason_must_match_the_original_role_review(self):
        link=self.packet['entries'][0]['role_links'][0];old=deepcopy(link)
        link['sgk_evidence_pages']=['sgk-cd3 PDF 999'];self.invalid('rationale/SGK pages differ')
        link.clear();link.update(old);link['reason']='Đủ vì chỉ có một KU.'
        self.invalid('rationale/SGK pages differ')

    def test_ku_summary_cannot_substitute_an_id(self):
        group=self.packet['by_primary_ku'][0];group['chunk_ids'][0]=self.packet['entries'][0]['chunk_id']
        self.invalid('By-KU IDs/count differ')

    def test_remaining_47_are_exactly_44_new_and_three_seed_objectives(self):
        d=self.owner['definition_decisions']
        self.assertEqual((len(d['remaining_47']),sum(x['seed_objective'] for x in d['remaining_47'])),(47,3))
        item=d['remaining_47'][0];item['current_objective']='Tự sửa định nghĩa';item['objective_sha256']=scope.sha(item['current_objective'].encode())
        self.invalid('Retained owner objective snapshot differs')

    def test_organize_draft_and_cancelled_merge_stay_separate(self):
        self.owner['definition_decisions']['g5_organize']['owner_resolution']='definition_final'
        self.invalid('Pending organize/separate slides decision changed')

    def test_source_policy_cannot_remove_warnings_or_assert_publisher_authenticity(self):
        source=self.owner['source_policy_A']
        source['publisher_authenticity_confirmed']=True;self.invalid('preserve 78 warnings')
        source['publisher_authenticity_confirmed']=False;source['warning_chunk_ids'].pop()
        self.invalid('preserve 78 warnings')

    def test_source_policy_a_matches_owner_verbatim_utf8(self):
        expected='Học liệu VBT tổng hợp từ web được tiếp tục đánh giá như học liệu tham khảo, chưa xác thực xuất bản.'
        text=(ROOT/scope.DECISIONS).read_bytes().decode('utf-8')
        self.assertEqual(self.owner['source_policy_A']['policy'],expected)
        self.assertEqual(self.result['source_policy_A']['policy'],expected)
        self.assertIn(expected,text)

    def test_exception_policy_titles_and_rules_match_owner_verbatim_utf8(self):
        expected={
            'CONTEXT':('Ngữ cảnh',
                'Bắt buộc đọc câu hỏi trước đó qua liên kết ngữ cảnh đã có.\n'
                'Áp dụng cho các câu hỏi tham chiếu Câu 1/Câu 8. Không được sử dụng riêng chunk nếu thiếu ngữ cảnh cần thiết.'),
            'SCHOOL_WEBSITE':('Website trường học',
                'AI hướng dẫn cách tìm; không tự bịa địa chỉ hay thông tin trường.\n'
                'Không giả định website hoặc dữ liệu của một trường cụ thể khi nguồn không cung cấp.'),
            'UI_VERSION':('Phiên bản giao diện',
                'Chỉ giải thích đáp án theo phiên bản phần mềm và hình minh họa tương ứng.\n'
                'Áp dụng cho các thao tác View, Small icons. Không tự suy diễn giao diện của phiên bản phần mềm khác.'),
            'TEXTBOOK_IMAGE':('Ảnh SGK',
                'Cần đối chiếu hình gốc; chưa cho AI nhận dạng hình chỉ từ văn bản.\n'
                'Áp dụng cho chunk SGK nhắc đến Hình 1 nhưng thiếu ảnh tương ứng trong metadata.')}
        text=(ROOT/scope.DECISIONS).read_bytes().decode('utf-8')
        for source in (self.owner,self.result):
            actual={p['policy_id']:(p['title'],p['approved_rule_text']) for p in source['exception_policies']}
            self.assertEqual(actual,expected)
        for title,rule in expected.values():
            with self.subTest(title=title):
                self.assertIn(title,text)
                self.assertIn(json.dumps(rule,ensure_ascii=False),text)

    def test_exception_policy_does_not_approve_or_implement_mapping(self):
        policies=self.owner['exception_policies']
        self.assertEqual([len(p['chunk_ids']) for p in policies],[2,2,3,1])
        policies[0]['runtime_implemented']=True;self.invalid('policy-only')
        policies[0]['runtime_implemented']=False;policies[0]['mapping_status']='approved'
        self.invalid('cannot approve mappings')

    def test_exception_policy_id_cannot_be_replaced(self):
        self.owner['exception_policies'][0]['chunk_ids'][0]=self.packet['entries'][0]['chunk_id']
        self.invalid('policy IDs differ')

    def test_two_missing_auxiliary_histories_do_not_require_recreating_lists(self):
        checks={c['file']:c for c in self.result['source_provenance_checks']}
        self.assertTrue(self.result['packet_sufficient_for_exact_scope_validation'])
        for name in scope.AUXILIARY_SOURCES:
            self.assertEqual(checks[name]['status'],'unavailable_auxiliary_provenance')
            self.assertFalse(checks[name]['reconstructed'])
        for name in scope.DIRECT_SOURCES:self.assertEqual(checks[name]['status'],'checksum_verified')

    def test_missing_canonical_packet_cannot_fall_back_to_tmp_or_infer_scope(self):
        original=Path.is_file
        with patch.object(Path,'is_file',lambda p:False if p==ROOT/scope.PACKET else original(p)):
            with self.assertRaisesRegex(FileNotFoundError,'no fallback'):scope.load(ROOT)

    def test_packet_byte_drift_fails_before_semantic_validation(self):
        original=Path.read_bytes
        def changed(path):
            data=original(path)
            return data+b'\n' if path==ROOT/scope.PACKET else data
        with patch.object(Path,'read_bytes',changed):
            with self.assertRaisesRegex(scope.proposal.legacy.stage1.AuditError,'Packet bytes differ'):scope.load(ROOT)

    def test_available_auxiliary_with_wrong_checksum_is_reported_not_ignored(self):
        missing=ROOT/scope.FOLDER/'week5_stage2_final_mapping_recommendations.json'
        is_file,read_bytes=Path.is_file,Path.read_bytes
        with patch.object(Path,'is_file',lambda p:True if p==missing else is_file(p)), \
             patch.object(Path,'read_bytes',lambda p:b'not the reviewed source' if p==missing else read_bytes(p)):
            with self.assertRaisesRegex(scope.proposal.legacy.stage1.AuditError,'source checksum mismatch'):scope.load(ROOT)

    def test_default_run_is_read_only_and_offline(self):
        with patch.object(socket,'socket',side_effect=AssertionError('Network forbidden')), \
             patch.object(scope,'write_reports',side_effect=AssertionError('Default must not write')),redirect_stdout(io.StringIO()) as output:
            code=scope.main([])
        self.assertEqual(code,0,output.getvalue())

    def test_additive_manifest_reproduces_and_failure_invalidates_only_new_reports(self):
        files=set(self.loaded['base_manifest']['files'])|{scope.FOLDER+'proposal_handoff_manifest.json',scope.PACKET,scope.DECISIONS,scope.SCRIPT,scope.TEST}
        with tempfile.TemporaryDirectory(prefix='.owner-scope-test-',dir=ROOT/'backend/tests/retrieval') as folder:
            root=Path(folder);self.assertTrue(root.resolve().is_relative_to(ROOT.resolve()))
            for relative in files:
                target=root/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target)
            scope.write_reports(root,self.result)
            exported=json.loads((root/scope.JSON_REPORT).read_bytes().decode('utf-8'))
            markdown=(root/scope.MD_REPORT).read_bytes().decode('utf-8')
            self.assertEqual(exported['source_policy_A']['policy'],self.owner['source_policy_A']['policy'])
            self.assertEqual(exported['exception_policies'],self.owner['exception_policies'])
            for policy in self.owner['exception_policies']:
                self.assertIn(policy['title'],markdown)
                self.assertIn(policy['approved_rule_text'],markdown)
            manifest=scope.read(root,scope.MANIFEST)
            self.assertEqual(len(manifest['files']),42)
            scope.proposal.check_pins(root,{p:m['sha256'] for p,m in manifest['files'].items()})
            outputs={p:(root/p).read_bytes() for p in (scope.JSON_REPORT,scope.MD_REPORT,scope.MANIFEST)}
            scope.write_reports(root,self.result)
            self.assertTrue(all((root/p).read_bytes()==blob for p,blob in outputs.items()))
            original=(root/scope.FOLDER/'mapping_proposals.json').read_bytes()
            (root/scope.PACKET).unlink()
            with redirect_stdout(io.StringIO()):code=scope.main(['--root',str(root),'--write-reports'])
            self.assertEqual(code,2)
            self.assertEqual(scope.read(root,scope.JSON_REPORT)['integrity_status'],'incomplete')
            self.assertEqual(scope.read(root,scope.MANIFEST)['ready_for_import'],False)
            self.assertEqual((root/scope.FOLDER/'mapping_proposals.json').read_bytes(),original)
            self.assertFalse(list((root/scope.FOLDER).glob('.owner-scope-*.tmp')))


if __name__=='__main__':unittest.main()
