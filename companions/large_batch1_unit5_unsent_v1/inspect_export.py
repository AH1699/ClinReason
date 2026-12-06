"""Saved-data-only complete inspection export after one-use verification.

Does not award a semantic pass or write INSPECTION.json. No imports of native
runtime, ledger queries, provider calls or grade changes.
"""
import argparse,base64,hashlib,json
from pathlib import Path
from . import plan
R=plan.ROOT
UNITS=[plan.VERSION]
read=lambda p:json.loads(p.read_text())
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 w=plan.WORK
 v=read(w/'VERIFICATION.json');c=read(w/'CLOSEOUT.json');report=read(w/'REPORT.json');m=read(w/'run/MANIFEST.json')
 assert v['closed_replay_equal'] and v['report_equal'] and v['result_sha256']==digest(w/'CLOSEOUT.json') and v['report_sha256']==digest(w/'REPORT.json')
 rows=[]
 for t in m['templates']:
  if t['kind']!='judge':continue
  pos=t['position'];rp=w/'run'/f'request-{pos:02d}.json';cp=w/'run'/f'capture-{pos:02d}.json'
  slot=next(s for s in m['plan']['review_slots'] if s['id']==t['slot_id'])
  row={'position':pos,'slot':slot,'answers':[c['accepted_answers'].get(x) for x in slot['answer_slots']],'report_row':next((x for x in report['rows'] if x['slot_id']==slot['id']),None),'raw_final':None,'review':None,'validation_error':None}
  if rp.exists():
   req=read(rp);compiled=req['compiled_review'];row['rubric_packet']=compiled['compact_packet']['parent']['payload'];row['request_sha256']=digest(rp)
  if cp.exists():
   saved=read(cp);cap=saved['capture'];row['capture_sha256']=digest(cp);row['outcome']=saved['decision_state'];e=cap['evaluation'];row['validation_error']=e['validation_error'];row['review']=e['review_receipt']
   try:
    env=json.loads(base64.b64decode(cap['raw_base64']))
    if req['provider']=='google':
     row['raw_final']=''.join(x['text'] for step in env.get('steps',[]) if step.get('type')=='model_output' for x in step.get('content',[]) if x.get('type')=='text')
    else:row['raw_final']=env['choices'][0]['message']['content']
   except (ValueError,KeyError,TypeError):row['raw_final']='[No complete readable final; preserved raw capture]'
  rows.append(row)
 assert len(rows)==m['plan']['maximum_new_review_calls']
 output={'closeout_sha256':digest(w/'CLOSEOUT.json'),'report_sha256':digest(w/'REPORT.json'),'verification_sha256':digest(w/'VERIFICATION.json'),'planned_rows':len(rows),'rows':rows,'semantic_inspection_pending':True}
 with (w/'INSPECTION_TABLE.json').open('x') as f:json.dump(output,f,ensure_ascii=False,indent=2)
 lines=[]
 for row in rows:
  lines.append('\nPOSITION '+str(row['position'])+' '+row['slot']['id'])
  lines.append('ANSWER: '+str(row['answers'][0]['text'] if row['answers'][0] else '[missing candidate]'))
  lines.append('OUTCOME: '+str(row.get('outcome','not_dispatched'))+' ERROR: '+str(row['validation_error']))
  lines.append('RAW REVIEW: '+str(row['raw_final']))
 with (w/'INSPECTION_TEXT.txt').open('x') as f:f.write('\n'.join(lines)+'\n')
 print(json.dumps({'rows':len(rows),'semantic_pass_created':False,'output':str(w/'INSPECTION_TEXT.txt')}))
if __name__=='__main__':main()
