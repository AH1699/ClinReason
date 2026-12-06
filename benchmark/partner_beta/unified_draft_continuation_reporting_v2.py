"""Read-only continuation closeout with the original eight-review denominator."""
from collections import Counter
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import hashlib,json
from . import unified_draft_review_reporting_v1 as parent
from .unified_scoring_v1 import sha
from .unified_scoring_design_v1 import require

ROOT=Path(__file__).resolve().parents[2]
SOURCE='data/projections/unified_draft_continuation_v2.json'
SOURCE_SHA='61ecaff70c9f18e70709c2932506386ac9bb6ce187a8dfefbf0540af37780398'


def analyze(c,settings,p):
    require(c['planned_requests']==7 and sum(c['request_outcomes'].values())==7 and
            c['planned_example_observations']==70 and c['planned_critique_observations']==49,'Fixed continuation denominators')
    require(c['original_planned_requests']==8 and c['original_planned_example_observations']==80 and c['original_planned_critique_observations']==56,'Original denominator preserved')
    require(p['closeout']['request_outcomes']=={'rejected':1,'not_dispatched':7} and p['result_sha256']==sha(p['closeout']) and p['independent_replay_equals_closeout'],'Exact preserved parent')
    require(not any(g['records'] for g in p['closeout']['groups']),'Never convert rejected parent observations')
    require(settings==p['settings'],'Judge settings changed')
    edges=c['canonical_recovery_origins'];require(len(edges)==7 and [e['origin_position'] for e in edges]==list(range(1,8)),'Exact origin traversal')
    bank={}
    for edge in edges:
        pos=edge['origin_position'];s=p['scope'][pos]
        require(edge['origin_request_id']==s['request_id'] and edge['origin_identity']['id']==s['request_id'] and
                edge['origin_identity']['semantic']==edge['canonical_semantic'] and edge['origin_unit']=='unified-draft-review-v1','Origin identity mismatch')
        require(edge['attempt_id'] not in bank and edge['attempt_id']!=p['scope'][0]['request_id'],'Duplicate/consumed review')
        bank[edge['attempt_id']]=(edge,s)
    require(len({e['canonical_semantic'] for e in edges})==7,'Duplicate canonical review')
    for g in c['groups']:
        for r in g['records']:
            require(r['request_id'] in bank,'Unlinked result');e,s=bank[r['request_id']]
            require(r['origin_request_id']==e['origin_request_id'] and r['canonical_semantic']==e['canonical_semantic'] and r['origin_position']==e['origin_position'],'Rebound result')
            require(all(r[k]==s[k] for k in ('criterion_id','language','judge')),'Origin scope changed')
    # This is an explicit reporting composition, not a rewrite of either unit.
    display=deepcopy(c);display.update(planned_requests=8,planned_example_observations=80,planned_critique_observations=56)
    outcomes=Counter(c['request_outcomes']);outcomes['rejected']+=1;display['request_outcomes']=dict(outcomes)
    a=parent.analyze(display,settings)
    a.update(continuation_planned_requests=7,continuation_request_outcomes=deepcopy(c['request_outcomes']),
        origin_consumed_rejected_requests=1,origin_consumed_missing_examples=10,origin_consumed_missing_critiques=7,
        explicit_original_scope_composition=True,parent_rejected_response_regraded=False,
        canonical_recovery_links_verified=True,wire_protocol='unified-draft-continuation-bridge-v2',
        parent_result_sha256=p['result_sha256'],continuation_result_sha256=sha(c))
    return a


def build():
    raw=(ROOT/SOURCE).read_bytes();require(hashlib.sha256(raw).hexdigest()==SOURCE_SHA,'Continuation projection changed');v=json.loads(raw);p=parent.build()
    require(v['state']=='closed_and_replayed' and v['independent_replay_equals_closeout'] and not v['closeout']['test_only'] and
            v['result_sha256']==sha(v['closeout']) and v['parent_result_sha256']==p['result_sha256'] and
            v['analysis']==analyze(v['closeout'],v['settings'],p),'Closed source equality required')
    return v


