"""Answer expectations transcribed separately from the source PDF review."""
import json
from pathlib import Path
import pytest
from test_workbook import event
from app.services.workbook_catalog import workbook_catalog
from app.services.workbook_service import initial,transition,eligible,view

KEYS=json.loads(Path(__file__).with_name('workbook_reviewed_batch.json').read_text())

@pytest.mark.parametrize('unit,expected',KEYS)
def test_reviewed_batch_grading_and_private_reveal(unit,expected):
    c=workbook_catalog()
    qid,r=next((qid,r) for qid,r in c.questions.items() if r['question']['metadata']['unit_key']==unit)
    answer=expected.split();rule=r['rule']
    groups=list(dict.fromkeys(o['group'] for o in rule['options'] if 'group' in o))
    wrong=([next(o['id'] for o in rule['options'] if o.get('group')==g and o['id'] not in answer) for g in groups]
           if groups else list(reversed(answer)) if rule['mode']=='ordering'
           else [next(o['id'] for o in rule['options'] if o['id'] not in answer)])
    # Mỗi câu chỉ nộp một lần: chấm sai và đúng trên hai bài làm riêng.
    state=transition(r,initial(),event(r,initial(),selected=wrong))
    assert state['is_correct'] is False and not eligible(r,state)
    assert view(qid,state)['solution'] is None
    state=transition(r,initial(),event(r,initial(),selected=answer))
    assert state['is_correct'] is True and state['attempts']==1
    assert not eligible(r,state) and view(qid,state)['solution'] is None
    assert transition(r,state,event(r,state,action='reveal'),lesson_submitted=True)['revealed'] is True

@pytest.mark.parametrize('unit',[
    'vbt-kntt3-B3-7','vbt-kntt3-B7-8','vbt-cd4-F-B6-28','vbt-cd3-E1-B1-E5',
])
def test_conflicting_pdf_solutions_are_withheld_without_publishing_answers(unit):
    c=workbook_catalog()
    qid,r=next((qid,r) for qid,r in c.questions.items() if r['question']['metadata']['unit_key']==unit)
    assert r['rule'] is None and r['solution'] is None
    public=c.public(qid)
    assert public['source_note'] and public['response_mode']=='written' and not public['has_solution']
    state=transition(r,initial(),event(r,initial(),text='Em đã đọc và làm bài.'))
    assert state['is_correct'] is None and not eligible(r,state)
