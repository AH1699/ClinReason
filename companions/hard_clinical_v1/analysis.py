"""Fixed denominators and conservative prospective gates; no clinical adoption."""
from . import bridge as b

def analyze(closeout):
    b.require(closeout['planned_requests']==4 and not closeout['historical_scores_changed'],'Fixed closed review')
    material=b.material();records=[r for g in closeout['groups'] for r in g['records']]
    b.require(len({(r['criterion_id'],r['judge']) for r in records})==len(records),'Duplicate review')
    examples=[];critiques=[];comparisons=[];decisions=[]
    core=('source_fidelity','clinical_coherence','clinical_priorities','language_en','language_zh','bilingual_equivalence','update_validity')
    for case in material['cases']:
        has=case['stages']['initial']['ordinal_proposal'] is not None
        relevant=[r for r in records if r['criterion_id']==case['id']]
        for judge in ('google','minimax'):
            record=next((r for r in relevant if r['judge']==judge),None)
            for topic in b.TOPICS:
                value=record['review']['critique'][topic] if record else None
                critiques.append({'case':case['id'],'judge':judge,'topic':topic,'status':value['status'] if value else 'missing_review','rationale':value['rationale'] if value else None})
            if not has:continue
            observed={record['host_map'][k]['id']:v for k,v in record['review']['examples'].items()} if record else {}
            for ex in material['examples']:
                row=observed.get(ex['id']);level=row['level'] if row else None
                examples.append({'case':case['id'],'judge':judge,'example':ex['id'],'language':ex['language'],'level':level,
                    'state':'missing_review' if row is None else 'reviewed_null' if level is None else 'numeric','author_hypothesis':ex['author_hypothesis'],'not_gold':True})
            for pair in material['comparisons']:
                left=observed.get(pair['lower']);right=observed.get(pair['higher']);complete=left is not None and right is not None and left['level'] is not None and right['level'] is not None
                ok=(left['level']<right['level'] if pair['relation']=='<' else left['level']==right['level']) if complete else False
                comparisons.append({'case':case['id'],'judge':judge,**pair,'state':'supported' if ok else 'not_supported' if complete else 'missing_or_null'})
        eligible=len(relevant)==2 and all(r['review']['case_verdict']=='usable_as_draft' and all(r['review']['critique'][k]['status']=='acceptable' for k in core) for r in relevant)
        stance=all(x['state']!='missing_review' and x['level']==x['author_hypothesis'] for x in examples if x['case']==case['id'] and x['example'].split('/')[0] in ('zero','contradictory'))
        ordinal=has and eligible and stance and all(r['review']['ordinal_verdict']=='usable_as_draft' and r['review']['critique']['ordinal_validity']['status']=='acceptable' for r in relevant) and all(x['state']=='supported' for x in comparisons if x['case']==case['id'])
        decisions.append({'case':case['id'],'accepted_reviews':len(relevant),'planned_reviews':2,'case_eligible_for_separate_exploration':eligible,
                          'initial_criterion_mode':'five_level_development' if ordinal else 'observation_only','operational_adoption':False,'difficulty_measured':False})
    b.require(len(examples)==40 and len(critiques)==36 and len(comparisons)==28,'Fixed denominators')
    return {'version':'hard-clinical-review-analysis-v1','closed_result_sha256':b.sha(closeout),'examples':examples,'critiques':critiques,'comparisons':comparisons,
            'summary':{s:sum(x['state']==s for x in examples) for s in ('numeric','reviewed_null','missing_review')},
            'planned_example_judgments':40,'planned_critiques':36,'prospective_decisions':decisions,
            'clinical_validation':False,'historical_scores_changed':False,'overall_score':None,'category_scores':None,'no_automatic_successor':True}
