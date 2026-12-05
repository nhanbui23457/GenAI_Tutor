"""Regression contracts for evidence-based roles and pending KU decisions."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'backend/scripts'))
import propose_rag_mapping as proposal


class QualityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.loaded=proposal.load(ROOT)
        cls.report=proposal.build(*cls.loaded)

    def setUp(self):
        self.data,self.plan,self.annotations,self.observations,self.recheck=deepcopy(self.loaded)
        self.quality=self.annotations['_quality_review']

    def build(self):
        return proposal.build(self.data,self.plan,self.annotations,self.observations,self.recheck)

    def assessment(self,unit,kind):
        return next(r for r in self.quality['role_reviews'] if (r['unit_key'],r['content_type'])==(unit,kind))

    def row(self,unit,kind,report=None):
        return next(r for r in (report or self.report)['chunks'] if (r['unit_key'],r['content_type'])==(unit,kind))

    def roles(self,unit,kind,report=None):
        return {l['proposal_key']:l['role_proposal'] for l in self.row(unit,kind,report)['knowledge_unit_roles']}

    def invalid(self,message):
        with self.assertRaisesRegex(proposal.legacy.stage1.AuditError,message): self.build()

    def test_missing_review_never_promotes_the_only_candidate(self):
        a=self.assessment('vbt-cd3-A1-B4-A22','solution')
        self.quality['role_reviews'].remove(a)
        result=self.build()
        row=self.row(a['unit_key'],'solution',result)
        self.assertEqual(len(row['proposed_keys']),1)
        self.assertEqual(row['role_review_status'],'missing_review')
        self.assertEqual(row['knowledge_unit_roles'][0]['role_proposal'],None)
        self.assertTrue(row['role_review_reason'])

    def test_single_candidate_with_ambiguous_content_stays_null(self):
        row=self.row('cd4-e1-b2-format','theory')
        self.assertEqual(row['proposed_keys'],['g4-slide-format'])
        self.assertIsNone(row['knowledge_unit_roles'][0]['role_proposal'])
        self.assertIn('Caps Lock',row['role_review_reason'])

    def test_explanatory_solution_can_be_primary(self):
        self.assertEqual(self.roles('vbt-cd3-A1-B4-A22','solution'),{'g3-power':'primary'})
        self.assertEqual(self.roles('cd3-a1-b4-shutdown','theory'),{'g3-power':'primary'})

    def test_code_only_solution_requires_context_and_has_no_role(self):
        for unit in ('vbt-cd3-A1-B1-A4','vbt-cd4-A2-B1-15','vbt-cd5-F-B1-1'):
            with self.subTest(unit=unit):
                row=self.row(unit,'solution')
                self.assertEqual(row['context_dependence'],'answer_code_requires_context')
                self.assertTrue(row['context_dependent'])
                self.assertIn(row['parent_question_id'],row['context_chunk_ids'])
                self.assertTrue(all(v is None for v in self.roles(unit,'solution').values()))

    def test_context_dependent_label_is_not_automatically_supporting(self):
        row=self.row('vbt-ctst3-B8-3','solution')
        self.assertTrue(row['context_dependent'])
        self.assertTrue(all(v is None for v in self.roles(row['unit_key'],'solution').values()))
        self.assertTrue(row['requires_visual_context'])

    def test_multi_ku_roles_are_per_link_with_separate_evidence(self):
        row=self.row('vbt-cd4-E1-B1-7','question')
        self.assertEqual(self.roles(row['unit_key'],'question'),{'g4-slides':'primary','g4-slide-save':'supporting'})
        for link in row['knowledge_unit_roles']:
            self.assertTrue(link['reason'])
            self.assertTrue(link['sgk_evidence'])
            self.assertTrue(link['objective_sha256'])
            self.assertIsNone(link['selected_role'])

    def test_equal_objectives_do_not_choose_first_candidate(self):
        for unit,kind in [('vbt-kntt3-B1-6','question'),('vbt-ctst3-B4-5','solution'),('cd3-a1-b5-summary','summary')]:
            with self.subTest(unit=unit,kind=kind):
                roles=self.roles(unit,kind)
                self.assertGreater(len(roles),1)
                self.assertTrue(all(v is None for v in roles.values()))

    def test_question_and_solution_roles_are_not_copied(self):
        self.assertEqual(self.roles('vbt-kntt3-B4-8','question')['g3-desktop'],'primary')
        self.assertTrue(all(v is None for v in self.roles('vbt-kntt3-B4-8','solution').values()))
        self.assertEqual(self.roles('vbt-kntt3-B5-9','question')['g3-typing'],'supporting')
        self.assertEqual(self.roles('vbt-kntt3-B5-9','solution'),{'g3-typing-app':'primary'})

    def test_changing_question_role_does_not_change_solution_role(self):
        a=self.assessment('vbt-cd3-A1-B4-A22','question')
        a['links'][0]['role_proposal']=None
        a['links'][0]['reason']='Chờ xem lại yêu cầu câu hỏi; không quyết định cho lời giải.'
        result=self.build()
        self.assertIsNone(self.roles(a['unit_key'],'question',result)['g3-power'])
        self.assertEqual(self.roles(a['unit_key'],'solution',result)['g3-power'],'primary')

    def test_stale_content_objective_context_or_image_discards_roles(self):
        unit='vbt-cd3-A1-B1-A5'
        original=deepcopy(self.quality)
        for mutation in ('content','objective','context','image'):
            with self.subTest(mutation=mutation):
                self.quality.clear(); self.quality.update(deepcopy(original))
                a=self.assessment(unit,'solution')
                if mutation=='content': a['content_sha256']='0'*64
                elif mutation=='objective': a['links'][0]['objective_sha256']='0'*64
                elif mutation=='context': a['context_evidence'][0]['content_sha256']='0'*64
                else: a['image_evidence'].append({'owner_chunk_id':a['chunk_id'],'sha256':'0'*64})
                result=self.build()
                self.assertEqual(self.row(unit,'solution',result)['role_review_status'],'stale_review')
                self.assertTrue(all(v is None for v in self.roles(unit,'solution',result).values()))

    def test_two_primary_links_rejected(self):
        a=self.assessment('vbt-cd4-E1-B1-7','question')
        for link in a['links']: link['role_proposal']='primary'
        self.invalid('At most one primary')

    def test_selected_role_cannot_be_written_at_any_review_level(self):
        self.assessment('vbt-cd3-A1-B4-A22','solution')['links'][0]['selected_role']='primary'
        self.invalid('cannot select an approved role')

    def test_pair_inheritance_is_explicitly_rejected(self):
        self.assessment('vbt-cd3-A1-B4-A22','solution')['inherited_from_pair']=True
        self.invalid('cannot be inherited')

    def test_sgk_evidence_is_required_and_hash_checked(self):
        a=self.assessment('vbt-cd3-A1-B4-A22','solution')
        old=deepcopy(a['links'][0]['sgk_evidence'])
        a['links'][0]['sgk_evidence']=[]
        self.invalid('needs SGK evidence')
        a['links'][0]['sgk_evidence']=old
        a['links'][0]['sgk_evidence'][0]['content_sha256']='0'*64
        self.invalid('Stale role SGK evidence')

    def test_code_answer_cannot_gain_role_by_editing_the_role_field(self):
        self.assessment('vbt-cd3-A1-B1-A4','solution')['links'][0]['role_proposal']='supporting'
        self.invalid('no independent role evidence')

    def test_definition_comparisons_cover_all_59_without_catalog_mutation(self):
        q=self.report['quality_review']
        self.assertEqual(len(q['definition_reviews']),59)
        self.assertEqual({d['proposal_key'] for d in q['definition_reviews']},
                         {k for f in q['definition_findings'] for k in f['proposal_keys']})
        self.assertEqual(q['programmatic_checks']['objective_pairs_compared'],1711)
        self.assertTrue(all(not d['applied'] and not d['catalog_id_changed'] for d in q['definition_reviews']))
        self.assertFalse(any(d['action_proposal']=='merge' for d in q['definition_reviews']))
        kept=next(d for d in q['definition_reviews'] if d['proposal_key']=='g3-slides')
        self.assertEqual(kept['action_proposal'],'keep')
        self.assertIsNone(kept['merge_into_existing_key'])
        self.assertEqual(kept['affected_chunk_ids'],['4adae84f-25c8-518b-836b-638fbb496297'])
        self.assertEqual(self.row('ctst3-b12-presentation-steps','example')['proposed_keys'],['g3-slides'])

    def test_unmapped_cases_keep_parent_and_do_not_force_eight_new_links(self):
        cases=self.report['quality_review']['unmapped_chunk_cases']
        self.assertEqual(len(cases),8)
        self.assertEqual(sum(c['new_evidence'] is None for c in cases),6)
        for c in cases:
            row=self.row(c['unit_key'],c['content_type'])
            self.assertEqual(row['proposed_keys'],[])
            self.assertEqual(row['knowledge_unit_roles'],[])
            self.assertIsNone(c['proposed_ku_key'])
            self.assertIsNone(c['role_proposal'])
            if c['content_type']=='solution': self.assertIn(c['parent_question_id'],c['context_chunk_ids'])

    def test_caps_lock_evidence_does_not_claim_shift_or_font_mapping(self):
        evidence=self.report['quality_review']['caps_lock_evidence']
        self.assertEqual(evidence['pdf_pages'],[31,32])
        self.assertTrue(evidence['caps_lock_supported'])
        self.assertFalse(evidence['shift_supported_on_these_pages'])
        for kind in ('question','solution'):
            row=self.row('vbt-cd4-E1-B2-10',kind)
            self.assertEqual(row['no_ku_reason'],'caps_shift_objective_agreed_ku_mapping_not_authorized')
            self.assertEqual(row['proposed_keys'],[])

    def test_shift_cannot_be_asserted_from_the_checked_caps_lock_pages(self):
        self.quality['caps_lock_evidence']['shift_supported_on_these_pages']=True
        self.invalid('not Shift')

    def test_approval_and_applied_definition_edits_are_rejected(self):
        self.quality['definition_reviews'][0]['applied']=True
        self.invalid('remain unapplied')

    def test_summary_counts_distinguish_roles_unknowns_and_approval(self):
        s=self.report['quality_review']['summary']
        self.assertEqual((s['primary_chunks'],s['supporting_chunks'],s['chunks_without_role_proposal']),(524,15,129))
        self.assertEqual(s['primary_chunks']+s['chunks_without_role_proposal'],653)
        self.assertEqual(s['partially_unresolved_chunks'],1)
        self.assertEqual(s['missing_or_stale_role_reviews'],0)
        self.assertEqual(s['approved_roles'],0)
        self.assertTrue(all(r['role_proposal'] is None and r['selected_role'] is None for r in self.report['chunks']))

    def test_owner_decisions_apply_exactly_three_wordings_and_keep_nine(self):
        decisions=self.annotations['_owner_decisions']['definition_decisions']
        definitions={d['proposal_key']:d for d in self.annotations['definitions']}
        expected={
            'g3-desktop':'Sử dụng các thao tác chuột để chọn, di chuyển biểu tượng, mở và đóng phần mềm trên màn hình nền theo tình huống trong SGK.',
            'g3-human-processing':'Xác định thông tin con người tiếp nhận, việc bộ não xử lí thông tin đó và kết quả của quá trình xử lí trong các tình huống cụ thể.',
            'g4-slides':'Khởi động phần mềm trình chiếu và tạo trang chiếu đơn giản bằng cách thêm trang, chọn bố cục phù hợp, nhập văn bản và chèn ảnh theo yêu cầu; phân biệt với thao tác lưu, định dạng và tạo hiệu ứng.'}
        self.assertEqual(len(decisions),12)
        for d in decisions:
            self.assertEqual(definitions[d['proposal_key']]['learning_objective'],expected.get(d['proposal_key'],d['previous_objective']))
            self.assertFalse(d['database_changed'])
            self.assertEqual(d['mapping_status'],'mapping_not_approved')
        self.assertEqual(self.report['quality_review']['summary']['definition_actions'],{'keep':56,'definition_updated':3})

    def test_retained_wording_cannot_be_silently_revised(self):
        definition=next(d for d in self.annotations['definitions'] if d['proposal_key']=='g5-product')
        definition['learning_objective']='Tự thay định nghĩa không được duyệt.'
        self.invalid('Owner objective differs')

    def test_cancelled_merge_cannot_reappear_in_active_quality_recommendations(self):
        d=next(d for d in self.quality['definition_reviews'] if d['proposal_key']=='g3-slides')
        d.update(action_proposal='merge',merge_into_existing_key='G3_F_01')
        self.invalid('revives cancelled merge')

    def test_changed_definitions_have_fresh_hashes_for_all_44_rechecked_chunks(self):
        record=self.annotations['_owner_decisions']; checks=record['role_reassessment']['links']
        self.assertEqual(len(checks),44)
        definitions={d['proposal_key']:d for d in self.annotations['definitions']}
        for check in checks:
            a=next(a for a in self.quality['role_reviews'] if a['chunk_id']==check['chunk_id'])
            link=next(l for l in a['links'] if l['proposal_key']==check['proposal_key'])
            expected=proposal.sha(definitions[link['proposal_key']]['learning_objective'].encode())
            self.assertEqual(link['objective_sha256'],expected)
            self.assertNotEqual(link['objective_sha256'],link['definition_recheck']['previous_objective_sha256'])
            self.assertTrue(link['definition_recheck']['reason'])

    def test_old_objective_hash_cannot_preserve_primary_after_definition_change(self):
        a=self.assessment('vbt-cd4-E1-B1-1','solution');link=a['links'][0]
        link['objective_sha256']=link['definition_recheck']['previous_objective_sha256']
        result=self.build()
        self.assertIsNone(self.roles(a['unit_key'],'solution',result)['g4-slides'])
        self.assertEqual(self.row(a['unit_key'],'solution',result)['role_review_status'],'stale_review')

    def test_delta_is_exactly_two_context_holds_and_one_cancelled_merge_reassessment(self):
        delta=self.report['quality_review']['mapping_comparison']
        changes={c['chunk_id']:(c['before'],c['after']) for c in delta['role_changes']}
        self.assertEqual(changes,{'8c144683-e9bf-5b65-8540-805d2bc92b9a':('primary',None),
                                 '9eb890ae-abec-5ef9-8f55-779144b311ad':('primary',None),
                                 '4adae84f-25c8-518b-836b-638fbb496297':(None,'primary')})
        self.assertTrue(delta['candidate_sets_unchanged'])
        self.assertEqual((delta['after']['multi_ku_chunks'],delta['after']['unmapped_chunks']),(44,8))
        for unit in ('ctst3-b2-brain','kntt3-b2-brain'):
            self.assertTrue(self.row(unit,'summary')['context_dependent'])

    def test_policy_approval_cannot_force_roles_approve_mapping_or_change_review_status(self):
        record=self.annotations['_owner_decisions']; original=deepcopy(record)
        for field,value in [('primary_required',True),('role_proposals_are_mapping_approval',True),('question_solution_independent',False)]:
            with self.subTest(field=field):
                record.clear();record.update(deepcopy(original));record['role_policy'][field]=value
                self.invalid('Role policy cannot')
        record.clear();record.update(deepcopy(original));record['review_status']='approved'
        self.invalid('must remain needs_review')

    def test_generic_solution_policy_cannot_enable_standalone_guidance_or_retrieval(self):
        policy=self.annotations['_owner_decisions']['generic_solution_policy']
        self.assertEqual(len(policy['chunk_ids']),6)
        for field in ('independent_ku_allowed','standalone_student_guidance_allowed','retrieval_implemented'):
            with self.subTest(field=field):
                policy[field]=True
                self.invalid('cannot create standalone guidance or retrieval')
                policy[field]=False

    def test_ten_handling_groups_preserve_twelve_content_holds_and_context(self):
        handling=self.annotations['_owner_decisions']['content_handling'];self.assertEqual(len(handling['groups']),10)
        cases=[c for g in handling['groups'] for c in g['cases']];self.assertEqual(len(cases),12)
        by_id={r['chunk_id']:r for r in self.report['chunks']}
        for case in cases:
            row=by_id[case['chunk_id']]
            self.assertTrue(all(l['role_proposal'] is None for l in row['knowledge_unit_roles']))
            if row['content_type']=='solution':
                self.assertTrue(row['context_dependent'])
                self.assertIn(row['parent_question_id'],row['context_chunk_ids'])
        handling['source_edits_allowed']=True;self.invalid('cannot edit source')

    def test_shift_has_selected_sgk_evidence_but_no_cross_grade_mapping_authorization(self):
        caps=self.annotations['_owner_decisions']['caps_shift'];evidence={e['evidence_id']:e for e in caps['evidence']}
        self.assertEqual(evidence['SHIFT-SGK-3']['chunk_id'],'80d8b492-52fe-56f8-b20e-e6d38cbb1e38')
        self.assertEqual(evidence['SHIFT-SGK-3']['pdf_pages'],[44])
        self.assertEqual(evidence['SHIFT-VBT-WEB-4']['source_type'],'printed_web_solution_page')
        caps['ku_creation_authorized']=True;self.invalid('cannot create KU or mapping')

    def test_shift_source_type_and_checksums_cannot_be_laundered(self):
        caps=self.annotations['_owner_decisions']['caps_shift']
        web=next(e for e in caps['evidence'] if e['evidence_id']=='SHIFT-VBT-WEB-4')
        web['source_type']='sgk';self.invalid('cannot relabel')
        web['source_type']='printed_web_solution_page';web['source_sha256']='0'*64
        self.invalid('Shift evidence checksum mismatch')


if __name__=='__main__': unittest.main()
