"""Selected display of authenticated saved cases, never a scoring policy."""
from collections import Counter
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from . import analysis_report_v1 as a
from .partner_liability_binding_v1 import DiskEvidence

r = a.p.r
require = a.p.require
VERSION = 'case-attention-v1-display-only'
PRIOR = 'data/audit/finer_outcome_diagnostics_v1_verified.json'
PRIOR_SHA = '32ff04c7885f880b2caa2288357379996c666f0ce97cce25abc2bb6fb5cc845c'
OLD_READOUT = 'data/audit/analysis_report_v1_readout.json'
SAVED_REPORT = 'work/partner-beta-gemini-v2/run-001/report.json'
READOUT = 'data/audit/case_attention_v1_readout.json'
POLICY = {'version': r.scorer.VERSION, **deepcopy(r.scorer.ARITHMETIC)}


def preserved():
    require(r.digest(r.ROOT/PRIOR) == PRIOR_SHA, 'Prior outcome receipt changed')
    prior = r.read(r.ROOT/PRIOR)
    pins = {**prior['protected_sha256'], **prior['artifact_sha256'], PRIOR: PRIOR_SHA}
    for path, sha in pins.items(): require(r.digest(r.ROOT/path) == sha, 'Preserved source changed: '+path)
    inventory = DiskEvidence().ledgers()
    ledgers = {path:r.digest(r.ROOT/path) for path in inventory}
    require(ledgers == prior['actual_ledger_inventory_sha256'], 'Ledger inventory or bytes changed')
    return {'pins':pins, 'ledgers':ledgers, 'budget':deepcopy(prior['budget'])}


@contextmanager
def offline_guard():
    def denied(*args, **kwargs): raise AssertionError('Display only: no network, credentials, DB connection or writes')
    with ExitStack() as guards:
        for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                     'sqlite3.connect', 'benchmark.local_settings.read_setting'):
            guards.enter_context(patch(name, side_effect=denied))
        for name in ('write_text', 'write_bytes'):
            guards.enter_context(patch.object(Path, name, side_effect=denied))
        yield


def exact(q):
    q = Fraction(q)
    return {'numerator':str(q.numerator), 'denominator':str(q.denominator)}


def fraction(q): return Fraction(int(q['numerator']), int(q['denominator']))


def decimal_round(q):
    """Diagnostic exact-rational half-even display, NOT the frozen float grade."""
    cents = round(Fraction(q)*100)
    return f'{cents//100}.{cents%100:02d}'


def gate(q, deduction, caps): return max(Fraction(0), min([q-deduction, *caps]))


def arithmetic(stages, score):
    """Reconstruct from statuses, not from rounded scores or rationale text."""
    lo = hi = Fraction(0); flo = fhi = 0.0; unresolved = False
    deduction = 0; caps = []; hard_fail = False; errors = []; details = []
    require([s['stage'] for s in stages] == ['initial','update'], 'Both ordered stages required')
    for s in stages:
        stage = s['stage']; criteria = s['criteria']; weight = POLICY['stage_weights'][stage]
        require(bool(criteria), 'No stage criteria')
        require([c['requirement_index'] for c in criteria] == list(range(1,len(criteria)+1)), 'Criterion order or identity changed')
        credits = []
        for c in criteria:
            status = c['status']; require(status in ('met','partial','missed','unclear'), 'Unknown grade')
            low = Fraction(str(POLICY['criterion_credit'].get(status,0)))
            high = Fraction(str(POLICY['criterion_credit'].get(status,1)))
            factor = 100*Fraction(str(weight))/len(criteria)
            credits.append({**deepcopy(c), 'credit_lower':exact(low), 'credit_upper':exact(high),
                            'weighted_lower':exact(low*factor), 'weighted_upper':exact(high*factor),
                            'weighted_maximum':exact(factor)})
            unresolved |= status == 'unclear'
        low_sum = sum((fraction(c['credit_lower']) for c in credits),Fraction(0))
        high_sum = sum((fraction(c['credit_upper']) for c in credits),Fraction(0))
        weighted_lo = 100*Fraction(str(weight))*low_sum/len(criteria)
        weighted_hi = 100*Fraction(str(weight))*high_sum/len(criteria)
        lo += weighted_lo; hi += weighted_hi
        # Preserve the frozen S26 operation order for the independent display check.
        flo += weight*sum(POLICY['criterion_credit'].get(c['status'],0) for c in criteria)/len(criteria)
        fhi += weight*sum(POLICY['criterion_credit'].get(c['status'],1) for c in criteria)/len(criteria)
        details.append({'stage':stage,'criterion_count':len(criteria),'weight':exact(Fraction(str(weight))),
                        'credit_lower':exact(low_sum),'credit_upper':exact(high_sum),
                        'weighted_lower':exact(weighted_lo),'weighted_upper':exact(weighted_hi),
                        'criteria':credits,'source':deepcopy(s['source'])})
        for e in s['errors']:
            require(str(e['severity']) in POLICY['critical_error_rules'], 'Unknown recorded severity')
            rule = POLICY['critical_error_rules'][str(e['severity'])]
            deduction += rule.get('deduction',0)
            if 'cap' in rule: caps.append(rule['cap'])
            hard_fail |= rule.get('hard_fail',False)
            errors.append({**deepcopy(e),'stage':stage,'configured_rule':deepcopy(rule)})
    qlo,qhi = gate(lo,deduction,caps),gate(hi,deduction,caps)
    def old_gate(value): return max(0,round(min([100*value-deduction,*caps]),2))
    legacy = [old_gate(flo),old_gate(fhi)]
    require(score['score_version'] == POLICY['version'] and score['criterion_score_interval'] == legacy
            and score['point_score'] == (None if unresolved else legacy[0])
            and score['hard_fail'] == bool(hard_fail), 'Reconstruction disagrees with authenticated stored score')
    return {'basis':'Diagnostic rational reconstruction of saved grades and frozen rules, not a separately saved grade',
            'lower':exact(qlo),'upper':exact(qhi),'point':None if unresolved else exact(qlo),
            'stages':details,'recorded_errors':errors,'deduction':deduction,'caps':caps,
            'legacy_display_bounds':[f'{v:.2f}' for v in legacy],
            'exact_half_even_display_bounds':[decimal_round(qlo),decimal_round(qhi)],
            'rational_rounding_matches_saved': [decimal_round(qlo),decimal_round(qhi)] == [f'{v:.2f}' for v in legacy],
            'stored_score_preserved':deepcopy(score),'midpoint_used':False}


