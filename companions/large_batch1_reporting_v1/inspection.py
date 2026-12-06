"""Print complete saved review text; bind operator-authored findings to sources."""
from pathlib import Path
import argparse, base64, hashlib, json, time
ROOT=Path(__file__).resolve().parents[2]
def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def work(index):
    assert 1 <= index <= 15
    return ROOT/'work/large-batch1-v1'/f'unit-{index:02d}'


def show(index, start, end):
    w=work(index); m=read(w/'run/MANIFEST.json'); table=read(w/'INSPECTION_TABLE.json'); c=read(w/'CLOSEOUT.json')
    families={f['id']:f for f in read(ROOT/'work/broader-bank-v1/BANK.json')['families']}
    shown=set()
    for pos in range(start,min(end,28)):
        slot=m['plan']['candidate_slots'][pos]; family=families[slot['family']]; language=slot['language']
        print('\nCANDIDATE',pos,slot['id'])
        if (slot['family'],language) not in shown:
            shown.add((slot['family'],language))
            print('EXACT PROMPT:',family['prompts'][language])
            print('EXACT RUBRIC:',json.dumps(family.get('rubrics',{}).get(language,family['rubric']),ensure_ascii=False))
        answer=c['accepted_answers'].get(slot['id']); print('ANSWER:',answer['text'] if answer else '[missing]')
        capture_path=w/'run'/f'capture-{pos:02d}.json'
        if capture_path.exists():
            cap=read(capture_path)['capture']; raw=json.loads(base64.b64decode(cap['raw_base64']))
            print('CANDIDATE ENVELOPE:',json.dumps({k:raw.get(k) for k in ('model','status','service_tier','openrouter_metadata','usage') if k in raw},ensure_ascii=False))
            print('CAPTURE STATE:',cap['http_status'],cap['complete'],cap['evaluation']['validation_error'])
        for row in table['rows']:
            if row['slot']['answer_slots']==[slot['id']]:
                print('RAW REVIEW',row['position'],row['slot']['judge'],row.get('outcome','not_dispatched'),'ERROR',row['validation_error'])
                print(row['raw_final'])


def bind(index, findings_path):
    w=work(index); m=read(w/'run/MANIFEST.json'); c=read(w/'CLOSEOUT.json'); authored=read(Path(findings_path)); table=read(w/'INSPECTION_TABLE.json')
    assert len(authored['findings'])==28 and all(type(s) is str and len(s)>30 for s in authored['findings'])
    assert authored['operator_confirmed_full_inspection'] is True
    rows=[]
    for pos,slot in enumerate(m['plan']['candidate_slots']):
        reviews=[row for row in table['rows'] if row['slot']['answer_slots']==[slot['id']]]
        assert len(reviews)==2
        answer=c['accepted_answers'].get(slot['id']); cp=w/'run'/f'capture-{pos:02d}.json'
        rows.append({'candidate_position':pos,'candidate_slot':slot['id'],'answer_sha256':answer['answer_sha256'] if answer else None,
                     'candidate_capture_sha256':sha(cp) if cp.exists() else None,
                     'review_positions':[r['position'] for r in reviews],
                     'review_request_sha256':[r.get('request_sha256') for r in reviews],
                     'review_capture_sha256':[r.get('capture_sha256') for r in reviews],
                     'finding':authored['findings'][pos]})
    result={'closeout_sha256':sha(w/'CLOSEOUT.json'),'verification_sha256':sha(w/'VERIFICATION.json'),'report_sha256':sha(w/'REPORT.json'),
            'inspected_at':time.time(),'all_actual_answers_reviews_rationales_invalids_inspected':True,
            'all_exact_bilingual_rubrics_inspected':True,'all_candidate_raw_envelopes_routing_usage_inspected':True,
            'planned_answers':28,'actual_answers':c['accepted_new_candidates'],'planned_reviews':56,
            'individual_findings':rows,'residual_issues':authored['residual_issues'],
            'continuation_permitted':authored['continuation_permitted'],'semantic_accuracy_certification':False,
            'historical_scores_changed':False,'new_grader_loop_authorized':False,'operator_findings_sha256':sha(Path(findings_path))}
    with (w/'INSPECTION.json').open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    print('Bound 28 operator findings; continuation:',result['continuation_permitted'])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('show','bind'));p.add_argument('unit',type=int)
    p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=28);p.add_argument('--findings');a=p.parse_args()
    show(a.unit,a.start,a.end) if a.command=='show' else bind(a.unit,a.findings)
