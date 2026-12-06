from . import plan
import json
def build(closeout):
 by={r['slot']['id']:r for r in closeout['records']};rows=[]
 for s in plan.build()['review_slots']:
  r=by.get(s['id']);level=r['assessment']['level'] if r else None
  rows.append({'slot':s,'level':level,'review_state':'numeric' if r and level is not None else 'reviewed_null' if r else 'missing','assessment':r['assessment'] if r else None})
 return {'rows':rows,'planned_reviews':24,'numeric':sum(r['review_state']=='numeric' for r in rows),'reviewed_null':sum(r['review_state']=='reviewed_null' for r in rows),'missing':sum(r['review_state']=='missing' for r in rows),'semantic_gate_passed':False,'reason':'Await verified source-bound audit against sealed references; authored controls not model performance.'}
def render(report,closeout):return '# Shared overcredit check — saved results\n\n'+json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2)+'\n'
