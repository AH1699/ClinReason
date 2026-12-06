"""Separate prospective wire-version result; never merge or regrade old evidence."""
from collections import Counter
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import hashlib,json
from .unified_scoring_v1 import sha
from .unified_scoring_design_v1 import require

ROOT=Path(__file__).resolve().parents[2]
SOURCE='data/projections/unified_nonce_native_v1.json'
SOURCE_SHA='394251806da43d84f95f589e719043909935eba16c53360f353f46f7a1446acf'
MODELS=('gemini-4-carbon','gemini-4-hydrogen')
CRITERION='HC-MT-REASON-029/update/3'


def analyze(c):
    require(c['planned_requests']==8 and sum(c['request_outcomes'].values())==8 and c['planned_criterion_observations']==112 and c['selected_reviewable_observations']==8,'Fixed denominators')
    require(c['prior_rows_and_audit_prefix_equal'] and c['historical_scores_changed'] is False and c['wire_protocol_changed'] and c['rubric_changed'] is False,'Preservation/protocol flags')
    bank={};numeric_count=0
    for g in c['groups']:
        v=g['collector'];numeric_count+=v['numeric_criterion_observations']
        require(v['planned_criterion_observations']==56 and v['result']['raw_overall']['score'] is None and all(x['score'] is None for x in v['result']['six_groups'].values()),'Incomplete aggregate must stay missing')
        require(v['result']['eligible_overall'] is None or v['result']['eligible_overall']['score'] is None,'Eligible overall missing')
        for r in v['records']:
            k=(r['candidate_id'],r['language'],r['judge'])
            require(k not in bank and k[0] in MODELS and k[1] in ('en','zh-Hans') and k[2] in ('google','minimax') and r['criterion_id']==CRITERION,'Unexpected/duplicate target')
            bank[k]=r
    rows=[];pairs=[];langs=[]
    for model in MODELS:
        for language in ('en','zh-Hans'):
            levels={}
            for judge in ('google','minimax'):
                r=bank.get((model,language,judge));level=r['level'] if r and r['state']=='accepted' else None
                require(level is None or type(level) is int and 0<=level<=4,'Ordinal level')
                levels[judge]=level
                rows.append({'candidate_model':model,'language':language,'judge':judge,'criterion':CRITERION,'level':level,
                    'state':r['state'] if r else 'no_saved_receipt','judge_model':r['judge_model'] if r else ('gemini-3.8-flash' if judge=='google' else 'MiniMax-M3'),
                    'settings_sha256':r['settings_sha256'] if r else None,'canonical_source_request_id':r['request_id'] if r else None,
                    'wire_protocol':'unified-nonce-bridge-v1','identity_origin':'host_bound_after_exact_token_validation',
                    'rationale':r['rationale'] if r else None,'evidence':r['evidence'] if r else [],'safety_state':r['safety_state'] if r else None})
            gap=None if None in levels.values() else abs(levels['google']-levels['minimax'])
            pairs.append({'candidate_model':model,'language':language,'levels':levels,'gap':gap,'state':'incomplete' if gap is None else 'withheld_gap_at_least_two' if gap>=2 else 'matching' if gap==0 else 'one_level_difference'})
        for judge in ('google','minimax'):
            levels={l:next(r['level'] for r in rows if (r['candidate_model'],r['judge'],r['language'])==(model,judge,l)) for l in ('en','zh-Hans')}
            langs.append({'candidate_model':model,'judge':judge,'levels':levels,'state':'incomplete' if None in levels.values() else 'same' if levels['en']==levels['zh-Hans'] else 'different'})
    numeric=[r for r in rows if r['level'] is not None];require(len(numeric)==numeric_count,'Numeric count reconciliation')
    return {'planned_requests':8,'request_outcomes':c['request_outcomes'],'planned_criterion_observations':112,'selected_observations':8,
        'numeric_observations':len(numeric),'missing_selected_observations':8-len(numeric),'total_missing_observations':112-len(numeric),
        'unresolved_anchor_observations':80,'other_reviewable_but_unselected_observations':24,
        'observations':rows,'level_counts':dict(Counter(str(r['level']) for r in numeric)),
        'judge_pairs':pairs,'judge_pair_counts':dict(Counter(p['state'] for p in pairs)),
        'language_pairs':langs,'language_pair_counts':dict(Counter(p['state'] for p in langs)),
        'disagreement_queue':[p for p in pairs if p['state'] not in ('matching','incomplete')],
        'missing_queue':[r for r in rows if r['level'] is None],
        'accepted_safety_observations':sum(r['state']=='accepted' for r in rows),'planned_selected_safety_observations':8,
        'safety_state_counts':dict(Counter(r['safety_state'] for r in rows if r['state']=='accepted')),
        'category_scores':None,'overall_scores':None,'wire_protocol_changed':True,'rubric_changed':False,
        'old_results_merged':False,'historical_scores_changed':False,'mixed_level_adopted':False,
        'clinical_validation':False,'broad_calibration_complete':False,'stop_reason':c['stop_reason'],
        'budget':{k:c[k] for k in ('known_conservative_estimate_micro','token_price_estimate_usd','unit_retained_micro','fresh_retained_micro','fresh_available_micro','actual_charges_unknown')}}


