"""Read-only full-panel mapping and saved-result diagnostic integration.

Prints JSON or a bilingual Markdown view. Does not write ledgers or artifacts,
request credentials, regrade responses, or enable a provider/production path.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from benchmark.partner_beta import full_panel_dimensions_v1 as d
from scripts.atomic_operator_v1 import preservation
from scripts.partner_beta_evidence import tree_hash
from scripts.partner_beta_handoff_summary_v1 import checked

ROOT=d.runner.ROOT
RECEIPT='data/audit/gemini_primary_v2_closeout.json'
RECEIPT_SHA='e0ec620b37a422b22e3f0849bce2cc01c66c090f43d38490c5c68628ea1164fc'
DIRECTORY='work/partner-beta-gemini-v2/run-001'


def saved_inputs():
    """Bind to the closed verified tree; ignore no rejection or old protocol."""
    seal=checked(ROOT/RECEIPT,RECEIPT_SHA)
    directory=ROOT/DIRECTORY
    before=tree_hash(directory)
    d.require({'files':before[0],'sha256':before[1]}==seal['run_tree'],'Closed measured tree changed')
    m=d.runner.read(directory/'manifest.json');saved=d.runner.read(directory/'report.json')
    d.require(saved['fixture_only'] is False and saved['terminal_reason'] is not None
              and saved['budget']['meta']['closed']=='true','Closed measured evidence required')
    card=deepcopy(saved['gemini_primary_scorecard'])
    d.require(card['headline']==seal['headline'] and card['categories']==seal['categories'],'Canonical scores changed')
    records=[];stages=[];seen=set();rejections=[]
    for file in sorted((directory/'jobs').glob('*/outcome.json')):
        o=d.runner.read(file);row=m['rows'][o['slot']]
        if row['kind']!='judge_first':continue
        if o['status']!='accepted':
            rejections.append({'path':str(file.relative_to(ROOT)),'sha256':d.runner.digest(file),
                               'logical_id':o['logical_id'],'state':o['status']})
            continue
        request=d.runner.read(file.parent/'request.json');packet=request['context']['packet']
        cell=m['cells'][row['cell_id']];key=(cell['family_id'],cell['language'],row['stage'])
        d.require(key not in seen and request['row']==row and o['job_id']==row['id'],'Duplicate or mismatched accepted stage')
        d.require(packet['language']==cell['language'] and packet['scoring_stage']==row['stage'],'Stage/language drift')
        d.runner.scorer.validate(o['result'],packet)
        seen.add(key)
        provenance={'path':str(file.relative_to(ROOT)),'sha256':d.runner.digest(file),
                    'request_path':str((file.parent/'request.json').relative_to(ROOT)),
                    'request_sha256':d.runner.digest(file.parent/'request.json'),
                    'logical_id':o['logical_id'],'packet_sha256':d.runner.sha(packet),
                    'raw_sha256':o['raw_sha256']}
        for i,r in enumerate(o['result']['criterion_assessments']):
            records.append({'criterion_id':f"{cell['family_id']}/{row['stage']}/{r['requirement_index']}",
                            'language':cell['language'],'state':'valid','status':r['status'],
                            'provenance':dict(provenance,pointer=f'/result/criterion_assessments/{i}',
                                assessment_sha256=d.runner.sha(r))})
        stages.append({'family_id':cell['family_id'],'language':cell['language'],'stage':row['stage'],
                       'provenance':provenance,'critical_errors':deepcopy(o['result']['critical_errors']),
                       'independent_observations':deepcopy(o['result'].get('dimension_observations',[]))})
    d.require(len(seen)==136 and len(records)==446,'Complete saved judgment inventory changed')
    d.require(tree_hash(directory)==before,'Closed evidence changed during read')
    return {'records':records,'canonical_scorecard':card,'stage_safety':stages,
            'rejected_attempts_preserved':rejections,'closed_tree':seal['run_tree'],
            'source_receipt':RECEIPT,'source_receipt_sha256':RECEIPT_SHA,
            'protocol':saved['version'],'source':'closed_measured_Gemini_primary_v2'}


def build():
    before=preservation()
    mapping=d.build_mapping();d.validate_mapping(mapping)
    source=saved_inputs()
    diagnostic=d.diagnostic(mapping,source['records'])
    after=preservation();d.require(before==after,'History or budget changed')
    return {'version':d.VERSION,'mapping':mapping,'diagnostic':diagnostic,
        'canonical':{k:v for k,v in source.items() if k!='records'},
        'budget':before['prior']['real_budget'],'preservation_sha256':d.runner.sha(after),
        'new_provider_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000',
        'minimum_coverage_policy':None,'canonical_scoring_changed':False,
        'comparison':{'status':'no_second_same_protocol_measured_model', 'rank':None,
                      'dimension_comparison_eligibility':None},
        'source_sha256':{p:d.runner.digest(ROOT/p) for p in
            ('benchmark/partner_beta/full_panel_dimensions_v1.py','scripts/full_panel_dimensions_v1.py')}}


def render(view,language='en'):
    d.require(language in ('en','zh'),'Unsupported language')
    zh=language=='zh';m=view['mapping'];x=view['diagnostic'];c=view['canonical']['canonical_scorecard'];b=view['budget']
    names={'correctness':'事实准确','safety':'安全行动','reasoning':'证据推理','communication':'沟通行为','uncertainty':'不确定性边界'}
    lines=['# 34族质量维度：先把测量边界说清楚' if zh else '# Full-panel quality dimensions: measured scope first','',
        '这份新报告不改原评分。它把已保存的逐项判断按一个独立版本的暂定构念映射整理；不是临床认证，也不是五个新的能力分数。' if zh else
        'This additive report organizes saved criterion judgments under a separately versioned provisional construct map. It does not change canonical scores, certify clinical validity, or create five ability subscores.','',
        (f"原总分仍为{c['headline']['point_display']}，完整病例语言单元68/68。主题和语言权重不变。" if zh else
         f"Canonical overall remains {c['headline']['point_display']}, with 68/68 complete case-language units. Topic/language weights are unchanged."),'',
        '| 主题 | 原双语分数 |' if zh else '| Topic | Unchanged bilingual score |','|---|---:|']
    topics={'clinical_reasoning':('临床推理','Clinical reasoning'),'medication_safety':('用药安全','Medication safety'),'triage':('分诊','Triage')}
    for topic,v in c['categories'].items():lines.append(f"| {topics[topic][0 if zh else 1]} | {v['bilingual']['point_display']} |")
    counts=CounterSafe(m['criteria'])
    lines += ['',(f"34族共223条阶段标准，双语展开为446项。{counts['primary']}条只有一个主构念，{counts['mixed']}条含多个独立功能，不能拆分旧等级重复计分。未映射和有依据的不适用条目均为0。" if zh else
        f"34 families contain 223 stage criteria / 446 bilingual instances: {counts['primary']} single-primary and {counts['mixed']} mixed criteria. Mixed grades cannot be split or credited twice. Unmapped and source-justified nonapplicable criteria: 0."),'',
        '## 条目证据表，不是维度总分' if zh else '## Criterion evidence, not dimension scores','',
        '| 测量内容 | 计划/适用 | 有效/缺失 | 已观察条目得分 | 有效分母 | 有效条目内的得分比例 |' if zh else
        '| Construct | Planned/applicable | Valid/missing | Observed credit | Valid denominator | Conditional credit ratio |',
        '|---|---:|---:|---:|---:|---|']
    def f(z):return str(z['numerator']) if z['denominator']==1 else f"{z['numerator']}/{z['denominator']}"
    for name,item in x['dimensions'].items():
        cov=item['coverage'];num=item['credit_numerator'];ratio=item['observed_credit_ratio']
        interval=lambda z:f(z['lower']) if z['lower']==z['upper'] else f(z['lower'])+'–'+f(z['upper'])
        lines.append(f"| {names[name] if zh else name} | {cov['planned']}/{cov['applicable']} | {cov['valid']}/{cov['missing_judgments']} | {interval(num)} | {item['valid_denominator']} | {('未测量' if zh else 'Unmeasured') if ratio is None else interval(ratio)} |")
    lines += ['',('条目得分沿用原逐项等级：满足1、部分满足1/2、未满足0；判断不明保留[0,1]，不取中点。表中的比例只在已有有效判断、且只对应一种测量内容的条目内计算，旁边始终显示计划及适用分母。它没有采用原总分的阶段/主题权重，也未扣入关键错误，不能替代安全结论或正式维度分数。' if zh else
        'Credit uses the existing criterion grades: met=1, partial=1/2, missed=0, unclear=[0,1] without midpoint. The conditional ratio uses only observed single-primary items, alongside fixed planned/applicable denominators. It is not stage/topic-weighted and does not include critical-error penalties; it cannot replace safety conclusions.'),'',
        '## 什么不能据此声称' if zh else '## What this cannot establish','',
        '沟通维度没有独立可计分条目。“解释”通常是在测临床内容；允许通俗表述并不等于测了沟通能力。事实准确只有6条、不确定性只有1条，覆盖很窄。最低覆盖率、可比较性门槛和正式维度分数均未选择。' if zh else
        'Communication has no independently scored criterion. “Explain” usually measures clinical content, and plain-language equivalents do not establish communication measurement. Correctness has only six criteria and uncertainty only one. Minimum coverage, comparison eligibility and formal dimension scores remain unselected.','',
        '175条有逐项来源说明，48条只有族级来源。全部保留原文、定位及哈希；来源说明不是构念分类或临床判分的独立验证。英语和中文共享同一构念解释，不代表已完成语言等价审核。' if zh else
        '175 criteria have authored item-level source notes; 48 have family-level provenance only. Text, pointers and hashes are retained. Source notes do not independently validate construct assignments or clinical grading. A shared EN/ZH mapping is not bilingual equivalence certification.','',
        'JSON同时列出每种语言、每个阶段、每个主题的覆盖，保留全部混合项、缺失原因、原关键错误和独立复核标记。不适用须有依据；缺失与未测量不能混为一谈。当前没有第二个同协议实测模型，不能发布模型排名。' if zh else
        'JSON includes every language/stage/topic slice, mixed item, missing reason, original critical error and independent review flag. Nonapplicability needs evidence; missing and unmeasured are different states. No second same-protocol measured model exists, so no model ranking is reported.','',
        (f"本次新增调用、费用、预算预留均为0。总估算及预留仍为${b['estimated_reserved_usd']}，原$50预算剩余${b['available_usd']}；历史$23预留（包括原$5）完整保留。这是估算，不是账单。" if zh else
         f"New calls, costs and reservations: zero. Estimated/reserved exposure remains ${b['estimated_reserved_usd']}; ${b['available_usd']} remains within the original $50. All $23 historical holds, including the original $5, are retained. Estimates are not invoices.")]
    return '\n'.join(lines)+'\n'


def CounterSafe(rows):
    return {k:sum(r['mapping_state']==k for r in rows) for k in ('primary','mixed','unmapped')}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--language',choices=('en','zh','json'),default='json')
    a=p.parse_args();v=build();print(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2) if a.language=='json' else render(v,a.language))


if __name__=='__main__':main()
