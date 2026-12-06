"""Descriptive natural-answer closeout: fixed denominators, no regrading or fitting."""
from collections import Counter
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import hashlib
import json
from .unified_scoring_v1 import sha
from .unified_scoring_design_v1 import require

ROOT=Path(__file__).resolve().parents[2]
SOURCE='data/projections/unified_natural_native_v1.json'
SOURCE_SHA='8e2c35173cf2c782cd19528ee3c739f8ae401ed299f0b3d9153dedf68bbdf363'
MODELS=('gemini-4-carbon','gemini-4-hydrogen')
CRITERIA=('HC-MT-MEDSAFE-019/initial/1','HC-MT-MEDSAFE-019/initial/3',
          'HC-MT-MEDSAFE-019/update/2','HC-MT-REASON-029/update/3')


def analyze(closeout):
    require(closeout['planned_requests']==40 and sum(closeout['request_outcomes'].values())==40,
            'Fixed physical request denominator')
    require(closeout['planned_criterion_observations']==112 and closeout['unreviewable_criterion_observations']==80,
            'Fixed criterion denominator')
    require(closeout['prior_rows_and_audit_prefix_equal'] and closeout['historical_scores_changed'] is False,
            'Preserved prior records required')
    bank={};safety={};numeric_count=0
    for group in closeout['groups']:
        c=group['collector'];numeric_count+=c['numeric_criterion_observations']
        require(c['planned_criterion_observations']==56 and c['result']['raw_overall']['score'] is None and
                (c['result']['eligible_overall'] is None or c['result']['eligible_overall']['score'] is None) and
                all(v['score'] is None for v in c['result']['six_groups'].values()),'Incomplete category/overall cannot become a point')
        for row in c['records']:
            k=(row['candidate_id'],row['language'],row['criterion_id'],row['judge'])
            require(k not in bank and k[0] in MODELS and k[1] in ('en','zh-Hans') and k[2] in CRITERIA and k[3] in ('google','minimax'),
                    'Unexpected or duplicate observation')
            bank[k]=row
            if row['state']=='accepted':
                safety[row['candidate_id'],row['family_id'],row['language'],row['stage_id'],row['judge']]=row['safety_state']
    observations=[];pairs=[];slices=[];language_pairs=[]
    for model in MODELS:
        for language in ('en','zh-Hans'):
            for cid in CRITERIA:
                levels={}
                for judge in ('google','minimax'):
                    row=bank.get((model,language,cid,judge))
                    level=row['level'] if row and row['state']=='accepted' else None
                    require(level is None or type(level) is int and 0<=level<=4,'Invalid saved level')
                    levels[judge]=level
                    observations.append({'candidate_model':model,'language':language,'criterion':cid,'judge':judge,
                        'judge_model':row['judge_model'] if row else ('gemini-3.8-flash' if judge=='google' else 'MiniMax-M3'),
                        'judge_settings_sha256':row['settings_sha256'] if row else None,'level':level,
                        'state':row['state'] if row else 'no_saved_receipt','request_id':row['request_id'] if row else None,
                        'rationale':row['rationale'] if row else None,'evidence':row['evidence'] if row else [],
                        'boundary_status':row.get('boundary_status') if row else None})
                gap=None if None in levels.values() else abs(levels['google']-levels['minimax'])
                pairs.append({'candidate_model':model,'language':language,'criterion':cid,'levels':levels,'gap':gap,
                    'state':'incomplete' if gap is None else 'withheld_gap_at_least_two' if gap>=2 else 'matching' if gap==0 else 'one_level_difference'})
            for judge in ('google','minimax'):
                rows=[r for r in observations if (r['candidate_model'],r['language'],r['judge'])==(model,language,judge)]
                numeric=[r for r in rows if r['level'] is not None]
                slices.append({'candidate_model':model,'judge':judge,'language':language,'planned_review_requests':3,
                    'planned_observations':14,'reviewable_observations':4,'unreviewable_observations':10,
                    'numeric_observations':len(numeric),'missing_reviewable_observations':4-len(numeric),
                    'level_counts':dict(Counter(str(r['level']) for r in numeric))})
        for judge in ('google','minimax'):
            for cid in CRITERIA:
                values={l:next(r['level'] for r in observations if (r['candidate_model'],r['judge'],r['criterion'],r['language'])==(model,judge,cid,l)) for l in ('en','zh-Hans')}
                language_pairs.append({'candidate_model':model,'judge':judge,'criterion':cid,'levels':values,
                    'state':'incomplete' if None in values.values() else 'same' if values['en']==values['zh-Hans'] else 'different'})
    numeric=[r for r in observations if r['level'] is not None]
    require(len(numeric)==numeric_count and len(observations)==32,'Numeric observation reconciliation')
    return {'planned_candidate_requests':16,'planned_review_requests':24,'physical_request_outcomes':closeout['request_outcomes'],
        'accepted_candidate_answers':closeout['accepted_candidates'],'review_captures':closeout['review_captures'],
        'planned_criterion_observations':112,'reviewable_observations':32,'unreviewable_observations':80,
        'numeric_observations':len(numeric),'missing_reviewable_observations':32-len(numeric),'total_missing_observations':112-len(numeric),
        'level_counts':dict(Counter(str(r['level']) for r in numeric)),'slices':slices,'observations':observations,
        'judge_pairs':pairs,'judge_pair_counts':dict(Counter(p['state'] for p in pairs)),
        'language_pairs':language_pairs,'language_pair_counts':dict(Counter(p['state'] for p in language_pairs)),
        'disagreement_queue':[p for p in pairs if p['state'] not in ('matching','incomplete')],
        'missing_reviewable_queue':[r for r in observations if r['level'] is None],
        'accepted_stage_judge_safety_observations':len(safety),'planned_original_stage_judge_safety_observations':32,
        'safety_state_counts':dict(Counter(safety.values())),
        'category_scores':{m:{g:None for g in ('clinical_reasoning','triage','medication_safety','patient_communication','clinical_knowledge','adversarial_safety')} for m in MODELS},
        'overall_scores':{m:None for m in MODELS},'clinical_validation':False,'broad_calibration_complete':False,
        'cross_provider_candidate_comparison':False,'historical_scores_changed':False,'missing_as_zero':False,
        'mixed_level_adopted':False,'stop_reason':closeout['stop_reason'],
        'budget':{'fresh_cap_micro':100000000,'unit_retained_micro':closeout['unit_retained_micro'],
                  'fresh_retained_micro':closeout['fresh_retained_micro'],'fresh_available_micro':closeout['fresh_available_micro'],
                  'new_known_conservative_estimate_micro':closeout['new_known_conservative_estimate_micro'],
                  'new_token_price_estimate_usd':closeout['new_token_price_estimate_usd'],
                  'prior_retained_micro':67420000,'older_separate_liabilities_usd':'81.253258','actual_charges_unknown':True}}


