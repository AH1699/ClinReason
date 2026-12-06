"""Bind human-authored inspection of all33 recovery rows and inherited context."""
import json,time
from . import plan
W=plan.WORK
read=plan.read
sha=plan.preparation.digest

def main():
 a=read(W/'OPERATOR_FINDINGS.json');t=read(W/'INSPECTION_TABLE.json');c=read(W/'CLOSEOUT.json');prior=read(plan.ORIGIN/'INSPECTION.json')
 assert a['operator_confirmed_full_inspection'] and len(a['findings'])==len(t['rows'])==33
 assert all(isinstance(x,str) and len(x)>30 for x in a['findings'])
 assert c['accepted_answers']==read(plan.ORIGIN/'CLOSEOUT.json')['accepted_answers']
 assert prior['all_actual_answers_reviews_rationales_invalids_inspected'] and prior['all_candidate_raw_envelopes_routing_usage_inspected']
 rows=[]
 for row,finding in zip(t['rows'],a['findings']):
  pos=row['position'];rp=W/'run'/f'request-{pos:02d}.json';cp=W/'run'/f'capture-{pos:02d}.json'
  assert row.get('request_sha256')==(sha(rp) if rp.exists() else None)
  assert row.get('capture_sha256')==(sha(cp) if cp.exists() else None)
  rows.append({'position':pos,'origin_position':plan.POSITIONS[pos],'slot_id':row['slot']['id'],'request_sha256':row.get('request_sha256'),'capture_sha256':row.get('capture_sha256'),'finding':finding})
 result={'closeout_sha256':sha(W/'CLOSEOUT.json'),'verification_sha256':sha(W/'VERIFICATION.json'),'report_sha256':sha(W/'REPORT.json'),'inspected_at':time.time(),'all_actual_answers_reviews_rationales_invalids_inspected':True,'all_exact_bilingual_rubrics_inspected':True,'all_candidate_raw_envelopes_routing_usage_inspected':True,'inherited_answer_inspection_sha256':sha(plan.ORIGIN/'INSPECTION.json'),'new_candidate_calls':0,'planned_new_reviews':33,'individual_findings':rows,'residual_issues':a['residual_issues'],'continuation_permitted':a['continuation_permitted'],'semantic_accuracy_certification':False,'historical_scores_changed':False,'new_grader_loop_authorized':False,'operator_findings_sha256':sha(W/'OPERATOR_FINDINGS.json')}
 with (W/'INSPECTION.json').open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2)
 print('Bound33 recovery findings',flush=True)
if __name__=='__main__':main()