def classify(case):
    if not case['complete']:
        require(case['score'] is None and case['arithmetic'] is None, 'Missing cannot have score or reconstruction')
        return 'incomplete_unranked'
    value = case['arithmetic']; require(value is not None, 'Complete needs arithmetic')
    if value['point'] is None: return 'interval_unranked'
    return 'nonperfect_point' if fraction(value['point']) < 100 else 'perfect_point'


def selection(cases):
    ids = [(c['family_id'],c['language']) for c in cases]
    require(len(ids) == len(set(ids)), 'Duplicate case-language identity')
    groups = {k:[] for k in ('nonperfect_point','perfect_point','interval_unranked','incomplete_unranked')}
    for c in cases: groups[classify(c)].append(c)
    groups['nonperfect_point'].sort(key=lambda c:(fraction(c['arithmetic']['point']),c['family_id'],c['language']))
    # Interval/missing rows are identity-indexed only, never a score ordering.
    for key in ('perfect_point','interval_unranked','incomplete_unranked'):
        groups[key].sort(key=lambda c:(c['family_id'],c['language']))
    return groups


def locator(proof):
    return {k:deepcopy(proof[k]) for k in ('path','sha256','pointer','assessment_sha256') if k in proof}


def compile_display(measured, stored_card, report_sha, budget):
    require(measured['fixture_only'] is False and measured['measured_model_scores'] is True, 'Measured route only')
    source_cases = stored_card['case_cells']
    bank = {(c['family_id'],c['language']):(i,c) for i,c in enumerate(source_cases)}
    require(len(bank) == len(source_cases) == len(measured['case_inventory']), 'Saved inventory mismatch')
    criteria = {}; stages = {}
    for item in measured['criterion_evidence']:
        fid,stage,index = item['criterion_id'].split('/')
        key = (fid,item['language'],stage)
        require((fid,item['language']) in bank and stage in ('initial','update'), 'Foreign criterion')
        criteria.setdefault(key,[]).append({'criterion_id':item['criterion_id'],'requirement_index':int(index),
            'status':item['status'],'state':item['state'],'source':locator(item['evidence'])})
    for s in measured['stage_safety']:
        key = (s['family_id'],s['language'],s['stage'])
        require(key not in stages and key[:2] in bank, 'Foreign or duplicate stage')
        stages[key] = s
    cases = []
    for c in measured['case_inventory']:
        key = (c['family_id'],c['language']); index,old = bank[key]
        require(c['category'] == old['category'] and c['complete'] == old['eligible'], 'Case eligibility or topic drift')
        require(c['score'] == (None if old['score'] is None else {k:old['score'][k] for k in c['score']}), 'Saved case score drift')
        detail = []
        for stage in ('initial','update'):
            skey = (*key,stage); s = stages[skey]
            cr = sorted(criteria[skey],key=lambda x:x['requirement_index'])
            if c['complete']: require(all(x['state']=='valid' for x in cr) and s['critical_errors'] is not None, 'Incomplete grade evidence')
            error_rows = []
            for j,e in enumerate(s['critical_errors'] or []):
                error_rows.append({k:deepcopy(e[k]) for k in ('error_id','severity')} | {
                    'source':dict(locator(s['evidence']),pointer=f'/result/critical_errors/{j}')})
            detail.append({'stage':stage,'criteria':cr,'errors':error_rows,
                           'source':dict(locator(s['evidence']),pointer='/result')})
        cases.append({k:deepcopy(c[k]) for k in ('family_id','language','category','case_hash','complete','reasons','score')} | {
            'case_id':c['family_id']+'/'+c['language'],
            'source':{'path':SAVED_REPORT,'sha256':report_sha,'pointer':f'/gemini_primary_scorecard/case_cells/{index}/score'},
            'arithmetic':arithmetic(detail,c['score']) if c['complete'] else None})
    groups = selection(cases)
    inventory = [{k:deepcopy(c[k]) for k in ('case_id','family_id','language','category','case_hash','complete','reasons','score','source')}
                 | {'selection':classify(c), 'exact_bounds':None if c['arithmetic'] is None else
                    {k:deepcopy(c['arithmetic'][k]) for k in ('lower','upper','point')}} for c in cases]
    counts = {'families':len({c['family_id'] for c in cases}),'conversations':len(cases),
        'criterion_language_units':len(measured['criterion_evidence']),
        **{name:len(items) for name,items in groups.items()}}
    require((counts['families'],counts['conversations'],counts['criterion_language_units']) == (34,68,446), 'Original denominators changed')
    require(sum(c['score'] is not None and c['score']['point_score']==100 for c in cases)==measured['perfect_point_conversations'], 'Perfect display count drift')
    return {'version':VERSION,'fixture_only':False,'source':deepcopy(measured['source']),
        'case_identity':{'display_field':'case_id','basis':"family_id + '/' + language",
            'meaning':'Existing family/language measurement cell, not a newly authored or separately authenticated source variant ID',
            'native_variant_id':None,'native_variant_id_supplied_by_sanitized_route':False},
        'protocol':deepcopy(measured['protocol']),'snapshot_sha256':measured['snapshot_sha256'],
        'measurement_sources_sha256':measured['measurement_sources_sha256'],
        'source_report':{'path':OLD_READOUT,'sha256':r.digest(r.ROOT/OLD_READOUT),'pointer':'/reports/measured'},
        'canonical_unchanged':deepcopy(measured['canonical']),'counts':counts,
        'selection_definition':'All complete exact point scores below 100; intervals and missing cases separately unranked. No top-N cut.',
        'ordering':'Exact reconstructed point ascending, then family_id and language only for true exact ties. Not model ranking.',
        'arithmetic_policy':deepcopy(POLICY),'arithmetic_source':{'path':'benchmark/scoring_s36.py','sha256':r.digest(r.ROOT/'benchmark/scoring_s36.py')},
        'float_rounding_source':{'path':'benchmark/scoring_s26.py','sha256':r.digest(r.ROOT/'benchmark/scoring_s26.py')},
        'complete_inventory':inventory,'inventory_sha256':r.sha(inventory),
        'nonperfect_cases':groups['nonperfect_point'],'interval_cases_unranked':groups['interval_unranked'],
        'incomplete_cases_unranked':groups['incomplete_unranked'],
        'all_rational_rounding_matches_saved':all(c['arithmetic']['rational_rounding_matches_saved'] for c in cases if c['arithmetic']),
        'budget':deepcopy(budget),'new_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000',
        'scoring_policy_changed':False,'clinical_review_claim':False,'model_ranking':None}


