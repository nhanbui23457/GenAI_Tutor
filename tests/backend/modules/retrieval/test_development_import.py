"""Offline safety checks for the new append-only importer, no DB or inference."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'backend/scripts'))
import import_retrieval_development as importer
from retrieval_unit_fixtures import importer_inputs


class DevelopmentImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with importer_inputs():
            cls.plan=importer.load_plan()

    def setUp(self):
        allocation=self.plan['owner']['catalog_allocation']
        self.before={
            'book_series':deepcopy(allocation['expected_existing_book_series']),
            'textbook_editions':deepcopy(allocation['expected_existing_editions']),
            'source_documents':[{'id':'old-source-'+str(i),'file_checksum':'old-sha-'+str(i)} for i in range(2)],
            'rag_chunks':[{'id':'old-chunk-'+str(i),'source_document_id':'old-source-0',
                           'sequence_no':i,'content_hash':'old-hash-'+str(i)} for i in range(14)],
            'lessons':[]}
        self.after=deepcopy(self.before)
        for table in importer.TABLES:self.after[table]+=deepcopy(self.plan['payload'][table])

    def test_versioned_authority_and_synthetic_payload_scope(self):
        self.assertEqual(len(self.plan['data']['binding_authorizations']),10)
        self.assertEqual([len(self.plan['payload'][t]) for t in importer.TABLES],[2,4,10,449])
        self.assertEqual(len({r['id'] for t in importer.TABLES for r in self.plan['payload'][t]}),465)
        self.assertTrue(all(s['verification_status']=='needs_review' for s in self.plan['payload']['source_documents']))
        self.assertEqual(self.plan['bundle'].profile.model,'unit-test-only')

    @unittest.skipUnless(os.name=='nt', 'Windows DPAPI backup requires Windows')
    def test_dpapi_backup_roundtrip(self):
        raw=importer.encoded(self.before)
        encrypted=importer.protect(raw)
        self.assertNotEqual(encrypted,raw)
        self.assertEqual(importer.protect(encrypted,decrypt=True),raw)

    def test_parent_order(self):
        rows=[{'id':'child','parent_question_id':'parent'},{'id':'parent','parent_question_id':None}]
        self.assertEqual([r['id'] for r in importer.parent_order(rows)],['parent','child'])

    def test_missing_parent_and_cycle_rejected(self):
        for rows in ([{'id':'a','parent_question_id':'missing'}],
                     [{'id':'a','parent_question_id':'b'},{'id':'b','parent_question_id':'a'}]):
            with self.assertRaisesRegex(ValueError,'parent_missing_or_cycle'):importer.parent_order(rows)

    def test_duplicate_payload_id_rejected(self):
        with self.assertRaisesRegex(ValueError,'duplicate_payload_id'):
            importer.parent_order([{'id':'a'},{'id':'a'}])

    def test_catalog_drift_is_blocked(self):
        self.before['textbook_editions'][0]['edition_year']=2025
        with self.assertRaisesRegex(ValueError,'edition_catalog_changed'):importer.check_before(self.before,self.plan)

    def test_existing_source_checksum_conflict_blocked(self):
        self.before['source_documents'][0]['file_checksum']=self.plan['payload']['source_documents'][0]['file_checksum']
        with self.assertRaisesRegex(ValueError,'source_checksum_collision'):importer.check_before(self.before,self.plan)

    def test_existing_uuid_not_silently_reused(self):
        self.before['source_documents'][0]['id']=self.plan['payload']['source_documents'][0]['id']
        with self.assertRaisesRegex(ValueError,'target_uuid_already_exists'):importer.check_before(self.before,self.plan)

    def test_existing_chunk_hash_conflict_blocked(self):
        self.before['rag_chunks'][0]['content_hash']=self.plan['payload']['rag_chunks'][0]['content_hash']
        with self.assertRaisesRegex(ValueError,'chunk_hash_or_sequence_collision'):importer.check_before(self.before,self.plan)

    def test_existing_sequence_conflict_blocked(self):
        row=self.plan['payload']['rag_chunks'][0]
        self.before['rag_chunks'][0].update(source_document_id=row['source_document_id'],sequence_no=row['sequence_no'])
        with self.assertRaisesRegex(ValueError,'chunk_hash_or_sequence_collision'):importer.check_before(self.before,self.plan)

    def test_roundtrip_and_old_row_preservation(self):
        importer.check_before(self.before,self.plan)
        self.assertEqual(importer.verify_rows(self.before,self.after,self.plan)['vectors_equal_float32'],449)

    def test_old_row_change_aborts(self):
        self.after['rag_chunks'][0]['content_hash']='changed'
        with self.assertRaisesRegex(ValueError,'preexisting_row_changed'):importer.verify_rows(self.before,self.after,self.plan)

    def test_missing_new_row_aborts(self):
        self.after['rag_chunks'].pop()
        with self.assertRaisesRegex(ValueError,'unexpected_row_count'):importer.verify_rows(self.before,self.after,self.plan)

    def test_source_status_elevation_aborts(self):
        self.after['source_documents'][-1]['verification_status']='verified'
        with self.assertRaisesRegex(ValueError,'stored_field_mismatch'):importer.verify_rows(self.before,self.after,self.plan)

    def test_corrupted_vector_aborts(self):
        self.after['rag_chunks'][-1]['embedding']='[1,2,3]'
        with self.assertRaisesRegex(ValueError,'stored_vector_mismatch'):importer.verify_rows(self.before,self.after,self.plan)

    def test_evidence_checksum_still_required_before_loading_vectors(self):
        with importer_inputs() as (root, owner):
            (root/next(iter(owner['evidence_sha256']))).write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'owner_evidence_changed'):
                importer.load_plan()
            importer.load_inputs.assert_not_called()

    def test_missing_evidence_stops_before_loading_vectors(self):
        with importer_inputs() as (root, owner):
            owner['evidence_sha256']={'absent-snapshot.json':'0'*64}
            (root/importer.OWNER_PATH).write_text(json.dumps(owner),encoding='utf-8')
            with self.assertRaises(FileNotFoundError):importer.load_plan()
            importer.load_inputs.assert_not_called()

    def test_owner_target_and_permission_guards_are_not_mocked(self):
        for kind,code in [('target','wrong_owner_target'),('permission','owner_permission_missing')]:
            with self.subTest(kind=kind), importer_inputs() as (root,owner):
                if kind=='target':owner['target']['environment']='production'
                else:owner['execution_authorization']['commit_if_preflight_rehearsal_preservation_pass']=False
                (root/importer.OWNER_PATH).write_text(json.dumps(owner),encoding='utf-8')
                with self.assertRaisesRegex(ValueError,code):importer.load_plan()
                importer.load_inputs.assert_not_called()


if __name__=='__main__':unittest.main()
