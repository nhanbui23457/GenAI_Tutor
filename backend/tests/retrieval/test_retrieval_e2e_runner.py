"""Offline guards for the evaluation-only RAM loader; not E2E evidence."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'backend/scripts'))
import test_retrieval_e2e_local as runner
from fixture_network_guard import owned_loopback_guard
from retrieval_unit_fixtures import synthetic_inputs


class E2ERunnerGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus,cls.model,cls.vectors,cls.offline=synthetic_inputs()

    def test_fixture_scope_and_statuses(self):
        tables=runner.ram_tables(self.corpus,self.model.profile,self.vectors)
        self.assertEqual([len(tables[k]) for k in ('book_series','textbook_editions','source_documents','rag_chunks')],[3,5,10,449])
        self.assertEqual({c['id'] for c in tables['rag_chunks']},self.corpus.approved_ids)
        self.assertTrue(all(s['verification_status']=='needs_review' for s in tables['source_documents']))
        self.assertTrue(all(s['textbook_edition_id'] is None for s in self.corpus._sources.values()))
        self.assertNotIn('chunk_knowledge_map',tables)

    def test_fixture_parent_insert_order(self):
        tables=runner.ram_tables(self.corpus,self.model.profile,self.vectors)
        inserted=set()
        for row in tables['rag_chunks']:
            self.assertTrue(row['parent_question_id'] is None or row['parent_question_id'] in inserted)
            inserted.add(row['id'])

    def test_fixture_leaves_every_approved_content_field_unchanged(self):
        tables=runner.ram_tables(self.corpus,self.model.profile,self.vectors)
        vector_fields={'embedding','embedding_model','embedding_dimensions','embedding_version','embedding_status'}
        for row in tables['rag_chunks']:
            original=self.corpus._chunks[row['id']]
            self.assertEqual({k:v for k,v in row.items() if k not in vector_fields},
                             {k:v for k,v in original.items() if k not in vector_fields})

    def test_artifact_tampering_stops_before_database(self):
        # Test the real checksum gate with disposable bytes, not an existing cache.
        names=('vectors.npy','vector_artifact.json','query_vectors.npy',
               'evaluation_cases_frozen.json','semantic_results.json','semantic_report.md')
        with tempfile.TemporaryDirectory(prefix='.cache-unit-',dir=Path(__file__).parent) as directory:
            cache=Path(directory); manifest={'files':{}}
            for name in names:
                blob=b'UNIT TEST ONLY - deliberately not a real evaluation artifact'
                (cache/name).write_bytes(blob)
                manifest['files'][name]={'sha256':runner.sha(blob),'bytes':len(blob)}
            manifest['files']['vectors.npy']['sha256']='0'*64
            (cache/'evaluation_artifact_manifest.json').write_text(json.dumps(manifest),encoding='utf-8')
            with patch.object(runner,'INPUT',cache), patch.object(runner,'inspect_bundle') as inspect:
                with self.assertRaisesRegex(AssertionError,'artifact_checksum_vectors.npy'):
                    runner.load_inputs()
                inspect.assert_not_called()

    def test_fault_requires_owned_ram_identity(self):
        from types import SimpleNamespace
        fake=SimpleNamespace(info={'in_memory':False,'evaluation_fixture':True})
        with self.assertRaisesRegex(AssertionError,'owned_ram_only'):
            runner.fault(fake,'rag_chunks','content','x','x')

    def test_wrong_rank_or_score_fails_api_comparison(self):
        case={'id':'test'};expected={'full_ranking':[{'chunk_id':'a','score':.9}]}
        self.assertEqual(runner.compare_case(case,[{'chunk_id':'a','score':.9}],expected,.3),0)
        for items in ([{'chunk_id':'b','score':.9}],[{'chunk_id':'a','score':.8}]):
            with self.assertRaises(AssertionError):runner.compare_case(case,items,expected,.3)

    def test_output_cannot_escape_workspace_tmp(self):
        with self.assertRaisesRegex(AssertionError,'output_outside_workspace_tmp'):
            runner.main(['--output-dir',str(ROOT/'not-a-test-output')])

    def test_network_guard_preserves_only_owned_windows_socket_pairs(self):
        class Listener:
            def getsockname(self):return ('127.0.0.1',42002)
        listener=Listener();guard=owned_loopback_guard(42001)
        guard('socket.connect',(None,('127.0.0.1',42001)))
        with self.assertRaises(RuntimeError):guard('socket.connect',(None,('127.0.0.1',42002)))
        guard('socket.bind',(listener,('127.0.0.1',0)))
        guard('socket.connect',(None,('127.0.0.1',42002)))
        for address in [('127.0.0.1',5432),('192.0.2.1',42001)]:
            with self.assertRaises(RuntimeError):guard('socket.connect',(None,address))
        with self.assertRaises(RuntimeError):guard('socket.getaddrinfo',('example.invalid',443))
        with self.assertRaises(RuntimeError):guard('socket.bind',(listener,('0.0.0.0',0)))


if __name__=='__main__':unittest.main()
