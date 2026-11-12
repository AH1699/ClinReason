"""Finite post-hoc analysis of fixed saved repeat scores; no scoring or transport."""
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction
from itertools import combinations, product
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

ROOT = Path.cwd()
OUT = ROOT/'data/audit/saved_repeat_separation_v1.json'
SOURCE = 'data/audit/s94_window9_closed_readout.json'
PLAN = 'config/broad_test_s85_plan_v1.json'
VERIFY = 'data/audit/s94_window9_readout_verification.json'
CATALOG = 'data/audit/s95_case_category_report.json'
PINS = {SOURCE: '5e4e7ed24c3f206df04397e6856c9926a517e0ec3449a875f953a983ffe22ab9',
        PLAN: 'f4a7e308246ceed6a4cd0c28f82e2243687373de60bb03ffb6187a3606bad3b3',
        VERIFY: '571f137b5b17fce9f11b3f177a1041f6b08f5ac03f364b6857639202efdaa9b9',
        CATALOG: '19790fcedf26e1305d8db7c9f5a92a50bf8b75b3cb192792460505c3390e992a'}
digest = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())
assert not OUT.exists(), 'Exclusive finite analysis output'
preserved = read(ROOT/'reports/m31_full_saved_submission/source.json')['preserved_files_sha256']
for folder in ('reports/m31_full_saved_submission', 'reports/model_comparison_beta_v1',
               'reports/medsafe025_saved_submission', 'reports/medsafe025_saved_comparison'):
    preserved.update({str(f.relative_to(ROOT)): digest(f) for f in (ROOT/folder).rglob('*') if f.is_file()})

def verify(pins):
    for name, expected in pins.items():
        assert digest(ROOT/name) == expected, name

def exact(value):
    cents = value * 100
    assert cents.denominator == 1
    sign = '-' if cents < 0 else ''
    n = abs(cents.numerator)
    return f'{sign}{n//100}.{n%100:02d}'

def sign(value):
    return (value > 0) - (value < 0)

def compare(a0, a1, b0, b1):
    if any(p is None for p in (a0, a1, b0, b1)):
        return {'status': 'unassessable', 'first_difference': None, 'repeat_difference': None,
                'observed_difference_envelope': None, 'round_transition': None}
    a0, a1, b0, b1 = (Fraction(str(p)) for p in (a0, a1, b0, b1))
    d0, d1 = a0-b0, a1-b1
    lower, upper = min(a0,a1)-max(b0,b1), max(a0,a1)-min(b0,b1)
    if lower > 0: state = 'left_strictly_separated'
    elif upper < 0: state = 'right_strictly_separated'
    elif lower == upper == 0: state = 'identical_observed_points'
    elif lower == 0 or upper == 0: state = 'envelopes_touch'
    else: state = 'envelopes_overlap'
    if d0*d1 < 0: transition = 'strict_reversal'
    elif d0 == d1 == 0: transition = 'tie_both_rounds'
    elif d0 == 0: transition = 'first_tie_repeat_separates'
    elif d1 == 0: transition = 'first_separates_repeat_tie'
    else: transition = 'same_strict_direction'
    return {'status': state, 'first_difference': exact(d0), 'repeat_difference': exact(d1),
            'observed_difference_envelope': [exact(lower),exact(upper)],
            'round_transition': transition}

def summary(rows):
    counts = Counter(r['status'] for r in rows)
    transitions = Counter(r['round_transition'] for r in rows if r['round_transition'] is not None)
    complete = len(rows)-counts['unassessable']
    return {'planned_comparisons': len(rows), 'four_scores_available': complete,
            'unassessable': counts['unassessable'], 'status_counts': dict(counts),
            'round_transitions': dict(transitions),
            'first_round_strict_differences_among_complete': sum(r['first_difference'] not in (None,'0.00') for r in rows),
            'strict_separation_across_all_observed_round_combinations':
                counts['left_strictly_separated']+counts['right_strictly_separated']}