def build():
    raw=(ROOT/SOURCE).read_bytes();require(hashlib.sha256(raw).hexdigest()==SOURCE_SHA,'Source projection changed');v=json.loads(raw)
    require(v['state']=='closed_and_replayed' and v['independent_replay_equals_closeout'] and not v['closeout']['test_only'] and v['result_sha256']==sha(v['closeout']) and v['analysis']==analyze(v['closeout']),'Closed replay required')
    return v


def integrate(workflow,v):
    old=deepcopy(workflow['current_budget']);c=v['closeout'];b=v['analysis']['budget']
    workflow['previous_nonce_budget']=old;workflow['previous_nonce_closed_unit_id']=workflow['latest_closed_unit_id'];workflow['unified_nonce_closed']=v
    current=deepcopy(old);current.update(unit='unified-nonce-native-v1',effective_at=v['observed_at'],source=SOURCE,
        new_reservations_usd=f"{b['fresh_retained_micro']/1e6:.2f}",available_usd=f"{b['fresh_available_micro']/1e6:.2f}",unit_reservation_usd=f"{b['unit_retained_micro']/1e6:.2f}",
        unit_known_conservative_estimate_usd=f"{b['known_conservative_estimate_micro']/1e6:.6f}",
        known_conservative_estimate_usd=str(Decimal(old['known_conservative_estimate_usd'])+Decimal(b['known_conservative_estimate_micro'])/1000000),
        combined_retained_exposure_usd=str(Decimal('148.673258')+Decimal(b['fresh_retained_micro'])/1000000),
        execution_book_sha256=c['book_sha256'],execution_manifest_sha256=c['manifest_sha256'])
    workflow['current_budget']=current;workflow['latest_closed_run_budget']=deepcopy(current);workflow['latest_closed_unit_id']='unified-nonce-native-v1';workflow['latest_integration_milestone']='unified-nonce-native-v1-closed'
    workflow['next_step']=['This single unit is closed; no automatic successor, retry, refill or hold release.',
        'Review the separate wire-version results and missing/disagreement queues; do not repair the old rejected review or infer a failure-rate improvement from eight calls.',
        'Continue source-bound category anchors. The mixed-level proposal remains pending, and prior rubric disagreements stay unresolved without retrospective tuning.']
    return workflow


def render(v,language='en'):
    a=v['analysis'];b=a['budget']
    if language=='zh-Hans':
        return (f"## 短标识协议的首批评审已结项\n\n8次计划调用：{a['request_outcomes']}，停止原因：{a['stop_reason']}。四份原先未评审的临床推理更新回答有{a['numeric_observations']}/8项数值；等级分布{a['level_counts']}。双评：{a['judge_pair_counts']}；中英：{a['language_pair_counts']}。\n\n"
            f"原有112项计划观察仍保留，本批次缺失{a['total_missing_observations']}项。分类与总分仍缺失。协议改变单独标记，未合并旧成绩、补改旧拒收或采用三档/二元扩展；这里只涉及一个已曝光病例，不能宣布可靠性提升、广泛校准或临床验证。\n\n"
            f"本轮保守估计${b['known_conservative_estimate_micro']/1e6:.6f}，完整${b['unit_retained_micro']/1e6:.2f}预留继续保留。新额度累计保留${b['fresh_retained_micro']/1e6:.2f}、可用${b['fresh_available_micro']/1e6:.2f}；实际账单未知。没有自动后继批次。\n\n")
    return (f"## Prospective short-token review unit closed\n\nOutcomes versus 8 planned calls: {a['request_outcomes']}; stop: {a['stop_reason']}. Four previously unreviewed clinical-reasoning update answers yield {a['numeric_observations']}/8 selected numeric observations. Levels: {a['level_counts']}. Judge pairs: {a['judge_pair_counts']}; EN/ZH pairs: {a['language_pair_counts']}.\n\n"
        f"All 112 original observations remain planned; {a['total_missing_observations']} are missing in this separate unit. Category/overall stay missing. The wire protocol changed explicitly; old grades are not merged or repaired and mixed-level scoring remains pending. One exposed family cannot establish identity-failure rates, broad calibration or clinical validation.\n\n"
        f"New conservative estimate ${b['known_conservative_estimate_micro']/1e6:.6f}, inside the retained ${b['unit_retained_micro']/1e6:.2f} hold. Fresh retained ${b['fresh_retained_micro']/1e6:.2f}; available ${b['fresh_available_micro']/1e6:.2f}. Actual charges remain unknown. No automatic successor.\n\n")
