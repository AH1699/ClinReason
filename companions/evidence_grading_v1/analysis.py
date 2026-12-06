"""Descriptive independent-review report; host hypotheses are not gold labels."""
from collections import Counter
from . import checks

def analyze(closeout):
 m=checks.build()['material'];records=[r for g in closeout['groups'] for r in g['records']]
 require=checks.require;require(len({r['request_id'] for r in records})==len(records),'Duplicate review')
 rows=[];critiques=[];decisions=[];comparisons=[]
 for r in records:
  for key,v in r['review']['examples'].items():
   h=r['host_map'][key];rows.append({'criterion':r['criterion_id'],'language':r['language'],'judge':r['judge'],'model':r['model'],'request_id':r['request_id'],'tag':h['tag'],'level':v['level'],'rationale':v['rationale'],'author_hypothesis_not_gold':h['author_hypothesis'],'origin':h['origin']})
  for topic,v in r['review']['critique'].items():critiques.append({'criterion':r['criterion_id'],'language':r['language'],'judge':r['judge'],'topic':topic,**v})
  by_tag={r['host_map'][key]['tag']:v['level'] for key,v in r['review']['examples'].items()}
  pairs=[('zero','one','ascending'),('one','two_a','ascending'),('two_a','three','ascending'),('three','four','ascending'),('two_a','two_b','equal'),('four','short_four','equal'),('four','correction','equal')]
  for a,b,rule in pairs:
   x,y=by_tag[a],by_tag[b];comparisons.append({'criterion':r['criterion_id'],'language':r['language'],'judge':r['judge'],'tags':[a,b],'levels':[x,y],'rule_hypothesis':rule,'supports_hypothesis':None if x is None or y is None else x<y if rule=='ascending' else x==y})
 for d in m['drafts']:
  rr=[r for r in records if r['criterion_id']==d['id']];cc=[c for c in critiques if c['criterion']==d['id']];pp=[p for p in comparisons if p['criterion']==d['id']]
  eligible=len(rr)==4 and all(r['review']['verdict']=='usable_as_draft' for r in rr) and all(c['status']=='acceptable' for c in cc) and all(p['supports_hypothesis'] is True for p in pp)
  decisions.append({'criterion':d['id'],'planned_reviews':4,'accepted_reviews':len(rr),'verdicts':dict(Counter(r['review']['verdict'] for r in rr)),'prospective_next_panel_mode':'five_level_development' if eligible else 'observation_only','reason':'Fixed conservative development gate; not adoption. Missing/negative/unresolved boundary evidence stays observation-only.','operational_adoption':False})
 def count(rr):return {'reviewed':len(rr),'numeric':sum(r['level'] is not None for r in rr),'reviewed_null':sum(r['level'] is None for r in rr),'levels':dict(Counter(str(r['level']) for r in rr if r['level'] is not None))}
 return {'version':'evidence-grading-review-analysis-v1','planned_requests':8,'accepted_reviews':len(records),'planned_example_judgments':80,'missing_example_judgments':80-len(rows),'summary':count(rows),'by_judge':{j:count([r for r in rows if r['judge']==j]) for j in ('google','minimax')},'by_language':{l:count([r for r in rows if r['language']==l]) for l in ('en','zh-Hans')},'rows':rows,'critiques':critiques,'comparisons':comparisons,'prospective_decisions':decisions,'missing_as_zero':False,'historical_regrading':False,'clinical_validation':False,'authored_controls_are_model_performance':False,'category_scores':None,'overall_score':None}
