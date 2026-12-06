from copy import deepcopy
import json
from companions.comparable_panel_v1.plan import ROOT, judges, wire, require, sha, digest
VERSION='shared-overcredit-check-v1'
WORK=ROOT/'work/shared-overcredit-check-v1'
MATERIAL=ROOT/'work/targeted-coverage-v1/CHECK_PANEL.json'
def material(): return json.loads(MATERIAL.read_bytes())
def build():
 candidates=[];reviews=[];answers={}
 for item in material()['answers']:
  ident=VERSION+'/'+item['id'];cp=item['packets']['google'];h=cp['parent']['host']
  s={'id':ident,'family':item['family'],'group':item['family'],'language':item['language'],'stage':'single','dependency':None,'provider':'saved','candidate_model':'authored-control','route':'inherited','selection_id':item['id']}
  candidates.append(s)
  answers[ident]={'slot_id':ident,'family':item['family'],'language':item['language'],'stage':'single','candidate_model':'authored-control','state':'accepted','text':item['text'],'answer_sha256':digest(item['text'].encode()),'candidate_request_id':'authored:'+sha(item['text']),'candidate_payload_sha256':sha(item['text'])}
  for judge in ('google','minimax'):reviews.append({'id':ident+'/'+judge,'family':item['family'],'group':item['family'],'language':item['language'],'stage':'single','judge':judge,'answer_slots':[ident],'criterion_ids':[item['family']],'selection_id':item['id']})
 p={'version':VERSION,'candidate_slots':candidates,'review_slots':reviews,'inherited_answers':answers,'material_sha256':sha(material()),'maximum_new_calls':24,'maximum_new_candidate_calls':0,'maximum_new_review_calls':24,'proposed_hold_micro':5000000,'window_seconds':14400,'coverage':{'planned_criterion_judgments':24,'new_judgments':24},'historical_grades_changed':False,'no_exact_agreement_gate':True,'no_successor':True}
 require(len(reviews)==24 and len(answers)==12,'Fixed scope');p['plan_sha256']=sha(p);return p
def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'] and accepted==plan['inherited_answers'],'Exact authored controls')
 if any(r['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees','complete_overload_charge_unknown') for r in outcomes):return 'stop_unit'
 return 'eligible_pending_native_guards'
