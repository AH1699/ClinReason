"""Predeclared prospective gates; no operational adoption or invented missing grades."""
from collections import Counter
from . import bridge as b
CASE_TOPICS=('source_applicability','source_to_reference','clinical_or_policy_scope','language_en','language_zh','bilingual_equivalence','criterion_inventory')
ORDINAL_TOPICS=CASE_TOPICS+('lower_boundaries','boundary_2_3','boundary_3_4','polarity')
def analyze(closeout):
 b.require(closeout['planned_requests']==24 and closeout['historical_scores_changed'] is False,'Fixed review denominator')
 records=[r for g in closeout['groups'] for r in g['records']];b.require(len({(r['criterion_id'],r['judge']) for r in records})==len(records),'Duplicate review')
 rows=[];challenges=[];decisions=[]
 for case in b.material()['cases']:
  relevant=[r for r in records if r['criterion_id']==case['id']]
  for judge in ('google','minimax'):
   r=next((r for r in relevant if r['judge']==judge),None)
   for topic in b.review.TOPICS:
    v=r['review']['critiques'][topic] if r else None;rows.append({'case':case['id'],'group':case['group'],'judge':judge,'topic':topic,'state':v['status'] if v else 'missing_review','rationale':v['rationale'] if v else None})
   for boundary in ('2_3','3_4'):
    v=r['review']['boundary_challenges'][boundary] if r else None;challenges.append({'case':case['id'],'judge':judge,'boundary':boundary,'state':v['state'] if v else 'missing_review','challenge':v})
  eligible=len(relevant)==2 and all(r['review']['case_verdict']=='usable_as_draft' and all(r['review']['critiques'][k]['status']=='acceptable' for k in CASE_TOPICS) for r in relevant)
  ordinal=eligible and all(r['review']['ordinal_verdict']=='usable_as_draft' and all(r['review']['critiques'][k]['status']=='acceptable' for k in ORDINAL_TOPICS) and all(x['state']=='assessable' and len(x['possible_levels'])==1 for x in r['review']['boundary_challenges'].values()) for r in relevant)
  decisions.append({'case':case['id'],'group':case['group'],'accepted_reviews':len(relevant),'planned_reviews':2,'case_eligible_for_separate_exploration':eligible,'initial_criterion_mode':'five_level_development' if ordinal else 'observation_only','ordinal_operational_adoption':False,'category_score':None,'gate_reason':'Requires both complete source/prompt reviews. Numeric development additionally needs all declared ordinal critiques acceptable and assessable single-level boundary challenges; neither grants operational adoption.','hypothesized_difficulty_not_measured':True})
 b.require(len(rows)==288 and len(challenges)==48,'Full planned denominators')
 return {'version':'common-category-review-v1-analysis','source_closeout_sha256':b.sha(closeout),'planned_reviews':24,'planned_critique_observations':288,'critiques':rows,'critique_summary':dict(Counter(x['state'] for x in rows)),'planned_boundary_challenges':48,'boundary_challenges':challenges,'boundary_summary':dict(Counter(x['state'] for x in challenges)),'prospective_decisions':decisions,'case_gate_topics':list(CASE_TOPICS),'ordinal_gate_topics':list(ORDINAL_TOPICS),'operational_adoption':False,'historical_scores_changed':False,'clinical_validation':False,'category_scores':None,'overall_score':None,'next_panel_planned_criterion_judgments':96,'no_automatic_successor':True}
