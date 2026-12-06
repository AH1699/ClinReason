"""Closed-only portable beta-use assessment; no native ledger or live API."""
from pathlib import Path
from copy import deepcopy
from decimal import Decimal
from collections import Counter
import hashlib,json
from . import beta_readiness_panel_v1 as p,beta_readiness_analysis_v1 as analysis
ROOT=p.ROOT;SOURCE='data/projections/beta_readiness_v1_closeout.json';SOURCE_SHA='bc7047fd4fd85c7cecc71300e95e31b307bfe60d1c584884ba85401abf6c0642'
def validate(v):
    p.require(v['unit']=='beta-readiness-v1' and v['state']=='closed' and v['simulation_only'] is False and v['final_verification'] is True and v['result_equality'] is True and v['source_identity_preserved'] is True,'Closed real replay required')
    p.require(v['material_sha256']==p.SOURCE_SHA and v['planned_calls']==v['planned_tasks']==28,'Fixed scope')
    p.require([r['row'] for r in v['records']]==p.schedule(),'Fixed schedule')
    c=Counter(r['state'] for r in v['records']);p.require(sum(v['counts'].values())==28 and all(c[k]==v['counts'][k] for k in v['counts']) and not any(c[k] for k in ('intent','dispatched','captured')),'Outcome conservation')
    p.require(v['analysis']==analysis.analyze(v),'Frozen descriptive analysis changed')
    b=v['budget'];p.require(b['inherited_holds_usd']=='63.42' and Decimal(b['unit_retained_usd'])>=4 and Decimal(b['total_retained_usd'])==Decimal('63.42')+Decimal(b['unit_retained_usd']) and Decimal(b['total_retained_usd'])+Decimal(b['available_usd'])==100,'Holds/allowance changed')
    p.require(b['old_holds_released'] is False and b['old_unknown_resolved'] is False and b['invoice_verified'] is False,'No invoice/unknown release')
    p.require(v['historical_preservation']=={'category_accepted_reviews':15,'category_attempted_reviews':32,'paired_answers':5,'attempted_answers':16,'observation_only_variants':4,'ambiguous_pairs_adopted':0,'previous_category_pilot_accepted_reviews':15,'previous_category_pilot_planned_reviews':16},'Historical cohort changed')
    return deepcopy(v)
def build():
    raw=(ROOT/SOURCE).read_bytes();p.require(hashlib.sha256(raw).hexdigest()==SOURCE_SHA,'Closed projection changed');return validate(json.loads(raw))
def render(v,language='en'):
    zh=language=='zh-Hans';a=v['analysis'];b=v['budget'];lines=['## Beta使用范围：独立结项评估' if zh else '## Beta uses: separate closed readiness assessment','',
      ('这是新编控制答案的开发测试，不是候选模型排名。以前的批次及余额在下方作为历史保留。' if zh else 'This is a development test of authored controls, not candidate model ranking. Earlier cohorts and balances below are preserved history.'),'',
      f"28 planned judgments; outcomes: {v['counts']}. Fixed panel assessment: {a['fixed_panel_assessment']}.",'',
      '| Language | Condition | Judge | Outcome | Criterion level | Category control score |','|---|---|---|---|---:|---:|']
    for r in a['rows']:lines.append(f"| {r['language']} | {r['condition']} | {r['judge']} | {r['state']} | {r['level']} | {r['single_judge_category_control_score']} |")
    lines+=['',('不把缺分当零，不把细粒度等级转换成Alpha类别分。临床验证、代表性排名、分数天花板解决与数值整合均未得到证明。详见双语结项说明及JSON中的所有比较、分歧和缺失。' if zh else 'Missing stays missing; criterion levels do not convert into Alpha category scores. Clinical validation, representative ranking, resolved ceiling and numerical integration are not established. The bilingual readout and JSON retain every contrast, disagreement and missing observation.'),'',
      f"Conservative estimate ${b['known_conservative_estimate_usd']} INCLUDED in hold ${b['unit_retained_usd']}; total retained ${b['total_retained_usd']}; available ${b['available_usd']}. Actual invoices unknown; all prior holds retained.",'']
    return '\n'.join(lines)