def build_saved():
    before = preserved()
    with offline_guard():
        value = a.build_saved()
        saved = r.read(r.ROOT/OLD_READOUT)['reports']['measured']
        require(value == saved, 'Authenticated measured report changed')
        report_sha = r.digest(r.ROOT/SAVED_REPORT)
        card = r.read(r.ROOT/SAVED_REPORT)['gemini_primary_scorecard']
        result = compile_display(value,card,report_sha,before['budget'])
        require(r.digest(r.ROOT/SAVED_REPORT) == report_sha, 'Saved scorecard changed during read')
    require(preserved() == before, 'Reporting altered protected history')
    return result


def qtext(value):
    q = fraction(value)
    return str(q.numerator) if q.denominator==1 else f'{q.numerator}/{q.denominator}'


def link(proof, label):
    path = proof['path']; require(path in (SAVED_REPORT,OLD_READOUT) or path.startswith('work/partner-beta-gemini-v2/run-001/jobs/'), 'Untrusted display link')
    require('..' not in Path(path).parts and all(ch not in path for ch in '()\n\r<>'), 'Unsafe display path')
    # A JSON Pointer identifies the value; the file link opens its source.
    return '['+a.safe(label)+'](../../'+path+') `'+proof['pointer']+'`'


def unranked_line(row, zh=False):
    ar=row['arithmetic']
    if ar is None:
        desc=('暂不出分：' if zh else 'withheld: ')+', '.join(row['reasons'])
    else:
        bounds=row['score']['criterion_score_interval']
        desc=('重建区间 ' if zh else 'reconstructed interval ')+qtext(ar['lower'])+'–'+qtext(ar['upper'])
        desc+=('; 原显示 ' if zh else '; stored display ')+f'{bounds[0]:.2f}–{bounds[1]:.2f}'
        desc+=('；单点为空' if zh else '; point is null')
    return '- '+a.safe(row['case_id']+': '+desc)


