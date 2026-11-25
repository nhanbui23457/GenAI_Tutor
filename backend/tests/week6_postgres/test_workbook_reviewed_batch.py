"""Reviewed VBT answers persisted and replayed through app.main against native PG."""
import json,re
from pathlib import Path
from uuid import uuid4
import pytest
from app.services.workbook_catalog import workbook_catalog

KEYS=json.loads((Path(__file__).parents[1]/'week6/workbook_reviewed_batch.json').read_text())

@pytest.mark.parametrize('unit,expected',KEYS)
def test_reviewed_batch_persist_replay_reveal_and_ownership(api,unit,expected):
    match=re.fullmatch(r'vbt-(cd|ctst|kntt)([345])-(.*)-([A-Z]*\d+)',unit)
    series,grade,code,_=match.groups();scope=f'{grade}/{series.upper()}/{code}'
    c=workbook_catalog();qid=next(qid for qid,r in c.questions.items() if r['question']['metadata']['unit_key']==unit)
    client,headers=api['client'],api['headers'];lesson=f'/api/v1/workbook/lessons/{scope}'
    def current(auth=headers):
        response=client.get(lesson,headers=auth);assert response.status_code==200,response.text
        return next(q for q in response.json() if q['id']==qid)
    q=current();path=f'/api/v1/workbook/questions/{qid}/events'
    assert q['progress']['solution'] is None and 'answer' not in q
    body=dict(event_id=str(uuid4()),revision=q['revision'],expected_version=0,action='submit',selected=expected.split())
    response=client.post(path,json=body,headers=headers);assert response.status_code==200,response.text
    saved=response.json()['progress']
    assert saved['is_correct'] is True and saved['solution'] is None
    assert current()['progress']==saved
    replay=client.post(path,json=body,headers=headers).json()
    assert replay['replayed'] and replay['progress']==saved
    reveal=dict(event_id=str(uuid4()),revision=q['revision'],expected_version=1,action='reveal')
    result=client.post(path,json=reveal,headers=headers);assert result.status_code==200,result.text
    assert result.json()['progress']['solution'] and current()['progress']==result.json()['progress']
    other=api['account']();assert current(other)['progress']['attempts']==0
    reveal.update(event_id=str(uuid4()),expected_version=0)
    assert client.post(path,json=reveal,headers=other).status_code==409
