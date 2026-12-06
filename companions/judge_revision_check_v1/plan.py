from pathlib import Path
import json
from companions.comparable_panel_v1.plan import ROOT,judges,wire,require,sha,digest
VERSION='judge-revision-check-v1';WORK=ROOT/'work/judge-revision-check-v1'
def material():return json.loads((WORK/'SAVED_CHECK.json').read_bytes())
def build():
 candidates=[];reviews=[];answers={}
 for item in material()['items']:
  a=item['answer'];ident=VERSION+'/'+item['id'];s={'id':ident,'family':item['family'],'group':item['category'],'language':item['language'],'stage':'single','dependency':None,'provider':'saved','candidate_model':a['candidate_model'],'route':'inherited','selection_id':item['id']};candidates.append(s);answers[ident]={**a,'slot_id':ident}
  for j in ['google','minimax']:reviews.append({'id':ident+'/'+j,'family':item['family'],'group':item['category'],'language':item['language'],'stage':'single','judge':j,'answer_slots':[ident],'criterion_ids':[item['parent_host']['anchor']['criterion_id']],'selection_id':item['id']})
 p={'version':VERSION,'candidate_slots':candidates,'review_slots':reviews,'inherited_answers':answers,'maximum_new_calls':48,'maximum_new_candidate_calls':0,'maximum_new_review_calls':48,'proposed_hold_micro':10000000,'window_seconds':14400,'coverage':{'planned_criterion_judgments':48,'new_judgments':48},'material_sha256':sha(material())};require(len(answers)==24 and len(reviews)==48,'Bounded check');p['plan_sha256']=sha(p);return p
def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and accepted==plan['inherited_answers'],'Exact saved inputs');return 'stop_unit' if any(x['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees') for x in outcomes) else 'eligible_pending_native_guards'
