from uuid import uuid4
import pytest
from app.core.errors import APIError
from app.services.workbook_catalog import workbook_catalog
from app.services.workbook_service import WorkbookEvent, initial, transition, view
from app.services.workbook_rules import valid_rule

def event(row,state,selected):
    return WorkbookEvent(event_id=uuid4(),revision=row['revision'],expected_version=state['version'],action='submit',selected=selected)

def test_fill_accepts_unicode_case_spacing_and_alternatives_without_exposing_answers():
    catalog=workbook_catalog()
    qid,row=next((q,r) for q,r in catalog.questions.items() if r['question']['metadata']['unit_key']=='vbt-cd3-A1-B2-A7')
    assert catalog.public(qid)['response_mode']=='fill'
    assert not {'answer','accepted','rule','solution'} & catalog.public(qid).keys()
    for invalid in ([],['1:Máy tính để bàn'],['1:x','1:y','2:x','3:x','4:x'],['1:x','2:x','3:x','unknown:x']):
        with pytest.raises(APIError) as denied: transition(row,initial(),event(row,initial(),invalid))
        assert denied.value.status==422
    wrong=['1:sai','2:Điện thoại thông minh','3:Máy tính bảng','4:laptop']
    state=transition(row,initial(),event(row,initial(),wrong))
    assert state['is_correct'] is False and view(qid,state)['solution'] is None
    correct=['1:  MÁY TÍNH  ĐỂ BÀN  ','2:điện thoại thông minh','3:máy tính bảng','4:LAPTOP']
    state=transition(row,initial(),event(row,initial(),correct))
    assert state['is_correct'] is True and state['attempts']==1 and view(qid,state)['solution'] is None

def test_multiple_valid_orders_and_invalid_rules():
    row=next(r for r in workbook_catalog().questions.values() if r['question']['metadata']['unit_key']=='vbt-cd5-F-B5-17')
    state=transition(row,initial(),event(row,initial(),list('21435')))
    assert state['is_correct'] is True
    assert not valid_rule(dict(mode='fill',options=[{'id':'1','text':'Ô 1'}],answer=['2:sai']))
    assert not valid_rule(dict(mode='fill',options=[{'id':'1','text':'Ô 1'}],answer=['1:x','1:y']))