with ExitStack() as stack:
    for name in ('socket.socket', 'socket.create_connection', 'sqlite3.connect', 'benchmark.local_settings.read_setting'):
        stack.enter_context(patch(name, side_effect=AssertionError('Saved JSON only')))
    verify(PINS); verify(preserved)
    source, plan = read(ROOT/SOURCE), read(ROOT/PLAN)
    receipt, catalog = read(ROOT/VERIFY), read(ROOT/CATALOG)
    assert receipt['artifact_sha256'][SOURCE] == PINS[SOURCE]
    assert receipt['report_replay_verified'] and source['finite_execution_closed'] and source['saved_data_only']
    assert source['replay']['journal_open_or_incomplete'] is False
    assert catalog['source']['sha256'] == PINS[SOURCE]
    assert plan['repeat_families'] == ['HC-MT-TRIAGE-019','HC-MT-MEDSAFE-018','HC-MT-MEDSAFE-024','HC-MT-REASON-030']
    models, judges, langs, families = plan['candidates'], plan['judges'], plan['languages'], plan['repeat_families']
    assert (len(models),len(judges),len(langs),len(families)) == (5,2,2,4)
    index = lambda r: (r['family_id'],r['language'],r['judge'],r['candidate_model'])
    first = {index(r):(i,r) for i,r in enumerate(source['first_score_records'])}
    repeat = {index(r):(i,r) for i,r in enumerate(source['repeat_score_records'])}
    assert len(first)==len(source['first_score_records'])==320 and len(repeat)==80
    assert set(repeat)==set(product(families,langs,judges,models))
    bindings = {r['job_id']:r for r in source['repeat_stability']['payload_bindings'] if r['kind']=='judge_repeat'}
    assert len(bindings)==147
    accepted_pairs = {(r['family_id'],r['language'],r['judge'],r['candidate_model']):r
                      for r in source['repeat_stability']['candidate_pairs']}
    assert len(accepted_pairs)==67
    cells=[]
    for key in product(families,langs,judges,models):
        fid,lang,judge,model=key; fi,a=first[key];ri,b=repeat[key]
        assert a['cell_id']==b['cell_id'] and a['split']==b['split']
        stage_bindings=[]
        for stage,status in b['stage_status'].items():
            job=f'judge_repeat__{fid}__{lang}__{model}__{stage}__{judge}'
            if status=='accepted':
                link=bindings[job]
                assert link['same_request_bytes'] and link['same_answer_and_reference_packet']
                assert link['repeat_of']==job.replace('judge_repeat__','judge_first__',1)
                stage_bindings.append(deepcopy(link))
            else:
                assert job not in bindings
        points={}
        for name,row in (('first',a),('repeat',b)):
            if row['score'] is not None:
                assert all(s=='accepted' for s in row['stage_status'].values())
                assert row['score']['score_version']=='s36-v1-variable-criteria-provisional'
                pt=row['score']['point_score']
                assert type(pt) in (int,float) and 0<=pt<=100
                points[name]=pt
            else:
                points[name]=None
        complete=all(v is not None for v in points.values())
        if complete:
            recorded=accepted_pairs[key]
            assert a['score']==recorded['first_score'] and b['score']==recorded['repeat_score']
            assert a['vector']==recorded['first_vector'] and b['vector']==recorded['repeat_vector']
        else:
            assert key not in accepted_pairs
        cells.append({'family_id':fid,'category':catalog['family_catalog'][fid]['category'],
            'language':lang,'judge':judge,'candidate_model':model,'historical_split':a['split'],
            'same_model_judging':judge==model,'same_provider_judging':judge.split('-')[0].lower()==model.split('-')[0].lower(),
            'first_source_pointer':f'/first_score_records/{fi}', 'repeat_source_pointer':f'/repeat_score_records/{ri}',
            'points':points,'both_rounds_available':complete,
            'stage_status':{'first':deepcopy(a['stage_status']),'repeat':deepcopy(b['stage_status'])},
            'score_objects':{'first':deepcopy(a['score']),'repeat':deepcopy(b['score'])},
            'identical_payload_stage_bindings':stage_bindings})
    cell_index={index(r):r for r in cells};comparisons=[]
    for fid,lang,judge in product(families,langs,judges):
        for left,right in combinations(models,2):
            a,b=cell_index[fid,lang,judge,left],cell_index[fid,lang,judge,right]
            x,y=a['points'],b['points']
            result=compare(x['first'],x['repeat'],y['first'],y['repeat'])
            comparisons.append({'family_id':fid,'category':a['category'],'language':lang,'judge':judge,
                'historical_split':a['historical_split'],'left_model':left,'right_model':right,
                'left_points':deepcopy(x),'right_points':deepcopy(y),**result,
                'missing_score_slots':[f'{side}:{rnd}' for side,p in (('left',x),('right',y))
                                       for rnd,point in p.items() if point is None]})
    assert len(comparisons)==160

    # Independent enumeration verifies the interval formula, ties, sign changes,
    # missingness and left/right symmetry across a finite score grid.
    checks=0
    for a0,a1,b0,b1 in product((None,0,25,60,65,82.5,100),repeat=4):
        result=compare(a0,a1,b0,b1); checks+=1
        if None in (a0,a1,b0,b1):
            assert result['status']=='unassessable' and result['observed_difference_envelope'] is None
            continue
        differences=[Fraction(str(a))-Fraction(str(b)) for a,b in product((a0,a1),(b0,b1))]
        assert result['observed_difference_envelope']==[exact(min(differences)),exact(max(differences))]
        assert (result['status']=='left_strictly_separated')==all(d>0 for d in differences)
        assert (result['status']=='right_strictly_separated')==all(d<0 for d in differences)
        mirror=compare(b0,b1,a0,a1)
        assert mirror['observed_difference_envelope']==[exact(-max(differences)),exact(-min(differences))]
        assert mirror['round_transition']==result['round_transition']
    assert compare(65,60,60,65)['round_transition']=='strict_reversal'
    assert compare(60,65,65,70)['status']=='envelopes_touch'

    groups=[]
    for fid,lang,judge in product(families,langs,judges):
        selected=[r for r in comparisons if (r['family_id'],r['language'],r['judge'])==(fid,lang,judge)]
        groups.append({'family_id':fid,'category':selected[0]['category'],'language':lang,'judge':judge,
                       'historical_split':selected[0]['historical_split'],**summary(selected)})
    result={'version':'saved-repeat-separation-v1','recorded_at':datetime.now(timezone.utc).isoformat(),
        'question':'Do observed first-score differences remain separated under the original identical-payload repeat judgments?',
        'analysis_type':'post_hoc_descriptive_fixed_saved_panel_not_preregistered_inference',
        'selection':'All original repeat families, languages, five configurations and two judges; no outcome-based case selection.',
        'source_sha256':PINS,'original_runtime_policy':deepcopy(plan['runtime_policy']),
        'source_protocol_sha256':source['replay']['protocol_sha256'],
        'scoring_version':'s36-v1-variable-criteria-provisional',
        'denominators':{'families':4,'languages':2,'judges':2,'candidate_configurations':5,
            'planned_first_repeat_cells':80,'complete_first_repeat_cells':67,'incomplete_first_repeat_cells':13,
            'planned_pairwise_comparisons':160,'accepted_repeat_stage_bindings':147},
        'summary_inventory_not_independent_trials':summary(comparisons),
        'by_judge':[{'judge':j,**summary([r for r in comparisons if r['judge']==j])} for j in judges],
        'by_family_language_judge':groups,'cells':cells,'comparisons':comparisons,
        'method':{'difference':'left minus right; original numeric scores are converted to exact decimal fractions',
            'observed_envelope':'[min(left first, left repeat)-max(right first, right repeat), max(left first, left repeat)-min(right first, right repeat)]',
            'interpretation':'Range across four combinations of the two actually observed scores per answer, not a confidence interval, population bound, new score, or bound on future repeats.',
            'strict_separation':'Both complete observed score ranges are disjoint; touching is not strict.',
            'round_transition':'Compare the original first-first and repeat-repeat differences; a strict reversal requires opposite nonzero signs.',
            'missing':'Any missing score withholds that comparison envelope and transition. No partial mean or zero fill.',
            'pooling':'Inventory counts only. No pooled model/judge/language performance, category mean or overall score.'},
        'limitations':['Two judgments per unchanged answer cannot establish population reliability or a minimum detectable difference.',
            'Four selected repeat families are not the whole 16-family broad panel or 34-family beta scope.',
            'Pairwise comparisons overlap in their answers and are not independent observations.',
            'Candidate generation settings differ; these are recorded-configuration comparisons, not isolated model effects.',
            'Same-provider and same-model judging remain present; judges are not independent clinical experts.',
            'Historical confirmation is already exposed; no fresh holdout or prospective tuning evidence is created.',
            'Stored score values and canonical labels remain unchanged; the analysis does not decide which judge or round is correct.'],
        'verification':{'saved_source_hashes_checked_before_after':True,'complete_pair_score_and_vector_identity_matches':67,
            'exact_payload_stage_bindings_checked':147,'finite_math_patterns_checked':checks,
            'network_credentials_sql_disabled':True,'protected_files_sha256':preserved},
        'no_new_model_evidence':True,'calibration_complete':False,'new_grade_or_threshold_adopted':False,
        'historical_results_changed':False,'missing_is_zero':False,'ranking':None,
        'paid_calls':0,'new_cost_usd':'0.000000','hold_release_usd':'0.000000',
        'retained_exposure_usd':'36.050000','remaining_headroom_usd':'13.950000',
        'analysis_script_sha256':digest(Path(__file__))}
    verify(PINS);verify(preserved)
    with OUT.open('x') as stream:
        stream.write(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n')
    assert read(OUT)==result
    print(json.dumps({'summary':result['summary_inventory_not_independent_trials'],'by_judge':result['by_judge'],
                      'math_checks':checks,'output':str(OUT.relative_to(ROOT))},indent=2))