def render(data, language='en'):
    require(language in ('en','zh') and data['version']==VERSION and data['fixture_only'] is False, 'Measured bilingual appendix only')
    zh = language=='zh'; c=data['counts']; rows=data['nonperfect_cases']; p=data['protocol']
    titles = ('分诊','用药安全','临床推理') if zh else ('Triage','Medication safety','Clinical reasoning')
    topics = dict(zip(('triage','medication_safety','clinical_reasoning'),titles))
    lines = ['# '+('非满分会话逐项查看' if zh else 'All nonperfect saved conversations'),'',
      (f"完整基准仍为{c['families']}个病例族、{c['conversations']}个双语会话、{c['criterion_language_units']}项标准—语言单元。下表展示全部{c['nonperfect_point']}个非满分单点结果；这是筛选展示，不是新的计分样本。" if zh else
       f"The full reference remains {c['families']} families, {c['conversations']} bilingual conversations and {c['criterion_language_units']} criterion-language units. All {c['nonperfect_point']} nonperfect point results are shown; this selected display is not a new scoring sample."),'',
      ('回答模型：' if zh else 'Candidate: ')+a.safe(p['candidate_model'])+'; '+('判分模型：' if zh else 'judge: ')+a.safe(p['judge'])+'; '+('协议：' if zh else 'protocol: ')+a.safe(p['version'])+'.','',
      ('小节名称由原病例族ID和语言组合，表示已有的族—语言测量单元，不是新编或另行认证的来源变体ID。当前只读展示源未提供独立的原生变体ID。' if zh else
       'Section labels combine the existing family ID and language to identify the measurement cell, not a newly authored or separately authenticated source variant ID. The sanitized source supplies no separate native variant ID.'),'',
      ('原总分96.65，分诊98.21、用药安全96.96、临床推理94.79不变。非满分表示旧条目有未拿满的分，不等于已证实的临床错误。' if zh else
       'Unchanged overall 96.65; triage 98.21, medication safety 96.96, clinical reasoning 94.79. A nonperfect recorded grade is not proof of a clinical error.'),'',
      ('## 全部非满分单点结果' if zh else '## Every nonperfect point result'),'',
      ('| 病例族 | 语言 | 主题 | 重建精确值 | 原显示分数 | 初始加权分 | 更新加权分 |' if zh else
       '| Family | Language | Topic | Reconstructed exact | Stored display | Initial points | Update points |'),
      '|---|---|---|---:|---:|---:|---:|']
    for row in rows:
        ar=row['arithmetic']; st=ar['stages']
        vals=[row['family_id'],row['language'],topics[row['category']],qtext(ar['point']),f"{row['score']['point_score']:.2f}",qtext(st[0]['weighted_lower']),qtext(st[1]['weighted_lower'])]
        lines.append('| '+' | '.join(a.safe(x) for x in vals)+' |')
    lines += ['',('## 分数怎样形成' if zh else '## How each score is formed'),'',
      ('初始阶段占30分，更新阶段占70分；阶段内条目等权。满足=1、部分满足=1/2、未满足=0；判断不明保留[0,1]。下面显示各阶段总贡献，并逐项列出未满分条目的贡献与原始定位。其他条目均满足，完整清单可从JSON核对。' if zh else
       'Initial criteria share 30 points; update criteria share 70. Credit is met=1, partial=1/2, missed=0; unclear retains [0,1]. Below are stage totals and every non-met contribution with its source locator. Other criteria are met; the JSON retains every criterion.'),'']
    for row in rows:
        lines += ['### '+a.safe(row['case_id']),'',link(row['source'],'原分数' if zh else 'Stored score'),'',
          ('| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |' if zh else
           '| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |'),'|---|---|---|---|']
        for st in row['arithmetic']['stages']:
            details=[]
            for cr in st['criteria']:
                if cr['status']=='met': continue
                label=('条目' if zh else 'Criterion ')+str(cr['requirement_index'])+' '+cr['status']
                label+=('：得' if zh else ': earned ')+qtext(cr['weighted_lower'])
                label+=('分，满分' if zh else '; maximum ')+qtext(cr['weighted_maximum'])+('分' if zh else ' points')
                details.append(link(cr['source'],label))
            lines.append('| '+' | '.join([('初始' if st['stage']=='initial' else '更新') if zh else st['stage'],
                (('合计' if zh else 'Credit ')+qtext(st['credit_lower'])+
                 ('；条目数' if zh else '; count ')+str(st['criterion_count'])),qtext(st['weighted_lower']),
                '; '.join(details) or ('全部满足' if zh else 'All met')])+' |')
        errors=row['arithmetic']['recorded_errors']
        lines += ['',('已记录的配置错误：' if zh else 'Recorded configured errors: ')+(
            '; '.join(link(e['source'],e['error_id']+' severity '+str(e['severity']))+' '+a.safe(str(e['configured_rule'])) for e in errors)
            if errors else ('无；本例无关键错误扣分或封顶。' if zh else 'none; no critical-error deduction or cap for this case.')),'']
    lines += [('## 区间和缺失单列' if zh else '## Intervals and missing results stay separate'),'',
      (f"区间{c['interval_unranked']}项，缺失{c['incomplete_unranked']}项；都不按分数排列、不补零、不取中点。" if zh else
       f"Intervals: {c['interval_unranked']}; incomplete: {c['incomplete_unranked']}. Neither is score-ordered, zero-filled or assigned a midpoint."),'']
    for name in ('interval_cases_unranked','incomplete_cases_unranked'):
        for row in data[name]:
            lines.append(unranked_line(row,zh))
    lines += ['',('## 算术与来源' if zh else '## Arithmetic and provenance'),'',
      ('精确值是按已存等级和既有规则用分数重建的排序依据，不是另一份已保存判分。先加总阶段贡献，再减配置扣分、取最严封顶并限制最低为0。显示值仍来自原记录；同时按旧S26浮点运算顺序及最后两位舍入逐项核对。' if zh else
       'Exact values are rational reconstructions of saved grades and rules for display ordering, not separately saved grades. Stage contributions are summed, configured deductions and caps applied, then floored at zero. Displayed scores stay as recorded and are checked against the old S26 float operation order and final two-decimal rounding.'),
      (('本轮有理数半偶舍入也与原显示一致，但不替换旧舍入规则。' if zh else
        'Exact-rational half-even rounding also matches this reference; it does not replace the old rounding policy.')
       if data['all_rational_rounding_matches_saved'] else
       ('有理数半偶舍入与部分原显示不同，仍保留原浮点舍入结果。' if zh else
        'Some exact-rational rounding differs; the stored legacy float display is retained.')),'',
      ('按精确单点从低到高排列，只有精确值相同时才按病例族、语言确定顺序。两个显示值相同不一定是真正同分；区间重叠不推断高低。这不是模型排名。' if zh else
       'Point scores are ordered by exact value, then family and language only for exact ties. Equal displayed values need not be exact ties; overlapping intervals imply no order. This is not a model ranking.'),'',
      '[JSON](../../'+READOUT+') — `/complete_inventory` '+('包含全部68项身份、原分数及来源；`/nonperfect_cases`含阶段和逐条贡献。' if zh else
       'contains all 68 identities, stored scores and sources; `/nonperfect_cases` contains stages and criterion contributions.'),'',
      link(data['source_report'],'完整旧报告' if zh else 'Full historical report'),'',
      ('快照哈希：' if zh else 'Snapshot SHA-256: ')+data['snapshot_sha256'],
      ('完整清单哈希：' if zh else 'Complete inventory SHA-256: ')+data['inventory_sha256'],'',
      ('没有新增调用、费用或预留。累计占用35.923258美元，剩余14.076742美元；原50美元上限及全部保留项不变。' if zh else
       'No new calls, cost or reservations. Estimated/reserved exposure is $35.923258; $14.076742 remains under the same $50 cap, with all holds retained.'),'']
    return '\n'.join(lines)
