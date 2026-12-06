"""Fixed six-group protocol comparison; never category performance or ordinal scores."""
from collections import Counter
from . import bridge as b

def analyze(closeout):
 b.require(closeout['planned_requests']==24 and closeout['historical_scores_changed']is False,'Fixed closed panel')
 material=b.material();records=[r for g in closeout['groups'] for r in g['records']]
 index={(r['criterion_id'],r['language'],r['judge']):r for r in records};b.require(len(index)==len(records),'Duplicate group/language/judge')
 rows=[];atoms=[];critiques=[]
 for group in material['groups']:
  for lang in ('en','zh-Hans'):
   for judge in ('google','minimax'):
    rec=index.get((group['id'],lang,judge));observed={rec['host_map'][key]['id']:(key,value) for key,value in rec['review']['examples'].items()} if rec else {}
    c=rec['review']['source_mapping_critique'] if rec else None;critiques.append({'group':group['id'],'language':lang,'judge':judge,'state':c['state'] if c else 'missing_review','rationale':c['rationale'] if c else None})
    for ex in group['examples']:
     if ex['language']!=lang:continue
     found=observed.get(ex['id']);key,value=found if found else (None,None);derived=rec['derived'][key] if rec else None
     expected=b.evaluate_formula(group['formula'],ex['author_hypothesis']);all_match=all(value['atoms'][cid]['state']==state for cid,state in ex['author_hypothesis'].items()) if value else None
     row={'group':group['id'],'language':lang,'judge':judge,'example':ex['id'],'kind':ex['kind'],'state':'reviewed' if value else 'missing_review','author_hypothesis_not_gold':True,'author_composite_hypothesis':expected,'all_atom_hypotheses_match':all_match,'judge_composite':value['composite_state'] if value else None,'derived_composite':derived['from_supplied_atom_labels'] if derived else None,'composite_consistent':derived['judge_composite_agrees'] if derived else None,'formula_support_established':derived['formula_support_established'] if derived else None,'consistent_full_support':derived['consistent_full_support'] if derived else None,'rationale':value['rationale'] if value else None,'request_id':rec['request_id'] if rec else None,'numeric_grade':None}
     rows.append(row)
     for cid,want in ex['author_hypothesis'].items():
      got=value['atoms'][cid]['state'] if value else None
      atoms.append({k:row[k] for k in ('group','language','judge','example','kind')}|{'atom':cid,'state':got if value else 'missing_review','author_hypothesis':want,'hypothesis_matches':got==want if value else None})
 b.require(len(rows)==144 and len(atoms)==648 and len(critiques)==24,'No denominator change')
 def summary(rs):return {'planned_examples':len(rs),'reviewed':sum(r['state']=='reviewed' for r in rs),'missing':sum(r['state']=='missing_review' for r in rs),'all_atom_hypotheses_match':sum(r['all_atom_hypotheses_match']is True for r in rs),'mismatches':sum(r['all_atom_hypotheses_match']is False for r in rs),'composite_inconsistency':sum(r['composite_consistent']is False for r in rs),'formula_support_established':sum(r['formula_support_established']is True for r in rs),'consistent_full_support':sum(r['consistent_full_support']is True for r in rs)}
 pairs=[]
 for g in rows:
  if g['judge']!='google':continue
  m=next(r for r in rows if r['judge']=='minimax' and r['example']==g['example'])
  aa=[a for a in atoms if a['example']==g['example']];ga={a['atom']:a['state'] for a in aa if a['judge']=='google'};ma={a['atom']:a['state'] for a in aa if a['judge']=='minimax'}
  complete=g['state']==m['state']=='reviewed'
  pairs.append({'group':g['group'],'language':g['language'],'example':g['example'],'both_reviews':complete,'atom_disagreements':[k for k in ga if ga[k]!=ma[k]] if complete else None,'composite_disagrees':g['judge_composite']!=m['judge_composite'] if complete else None})
 group_rows=[]
 for group in material['groups']:
  selected=[r for r in rows if r['group']==group['id']];cr=[c for c in critiques if c['group']==group['id']]
  ready=all(r['state']=='reviewed' and r['all_atom_hypotheses_match'] and r['composite_consistent'] for r in selected) and all(c['state']=='acceptable_as_development' for c in cr)
  group_rows.append({'group':group['id'],**summary(selected),'new_numeric_criteria':0,'category_score':None,'next_prospective_use':'supported_on_authored_controls_only' if ready else 'needs_semantic_review','no_automatic_adoption':True})
 return {'version':'clause-evidence-v1-analysis','closed_result_sha256':b.sha(closeout),'summary':summary(rows),'atom_summary':{'planned':648,**dict(Counter(a['state'] for a in atoms))},'by_group':group_rows,'by_language':{lang:summary([r for r in rows if r['language']==lang]) for lang in ('en','zh-Hans')},'by_judge':{j:summary([r for r in rows if r['judge']==j]) for j in ('google','minimax')},'rows':rows,'atoms':atoms,'critiques':critiques,'judge_pairs':pairs,'planned_pairs':72,'category_scores':None,'overall_score':None,'clinical_validation':False,'historical_scores_changed':False,'candidate_performance_measured':False,'operational_adoption':False,'no_automatic_successor':True,'comparability_scope':'Equal authored condition/language/judge coverage only; no cross-category clinical ability scale or numeric pooling.'}
