from uuid import uuid4
import pytest
from app.services.workbook_catalog import workbook_catalog

@pytest.mark.parametrize('grade,series,code,unit,answer',[
    (3,'CD','A1-B2','A7',['1:máy tính để bàn','2:điện thoại thông minh','3:máy tính bảng','4:laptop']),
    (3,'CTST','B3','1',['1:máy tính để bàn','2:laptop','3:điện thoại thông minh','4:máy tính bảng']),
    (3,'KNTT','B7','4',['1:hợp lý','2:nhanh','3:quy tắc']),
    (5,'CD','F-B9','35',['1:15','2:15']),
])
def test_fill_save_restore_replay_and_account_isolation(api,grade,series,code,unit,answer):
    client,headers=api['client'],api['headers']
    key=f'vbt-{series.lower()}{grade}-{code}-{unit}'
    qid=next(qid for qid,row in workbook_catalog().questions.items() if row['question']['metadata']['unit_key']==key)
    path=f'/api/v1/workbook/lessons/{grade}/{series}/{code}'
    def get(auth=headers):
        response=client.get(path,headers=auth);assert response.status_code==200,response.text
        return next(q for q in response.json() if q['id']==qid)
    q=get();assert q['response_mode']=='fill' and 'answer' not in q
    endpoint=f'/api/v1/workbook/questions/{qid}/events'
    body=dict(event_id=str(uuid4()),revision=q['revision'],expected_version=0,action='submit',selected=answer[:1])
    assert client.post(endpoint,headers=headers,json=body).status_code==422
    body.update(event_id=str(uuid4()),selected=answer)
    response=client.post(endpoint,headers=headers,json=body);assert response.status_code==200,response.text
    saved=response.json()['progress'];assert saved['is_correct'] is True and saved['solution'] is None
    assert get()['progress']==saved
    replay=client.post(endpoint,headers=headers,json=body).json();assert replay['replayed'] and replay['progress']==saved
    reveal=dict(event_id=str(uuid4()),revision=q['revision'],expected_version=1,action='reveal')
    response=client.post(endpoint,headers=headers,json=reveal);assert response.status_code==200,response.text
    assert response.json()['progress']['solution'] and get()['progress']==response.json()['progress']
    other=api['account']();assert get(other)['progress']['attempts']==0
