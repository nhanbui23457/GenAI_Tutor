"""Evaluator regression checks; these do not constitute semantic-model tests."""
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'backend/scripts'))
import evaluate_retrieval_semantics as evaluation


def row(cid,grade=3,series='CD',key='target'):
    return {'chunk_id':cid,'grade_level':grade,'series_code':series,
            'knowledge_units':[{'proposal_key':key,'role':'primary'}]}


class SemanticEvaluatorTests(unittest.TestCase):
    def test_filters_and_stable_ties(self):
        rows=[row('b'),row('a'),row('c',4),row('d',series='CTST')]
        self.assertEqual(evaluation.ranking([.8,.8,.99,.98],rows,3,'CD'),[1,0])
        self.assertEqual(evaluation.ranking([.8,.8,.99,.98],rows,4,'CTST'),[])

    def test_optional_filters(self):
        rows=[row('a'),row('b',4),row('c',series='CTST')]
        self.assertEqual(evaluation.ranking([.5,.9,.8],rows,3,None),[2,0])
        self.assertEqual(evaluation.ranking([.5,.9,.8],rows,None,'CD'),[1,0])

    def test_supporting_does_not_count_as_primary(self):
        rows=[row('a',key='other'),row('b')]
        rows[0]['knowledge_units'].append({'proposal_key':'target','role':'supporting'})
        rank=evaluation.first_rank([0,1],lambda i:evaluation.primary(rows[i])=='target')
        self.assertEqual(rank,2)

    def test_metrics_include_misses_and_rank_beyond_five(self):
        result=evaluation.metrics([{'primary_rank':r} for r in [1,3,7,None]])
        self.assertEqual(result['hit_at_1'],.25)
        self.assertEqual(result['hit_at_3'],.5)
        self.assertEqual(result['hit_at_5'],.5)
        self.assertAlmostEqual(result['mrr'],(1+1/3+1/7)/4)
        self.assertAlmostEqual(result['mrr_at_5'],(1+1/3)/4)

    def test_threshold_does_not_credit_wrong_topic(self):
        positives=[{'primary_rank':1,'top5':[{'score':.9}]},
                   {'primary_rank':3,'top5':[{'score':.95}]},
                   {'primary_rank':1,'top5':[{'score':.8}]}]
        result=evaluation.threshold_stats(positives,[{'top5':[{'score':.91}]}],.85)
        self.assertEqual([result[k] for k in ('correct_top1_accepted','wrong_top1_accepted',
                                             'positives_rejected','negatives_false_accepted')],[1,1,1,1])
        self.assertEqual(result['accepted_primary_precision'],1/3)

    def test_fixed_cases_match_accepted_primary_and_legacy_benchmark(self):
        corpus=evaluation.ApprovedCorpus(ROOT)
        rows=[corpus._view(cid) for cid in sorted(corpus.approved_ids)]
        evaluation.validate_cases(evaluation.read(evaluation.CASES),rows)

    def test_rejects_supporting_only_ground_truth(self):
        corpus=evaluation.ApprovedCorpus(ROOT)
        rows=[corpus._view(cid) for cid in sorted(corpus.approved_ids)]
        spec=evaluation.read(evaluation.CASES)
        spec['positive_cases'][0]['expected_primary']='not_an_approved_primary'
        with self.assertRaisesRegex(AssertionError,'missing_primary_ground_truth'):
            evaluation.validate_cases(spec,rows)

    def test_cached_vector_identity_checks(self):
        import numpy as np
        corpus=evaluation.ApprovedCorpus(ROOT)
        rows=[corpus._view(cid) for cid in sorted(corpus.approved_ids)]
        records=[{'row':i,'chunk_id':r['chunk_id'],'content_sha256':r['content_sha256'],
                  'input_sha256':evaluation.document_input_sha(r['content'])} for i,r in enumerate(rows)]
        matrix=np.zeros((449,384),dtype=np.float32);matrix[:,0]=1
        profile={'model':'unit-test-fixture-only','dimensions':384,'version':'test'}
        evaluation.validate_vectors(matrix,records,rows,profile,profile)
        for mutation in ('nan','norm','hash','duplicate','profile'):
            with self.subTest(mutation=mutation):
                vectors=matrix.copy(); metadata=json.loads(json.dumps(records)); actual=dict(profile)
                if mutation=='nan': vectors[0,0]=float('nan')
                elif mutation=='norm': vectors[0,0]=2
                elif mutation=='hash': metadata[0]['input_sha256']='0'*64
                elif mutation=='duplicate': metadata[1]['chunk_id']=metadata[0]['chunk_id']
                else: actual['version']='unverified'
                with self.assertRaises(AssertionError):
                    evaluation.validate_vectors(vectors,metadata,rows,actual,profile)


if __name__=='__main__': unittest.main()
