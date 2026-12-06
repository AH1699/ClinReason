"""Portable, source-bound view of the separate closed new-category diagnostic.
Never opens a ledger, calls a provider or rewrites a historical cohort.
"""
from copy import deepcopy
from collections import Counter
from decimal import Decimal
import hashlib,json
from pathlib import Path
from . import new_category_analysis_v1 as analysis,new_category_pilot_v1 as p
ROOT=Path(__file__).resolve().parents[2]
SOURCE='data/projections/new_category_pilot_v1_closeout.json'
SOURCE_SHA='30942e999b96f4734e7c689965539b37854c4b596c575543478e9432bb1049f3'

def validate(value):
    p.require(value['unit']=='new-category-pilot-v1' and value['state']=='closed' and value['simulation_only'] is False,'Only closed real evidence')
    p.require(value['final_verification'] is True and value['result_equality'] is True and value['source_identity_preserved'] is True,'Independent replay/source proof required')
    p.require(value['material_sha256']==p.SOURCE_SHA,'Fixed material differs')
    p.require(value['planned_calls']==value['planned_tasks']==24 and sum(value['counts'].values())==24,'All planned outcomes must remain')
    p.require(not any(value['counts'][s] for s in ('intent','dispatched','captured')),'Incomplete records are not final')
    p.require([x['row'] for x in value['records']]==p.schedule(),'Record schedule changed')
    states=Counter(x['state'] for x in value['records'])
    p.require(all(value['counts'][k]==states[k] for k in value['counts']) and set(states)<=set(value['counts']),'Outcome counts differ from records')
    p.require(value['analysis']==analysis.analyze(value),'Saved prospective analysis differs')
    b=value['budget'];p.require(b['inherited_holds_usd']=='60.42' and Decimal(b['unit_retained_usd'])>=3,'Hold released')
    p.require(Decimal(b['total_retained_usd'])==Decimal('60.42')+Decimal(b['unit_retained_usd']) and Decimal(b['available_usd'])==100-Decimal(b['total_retained_usd']),'Allowance arithmetic differs')
    p.require(b['old_holds_released'] is False and b['invoice_verified'] is False and b['old_unknown_resolved'] is False,'Prior hold or invoice claim changed')
    p.require(value['historical_preservation']=={'accepted_category_reviews':15,'attempted_category_reviews':32,'paired_numeric_answers':5,'attempted_numeric_answers':16,'observation_only_variants':4,'ambiguous_pairs_adopted':0,'original_unknown_parent_hold_usd':'5.00'},'Historical category/symptom evidence changed')
    return deepcopy(value)

def build():
    raw=(ROOT/SOURCE).read_bytes();p.require(hashlib.sha256(raw).hexdigest()==SOURCE_SHA,'Closed category projection changed')
    return validate(json.loads(raw))

def render(value,language='en'):
    zh=language=='zh-Hans'
    title='## 新类别诊断批次：独立结项' if zh else '## New category diagnostic: separate verified closeout'
    notice=('本段仅报告新四个版本；下面保留的准备包及旧结项是带日期的历史记录，不能把其零采集或旧余额当作当前状态。没有补写旧评分。' if zh else
            'This section reports only the four new variants. The preparation packet and earlier closeouts below are dated history; their uncollected counts and prior balances are not the current state. No old score was backfilled.')
    return '\n'.join([title,'',notice,'',analysis.render(value['analysis'],value['budget'],language),'',
        ('原有15/32评审通过、5/16配对成绩、4个只观察版本和两组未采用的含糊评分保持原样。此批不证明临床有效性或模型排名，亦不启动自动续批。' if zh else
         'Historical15/32 accepted reviews,5/16 paired scores, four observation-only variants and both unadopted ambiguous pairs remain unchanged. This panel establishes neither clinical validity nor model ranking and starts no successor.'),''])
