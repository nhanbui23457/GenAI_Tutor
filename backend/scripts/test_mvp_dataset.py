"""MVP handoff regression tests; use the validated local artifacts, never the DB."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from build_mvp_dataset import build
from prepare_corpus import digest, read_json, write_json

BASE = Path(__file__).resolve().parents[1] / 'rag/week3'


class MVPExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = TemporaryDirectory(prefix='week3-mvp-tests-')
        cls.base = Path(cls.folder.name)
        (cls.base/'output').mkdir()
        cls.files = ['review_selection.json','source_manifest.json','mvp_selection.json',
                     'output/Dataset_Cleaned.json','output/validation_report.json']
        cls.original = {name:(BASE/name).read_bytes() for name in cls.files}
        shutil.copytree(BASE/'output/assets',cls.base/'output/assets')

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def setUp(self):
        for name,data in self.original.items():
            (self.base/name).write_bytes(data)

    def change(self, name, mutate, refresh_hash=False):
        path = self.base/name
        data = read_json(path)
        mutate(data)
        write_json(path,data)
        if refresh_hash:
            # Exercise export checks beyond the upstream checksum gate.
            report = read_json(self.base/'output/validation_report.json')
            report['artifact_sha256'][path.name] = digest(path.read_bytes())
            write_json(self.base/'output/validation_report.json',report)

    def reject(self, message):
        with self.assertRaisesRegex(ValueError,message):
            build(self.base)

    def test_complete_and_reproducible(self):
        result = build(self.base)
        self.assertTrue(result['complete'])
        self.assertEqual(result['accepted_questions'],250)
        self.assertTrue(all(row['accepted']==50 for row in result['per_book'].values()))
        self.assertEqual(result['total_chunks'],653)
        names = ['Dataset_MVP_Cleaned.json','Dataset_MVP_Grade3.json','mvp_validation_report.json']
        before = {n:(self.base/'output'/n).read_bytes() for n in names}
        self.assertEqual(result,build(self.base))
        self.assertEqual(before,{n:(self.base/'output'/n).read_bytes() for n in names})
        self.assertEqual((self.base/'output/Dataset_Cleaned.json').read_bytes(),self.original['output/Dataset_Cleaned.json'])

    def test_duplicate_question(self):
        self.change('mvp_selection.json',lambda d:d['questions'].append(d['questions'][0]))
        self.reject('Duplicate MVP question')

    def test_wrong_question_number(self):
        self.change('mvp_selection.json',lambda d:d['questions'][0].update(question_code='wrong'))
        self.reject('source or lesson mismatch')

    def test_unverified_selection(self):
        self.change('mvp_selection.json',lambda d:d['questions'][0].update(status='needs_review'))
        self.reject('Unverified MVP question')

    def test_stale_validation(self):
        self.change('source_manifest.json',lambda d:d.update(changed=True))
        self.reject('Base validation is stale')

    def test_stale_code(self):
        self.change('output/validation_report.json',lambda d:d['script_sha256'].update({'prepare_corpus.py':'0'*64}))
        self.reject('code is stale')

    def test_missing_context(self):
        self.change('mvp_selection.json',lambda d:d.update(questions=[r for r in d['questions'] if r['unit_key']!='vbt-cd5-F-B3-11']))
        self.reject('Missing question context')

    def test_missing_sgk(self):
        self.change('output/Dataset_Cleaned.json',lambda d:d.update(rag_chunks=[c for c in d['rag_chunks'] if c['metadata']['unit_key']!='cd5-f-b7-until']),True)
        self.reject('Missing selected SGK')

    def test_swapped_answers(self):
        def swap(d):
            rows = [c for c in d['rag_chunks'] if c['content_type']=='solution' and c['metadata']['unit_key'] in {'vbt-cd5-F-B1-1','vbt-cd5-F-B1-2'}]
            rows[0]['parent_question_id'],rows[1]['parent_question_id'] = rows[1]['parent_question_id'],rows[0]['parent_question_id']
        self.change('output/Dataset_Cleaned.json',swap,True)
        self.reject('different question')

    def test_wrong_grade(self):
        def wrong(d):
            next(c for c in d['rag_chunks'] if c['metadata']['unit_key']=='vbt-cd5-F-B1-1')['metadata']['grade_level']=4
        self.change('output/Dataset_Cleaned.json',wrong,True)
        self.reject('metadata does not match')

    def test_missing_image_record(self):
        def drop(d):
            path = next(c for c in d['rag_chunks'] if c['metadata']['unit_key']=='vbt-cd5-F-B3-12' and c['content_type']=='question')['metadata']['images'][0]['path']
            d['assets']=[a for a in d['assets'] if a['path']!=path]
        self.change('output/Dataset_Cleaned.json',drop,True)
        self.reject('Missing MVP image')

    def test_reduced_target(self):
        self.change('mvp_selection.json',lambda d:d['targets'].update({'vbt-cd5':49}))
        self.reject('targets must be 50')

    def remove_independent_question(self):
        # This question is not a prerequisite; failure must come from the quota gate.
        self.change('mvp_selection.json',lambda d:d.update(questions=[
            r for r in d['questions'] if r['unit_key']!='vbt-cd5-A-B1-1']))

    def test_missing_one_question_invalidates_previous_success(self):
        build(self.base)
        before=(self.base/'output/Dataset_MVP_Cleaned.json').read_bytes()
        self.remove_independent_question()
        self.reject('exactly 250 questions, 50 per book')
        report=read_json(self.base/'output/mvp_validation_report.json')
        self.assertEqual(report['status'],'failed')
        self.assertFalse(report['complete'])
        self.assertNotIn('mvp_sha256',report)
        self.assertEqual(before,(self.base/'output/Dataset_MVP_Cleaned.json').read_bytes())

    def test_cli_missing_question_returns_failure_and_replaces_stale_report(self):
        write_json(self.base/'output/mvp_validation_report.json',dict(status='passed',complete=True))
        self.remove_independent_question()
        result=subprocess.run([sys.executable,str(Path(__file__).with_name('build_mvp_dataset.py')),
                               '--base',str(self.base)],capture_output=True)
        self.assertNotEqual(result.returncode,0)
        report=read_json(self.base/'output/mvp_validation_report.json')
        self.assertEqual(report['status'],'failed')
        self.assertFalse(report['complete'])
        self.assertIn('exactly 250 questions',report['error'])

    def test_all_dependent_questions_resolve_context_and_question_images(self):
        build(self.base)
        dataset=read_json(self.base/'output/Dataset_MVP_Cleaned.json')
        by_id={c['id']:c for c in dataset['rag_chunks'] if c['content_type']=='question'}
        by_key={c['metadata']['unit_key']:c for c in by_id.values()}
        units={u['key']:u for u in read_json(self.base/'review_selection.json')['units']}
        expected={
            'vbt-kntt3-B2-2':['vbt-kntt3-B2-1'],
            'vbt-kntt3-B2-4':['vbt-kntt3-B2-3'],
            'vbt-kntt3-B2-9':['vbt-kntt3-B2-8'],
            'vbt-ctst3-B8-2':['vbt-ctst3-B8-1'],
            'vbt-ctst3-B8-3':['vbt-ctst3-B8-1'],
            'vbt-ctst3-B8-4':['vbt-ctst3-B8-1'],
            'vbt-cd4-E1-B2-13':['vbt-cd4-E1-B1-7'],
            'vbt-cd4-E1-B3-16':['vbt-cd4-E1-B1-7','vbt-cd4-E1-B2-13'],
            'vbt-cd5-C2-B1-14':['vbt-cd5-C2-B1-13'],
            'vbt-cd5-F-B3-12':['vbt-cd5-F-B3-11'],
        }
        self.assertEqual(set(expected),{k for k,c in by_key.items() if c['metadata']['context_question_ids']})
        assets={a['path']:a for a in dataset['assets']}
        for key,parents in expected.items():
            with self.subTest(question=key):
                resolved=[]
                visited=set()
                def visit(cid):
                    if cid in visited:
                        return
                    visited.add(cid)
                    question=by_id[cid]  # Solutions cannot be resolved through this index.
                    for parent in question['metadata']['context_question_ids']:
                        visit(parent)
                    resolved.append(question)
                visit(by_key[key]['id'])
                self.assertEqual([c['metadata']['unit_key'] for c in resolved],parents+[key])
                images=[i for c in resolved for i in c['metadata']['images']]
                self.assertEqual(images,[i for k in parents+[key] for i in units[k]['question']['images']])
                answer_paths={i['path'] for c in dataset['rag_chunks'] if c['content_type']=='solution'
                    and c['metadata']['unit_key'] in parents+[key] for i in c['metadata']['images']}
                self.assertTrue(answer_paths.isdisjoint(i['path'] for i in images))
                for img in images:
                    blob=(self.base/'output'/img['path']).read_bytes()
                    self.assertEqual(img['sha256'],digest(blob))
                    self.assertEqual(assets[img['path']]['sha256'],img['sha256'])
                    self.assertEqual(assets[img['path']]['size_bytes'],len(blob))
        self.assertEqual(len(by_key['vbt-cd5-F-B3-12']['metadata']['images']),1)
        self.assertEqual(len(by_key['vbt-cd5-F-B3-11']['metadata']['images']),1)

    def test_dropped_context_image_even_with_updated_dataset_hash(self):
        def drop(d):
            c=next(c for c in d['rag_chunks'] if c['metadata']['unit_key']=='vbt-ctst3-B8-1' and c['content_type']=='question')
            c['metadata']['images']=[]
            c['has_image']=False
        self.change('output/Dataset_Cleaned.json',drop,True)
        self.reject('images differ from reviewed')

    def test_dropped_both_context_keys_and_ids(self):
        def drop(d):
            c=next(c for c in d['rag_chunks'] if c['metadata']['unit_key']=='vbt-cd5-F-B3-12' and c['content_type']=='question')
            c['metadata'].update(context_unit_keys=[],context_question_ids=[])
        self.change('output/Dataset_Cleaned.json',drop,True)
        self.reject('context differs from reviewed')

    def test_context_id_cannot_point_to_solution(self):
        def wrong(d):
            c=next(c for c in d['rag_chunks'] if c['metadata']['unit_key']=='vbt-cd5-F-B3-12' and c['content_type']=='question')
            answer=next(c for c in d['rag_chunks'] if c['metadata']['unit_key']=='vbt-cd5-F-B3-11' and c['content_type']=='solution')
            c['metadata']['context_question_ids']=[answer['id']]
        self.change('output/Dataset_Cleaned.json',wrong,True)
        self.reject('Wrong exported context link')

    def context_image_path(self):
        dataset=read_json(self.base/'output/Dataset_Cleaned.json')
        c=next(c for c in dataset['rag_chunks'] if c['metadata']['unit_key']=='vbt-ctst3-B8-1' and c['content_type']=='question')
        return self.base/'output'/c['metadata']['images'][0]['path']

    def test_missing_context_image_file(self):
        path=self.context_image_path()
        blob=path.read_bytes()
        self.addCleanup(path.write_bytes,blob)
        path.unlink()
        with self.assertRaises(FileNotFoundError):
            build(self.base)
        self.assertEqual(read_json(self.base/'output/mvp_validation_report.json')['status'],'failed')

    def test_modified_context_image_bytes(self):
        path=self.context_image_path()
        blob=path.read_bytes()
        self.addCleanup(path.write_bytes,blob)
        path.write_bytes(blob+b'changed')
        self.reject('image bytes changed')

    def test_solution_image_cannot_replace_context_question_image(self):
        def replace(d):
            q=next(c for c in d['rag_chunks'] if c['metadata']['unit_key']=='vbt-ctst3-B8-1' and c['content_type']=='question')
            answer=next(c for c in d['rag_chunks'] if c['metadata']['unit_key']=='vbt-cd5-F-B1-2' and c['content_type']=='solution')
            q['metadata']['images']=answer['metadata']['images']
        self.change('output/Dataset_Cleaned.json',replace,True)
        self.reject('images differ from reviewed')


if __name__ == '__main__':
    unittest.main()
