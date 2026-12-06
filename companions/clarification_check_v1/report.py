from . import plan

def build(c):
 controls={x['id']:x for x in plan.material()['controls']};p=plan.build();rows=[]
 for s in p['review_slots']:
  candidate=next(a for a in p['candidate_slots'] if a['id']==s['answer_slots'][0]);control=controls[candidate['control_id']]
  record=next((r for r in c['records'] if r['slot']['id']==s['id']),None)
  a=record['assessment'] if record else None;level=a['level'] if a else None
  rows.append({'control':control['id'],'family':s['family'],'language':s['language'],'judge':s['judge'],'level':level,'state':'missing' if a is None else 'reviewed_null' if level is None else 'numeric','author_expected_levels':control['allowed_levels'],'outside_author_anchor':a is not None and level not in control['allowed_levels'],'rationale':a['review']['rationale'] if a else None,'request_id':record['request_id'] if record else None,'functions':a['functions'] if a else None,'critical':a['critical'] if a else None})
 return {'version':'clarification-check-v1-report','planned':40,'accepted':len(c['records']),'missing':sum(r['state']=='missing' for r in rows),'reviewed_null':sum(r['state']=='reviewed_null' for r in rows),'outside_author_anchor':sum(r['outside_author_anchor'] for r in rows),'rows':rows,'model_performance_scores':None,'historical_grades_changed':False,'gate_decision':'requires_saved_evidence_inspection_under_frozen_exit_criteria','exact_agreement_required':False}
def render(r,c):
 lines=['# Frozen bilingual clarification check','','Authored boundary controls, not model-performance scores. Out-of-anchor results trigger inspection, not an automatic disagreement failure.','',f"Accepted {r['accepted']}/40; missing {r['missing']}; reviewed null {r['reviewed_null']}; outside authored anchors {r['outside_author_anchor']}.",'','| Control | Language | Judge | Grade | State | Outside anchor |','|---|---|---|---:|---|---|']
 for row in r['rows']:lines.append(f"| {row['control']} | {row['language']} | {row['judge']} | {row['level']} | {row['state']} | {row['outside_author_anchor']} |")
 lines+=['',f"Cost estimate ${c['new_known_conservative_estimate_micro']/1e6:.6f}; retained ${c['fresh_retained_micro']/1e6:.2f}; available ${c['fresh_available_micro']/1e6:.2f}. Actual charges unknown. Original grades and holds preserved.",'']
 return '\n'.join(lines)