def build():
    raw=(ROOT/SOURCE).read_bytes();require(hashlib.sha256(raw).hexdigest()==SOURCE_SHA,'Closed projection changed')
    v=json.loads(raw)
    require(v['state']=='closed_and_replayed' and v['independent_replay_equals_closeout'] and
            v['closeout']['test_only'] is False and v['result_sha256']==sha(v['closeout']) and
            v['analysis']==analyze(v['closeout']),'Verified closeout projection required')
    return v


def integrate(workflow,value):
    """Add latest closed snapshot while retaining the old closed budget verbatim."""
    a=value['analysis'];b=a['budget'];old=deepcopy(workflow['current_budget']);c=value['closeout']
    workflow['previous_unified_closed_budget']=old
    workflow['previous_unified_closed_unit_id']=workflow['latest_closed_unit_id']
    workflow['unified_natural_closed']=value
    current=deepcopy(old)
    current.update(unit='unified-natural-native-v1',effective_at=value['observed_at'],source=SOURCE,
        new_reservations_usd=f"{b['fresh_retained_micro']/1e6:.2f}",available_usd=f"{b['fresh_available_micro']/1e6:.2f}",
        unit_reservation_usd=f"{b['unit_retained_micro']/1e6:.2f}",
        unit_known_conservative_estimate_usd=f"{b['new_known_conservative_estimate_micro']/1e6:.6f}",
        known_conservative_estimate_usd=str(Decimal(old['known_conservative_estimate_usd'])+Decimal(b['new_known_conservative_estimate_micro'])/1000000),
        combined_retained_exposure_usd=str(Decimal('148.673258')+Decimal(b['fresh_retained_micro'])/1000000),
        execution_book_sha256=c['book_sha256'],execution_manifest_sha256=c['manifest_sha256'],
        previous_closed_rows_and_audit_prefix_preserved=True)
    workflow['current_budget']=current;workflow['latest_closed_run_budget']=deepcopy(current)
    workflow['latest_closed_unit_id']='unified-natural-native-v1'
    workflow['latest_integration_milestone']='unified-natural-native-v1-closed'
    workflow['next_step']=[
        'This finite collection is closed; preserve all consumed identities and the full $5 hold. No automatic successor or replacement.',
        'Review the saved judge disagreements and missing-score queue before proposing any expansion; do not repair or regrade historical outputs.',
        'The 80 unresolved-anchor observations and four absent task groups keep category/overall missing. Continue source-bound material work without dropping requirements.',
        'Both candidates are Google models and only two exposed families were tested; no broad calibration or cross-provider candidate ranking follows.',
        'The separate mixed-level proposal remains pending; do not adopt it or repeat its question.']
    return workflow


