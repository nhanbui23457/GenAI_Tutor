"""Evidence/independence contracts for Stage 2 proposals. No DB or network."""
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
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'backend/scripts'))
import propose_rag_mapping as proposal


class ProposalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.loaded = proposal.load(ROOT)
        cls.report = proposal.build(*cls.loaded)

    def setUp(self):
        self.data, self.plan, self.annotations, self.observations, self.recheck = deepcopy(self.loaded)

    def build(self):
        return proposal.build(self.data, self.plan, self.annotations, self.observations, self.recheck)

    def annotation(self, unit, kind):
        return next(a for a in self.annotations['annotations'] if (a['unit_key'],a['content_type']) == (unit,kind))

    def row(self, unit, kind):
        return next(a for a in self.report['chunks'] if (a['unit_key'],a['content_type']) == (unit,kind))

    def invalid(self, message):
        with self.assertRaisesRegex(proposal.legacy.stage1.AuditError, message):
            self.build()

    def work(self):
        return tempfile.TemporaryDirectory(prefix='.proposal-test-',dir=ROOT/'backend/tests/retrieval')

    def test_counts_distinguish_proposals_from_confirmations(self):
        s=self.report['summary']
        self.assertEqual((s['chunks'],s['source_edition_proposals'],s['lesson_scopes']), (653,9,60))
        self.assertEqual(s['existing_ku_counts'],{'G3_A_01':37,'G3_A_04':26,'G3_F_01':24})
        self.assertEqual((s['existing_ku_candidate_chunks'],s['new_definition_candidate_chunks'],s['overlap_existing_and_new']), (87,569,11))
        self.assertEqual((s['new_ku_definitions'],s['without_ku_proposal'],s['multi_objective_chunks']), (56,8,44))
        self.assertEqual(s['new_confirmed_mappings'],0)
        self.assertEqual(s['new_approved_mappings'],0)
        self.assertFalse(self.report['ready_for_import'])
        self.assertFalse(self.report['database_accessed'])

    def test_all_original_mapping_rows_and_full_text_preserved(self):
        source={c['id']:c for c in self.data['dataset']['rag_chunks']}
        original={r['chunk_id']:r for r in self.plan['chunks']}
        self.assertEqual(set(source),{r['chunk_id'] for r in self.report['chunks']})
        for r in self.report['chunks']:
            self.assertEqual(r['full_content'],source[r['chunk_id']]['content'])
            self.assertEqual(r['original_mapping'],original[r['chunk_id']])
            self.assertEqual(r['decision'],'needs_review')
            self.assertFalse(r['ready_for_import'])
            self.assertIsNone(r['selected_ku_id'])
            self.assertIsNone(r['selected_role'])

    def test_mvp_scope_and_every_ku_relevance_are_traceable_to_selected_chunks(self):
        audit = self.report['mvp_scope_audit']
        self.assertEqual(audit['totals'], {'question':250, 'solution':250, 'sgk':153, 'total':653})
        self.assertEqual(audit['new_ku_by_grade'], {'3':24, '4':14, '5':18})
        self.assertEqual(audit['sgk_only_new_ku_keys'], ['g3-benefits', 'g3-slides'])
        self.assertFalse(audit['stage3_authorized'])
        self.assertFalse(audit['data_expansion_allowed'])
        selected = {c['id']:c for c in self.data['dataset']['rag_chunks']}
        for group in self.report['ku_review_groups']:
            self.assertTrue(group['applies_to_chunk_ids'])
            counts = group['mvp_relevance']['chunk_counts']
            members = [selected[cid] for cid in group['applies_to_chunk_ids']]
            self.assertEqual(sum(counts.values()), len(members))
            self.assertEqual(counts['question'], sum(c['content_type']=='question' for c in members))
            self.assertEqual(counts['solution'], sum(c['content_type']=='solution' for c in members))
            for anchor in group['anchors']:
                self.assertIn(anchor['chunk_id'], selected)
                self.assertNotIn(selected[anchor['chunk_id']]['content_type'], ('question','solution'))

    def test_grade4_and_grade5_other_series_are_outside_mvp(self):
        for grade in (4,5):
            for series in ('CTST','KNTT'):
                with self.subTest(grade=grade, series=series):
                    c = next(c for c in self.data['dataset']['rag_chunks'] if c['metadata']['grade_level']==grade)
                    c['metadata']['series_code'] = series
                    self.invalid('Outside confirmed MVP')
                    c['metadata']['series_code'] = 'CD'

    def test_same_total_cannot_hide_changed_question_solution_counts(self):
        self.data['dataset']['rag_chunks'][0]['content_type'] = 'solution'
        self.invalid('MVP counts')

    def test_extra_source_is_rejected_even_without_new_chunks(self):
        extra = deepcopy(self.data['dataset']['source_documents'][0])
        extra['id'] = 'extra-source'
        self.data['dataset']['source_documents'].append(extra)
        self.invalid('MVP source inventory')

    def test_unused_ku_cannot_be_added_for_textbook_coverage(self):
        extra = deepcopy(self.annotations['definitions'][0])
        extra['proposal_key'] = 'unused-coverage-only'
        self.annotations['definitions'].append(extra)
        self.invalid('no selected MVP chunk')

    def test_out_of_scope_book_cannot_be_added_as_observation(self):
        extra = deepcopy(self.observations['books'][0])
        extra.update(document_key='sgk-ctst4', grade_level=4, series_code='CTST')
        self.observations['books'].append(extra)
        doc = deepcopy(next(d for d in self.data['manifest']['documents'] if d['key']=='sgk-cd3'))
        doc.update(key='sgk-ctst4', grade_level=4, series_code='CTST')
        self.data['manifest']['documents'].append(doc)
        self.invalid('exactly the five selected MVP books')
        # Even without an extra book observation, an out-of-scope citation fails.
        self.observations['books'].pop()
        self.data['dataset']['rag_chunks'][0]['metadata']['reference_checks'][0]['document_key'] = 'sgk-ctst4'
        self.invalid('Reference outside confirmed MVP')

    def test_dataset_revision_cannot_be_authorized_by_repinning_annotations(self):
        self.data['input_sha256'][proposal.MVP_DATASET] = '0'*64
        self.annotations['pinned_input_sha256'] = deepcopy(self.data['input_sha256'])
        with patch.object(proposal.legacy,'load_inputs',return_value=self.data):
            with self.assertRaisesRegex(proposal.legacy.stage1.AuditError,'MVP dataset changed'):
                proposal.load(ROOT)

    def test_all_500_pair_chunks_have_current_individual_notes(self):
        pairs=self.report['question_solution_review']
        self.assertEqual(len(pairs),250)
        ids=[]
        for p in pairs:
            ids.extend([p['question_chunk_id'],p['solution_chunk_id']])
            self.assertFalse(p['propagated_by_unit_key'])
            self.assertNotEqual(p['question_review']['focus'],p['solution_review']['focus'])
        self.assertEqual(len(set(ids)),500)
        self.assertEqual(sum(not p['same_proposals_after_independent_reading'] for p in pairs),7)

    def test_solution_does_not_inherit_question_targets(self):
        q=self.annotation('vbt-kntt3-B5-9','question')
        q['proposed_keys']=['g3-typing']
        q['independent_review']['reviewed_proposed_keys']=['g3-typing']
        # The edited candidate scope needs a corresponding catalog review scope;
        # the old role assessment is deliberately left stale, never inherited.
        d=next(d for d in self.annotations['_quality_review']['definition_reviews'] if d['proposal_key']=='g3-typing-app')
        d['affected_chunk_ids'].remove(q['chunk_id'])
        result=self.build()
        s=next(r for r in result['chunks'] if r['unit_key']=='vbt-kntt3-B5-9' and r['content_type']=='solution')
        self.assertEqual(s['proposed_keys'],['g3-typing-app'])
        self.assertEqual(s['parent_question_id'],q['chunk_id'])
        changed=next(r for r in result['chunks'] if r['chunk_id']==q['chunk_id'])
        self.assertEqual(changed['role_review_status'],'stale_review')
        self.assertTrue(all(l['role_proposal'] is None for l in changed['knowledge_unit_roles']))

    def test_generic_practice_solutions_have_no_inherited_ku(self):
        for unit in ('vbt-cd3-A3-B4-A70','vbt-cd4-A2-B1-14','vbt-cd4-A2-B2-19',
                     'vbt-cd4-E1-B1-7','vbt-cd4-E1-B2-13','vbt-cd4-E1-B3-16'):
            with self.subTest(unit=unit):
                q,s=self.row(unit,'question'),self.row(unit,'solution')
                self.assertTrue(q['proposed_keys'])
                self.assertEqual(s['proposed_keys'],[])
                self.assertIsNone(s['role_proposal'])
                self.assertIn(q['chunk_id'],s['context_chunk_ids'])

    def test_caps_lock_is_not_font_formatting_just_because_same_lesson(self):
        for kind in ('question','solution'):
            r=self.row('vbt-cd4-E1-B2-10',kind)
            self.assertEqual(r['proposed_keys'],[])
            self.assertEqual(r['no_ku_reason'],'caps_shift_objective_agreed_ku_mapping_not_authorized')
            self.assertEqual(r['previous_no_ku_reason'],'objective_gap_caps_lock_shift')

    def test_multiple_objectives_not_lost_in_short_label(self):
        for kind in ('question','solution'):
            self.assertEqual(set(self.row('vbt-kntt3-B1-6',kind)['proposed_keys']),{'G3_A_01','g3-info-forms'})
            self.assertEqual(set(self.row('vbt-kntt3-B5-8',kind)['proposed_keys']),{'g3-keyboard','g3-typing'})
        self.assertEqual(self.row('vbt-cd4-E1-B2-13','question')['proposed_keys'],['g4-slides','g4-slide-save'])

    def test_context_closure_and_inherited_images(self):
        s=self.row('vbt-ctst3-B8-3','solution')
        q=self.row('vbt-ctst3-B8-3','question')
        self.assertIn(q['chunk_id'],s['context_chunk_ids'])
        self.assertGreater(len(s['context_chunk_ids']),1)
        self.assertTrue(s['requires_visual_context'])
        self.assertTrue(any(i['owner_chunk_id'] != s['chunk_id'] for i in s['images_including_context']))
        self.assertEqual(s['requires_visual_context'],bool(s['images_including_context']))

    def test_empty_proposal_requires_reason(self):
        a=self.annotation('vbt-cd4-E1-B2-10','solution')
        del a['no_ku_reason']
        self.invalid('Missing KU needs')

    def test_missing_individual_review_fails(self):
        del self.annotation('vbt-kntt3-B5-9','solution')['independent_review']
        self.invalid('own current content review')

    def test_copied_question_review_fails_for_solution(self):
        self.annotation('vbt-kntt3-B5-9','solution')['independent_review']=deepcopy(self.annotation('vbt-kntt3-B5-9','question')['independent_review'])
        self.invalid('own current content review')

    def test_targets_changed_without_rechecking_content_fails(self):
        self.annotation('vbt-kntt3-B5-9','solution')['proposed_keys']=['g3-typing']
        self.invalid('own current content review')

    def test_duplicate_chunk_annotation_fails(self):
        self.annotations['annotations'].append(deepcopy(self.annotations['annotations'][0]))
        self.invalid('Duplicate')

    def test_missing_chunk_annotation_fails(self):
        self.annotations['annotations'].pop()
        self.invalid('coverage')

    def test_changed_content_hash_fails(self):
        self.annotations['annotations'][0]['content_sha256']='0'*64
        self.invalid('content checksum')

    def test_wrong_grade_ku_fails(self):
        a=self.annotation('vbt-cd4-A1-B1-1','question')
        a['proposed_keys']=['G3_A_04']
        a['independent_review']['reviewed_proposed_keys']=['G3_A_04']
        self.invalid('wrong grade')

    def test_unknown_ku_fails(self):
        a=self.annotation('vbt-cd4-A1-B1-1','question')
        a['proposed_keys']=['invented']
        a['independent_review']['reviewed_proposed_keys']=['invented']
        self.invalid('Unknown KU')

    def test_seed_objective_cannot_be_rewritten(self):
        d=next(x for x in self.annotations['definitions'] if x['proposal_key']=='G3_A_01')
        d['learning_objective']='Any information'
        self.invalid('objective or grade')

    def test_new_ku_cannot_invent_identifiers(self):
        self.annotations['definitions'][0]['database_code']='G3_NEW'
        self.invalid('invent DB identifiers')

    def test_ku_without_sgk_anchor_fails(self):
        self.annotations['definitions'][0]['anchor_unit_keys']=[]
        self.invalid('content anchors')

    def test_question_is_not_a_textbook_anchor(self):
        self.annotations['definitions'][0]['anchor_unit_keys']=['vbt-cd3-A1-B1-A1']
        self.invalid('unique SGK chunk')

    def test_approval_cannot_enter_via_annotation(self):
        self.annotations['annotations'][0]['decision']='approved'
        self.invalid('cannot approve')

    def test_missing_edition_book_fails(self):
        self.observations['books']=[b for b in self.observations['books'] if b['document_key']!='sgk-kntt3']
        self.invalid('observed textbooks')

    def test_wrong_book_series_fails(self):
        self.observations['books'][0]['series_code']='KNTT'
        self.invalid('Book grade/series')

    def test_wrong_lesson_grade_fails(self):
        self.observations['lessons'][0]['grade_level']=5
        self.invalid('coverage|evidence')

    def test_duplicate_scoped_lesson_fails(self):
        self.observations['lessons'].append(deepcopy(self.observations['lessons'][0]))
        self.invalid('Duplicate scoped lesson')

    def test_same_b1_codes_in_distinct_books_keep_separate_scopes(self):
        lessons=[l for l in self.report['lesson_identity_proposals'] if l['lesson_code']=='B1']
        self.assertEqual({(l['grade_level'],l['series_code']) for l in lessons},{(3,'CTST'),(3,'KNTT')})
        for g in self.report['ku_review_groups']:
            members={r['chunk_id']:r for r in self.report['chunks'] if r['chunk_id'] in g['applies_to_chunk_ids']}
            for subset in g['scoped_subsets']:
                self.assertTrue(all(proposal.legacy.group_id(proposal.legacy.key_of(members[i]))==subset['group_id'] for i in subset['chunk_ids']))

    def test_book_page_outside_pdf_fails(self):
        self.observations['books'][0]['identity_pages'].append(10000)
        self.invalid('PDF page outside')

    def test_unverified_publication_year_cannot_be_invented(self):
        self.observations['books'][0]['edition_year']=2023
        self.invalid('Unverified edition year')

    def test_warning_coverage_keeps_all_78_original_ids(self):
        old={r['chunk_id'] for r in self.plan['chunks'] if r['issues']}
        ids=[i for w in self.report['warning_assessments'] for i in w['applies_to_chunk_ids']]
        self.assertEqual(set(ids),old)
        self.assertEqual(len(ids),78)
        self.assertEqual(len(self.report['warning_assessments']),7)
        self.assertTrue(all(w['decision']=='needs_review' for w in self.report['warning_assessments']))

    def test_removed_warning_observation_fails(self):
        self.observations['warning_assessments'].pop()
        self.invalid('Warning coverage')

    def test_warning_wrong_checksum_fails(self):
        self.observations['warning_assessments'][0]['source_sha256']='0'*64
        self.invalid('Warning source checksum')

    def test_web_source_cannot_be_relabelled_official_workbook(self):
        self.observations['solution_source_observations'][0]['source_type']='official_workbook'
        self.invalid('official workbook')

    def test_representative_source_wrong_book_fails(self):
        w=self.observations['solution_source_observations'][0]
        ref=next(x for x in self.data['manifest']['documents'] if x['key']=='pdf-ctst3-b1')
        w['document_key']=ref['key'];w['source_sha256']=ref['sha256']
        self.invalid('Solution edition/source')

    def test_catalog_missing_seed_is_not_asserted_missing_database(self):
        catalog=self.report['catalog_review']
        self.assertEqual(len(catalog),95)
        for row in catalog:
            self.assertEqual(row['database_presence'],'not_checked')
            self.assertEqual(row['review_status'],'needs_review')
            self.assertTrue(row['applies_to_chunk_ids'])
            self.assertTrue(row['required_before_import'])
        self.assertEqual(len(self.report['hierarchy_supplement']),4)
        for row in self.report['hierarchy_supplement']:
            self.assertIsNone(row['proposed_id'])
            self.assertTrue(row['applies_to_chunk_ids'])

    def test_parent_topic_child_scope_cannot_cross_books(self):
        self.observations['hierarchy_supplement'][0]['child_topic_codes']=['not-in-CD4']
        self.invalid('child scope')

    def test_nine_editions_keep_unknown_ids_year_and_document_lesson_null(self):
        for e in self.report['edition_proposals']:
            self.assertIsNone(e['proposed_edition_id'])
            self.assertIsNone(e['edition_year'])
            self.assertIsNone(e['document_lesson_id'])
        web=[e for e in self.report['edition_proposals'] if e['source_kind']=='cleaned_docx_compiling_web_solutions']
        self.assertEqual(len(web),5)
        self.assertTrue(all(e['representative_web_evidence'] for e in web))

    def test_current_local_sources_are_complete_without_temp_cache_or_network(self):
        original=Path.read_bytes
        def read(path):
            self.assertNotIn('appdata/local/temp',str(path).replace('\\','/').lower())
            return original(path)
        with patch.object(Path,'read_bytes',read),patch.object(socket,'socket',side_effect=AssertionError('network forbidden')):
            with patch.object(proposal,'write_reports',side_effect=AssertionError('default must not write')):
                with redirect_stdout(io.StringIO()) as output:
                    code=proposal.main(['--root',str(ROOT)])
        self.assertEqual(code,0,output.getvalue())
        self.assertEqual(json.loads(output.getvalue())['missing_local_sources'],[])

    def test_missing_local_source_returns_incomplete(self):
        checks=[{'document_key':'sgk-cd3','status':'missing_local_source'}]
        with patch.object(proposal,'load_local_sources',return_value=(checks,{})),redirect_stdout(io.StringIO()) as output:
            code=proposal.main(['--root',str(ROOT)])
        self.assertEqual(code,2)
        self.assertEqual(json.loads(output.getvalue())['integrity_status'],'incomplete')

    def test_invalid_local_source_returns_failed(self):
        with patch.object(proposal,'load_local_sources',side_effect=proposal.legacy.stage1.AuditError('checksum mismatch')),redirect_stdout(io.StringIO()) as output:
            code=proposal.main(['--root',str(ROOT)])
        self.assertEqual(code,1)
        self.assertEqual(json.loads(output.getvalue())['integrity_status'],'failed')

    def test_secondary_docx_snapshot_and_override(self):
        with self.work() as folder:
            root=Path(folder);path=root/'note.docx'
            with ZipFile(path,'w') as z:
                z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Observed paragraph</w:t></w:r></w:p></w:body></w:document>')
            source={'path':'unused/note.docx','sha256':proposal.sha(path.read_bytes()),'paragraphs':[{'paragraph':1,'text':'Observed paragraph'}]}
            obs={'secondary_sources':[source]}
            self.assertEqual(proposal.check_secondary_sources(obs,root)[0]['status'],'bytes_and_snapshot_verified')
            source['paragraphs'][0]['text']='invented'
            with self.assertRaisesRegex(proposal.legacy.stage1.AuditError,'snapshot mismatch'):
                proposal.check_secondary_sources(obs,root)
            source['sha256']='0'*64
            with self.assertRaisesRegex(proposal.legacy.stage1.AuditError,'checksum mismatch'):
                proposal.check_secondary_sources(obs,root)

    def test_archived_secondary_sources_are_not_reopened(self):
        with self.work() as folder,patch.object(proposal,'check_secondary_sources',side_effect=AssertionError('Do not reopen NotebookLM')),redirect_stdout(io.StringIO()) as output:
            code=proposal.main(['--root',str(ROOT),'--secondary-root',folder])
        self.assertEqual(code,0,output.getvalue())
        self.assertEqual(json.loads(output.getvalue())['missing_secondary_sources'],[])

    def test_pinned_checksum_and_path_escape_fail(self):
        with self.work() as folder:
            root=Path(folder);(root/'evidence').write_bytes(b'original')
            proposal.check_pins(root,{'evidence':proposal.sha(b'original')})
            (root/'evidence').write_bytes(b'changed')
            with self.assertRaisesRegex(proposal.legacy.stage1.AuditError,'Stale evidence'):
                proposal.check_pins(root,{'evidence':proposal.sha(b'original')})
            with self.assertRaisesRegex(proposal.legacy.stage1.AuditError,'escapes repository'):
                proposal.check_pins(root,{'../evidence':'0'*64})

    def test_stale_input_pin_fails_before_build(self):
        old=proposal.read_json
        def read(path):
            result=old(path)
            if path.name=='proposal_annotations.json':
                result['pinned_input_sha256']={}
            return result
        with patch.object(proposal,'read_json',side_effect=read):
            with self.assertRaisesRegex(proposal.legacy.stage1.AuditError,'Pinned inputs changed'):
                proposal.load(ROOT)

    def test_reports_include_every_handoff_file_and_invalidate_old_success(self):
        base=proposal.read_json(ROOT/proposal.FOLDER/'handoff_manifest.json')
        files=set(base['files']) | {proposal.FOLDER+'handoff_manifest.json'} | set(proposal.SUPPLEMENT_FILES)
        with self.work() as folder:
            root=Path(folder)
            for relative in files:
                if relative in {proposal.FOLDER+x for x in proposal.OUTPUTS}:
                    continue
                target=root/relative;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/relative,target)
            proposal.write_reports(root,self.report)
            manifest=proposal.read_json(root/proposal.FOLDER/proposal.MANIFEST)
            self.assertEqual(set(manifest['files']),files)
            self.assertEqual(len(manifest['files']),35)
            proposal.check_pins(root,{p:r['sha256'] for p,r in manifest['files'].items()})
            failure={'stage':self.report['stage'],'integrity_status':'failed','status':'needs_review','ready_for_import':False,'error':'bad evidence'}
            proposal.write_reports(root,failure)
            self.assertEqual(proposal.read_json(root/proposal.FOLDER/'mapping_proposals.json')['integrity_status'],'failed')
            self.assertEqual(proposal.read_json(root/proposal.FOLDER/proposal.MANIFEST)['integrity_status'],'failed')
            self.assertIn('failed',(root/proposal.FOLDER/'proposal_review.md').read_text(encoding='utf-8'))
            self.assertIn('bad evidence',(root/proposal.FOLDER/'mapping_quality_report.md').read_text(encoding='utf-8'))
            self.assertFalse(list((root/proposal.FOLDER).glob('.proposal-*.tmp')))


if __name__ == '__main__':
    unittest.main()
