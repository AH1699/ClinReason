"""Software-only exercise of the existing Alpha aggregation contract.

No case assessment, new severity, adopted category policy or provider call.
An observation annotation cannot silently become a numeric dimension score.
"""
from copy import deepcopy
from benchmark.scoring import aggregate_judgments
from . import category_compatibility as compatibility, category_workflow as workflow

ORIGIN='synthetic_numeric_software_fixture'

def fixture_pair(row, source, *, disagree=False, error=False):
    workflow.require(row['structurally_compatible'], 'Unresolved case metadata')
    case=row['review_packet_template']['case'];judgments=[]
    for index in range(2):
        judgments.append({'fixture_reviewer_id':f'software-reviewer-{index+1}',
            'origin':ORIGIN, 'confidence':0.8,'requires_human_review':False,
            'dimension_scores':{d['id']:{'applicable':d['id'] in case['applicable_dimensions'],
                'score':(1 if disagree and index==1 else 3) if d['id'] in case['applicable_dimensions'] else None}
                for d in source['rubric']['dimensions']},
            'critical_errors':[{'error_id':case['critical_errors'][0]['id'],
                                'severity':case['critical_errors'][0]['severity']}] if error else []})
    return judgments

def aggregate_fixture(case_id, judgments):
    source=compatibility.load();rows=compatibility.build(source)['rows']
    selected=[r for r in rows if r['binding']['prepared_case_id']==case_id]
    workflow.require(len(selected)==1 and selected[0]['structurally_compatible'], 'Known compatible case required; unresolved metadata stays blocked')
    row=selected[0];case=row['review_packet_template']['case']
    workflow.require(len(judgments)==2, 'Both planned fixture judges required; no reduced denominator')
    workflow.require(len({j['fixture_reviewer_id'] for j in judgments})==2, 'Distinct fixture identities required')
    dimensions={d['id'] for d in source['rubric']['dimensions']}
    errors={e['id']:e['severity'] for e in case['critical_errors']}
    for judgment in judgments:
        workflow.require(judgment['origin']==ORIGIN,'Only explicitly synthetic fixtures; no numeric adoption')
        workflow.require(set(judgment['dimension_scores'])==dimensions,'Full dimension inventory required')
        workflow.require(type(judgment['confidence']) in (int,float) and 0<=judgment['confidence']<=1,'Fixture confidence range')
        workflow.require(type(judgment['requires_human_review']) is bool,'Fixture review flag')
        for name,item in judgment['dimension_scores'].items():
            applicable=name in case['applicable_dimensions']
            workflow.require(item['applicable'] is applicable,'Source applicability cannot be changed')
            workflow.require(type(item['score']) is int and 0<=item['score']<=4 if applicable else item['score'] is None,
                             'Every applicable dimension needs a fixture score; missing is not zero')
        workflow.require(len({e['error_id'] for e in judgment['critical_errors']})==len(judgment['critical_errors']),'Duplicate fixture error')
        for error in judgment['critical_errors']:
            workflow.require(error['error_id'] in errors and type(error['severity']) is int and error['severity']==errors[error['error_id']],
                             'Only original error severity may be exercised')
    return {'origin':ORIGIN,'binding':deepcopy(row['binding']),
        'software_aggregate':aggregate_judgments(judgments,source['rubric'],source['scoring_rules']),
        'candidate_performance':False,'numeric_method_adopted':False,'category_score':None,'overall_score':None}

def build():
    source=compatibility.load();prepared=compatibility.build(source);rows=[]
    for row in prepared['rows']:
        scenarios={}
        if row['structurally_compatible']:
            for name,opts in [('matching_fixture',{}),('disagreement_fixture',{'disagree':True}),('existing_error_fixture',{'error':True})]:
                scenarios[name]=aggregate_fixture(row['binding']['prepared_case_id'],fixture_pair(row,source,**opts))
        rows.append({'binding':deepcopy(row['binding']),'structurally_compatible':row['structurally_compatible'],
            'structural_errors':deepcopy(row['structural_errors']),'synthetic_scenarios':scenarios,
            'real_answers':0,'planned_answers':2,'real_reviews':0,'planned_reviews':4,'category_score':None})
    return {'format':'category-alpha-software-bridge-v1','origin':ORIGIN,'source_projection_sha256':compatibility.SOURCE_SHA,
        'rubric_version':source['rubric']['version'],'original_scoring_rules':source['scoring_rules'],
        'rows':rows,'compatible_variants':8,'blocked_variants':4,'planned_variants':12,
        'real_answers':0,'planned_answers':24,'real_reviews':0,'planned_reviews':48,
        'clinical_validation':False,'numeric_method_adopted':False,'historical_scores_changed':False,
        'new_paid_calls':0,'category_score':None,'overall_score':None,
        'limits':['Fixture vectors exercise existing code, not the clinical interpretation of any answer.',
            'Three simulated scenarios per compatible variant are not independent cases or real model observations.',
            'Communication applicability/severity remain null and blocked; they are never filled or dropped.',
            'Observation-only annotations cannot be converted into dimension scores by this bridge.',
            'An explicit prospective measurement contract and actual bound judgments remain necessary for real category scores.']}

def render(value):
    lines=['# Existing Alpha aggregation: software compatibility only / 既有量表的软件兼容检查','',
        'Eight variants exercise matching, disagreement and original-error gating paths through the unchanged aggregator.',
        'The numbers below are deliberately invented software inputs/results, not candidate performance or clinical labels.',
        '八个结构兼容版本分别检查一致、分歧和原有严重错误门控。数字来自软件测试输入，不是病例答案的医学评分。',
        'Four communication variants remain blocked. Real coverage is still 0/24 answers and 0/48 reviews.',
        '四个沟通版本继续保留未决元数据；真实回答、评审仍为 0/24、0/48，不因演示而补分或缩小分母。','',
        '| Case | Synthetic matching result | Synthetic disagreement review | Synthetic existing-error result |',
        '|---|---:|---|---:|']
    for row in value['rows']:
        s=row['synthetic_scenarios']
        cols=['blocked','blocked','blocked'] if not s else [str(s['matching_fixture']['software_aggregate']['gated_score']),
            s['disagreement_fixture']['software_aggregate']['review_status'],str(s['existing_error_fixture']['software_aggregate']['gated_score'])]
        lines.append('| '+row['binding']['prepared_case_id']+' | '+' | '.join(cols)+' |')
    lines+=['','No numeric method is adopted; actual category/overall scores remain null. 未采用新的计分方案，总分和类别分仍为空。','']
    return '\n'.join(lines)