def integrate(workflow,v):
    old=deepcopy(workflow['current_budget']);c=v['closeout'];b=v['analysis']['budget']
    workflow['previous_draft_continuation_budget']=old;workflow['previous_draft_continuation_closed_unit_id']=workflow['latest_closed_unit_id'];workflow['unified_draft_continuation']=v
    current=deepcopy(old);current.update(unit='unified-draft-continuation-v2',effective_at=v['observed_at'],source=SOURCE,
        new_reservations_usd=f"{b['fresh_retained_micro']/1e6:.2f}",available_usd=f"{b['fresh_available_micro']/1e6:.2f}",unit_reservation_usd=f"{b['unit_retained_micro']/1e6:.2f}",
        unit_known_conservative_estimate_usd=f"{b['known_conservative_estimate_micro']/1e6:.6f}",
        known_conservative_estimate_usd=str(Decimal(old['known_conservative_estimate_usd'])+Decimal(b['known_conservative_estimate_micro'])/1000000),
        combined_retained_exposure_usd=str(Decimal('148.673258')+Decimal(b['fresh_retained_micro'])/1000000),
        execution_book_sha256=c['book_sha256'],execution_manifest_sha256=c['manifest_sha256'])
    workflow['current_budget']=current;workflow['latest_closed_run_budget']=deepcopy(current)
    workflow['latest_closed_unit_id']='unified-draft-continuation-v2';workflow['latest_integration_milestone']='unified-draft-continuation-v2-closed'
    workflow['next_step']=['Review the original-scope author/judge disagreement, ambiguity and critique queues before changing a prospective draft.',
        'Keep the consumed first review missing; no replacement, regrade, silent denominator reduction or automatic successor.',
        'Any revised anchor requires a separate prospective version and genuinely new tests; current drafts and mixed-level proposal remain unadopted.',
        'Operational category coverage remains 10 development slots and 74 unresolved until valid anchor adoption; clinical validation remains pending.']
    return workflow


def render(v,language='en'):
    a=v['analysis'];b=a['budget'];s=a['example_state_counts']
    if language=='zh-Hans':
        return (f"## 七条未发送评审的独立接续已结项\n\n本单元7次计划调用：{a['continuation_request_outcomes']}。保留原8次评审口径，80项示例观察中数值{s.get('numeric',0)}项、已审但无法定档{s.get('reviewed_unresolved',0)}项、缺评{s.get('missing_review',0)}项。首条旧拒收保持缺失；没有补改或重发。\n\n"
            f"边界对照：{a['boundary_counts']}；双评比较：{a['judge_pair_counts']}；中英比较：{a['language_pair_counts']}。作者标注对照：{a['author_match_counts']}。作者预期只是待检验假设，不能据此强行改分。\n\n"
            "这些是对手写示例和未采用草案的初步模型审阅，不是候选模型成绩或临床/语言专家验证。分类与总分仍缺失；草案、病例提示澄清及三档／二元决定没有启用。\n\n"
            f"本单元保守费用估计${b['known_conservative_estimate_micro']/1e6:.6f}，完整${b['unit_retained_micro']/1e6:.2f}预留保留。累计保留${b['fresh_retained_micro']/1e6:.2f}、可用${b['fresh_available_micro']/1e6:.2f}，实际账单未知。没有自动后继批次。\n\n")
    return (f"## Seven-unsent draft-review continuation closed\n\nContinuation outcomes versus 7 planned calls: {a['continuation_request_outcomes']}. In the original eight-review scope, 80 example observations contain {s.get('numeric',0)} numeric, {s.get('reviewed_unresolved',0)} reviewed-unresolved and {s.get('missing_review',0)} missing reviews. The consumed first rejection stays missing, unrepaired and unsent again.\n\n"
        f"Boundary comparisons: {a['boundary_counts']}; judge pairs: {a['judge_pair_counts']}; EN/ZH pairs: {a['language_pair_counts']}. Author comparisons: {a['author_match_counts']}. Author expectations are hypotheses, not ground truth or score-fitting targets.\n\n"
        "These are preliminary model reviews of authored examples and unadopted drafts, not candidate-model performance or clinical/expert language validation. Category/overall remain missing; no draft activation, pending prompt clarification, mixed-level adoption or historical regrade.\n\n"
        f"New conservative estimate ${b['known_conservative_estimate_micro']/1e6:.6f}, inside the full retained ${b['unit_retained_micro']/1e6:.2f} hold. Fresh retained ${b['fresh_retained_micro']/1e6:.2f}; available ${b['fresh_available_micro']/1e6:.2f}. Actual charges unknown; no automatic successor.\n\n")