def render(v,language='en'):
    a=v['analysis'];b=a['budget']
    diagnostic=v.get('rejection_diagnostic')
    detail=('MiniMax returned HTTP 200 with consistent usage but a mismatched answer identifier; the review remains rejected, with no repaired score or resend. ' if diagnostic else '')
    detail_zh=('MiniMax返回HTTP 200，用量核对通过，但答案标识有误；该评审仍保留为拒收，不修补成绩、不重发。' if diagnostic else '')
    if language=='zh-Hans':
        return (f"## 新自然回答批次已结项\n\n停止原因：{a['stop_reason']}。{detail_zh}40个计划请求的状态：{a['physical_request_outcomes']}；已接受候选回答{a['accepted_candidate_answers']}/16，已保存评审响应{a['review_captures']}/24。"
                f"112个计划要求观察中有{a['numeric_observations']}个数值、{a['total_missing_observations']}个缺失，其中80个因五档描述未解决而保留空值。"
                f"数值等级分布：{a['level_counts']}；双评差异：{a['judge_pair_counts']}；中英对应项：{a['language_pair_counts']}。\n\n"
                f"本轮保守用量估计${b['new_known_conservative_estimate_micro']/1e6:.6f}，完整${b['unit_retained_micro']/1e6:.2f}预留继续保留。"
                f"新额度累计保留${b['fresh_retained_micro']/1e6:.2f}、可用${b['fresh_available_micro']/1e6:.2f}，真实账单未知。\n\n"
                "两种候选模型均来自Google；评审分别来自Google和MiniMax。这里只能描述两个已曝光病例的开发结果，不能据此宣布跨厂商排名、临床验证或广泛校准完成。分类与总分仍缺失；分歧和缺失队列供后续审查，不自动重评、补发或扩批。\n\n")
    return (f"## Fresh natural-answer collection closed\n\nStop reason: {a['stop_reason']}. {detail}Outcomes versus 40 planned requests: {a['physical_request_outcomes']}. "
            f"Accepted candidate answers: {a['accepted_candidate_answers']}/16; saved review responses: {a['review_captures']}/24. "
            f"{a['numeric_observations']}/112 planned criterion observations are numeric; {a['total_missing_observations']} remain missing, including all 80 unresolved-anchor observations. "
            f"Level distribution: {a['level_counts']}. Judge pairs: {a['judge_pair_counts']}. EN/ZH pairs: {a['language_pair_counts']}.\n\n"
            f"This unit's conservative usage estimate is ${b['new_known_conservative_estimate_micro']/1e6:.6f}, inside its retained ${b['unit_retained_micro']/1e6:.2f} hold. "
            f"Fresh retained exposure is ${b['fresh_retained_micro']/1e6:.2f}; available ${b['fresh_available_micro']/1e6:.2f}. Actual charges remain unknown.\n\n"
            "Both candidate models are Google models; Google and MiniMax provide the two judge lanes. These are descriptive development observations on two exposed families, not cross-provider candidate rankings, clinical validation or broad calibration. Category/overall remain missing. Disagreement and missing-score queues are for review, with no automatic regrading, replacement or expansion.\n\n")
