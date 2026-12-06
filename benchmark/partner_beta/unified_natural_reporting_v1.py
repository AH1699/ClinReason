"""Portable saved-data inventory; no judge, candidate or admission operations."""
from collections import Counter
from pathlib import Path
import hashlib
import json
from .unified_scoring_design_v1 import require

ROOT = Path(__file__).resolve().parents[2]
SOURCE = 'data/projections/unified_natural_inventory_v1.json'
SOURCE_SHA = 'c5ba077c5c68048a88a0ea64caca931b61a43f778d5639294c14c2b4b2ea9a18'


def analyze(value):
    answers = value['saved_answer_rows']; material = value['material']; rows = material['rows']
    require(len({a['source'] for a in answers}) == len(answers), 'Duplicate candidate record')
    require(len(answers) == value['candidate_answers'] == 104, 'Candidate inventory count mismatch')
    for a in answers:
        w = a['prior_target_witness']; identity = w['identity']
        require(a['eligibility'] == 'excluded_prior_request_exposure' and a['dispatch_authorized'] is False,
                'Consumed answer cannot become eligible')
        require(identity['role'] == 'judge' and identity['family'] == a['family'] and
                identity['language'] == a['language'] and identity['stage'] == a['stage'] and
                ('__'+a['model']+'__'+a['stage']) in identity['job_id'], 'Prior target identity mismatch')
    slots = [(r['family_id'],r['language'],r['stage']) for r in rows]
    require(len(set(slots)) == len(slots), 'Duplicate material slot')
    units = [u for r in rows for u in r['requirements']]
    require(len(units) == material['criterion_language_slots'] == 84, 'Changed planned denominator')
    require(all(u['unified_score'] is None and u['planned_judges']==2 for u in units), 'Inventory is not a grade')
    reviewable = sum(u['development_five_levels_available'] for u in units)
    require(reviewable==material['five_level_development_slots']==10 and
            material['unreviewable_observations']==2*(len(units)-reviewable), 'Unresolved criteria omitted')
    require(material['overall_score'] is None and all(v is None for v in material['category_scores'].values()),
            'Incomplete material has no aggregate score')
    require(value['provider_requests']==0 and material['live_dispatch_ready'] is False and
            material['mixed_level_adopted'] is False, 'Offline inventory cannot authorize dispatch or new scales')
    groups = {}
    for group in material['category_scores']:
        selected = [r for r in rows if r['group']==group]
        families = {r['family_id'] for r in selected}
        for family in families:
            require({r['language'] for r in selected if r['family_id']==family}=={'en','zh-Hans'}, 'Language missing')
        group_units = [u for r in selected for u in r['requirements']]
        groups[group] = {'families':len(families),'criterion_language_slots':len(group_units),
                         'five_level_development_slots':sum(u['development_five_levels_available'] for u in group_units),
                         'category_score':None}
    require(len(groups)==6, 'Six groups must remain planned')
    return {'saved_candidates':len(answers), 'eligible_saved_candidates':0,
        'candidate_counts_by_model':dict(Counter(a['model'] for a in answers)),
        'candidate_counts_by_language':dict(Counter(a['language'] for a in answers)),
        'groups':groups,'planned_judge_observations':168,'unreviewable_observations':148,
        'new_measured_observations':0,'historical_regrading':False}


def build():
    raw=(ROOT/SOURCE).read_bytes()
    require(hashlib.sha256(raw).hexdigest()==SOURCE_SHA, 'Saved inventory projection changed')
    value=json.loads(raw); value['analysis']=analyze(value)
    return value


def render(value,language='en'):
    analyze(value)
    if language=='zh-Hans':
        return ('## 自然回答与六类材料盘点\n\n已核对的104份真实模型回答都曾作为评审对象发送，'
                '本轮可复用数量为0；另24条只有账本记录、来源不够明确的条目继续排除。'
                '旧请求中的分块回答已按原顺序拼接核查，不能把普通全文搜索未命中当作未发送。\n\n'
                '材料目录涵盖六类任务、九个病例家族、18个中英版本。84个要求／语言单元中，'
                '10个已有可用于开发测试的五档描述；其余74个仍未解决。因此168个计划评审观察中，'
                '148个暂不能进行数值评审，类别与总分继续留空。这是材料目录，不是新测得的成绩。\n\n'
                '下一步需用经过历史查重的全新模型／病例组合采集回答，并保留同模型前后轮对话关系。'
                '没有新调用或预留；最近闭合账本仍为预留2.50美元、可用97.50美元。三档／二元方案仍待定。\n\n')
    return ('## Natural-answer eligibility and six-group material\n\nAll 104 source-verified natural answers were '
            'already targets in prior judge requests: zero eligible saved answers for this panel. Another 24 ledger-only '
            'records remain excluded. Ordered transcript chunks are reconstructed; a plain-text no-match cannot clear reuse.\n\n'
            'The six-group catalog contains nine families and 18 bilingual variants. Of 84 criterion-language slots, '
            '10 have existing development five-level descriptions and 74 remain unresolved. This retains 168 planned '
            'judge observations, including 148 unreviewable observations; category and overall remain missing. '
            'This is material inventory, not new model performance.\n\n'
            'Next: collect genuinely new answers under history-screened model/case identities, preserving same-model '
            'initial/update lineage. No new calls or reservations. Last closed budget remains $2.50 retained/$97.50 available; '
            'the mixed-level proposal remains pending.\n\n')
