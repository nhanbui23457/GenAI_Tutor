"""General regression cases drawn from OCR/figure/context errors in Week 3 review logs."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from batch_corpus import (parse_question, make_chunks, validate_staging, resolve_dependencies,
                          duplicate_groups, write_changed, local_id, candidate_references, run, SCOPE, digest)
from corpus_inventory import question_inventory


class BatchCorpusTests(unittest.TestCase):
    def fixture(self, body=None):
        body=body or ['Câu hỏi: Chọn cách tắt máy đúng.','A. Rút điện. B. Chọn Shut down.',
                      'Lời giải chi tiết: Chọn B.']
        texts=['Bài 1: Làm việc với máy tính','Câu 1',*body]
        ps=[dict(paragraph=n,text=t,images=[]) for n,t in enumerate(texts,1)]
        row=dict(document_key='vbt-cd3',heading_paragraph=2,end_paragraph=len(ps),question_code='1',
                 topic_heading='CHỦ ĐỀ A: Máy tính và em',lesson_heading=texts[0],unit_key=None,review_status='not_reviewed')
        source=dict(key='vbt-cd3',grade_level=3,series_code='CD',sha256='a'*64,relative_path='VBT/input.docx')
        catalog=[dict(relative_path='VBT/Cánh diều/Lớp 3/B1_Làm việc với máy tính.pdf',
                      grade_level=3,series_code='CD',sha256='b'*64,page_count=5)]
        layout=dict(tables=[],numbered_paragraphs=[])
        return row,ps,source,catalog,layout

    def parsed(self,body=None):
        row,ps,source,catalog,layout=self.fixture(body)
        u=parse_question(row,ps,source,catalog,layout)
        return u,dict(documents={'vbt-cd3':ps},assets=[]),dict(questions=[row]),catalog,{'vbt-cd3':layout}

    def assert_valid(self,u,p,i,c,l):
        return validate_staging([u],make_chunks([u]),p,i,c,l)

    def test_structure_does_not_claim_verified(self):
        u,*args=self.parsed();self.assertEqual(u['quality_group'],'A')
        self.assertFalse(u['accepted_into_verified_dataset']);self.assertEqual(u['content_verification'],'not_verified')
        self.assert_valid(u,*args)

    def test_loss_of_choice_detected_even_with_rehashed_chunk(self):
        u,*args=self.parsed();u['question']['content']='Chọn cách tắt máy đúng.'
        with self.assertRaisesRegex(ValueError,'Content differs'):self.assert_valid(u,*args)

    def test_missing_solution_quarantined(self):
        u,*args=self.parsed(['Câu hỏi: Một đề chưa có lời giải.'])
        self.assertEqual(u['quality_group'],'C');self.assertEqual(make_chunks([u]),[])
        self.assert_valid(u,*args)

    def test_missing_question_quarantined(self):
        u,*args=self.parsed(['Lời giải chi tiết: Chỉ có đáp án.'])
        self.assertEqual(u['quality_group'],'C');self.assert_valid(u,*args)

    def test_duplicate_id_rejected(self):
        u,p,i,c,l=self.parsed();chunks=make_chunks([u]);chunks.append(deepcopy(chunks[0]))
        with self.assertRaises(ValueError):validate_staging([u],chunks,p,i,c,l)

    def test_wrong_parent_rejected(self):
        u,p,i,c,l=self.parsed();chunks=make_chunks([u]);chunks[1]['parent_question_id']=local_id('wrong')
        with self.assertRaises(ValueError):validate_staging([u],chunks,p,i,c,l)

    def test_image_remains_on_original_paragraph(self):
        row,ps,s,c,l=self.fixture();img=dict(path='assets/a.png',sha256='c'*64,docx_member='word/media/image1.png')
        ps[3]['images']=[img];u=parse_question(row,ps,s,c,l)
        self.assertEqual(u['quality_group'],'B');self.assertEqual(u['question']['images'][0]['paragraph'],4)
        p=dict(documents={'vbt-cd3':ps},assets=[img]);i=dict(questions=[row])
        self.assert_valid(u,p,i,c,{'vbt-cd3':l});u['question']['images']=[]
        with self.assertRaises(ValueError):self.assert_valid(u,p,i,c,{'vbt-cd3':l})

    def test_missing_image_asset_rejected(self):
        row,ps,s,c,l=self.fixture();ps[3]['images']=[dict(path='assets/missing.png',sha256='c'*64)]
        u=parse_question(row,ps,s,c,l)
        with self.assertRaisesRegex(ValueError,'Unresolved image'):
            self.assert_valid(u,dict(documents={'vbt-cd3':ps},assets=[]),dict(questions=[row]),c,{'vbt-cd3':l})

    def test_metadata_grade_mismatch_rejected(self):
        u,*args=self.parsed();u['grade_level']=4
        with self.assertRaises(ValueError):self.assert_valid(u,*args)

    def test_chunk_metadata_and_context_cannot_diverge(self):
        u,p,i,c,l=self.parsed()
        for field,value in [('grade_level',4),('lesson_code','invented'),('context_candidates',[{'question_code':'99'}])]:
            chunks=make_chunks([u]);chunks[0]['metadata'][field]=value
            with self.assertRaises(ValueError):validate_staging([u],chunks,p,i,c,l)

    def test_changed_original_source_blocks_run(self):
        with TemporaryDirectory() as folder:
            root=Path(folder);base=root/'review';source=root/'sources';source.mkdir()
            docs=[]
            for key,(grade,series) in SCOPE.items():
                file=source/(key+'.docx');file.write_bytes(b'original fixture')
                docs.append(dict(key=key,role='clean_input',grade_level=grade,series_code=series,
                                 relative_path=file.name,sha256=digest(file.read_bytes())))
            manifest=dict(corpus_id='fixture',documents=docs);selection=dict(units=[])
            write_changed(base/'source_manifest.json',manifest);write_changed(base/'review_selection.json',selection)
            paragraphs={key:[] for key in SCOPE}
            prepared=dict(manifest_sha256=digest((base/'source_manifest.json').read_bytes()),
                          selection_sha256=digest((base/'review_selection.json').read_bytes()),
                          source_checksums={d['key']:d['sha256'] for d in docs},documents=paragraphs,
                          question_inventory=question_inventory(paragraphs,manifest,[]),assets=[])
            write_changed(base/'output/Corpus_Prepared.json',prepared)
            write_changed(base/'output/Dataset_Cleaned.json',{})
            (source/'vbt-cd3.docx').write_bytes(b'changed fixture')
            with self.assertRaisesRegex(ValueError,'Source changed'):run(base,source)

    def test_cross_book_pdf_not_selected(self):
        row,ps,s,c,l=self.fixture();c[0]['grade_level']=4
        self.assertEqual(candidate_references(row,s,c),[])

    def test_answer_leak_is_not_silently_approved(self):
        u,*args=self.parsed(['Câu hỏi: Đáp án đúng là B. Chọn một đáp án.','Lời giải chi tiết: B.'])
        self.assertEqual(u['quality_group'],'B')
        self.assertIn('possible_answer_in_question',{x['code'] for x in u['issues']})
        self.assert_valid(u,*args)

    def test_exact_duplicate_report_preserves_both_sources(self):
        u,*_=self.parsed();v=deepcopy(u);v['key']='vbt-cd3:p10';v['id']=local_id(v['key'])
        groups=duplicate_groups([u,v]);self.assertEqual(len(groups),1)
        self.assertEqual(len(make_chunks([u,v])),4)

    def test_unresolved_context_flagged(self):
        u,p,i,c,l=self.parsed(['Câu hỏi: Theo tình huống ở Câu 9, em làm gì?','Lời giải chi tiết: Hỏi người lớn.'])
        resolve_dependencies([u],i)
        self.assertEqual(u['context_candidates'][0]['status'],'unresolved')
        self.assertIn('unresolved_context',{x['code'] for x in u['issues']})

    def test_shared_context_not_dropped(self):
        row,ps,s,c,l=self.fixture();ps.insert(1,dict(paragraph=2,text='Đọc tình huống: Lan đang dùng máy tính.',images=[]))
        for n,p in enumerate(ps,1):p['paragraph']=n
        row['heading_paragraph']=3;row['end_paragraph']=len(ps)
        u=parse_question(row,ps,s,c,l)
        self.assertEqual(u['lesson_context'][0]['paragraph'],2)
        self.assertEqual(make_chunks([u])[0]['metadata']['lesson_context'],u['lesson_context'])

    def test_long_question_kept_whole(self):
        text='Nội dung đề và lựa chọn cần giữ. '*80
        u,*args=self.parsed(['Câu hỏi: '+text,'Lời giải chi tiết: Đáp án theo đề.'])
        self.assertGreater(len(make_chunks([u])[0]['content']),1200)
        self.assert_valid(u,*args)

    def test_no_unjustified_paragraph_removal(self):
        u,*args=self.parsed();u['excluded_paragraphs'].append(dict(paragraph=4,reason='standalone_website_navigation'))
        u['question']['paragraphs'].remove(4);u['question']['content']='Chọn cách tắt máy đúng.'
        with self.assertRaisesRegex(ValueError,'Unjustified'):self.assert_valid(u,*args)

    def test_standalone_navigation_logged(self):
        u,*args=self.parsed(['Câu hỏi: Đề bài.','Lời giải chi tiết: Lời giải.','Xem thêm tại: https://example.test'])
        self.assertEqual(u['excluded_paragraphs'][0]['reason'],'standalone_website_navigation')
        self.assert_valid(u,*args)

    def test_optional_lesson_suffix_stops_previous_answer(self):
        u,*args=self.parsed(['Câu hỏi: Đề bài.','Lời giải chi tiết: Lời giải.',
                            'Bài 11A: Luyện tập sử dụng bàn phím','Đọc tình huống cho bài mới.'])
        self.assertEqual(u['solution']['content'],'Lời giải.')
        self.assertEqual(len(u['excluded_paragraphs']),2)
        self.assert_valid(u,*args)

    def test_repeated_question_prompt_logged(self):
        u,*args=self.parsed(['Câu hỏi: Đề bài.','Đề bài.','Lời giải chi tiết: Lời giải.'])
        self.assertEqual(u['question']['content'],'Đề bài.');self.assert_valid(u,*args)

    def test_actual_placeholder_cannot_become_a_pair(self):
        u,*args=self.parsed(['Câu hỏi: [Phần câu hỏi không hiển thị đầy đủ trong PDF.]','Lời giải chi tiết: Đáp án.'])
        self.assertEqual(u['quality_group'],'C');self.assertEqual(make_chunks([u]),[])

    def test_table_geometry_preserved_and_validated(self):
        row,ps,s,c,l=self.fixture();l['tables']=[dict(table_index=1,rows=[[dict(paragraphs=[3,4],properties_xml=None)]])]
        u=parse_question(row,ps,s,c,l);p=dict(documents={'vbt-cd3':ps},assets=[]);i=dict(questions=[row])
        self.assert_valid(u,p,i,c,{'vbt-cd3':l});u['table_references']=[]
        with self.assertRaisesRegex(ValueError,'Table geometry'):self.assert_valid(u,p,i,c,{'vbt-cd3':l})

    def test_deterministic_and_does_not_rewrite_unchanged_output(self):
        u,*_=self.parsed();self.assertEqual(make_chunks([u]),make_chunks([deepcopy(u)]))
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'out.json';self.assertTrue(write_changed(path,make_chunks([u])))
            before=path.stat().st_mtime_ns;self.assertFalse(write_changed(path,make_chunks([u])))
            self.assertEqual(before,path.stat().st_mtime_ns)


if __name__=='__main__':unittest.main()
