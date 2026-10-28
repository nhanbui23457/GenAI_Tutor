"""Validate week-3 artifacts and regression cases locally; no DB or network."""
from __future__ import annotations

import argparse
from copy import deepcopy
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from build_rag_dataset import build_reviewed_dataset, render_reviewed_markdown
from corpus_inventory import question_inventory
from extract_review_figures import extract
from prepare_corpus import (DEFAULT_SOURCE_ROOT, check_context_links, digest, prepare_reviewed, read_docx_with_images, read_json,
                            require, safe_local_path, write_json)


def validate(source_root: Path, base: Path) -> dict:
    manifest_path, selection_path = base / 'source_manifest.json', base / 'review_selection.json'
    output = base / 'output'
    manifest, selection = read_json(manifest_path), read_json(selection_path)
    prepared, dataset = read_json(output / 'Corpus_Prepared.json'), read_json(output / 'Dataset_Cleaned.json')
    report = read_json(output / 'review_report.json')
    checks = []

    def passed(name, condition):
        require(condition, name)
        checks.append(name)

    def rejects(name, operation):
        try:
            operation()
        except ValueError:
            checks.append(name)
        else:
            raise ValueError(f'{name}: accepted invalid input')

    chunks = dataset['rag_chunks']
    by_id = {c['id']: c for c in chunks}
    questions = [c for c in chunks if c['content_type'] == 'question']
    solutions = [c for c in chunks if c['content_type'] == 'solution']
    exported_keys = {c['metadata']['unit_key'] for c in questions}
    deferred_keys = {u['unit_key'] for u in report['deferred_units']}
    passed('reviewed_questions_partition', len(questions) == len(solutions) == len(exported_keys)
           and len(deferred_keys) == len(report['deferred_units']) and exported_keys.isdisjoint(deferred_keys)
           and exported_keys | deferred_keys == {u['key'] for u in selection['units']})
    passed('all_selected_theory_exported', {c['metadata']['unit_key'] for c in chunks
           if c['content_type'] not in {'question', 'solution'}} == {u['key'] for u in selection['theory_units']})
    passed('unique_chunk_ids', len(by_id) == len(chunks))
    passed('question_solution_links', all(c['parent_question_id'] in by_id
           and by_id[c['parent_question_id']]['content_type'] == 'question'
           and by_id[c['parent_question_id']]['metadata']['unit_key'] == c['metadata']['unit_key']
           and by_id[c['parent_question_id']]['source_document_id'] == c['source_document_id'] for c in solutions)
           and {c['parent_question_id'] for c in solutions} == {c['id'] for c in questions})
    pending = {u['key'] for u in selection['units'] if u['review_status'] == 'needs_review'}
    passed('pending_units_excluded', pending.isdisjoint(c['metadata']['unit_key'] for c in chunks)
           and pending.issubset(deferred_keys))
    passed('content_hashes_and_size_limit', all(c['content_hash'] == digest(c['content'].encode('utf-8'))
           and len(c['content']) <= 1200 for c in chunks))
    passed('no_import_embedding_or_mapping_claim', dataset['chunk_knowledge_map'] == [] and all(
        not c['metadata']['ready_for_import'] and not c['metadata']['ready_for_retrieval']
        and c['embedding'] is None and c['lesson_id'] is None for c in chunks))
    passed('manifest_and_selection_hashes', prepared['manifest_sha256'] == digest(manifest_path.read_bytes())
           and prepared['selection_sha256'] == digest(selection_path.read_bytes()))
    passed('all_original_sources_unchanged', all(digest(safe_local_path(source_root,d['relative_path']).read_bytes())
           == d['sha256'] for d in manifest['documents']))
    passed('all_asset_hashes_and_sizes', all((lambda b: len(b) == a['size_bytes'] and digest(b) == a['sha256'])(
        safe_local_path(output,a['path']).read_bytes()) for a in prepared['assets']))
    originals = {}
    for doc in manifest['documents']:
        if doc['role'] == 'clean_input':
            _, images = read_docx_with_images(safe_local_path(source_root,doc['relative_path']).read_bytes())
            originals.update(images)
    passed('all_545_original_images_preserved', len(originals) == 545
           and all(safe_local_path(output,path).read_bytes() == blob for path,blob in originals.items()))
    passed('all_restored_figures_match_embedded_pdf_bytes',
           extract(source_root,manifest_path,selection_path,True) == len(selection['figure_restorations']))
    exported = {c['metadata']['unit_key']:c for c in questions}
    restored_keys = [f'vbt-cd3-{lesson}-A{number}' for lesson,number in
                     [('A1-B2',8),('A1-B2',9),('A1-B3',16),('A1-B4',21),('A1-B5',27),('A1-B5',29),('A1-B5',34)]]
    passed('seven_A1_questions_restored', all(k in exported
           and exported[k]['metadata']['images'][0]['origin'] == 'reference_pdf' for k in restored_keys))
    passed('A2_recovered_text_has_evidence', all(f'vbt-cd3-A2-B{lesson}-A{n}' in exported
           and exported[f'vbt-cd3-A2-B{lesson}-A{n}']['metadata']['supplemental_evidence']
           for lesson,n in [(1,35),(1,37),(1,39),(2,41)]))
    passed('A45_unresolved_answer_stays_pending', 'vbt-cd3-A2-B3-A45' in pending)
    passed('A36_objects_and_A38_canal_images', exported['vbt-cd3-A2-B1-A36']['metadata']['images'][0]['pdf_image_name'] == 'Image1.jpg'
           and exported['vbt-cd3-A2-B1-A38']['metadata']['images'][0]['docx_member'] == 'word/media/image15.png')
    passed('A16_wrong_placement_not_reintroduced', all(img.get('docx_member') != 'word/media/image7.png'
           for img in exported['vbt-cd3-A1-B3-A15']['metadata']['images']))
    passed('A19_close_window_still_right_side', any(c['metadata']['unit_key'] == 'vbt-cd3-A1-B3-A19'
           and c['content_type'] == 'solution' and 'phải' in c['content'] for c in chunks))
    def chunk(key, kind):
        return next(c for c in chunks if c['metadata']['unit_key'] == key and c['content_type'] == kind)

    passed('A46_answer_distinguishes_senses_and_brain',
           'Các câu đúng là: 1), 2).' in chunk('vbt-cd3-A2-B4-A46','solution')['content']
           and 'bộ não xử lí thông tin' in chunk('vbt-cd3-A2-B4-A46','solution')['content'])
    passed('CTST_B2_answer_tables_stay_in_solutions', all(
           any(i.get('docx_member') == member for i in chunk(f'vbt-ctst3-B2-{n}','solution')['metadata']['images'])
           and not any(i.get('docx_member') == member for i in chunk(f'vbt-ctst3-B2-{n}','question')['metadata']['images'])
           for n,member in [(1,'word/media/image4.png'),(3,'word/media/image5.png')]))
    passed('CTST_B2_locks_belong_to_question_5',
           any(i.get('docx_member') == 'word/media/image7.png' for i in chunk('vbt-ctst3-B2-5','question')['metadata']['images'])
           and not any(i.get('docx_member') == 'word/media/image7.png' for i in chunk('vbt-ctst3-B2-4','question')['metadata']['images']))
    passed('context_points_to_exported_question_only', all(
           c['metadata']['context_question_ids'] == [exported[k]['id'] for k in c['metadata']['context_unit_keys']]
           for c in chunks))
    passed('KNTT_B2_dependent_questions_keep_context', all(
           exported[f'vbt-kntt3-B2-{n}']['metadata']['context_unit_keys'] == [f'vbt-kntt3-B2-{parent}']
           for n,parent in [(2,1),(4,3),(9,8)]))
    passed('CD_A49_keeps_all_four_keyboard_zones', all(text in chunk('vbt-cd3-A3-B1-A49','question')['content']
           for text in ['a) Khu vực chính', 'b) Khu vực phím chức năng',
                        'c) Khu vực phím số', 'd) Khu vực phím điều khiển']))
    passed('CD_A54_table_labels_recovered', all(text in chunk('vbt-cd3-A3-B1-A54','question')['content']
           for text in ['5) Hàng phím chứa phím cách', 'd) Q W E R T Y P', 'e) M N C X V Z']))
    passed('CTST_B3_mismatched_phone_figure_stays_pending', 'vbt-ctst3-B3-2' in pending)
    passed('CTST_B3_stylus_row_preserved', 'c) Người dùng sử dụng bút cảm ứng để vẽ trực tiếp'
           in chunk('vbt-ctst3-B3-4','question')['content'])
    passed('KNTT_B3_mirrored_solution_uses_text_keeps_original_asset',
           not chunk('vbt-kntt3-B3-1','solution')['metadata']['images']
           and chunk('vbt-kntt3-B3-1','question')['metadata']['images'][0]['docx_member']=='word/media/image11.png'
           and 'Các ô phía trái' in chunk('vbt-kntt3-B3-1','solution')['content']
           and prepared['documents']['vbt-kntt3'][307]['images'][0]['docx_member']=='word/media/image12.png'
           and any('đoạn 308' in note for note in chunk('vbt-kntt3-B3-1','solution')['metadata']['review_notes']))
    passed('KNTT_B3_answers_only_select_available_choices',
           'Bàn phím' in chunk('vbt-kntt3-B3-4','solution')['content']
           and 'chuột' not in chunk('vbt-kntt3-B3-4','solution')['content'].lower()
           and 'điện thoại thông minh' in chunk('vbt-kntt3-B3-7','solution')['content']
           and 'máy tính bảng' not in chunk('vbt-kntt3-B3-7','solution')['content'])
    passed('KNTT_B3_matching_answers_complete',
           chunk('vbt-kntt3-B3-6','solution')['content'].count('→')==5
           and all('→ '+name in chunk('vbt-kntt3-B3-6','solution')['content']
                   for name in ['Chuột','Màn hình','Bàn phím','Loa','Thân máy'])
           and chunk('vbt-kntt3-B3-8','solution')['content'].count('→')==3
           and 'Ví dụ' not in chunk('vbt-kntt3-B3-8','solution')['content'])
    passed('KNTT_B3_safety_question_uses_two_source_marks', 'hình thứ nhất và thứ hai'
           in chunk('vbt-kntt3-B3-9','solution')['content'])
    passed('CD_A56_all_fingers_and_keys_preserved',
           '9) Ngón cái' in chunk('vbt-cd3-A3-B2-A56','question')['content']
           and all(pair in chunk('vbt-cd3-A3-B2-A56','solution')['content'] for pair in
                   ['1) - e)', '2) - g)', '3) - d)', '4) - h)', '5) - c)',
                    '6) - i)', '7) - b)', '8) - k)', '9) - a)']))
    passed('CD_A57_icons_and_corrected_PowerPoint_label',
           [i['docx_member'] for i in chunk('vbt-cd3-A3-B2-A57','question')['metadata']['images']]
           == [f'word/media/image{n}.png' for n in range(19,23)]
           and '2) — biểu tượng của RapidTyping' in chunk('vbt-cd3-A3-B2-A57','solution')['content']
           and '3) là biểu tượng của PowerPoint' in chunk('vbt-cd3-A3-B2-A57','solution')['content'])
    drill_rows = ['asdf jkl; asdf jlk; dsaf', 'fghj ghjf hjkl jklh hlkj', 'askl sa;l aslk l;as lsa;']
    passed('CD_A60_fifteen_cells_and_semicolons', all(
           row in chunk('vbt-cd3-A3-B2-A60',kind)['content']
           for row in drill_rows for kind in ['question','solution']))
    passed('CTST_B4_recovered_prompt_and_matching_table',
           'nên bạn ấy đã rút phích cắm điện' in chunk('vbt-ctst3-B4-2','question')['content']
           and chunk('vbt-ctst3-B4-2','question')['metadata']['supplemental_evidence']
           and 'e) Nháy phải chuột' in chunk('vbt-ctst3-B4-4','question')['content']
           and '1 - b, 2 - a, 3 - d, 4 - e, 5 - c' in chunk('vbt-ctst3-B4-4','solution')['content'])
    passed('KNTT_B4_keeps_six_posture_choices',
           chunk('vbt-kntt3-B4-2','question')['content'].count('□') == 6
           and all(t in chunk('vbt-kntt3-B4-2','question')['content']
                   for t in ['Cận thị', 'Đau tai', 'Đau lưng', 'Nhức đầu', 'Đau răng', 'Vẹo cột sống']))
    passed('KNTT_B4_answers_identify_figures_and_fill_positions',
           'hình thứ tư' in chunk('vbt-kntt3-B4-1','solution')['content']
           and 'hình thứ ba' in chunk('vbt-kntt3-B4-6','solution')['content']
           and 'Ô bên phải phía dưới: Tay đặt ngang' in chunk('vbt-kntt3-B4-3','solution')['content']
           and 'Ô bên phải phía dưới: Nút cuộn' in chunk('vbt-kntt3-B4-4','solution')['content'])
    passed('KNTT_B4_five_matching_pairs_replace_placeholder',
           chunk('vbt-kntt3-B4-5','solution')['content'].count('→') == 5
           and '5) Dùng ngón tay giữa' in chunk('vbt-kntt3-B4-5','question')['content']
           and 'Mẫu trong hình: Di chuyển chuột → mục 2' in chunk('vbt-kntt3-B4-5','question')['content'])
    passed('KNTT_B4_third_correct_action_restored',
           chunk('vbt-kntt3-B4-7','solution')['content'].count('☑') == 3
           and '☑ Không tự ý xóa các biểu tượng' in chunk('vbt-kntt3-B4-7','solution')['content']
           and '□ Di chuyển màn hình' in chunk('vbt-kntt3-B4-7','solution')['content'])
    passed('KNTT_B4_practice_uses_start_context_left_drag_no_advert',
           exported['vbt-kntt3-B4-11']['metadata']['context_unit_keys'] == ['vbt-kntt3-B4-9']
           and 'Câu 9 của bài này' in chunk('vbt-kntt3-B4-11','solution')['content']
           and 'Bước 5: Nhấn giữ nút trái' in chunk('vbt-kntt3-B4-11','solution')['content']
           and all(i.get('docx_member') != 'word/media/image40.png'
                   for i in chunk('vbt-kntt3-B4-11','solution')['metadata']['images'])
           and prepared['documents']['vbt-kntt3'][548]['images'][0]['docx_member'] == 'word/media/image40.png')
    passed('KNTT_B4_shutdown_answer_image_and_context',
           not chunk('vbt-kntt3-B4-12','question')['metadata']['images']
           and [i['docx_member'] for i in chunk('vbt-kntt3-B4-12','solution')['metadata']['images']]
           == ['word/media/image41.png']
           and exported['vbt-kntt3-B4-12']['metadata']['context_unit_keys'] == ['vbt-kntt3-B4-10'])
    passed('CD_keyboard_answer_images_stay_out_of_questions', all(
        not {i['sha256'] for i in chunk(key,'question')['metadata']['images']}.intersection(
            i['sha256'] for i in chunk(key,'solution')['metadata']['images'])
        and len(chunk(key,'solution')['metadata']['images']) == count
        for key,count in [('vbt-cd3-A3-B4-A67',1),('vbt-cd3-A3-B4-A69',2)]))
    passed('keyboard_missing_or_obscured_figures_restored', all(
        len(chunk(key,'question')['metadata']['images']) == 1
        and chunk(key,'question')['metadata']['images'][0].get('origin') == 'reference_pdf'
        for key in ['vbt-cd3-A3-B4-A68','vbt-cd3-A3-B4-A69','vbt-ctst3-B5-2','vbt-ctst3-B5-6']))
    passed('CTST_keyboard_fill_blanks_and_matching_not_answered_in_question',
        chunk('vbt-ctst3-B5-4','question')['content'].count('........') == 9
        and 'a- Hình 8' not in chunk('vbt-ctst3-B5-6','question')['content']
        and 'dấu chấm (.)' in chunk('vbt-ctst3-B5-5','solution')['content'])
    passed('KNTT_keyboard_five_complete_lines_each', all(
        chunk(f'vbt-kntt3-B5-{number}','solution')['content'].count(row) == 5
        for number,row in [(3,'Q, W, E, R, T, Y, U, I, O, P'),
                           (4,'Z, X, C, V, B, N, M, dấu phẩy (,), dấu chấm (.), dấu gạch chéo (/)')]))
    passed('KNTT_starting_position_excludes_wrong_answer_image_preserves_asset',
        not chunk('vbt-kntt3-B5-5','solution')['metadata']['images']
        and bool(prepared['documents']['vbt-kntt3'][639]['images'])
        and 'ngón trỏ (phím F)' in chunk('vbt-kntt3-B5-5','solution')['content']
        and 'ngón trỏ (phím J)' in chunk('vbt-kntt3-B5-5','solution')['content'])
    passed('CD_A31_recovered_choices_keep_corrected_answer',
        'vbt-cd3-A1-B5-A31' not in pending
        and all(t in chunk('vbt-cd3-A1-B5-A31','question')['content']
                for t in ['1) 15 phút', '2) 30 phút', '3) 60 phút', '4) 90 phút'])
        and chunk('vbt-cd3-A1-B5-A31','question')['metadata']['supplemental_evidence']
        and 'sử dụng máy tính khoảng 30 phút' in chunk('vbt-cd3-A1-B5-A31','solution')['content'])
    passed('CD_internet_figures_assigned_to_correct_questions', all(
        chunk(f'vbt-cd3-B-B1-B{n}','question')['metadata']['images'][0]['pdf_page'] == page
        and len(chunk(f'vbt-cd3-B-B1-B{n}','question')['metadata']['images']) == 1
        for n,page in [(1,2),(2,3),(3,4)])
        and all('[suspicious link removed]' not in c['content'] for c in chunks))
    notebooklm = read_json(base/'notebooklm_review.json')
    passed('notebooklm_reports_match_reviewed_versions', len(notebooklm['reports']) == 5
        and all(digest(safe_local_path(source_root,r['relative_path']).read_bytes()) == r['sha256']
                for r in notebooklm['reports']))
    baseline = read_json(base/'checkpoints/pre_mvp_2026_10_17/Dataset_Cleaned.json')
    passed('pre_mvp_367_chunks_preserved', len(baseline['rag_chunks']) == 367
        and all(by_id.get(c['id']) == c for c in baseline['rag_chunks']))
    passed('CTST_internet_source_answer_errors_corrected', all(t in chunk('vbt-ctst3-B6-5','solution')['content']
        for t in ['C. Hướng dẫn học Toán 3', 'E. Phim hoạt hình', 'G. Truyện ngụ ngôn'])
        and '4 – b' in chunk('vbt-ctst3-B9-3','solution')['content'])
    passed('CTST_tree_search_answer_note_kept_in_solution',
        'Ghi chú: Cách tìm ở mục D' not in chunk('vbt-ctst3-B7-2','question')['content']
        and 'Ghi chú: Cách tìm ở mục D' in chunk('vbt-ctst3-B7-2','solution')['content'])
    passed('CTST_folder_tree_complete_and_context_linked', all(t in chunk('vbt-ctst3-B8-3','solution')['content']
        for t in ['Khối lớp 4','Khối lớp 5']) and all(
        chunk('vbt-ctst3-B8-1','question')['id'] in chunk(f'vbt-ctst3-B8-{n}','question')['metadata']['context_question_ids']
        for n in [2,3,4]))
    passed('CTST_step_figures_restored_without_cropping', all(
        chunk(k,'question')['metadata']['images'][0]['pdf_image_name'] == name
        for k,name in [('vbt-ctst3-B12-2','Image3.jpg'),('vbt-ctst3-B13-2','Image2.jpg')]))
    passed('CTST_correct_arithmetic_preserved', chunk('vbt-ctst3-B13-5','solution')['content'].endswith('=0'))
    passed('CTST_condition_table_has_all_six_rows', all(t in chunk('vbt-ctst3-B14-2','question')['content']
        for t in ['3) Chủ nhật tuần này trời mưa','6) Máy tính bị bụi bẩn'])
        and 'bị lỏng hoặc tuột' in chunk('vbt-ctst3-B14-2','solution')['content'])
    passed('CTST_task_answer_figures_not_in_questions', all(
        not {i['path'] for i in chunk(k,'question')['metadata']['images']} &
            {i['path'] for i in chunk(k,'solution')['metadata']['images']}
        for k in ['vbt-ctst3-B15-1','vbt-ctst3-B15-2'])
        and 'chia nhỏ nhiệm vụ' in chunk('vbt-ctst3-B15-2','question')['content'])
    grade3_baseline = read_json(base/'checkpoints/mvp_grade3_150_2026_10_18/Dataset_MVP_Grade3.json')
    passed('grade3_150_checkpoint_chunks_unchanged', all(
        by_id.get(c['id']) == c for c in grade3_baseline['rag_chunks']))
    passed('CD4_notebooklm_conflicts_resolved_by_actual_question',
        '3) – d' in chunk('vbt-cd4-A1-B1-5','solution')['content']
        and '2) và 4)' in chunk('vbt-cd4-B-B2-7','solution')['content']
        and '1), 3) và 4)' in chunk('vbt-cd4-C1-B1-1','solution')['content']
        and '1), 2)' in chunk('vbt-cd4-D-B1-2','solution')['content'])
    passed('CD4_tables_complete_and_answers_separate',
        '9) Ngón tay cái' in chunk('vbt-cd4-A2-B1-13','question')['content']
        and '4) New Rename' in chunk('vbt-cd4-C2-B1-11','question')['content']
        and '5) I, U' in chunk('vbt-cd4-E1-B2-9','question')['content']
        and '1) – d)' not in chunk('vbt-cd4-E1-B2-9','question')['content']
        and '5) – e)' in chunk('vbt-cd4-E1-B2-9','solution')['content'])
    passed('CD4_cross_lesson_project_context_resolves',
        chunk('vbt-cd4-E1-B2-13','question')['metadata']['context_question_ids'] ==
        [chunk('vbt-cd4-E1-B1-7','question')['id']]
        and chunk('vbt-cd4-E1-B3-16','question')['metadata']['context_question_ids'] ==
        [chunk('vbt-cd4-E1-B1-7','question')['id'],chunk('vbt-cd4-E1-B2-13','question')['id']])
    cd4_baseline = read_json(base/'checkpoints/mvp_200_2026_10_18/Dataset_MVP_Cleaned.json')
    passed('first_200_MVP_questions_and_SGK_unchanged', len(cd4_baseline['rag_chunks']) == 531
        and all(by_id.get(c['id']) == c for c in cd4_baseline['rag_chunks']))
    passed('CD5_journal_sample_is_solution_only',
        not chunk('vbt-cd5-A-B2-6','question')['metadata']['images']
        and chunk('vbt-cd5-A-B2-6','question')['content'].endswith('trong ngày của em.')
        and chunk('vbt-cd5-A-B2-6','solution')['metadata']['images'][0]['paragraph'] == 53
        and '| STT | Thời gian | Nội dung công việc | Mục tiêu | Phương pháp thực hiện | Ghi chú |'
            in chunk('vbt-cd5-A-B2-6','solution')['content'])
    passed('CD5_eight_information_options_and_copyright_question_image',
        '8) Phải chuẩn bị' in chunk('vbt-cd5-C1-B2-8','question')['content']
        and '1), 2), 4), 5), 7) và 8)' in chunk('vbt-cd5-C1-B2-8','solution')['content']
        and [i['paragraph'] for i in chunk('vbt-cd5-D-B1-2','question')['metadata']['images']] == [379]
        and not chunk('vbt-cd5-D-B1-2','solution')['metadata']['images'])
    passed('CD5_Word_insert_keeps_five_fill_positions',
        'chọn lệnh 5 để chèn ảnh' in chunk('vbt-cd5-E-B3-12','question')['content']
        and '3. Online Pictures.' in chunk('vbt-cd5-E-B3-12','solution')['content']
        and '5. Insert.' in chunk('vbt-cd5-E-B3-12','solution')['content'])
    passed('CD5_restored_program_retains_result_and_target_retains_blocks', all(
        len(chunk(key,part)['metadata']['images']) == 2
        and chunk(key,part)['metadata']['images'][0]['origin'] == 'reference_pdf'
        and chunk(key,part)['metadata']['images'][1]['paragraph'] == paragraph
        for key,part,paragraph in [('vbt-cd5-F-B1-2','solution',784),('vbt-cd5-F-B5-17','question',939)]))
    passed('CD5_Scratch_solutions_do_not_leak_into_question_images', all(
        not {i['path'] for i in chunk(key,'question')['metadata']['images']} &
            {i['path'] for i in chunk(key,'solution')['metadata']['images']}
        and len(chunk(key,'question')['metadata']['images']) == 1
        and len(chunk(key,'solution')['metadata']['images']) == count
        for key,count in [('vbt-cd5-F-B1-2',2),('vbt-cd5-F-B1-3',1),('vbt-cd5-F-B1-4',2)]))
    passed('CD5_Scratch_pen_gap_and_command_order',
        '4) – 2) – 3) – 1)' in chunk('vbt-cd5-F-B1-2','solution')['content']
        and 'mỗi đoạn dài 100 bước, cách nhau 50 bước' in chunk('vbt-cd5-F-B1-3','solution')['content']
        and 'In hình → Di chuyển 100 bước → In hình' in chunk('vbt-cd5-F-B1-4','solution')['content'])
    passed('CD5_costume_options_and_context_complete',
        '4) Chuyển sang trang phục fish-d.' in chunk('vbt-cd5-F-B3-12','question')['content']
        and chunk('vbt-cd5-F-B3-12','question')['metadata']['images'][0]['pdf_image_name'] == 'Image4.jpg'
        and chunk('vbt-cd5-F-B3-12','question')['metadata']['context_question_ids'] ==
            [chunk('vbt-cd5-F-B3-11','question')['id']])
    passed('CD5_repeat_count_and_stop_condition_belong_to_correct_lessons',
        'thay đổi trang phục 10 lần' in chunk('vbt-cd5-F-B6-21','solution')['content']
        and 'phím s được bấm?' in chunk('vbt-cd5-F-B7-26','solution')['content']
        and chunk('vbt-cd5-F-B7-26','question')['metadata']['docx_paragraphs'] == [1016,1017,1018,1019])
    inventory = question_inventory(prepared['documents'],manifest,selection['units'])
    passed('inventory_matches_corpus_and_artifact', prepared['question_inventory'] == inventory
           and read_json(output/'question_inventory.json') == inventory)
    passed('five_book_question_inventory', {b['document_key']:b['question_headings'] for b in inventory['books']}
           == {'vbt-cd3':154,'vbt-ctst3':101,'vbt-kntt3':147,'vbt-cd4':141,'vbt-cd5':131}
           and all(b['question_headings'] == b['selected_questions'] + b['not_reviewed_questions']
                   and not b['complete_book'] for b in inventory['books']))
    # Existing Word drafts are optional artifacts from earlier batches. Report stale drafts;
    # do not rewrite or certify a document that has not had separate layout inspection.
    word_drafts = []
    for doc in manifest['documents']:
        if doc['role'] != 'clean_input':
            continue
        draft = output / 'word_drafts' / (Path(doc['relative_path']).stem + '_review_draft.docx')
        if not draft.exists():
            continue
        paragraphs,_ = read_docx_with_images(draft.read_bytes())
        matches = [(p['text'],p['images']) for p in paragraphs] == [
            (p['text'],p['images']) for p in prepared['documents'][doc['key']]]
        word_drafts.append(dict(document_key=doc['key'], file_name=draft.name,
                               text_and_image_placement='current' if matches else 'stale'))
    passed('word_figure_limit_declared', prepared['word_figure_restorations_applied'] is False)
    rebuilt, rebuilt_report = build_reviewed_dataset(prepared,manifest,selection,output)
    passed('repeated_dataset_and_report_identical', all(dataset[k] == v for k,v in rebuilt.items())
           and report == rebuilt_report)
    passed('markdown_matches_dataset', (output/'Dataset_Cleaned.md').read_text(encoding='utf-8') ==
           render_reviewed_markdown(rebuilt,rebuilt_report))
    def bad_build(field, value):
        bad = deepcopy(prepared)
        bad['entries'][0]['question'][field] = value
        return build_reviewed_dataset(bad,manifest,selection,output)
    rejects('reject_altered_prepared_text', lambda: bad_build('content','changed'))
    rejects('reject_dropped_question_image', lambda: bad_build('images',[]))
    bad = deepcopy(prepared)
    bad['figure_restorations'][0]['pdf_page'] = 1
    rejects('reject_altered_figure_log', lambda: build_reviewed_dataset(bad,manifest,selection,output))
    rejects('reject_path_traversal', lambda: safe_local_path(base,'../escape.jpg'))
    rejects('reject_windows_absolute_path', lambda: safe_local_path(base,'C:/escape.jpg'))
    def bad_context(modify):
        units = deepcopy(selection['units'])
        modify({u['key']:u for u in units})
        return check_context_links(units)
    k1,k2 = 'vbt-kntt3-B2-1','vbt-kntt3-B2-2'
    for label,target in [('unknown','missing'),('self',k2),('cross_book','vbt-ctst3-B2-1'),
                         ('cross_lesson','vbt-kntt3-B1-1')]:
        rejects(f'reject_{label}_context', lambda target=target: bad_context(
            lambda units:units[k2].update(context_unit_keys=[target])))
    rejects('reject_cyclic_context', lambda: bad_context(lambda units:units[k1].update(context_unit_keys=[k2])))
    project = 'vbt-cd4-E1-B2-13'
    rejects('reject_cross_lesson_without_evidence_note', lambda: bad_context(
        lambda units: units[project].pop('context_cross_lesson_justification')))
    rejects('reject_cross_topic_even_with_evidence_note', lambda: bad_context(
        lambda units: units[project].update(context_unit_keys=['vbt-cd4-A1-B1-1'])))
    rejects('reject_pending_cross_lesson_context', lambda: bad_context(
        lambda units: units['vbt-cd4-E1-B1-7'].update(review_status='needs_review')))
    def block_prerequisite():
        bad_prepared, bad_selection = deepcopy(prepared), deepcopy(selection)
        for units in (bad_prepared['entries'],bad_selection['units']):
            next(u for u in units if u['key']==k1).update(review_status='needs_review',defer_reason='Regression fixture')
        bad_prepared['question_inventory'] = question_inventory(bad_prepared['documents'],manifest,bad_selection['units'])
        return build_reviewed_dataset(bad_prepared,manifest,bad_selection,output)
    blocked_dataset, blocked_report = block_prerequisite()
    passed('pending_prerequisite_blocks_dependent_question',
           {k1,k2}.issubset(u['unit_key'] for u in blocked_report['deferred_units'])
           and not any(c['metadata']['unit_key'] in {k1,k2} for c in blocked_dataset['rag_chunks']))
    legacy = Path(__file__).resolve().parents[1] / 'rag/pilot'
    legacy_hashes = {str(p):digest(p.read_bytes()) for p in legacy.rglob('*') if p.is_file()}
    with TemporaryDirectory(prefix='week3-validation-') as folder:
        temp = Path(folder)
        shutil.copytree(base/'reviewed_figures',temp/'reviewed_figures')
        write_json(temp/'manifest.json',manifest)
        write_json(temp/'selection.json',selection)
        current = prepare_reviewed(source_root,temp/'manifest.json',temp/'selection.json',temp/'out',False)
        passed('repeated_preparation_identical', current == {k:v for k,v in prepared.items() if k != 'word_draft_status'})
        def bad_prepare(modify):
            bad_selection = deepcopy(selection)
            modify(bad_selection)
            write_json(temp/'selection.json',bad_selection)
            return prepare_reviewed(source_root,temp/'manifest.json',temp/'selection.json',temp/'bad',False)
        rejects('reject_changed_figure_pdf_checksum', lambda: bad_prepare(
            lambda s:s['figure_restorations'][0].update(source_sha256='0'*64)))
        rejects('reject_figure_on_unreviewed_page', lambda: bad_prepare(
            lambda s:s['figure_restorations'][0].update(pdf_page=1)))
        rejects('reject_figure_replacement_mismatch', lambda: bad_prepare(
            lambda s:s['figure_restorations'][1].update(replaces_images=[])))
        def bad_retained(s, duplicate=False):
            target = next(f for f in s['figure_restorations'] if f.get('retained_images'))
            target['retained_images'] = target['retained_images'] * 2 if duplicate else [{'path':'assets/foreign.jpg'}]
        rejects('reject_retained_image_from_another_part', lambda: bad_prepare(bad_retained))
        rejects('reject_duplicate_retained_image', lambda: bad_prepare(lambda s: bad_retained(s,True)))
        rejects('reject_duplicate_figure_target', lambda: bad_prepare(
            lambda s:s['figure_restorations'].append(deepcopy(s['figure_restorations'][0]))))
        rejects('reject_unknown_figure_target', lambda: bad_prepare(
            lambda s:s['figure_restorations'][0].update(unit_key='unknown')))
        rejects('reject_unreviewed_figure_evidence', lambda: bad_prepare(
            lambda s:s['figure_restorations'][0]['reference_checks'][0].update(status='partial')))
        rejects('reject_unsafe_figure_path', lambda: bad_prepare(
            lambda s:s['figure_restorations'][0].update(relative_path='../escape.jpg')))
        # A checksum-valid reference to another book must still be rejected.
        def cross_series(s):
            ref = next(d for d in manifest['documents'] if d['key']=='pdf-ctst3-b1')
            s['figure_restorations'][0].update(source_document_key=ref['key'],source_sha256=ref['sha256'])
            s['figure_restorations'][0]['reference_checks'][0]['document_key']=ref['key']
        rejects('reject_cross_series_figure', lambda: bad_prepare(cross_series))
        write_json(temp/'selection.json',selection)
        figure_path = temp/selection['figure_restorations'][0]['relative_path']
        figure_path.write_bytes(figure_path.read_bytes()+b'tampered')
        rejects('reject_tampered_restored_figure', lambda: prepare_reviewed(
            source_root,temp/'manifest.json',temp/'selection.json',temp/'bad',False))
        asset_path=temp/'out'/prepared['assets'][0]['path']
        asset_path.write_bytes(b'tampered')
        rejects('reject_tampered_output_asset', lambda: build_reviewed_dataset(prepared,manifest,selection,temp/'out'))
    passed('legacy_pilot_unchanged_during_validation', all(digest(Path(p).read_bytes()) == h
           for p,h in legacy_hashes.items()))
    return dict(status='passed',scope='Selected reviewed questions and SGK in review_selection.json; historical chunks preserved; local review only',
        checks_passed=len(checks),checks=checks,summary=dataset['summary'],reviewed_questions=len(selection['units']),
        sgk_excerpts=len(selection['theory_units']),original_image_assets=len(originals),image_assets=len(prepared['assets']),
        restored_figures=len(selection['figure_restorations']),text_corrections=len(selection['corrections']),
        image_relocations=len(selection['image_relocations']),
        question_inventory_summary=inventory['books'], existing_word_drafts=word_drafts,
        word_layout_qa=dict(status='not_verified',reason='Requires separate render and visual inspection',final_docx_delivery=False),
        word_figure_restorations_applied=False,
        limitations=['Checks cover selected local data, not complete books or official answer correctness.',
                     'PDF figures supplement JSON/Markdown only; Word layout remains unverified.',
                     'No database, migration, seed, embedding or retrieval.'],
        script_sha256={name:digest((Path(__file__).parent/name).read_bytes()) for name in
                       ('prepare_corpus.py','build_rag_dataset.py','corpus_inventory.py','extract_review_figures.py','validate_reviewed_corpus.py')},
        artifact_sha256={p.name:digest(p.read_bytes()) for p in
                        [manifest_path,selection_path,output/'Corpus_Prepared.json',output/'Dataset_Cleaned.json']})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,default=DEFAULT_SOURCE_ROOT,
                        help='Directory containing VBT/ and sgk/ (default: shared source folder)')
    parser.add_argument('--base',type=Path,default=Path(__file__).resolve().parents[1]/'rag/week3')
    args = parser.parse_args()
    # Leave a failure report on errors rather than retaining a stale success report.
    try:
        result = validate(args.source_root,args.base)
    except Exception as exc:
        write_json(args.base/'output/validation_report.json',dict(status='failed',error=str(exc)))
        raise
    write_json(args.base/'output/validation_report.json',result)
    print(f"Passed {result['checks_passed']} checks; {result['summary']['exported_chunks']} chunks.")


if __name__ == '__main__':
    main()
