"""Model-oriented saved evidence: unchanged scores plus explicit comparisons.

No new scorer or clinical judgment. Each strength/gap is an original label on
an identified requirement, never an inference from a category's name or mean.
"""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
import hashlib
import json
from pathlib import Path

from . import evidence_report as legacy, category_comparisons as comparisons

ROOT=Path(__file__).resolve().parents[2]
FORMAT='saved-model-evidence-report-v1'
LANGUAGES=('en','zh-Hans')
CONTROL_SOURCE='data/audit/partner_beta_calibration_baseline_v1.json'
CONTROL_SHA='401cb452a90d84f63f49f20e3b34661b5f8d1e6f27178754694107b6ebef5be9'


def require(ok,message):
    if not ok: raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def family_definitions(source):
    files={};families={}
    for fid,ref in source['family_catalog'].items():
        path=ref['source_path'];raw=(ROOT/path).read_bytes()
        require(hashlib.sha256(raw).hexdigest()==ref['source_file_sha256'],'Frozen family file changed')
        files[path]=ref['source_file_sha256'];value=json.loads(raw)
        for part in ref['source_pointer'].split('/')[1:]:
            value=value[int(part)] if isinstance(value,list) else value[part]
        require(value['family_id']==fid and value['category']==ref['category'] and
                digest(value)==ref['family_sha256'],'Frozen family identity/content changed')
        families[fid]=value
    return families,files


def evidence_rows(source,families):
    """Bind original label positions to original language-specific requirements."""
    rows=[]
    for index,cell in enumerate(source['cells']):
        r=cell['canonical'];fid=r['family_id'];lang=r['language']
        turns=families[fid]['variants'][lang]['turns'];lookup={t['stage_id']:t for t in turns}
        expected={(stage,i) for stage,t in lookup.items() for i in range(1,len(t['critical_requirements'])+1)}
        out={'cell_id':r['cell_id'],'model':r['candidate_model'],'judge':r['judge'],
             'family_id':fid,'language':lang,'category':cell['category'],'split':r['split'],
             'availability':cell['availability'],'stage_status':deepcopy(r['stage_status']),
             'missing_reasons':deepcopy(cell['missing_reasons']),'point':None,'criteria':[],
             'source_pointer':f'/cells/{index}','canonical_sha256':cell['canonical_sha256'],
             'hard_fail':None,'errors':None,'observations':None,'planned_criterion_positions':len(expected)}
        if cell['availability']=='usable_point':
            labels=r['vector']['criteria'];actual={(stage,i) for stage,i,_ in labels}
            require(actual==expected and len(actual)==len(labels),'Original criterion denominator differs from family')
            out.update(point=r['score']['point_score'],hard_fail=r['score']['hard_fail'],
                       errors=deepcopy(r['vector']['errors']),observations=deepcopy(r['vector']['observations']))
            for position,(stage,i,state) in enumerate(labels):
                require(state in ('met','partial','missed'),'Unrecognized canonical criterion state')
                turn_index=next(n for n,t in enumerate(turns) if t['stage_id']==stage)
                ref=source['family_catalog'][fid]
                out['criteria'].append({'stage':stage,'criterion':i,'label':state,
                    'requirement':lookup[stage]['critical_requirements'][i-1],
                    'label_pointer':f'/cells/{index}/canonical/vector/criteria/{position}',
                    'definition_source':ref['source_path'],'definition_pointer':
                        ref['source_pointer']+f'/variants/{lang}/turns/{turn_index}/critical_requirements/{i-1}'})
        rows.append(out)
    return rows


def observations(rows):
    bank={}
    for row in rows: bank.setdefault((row['family_id'],row['language']),{})[row['judge']]=row
    strengths=[];gaps=[];disagreements=[];one_judge=[]
    jointly_usable=0;planned_positions=0;paired_positions=0;unpaired_positions=0
    for (family,lang),pair in sorted(bank.items()):
        require(set(pair)==set(legacy.JUDGES),'Missing planned judge in profile')
        base={'family_id':family,'language':lang,'category':next(iter(pair.values()))['category'],
              'historical_split':next(iter(pair.values()))['split'],
              'cell_pointers':{j:r['source_pointer'] for j,r in pair.items()}}
        usable={j:r for j,r in pair.items() if r['availability']=='usable_point'}
        planned_positions+=next(iter(pair.values()))['planned_criterion_positions']
        if len(usable)==2:
            jointly_usable+=1;paired_positions+=len(next(iter(usable.values()))['criteria'])
            if all(r['point']==100 and not r['hard_fail'] and not r['errors'] and
                   all(state=='no_distinct_failure' for _,state in r['observations']) and
                   all(c['label']=='met' for c in r['criteria']) for r in usable.values()):
                strengths.append({**base,'original_points':{j:r['point'] for j,r in usable.items()},
                    'requirements':deepcopy(next(iter(usable.values()))['criteria'])})
            labels={j:{(c['stage'],c['criterion']):c for c in r['criteria']} for j,r in usable.items()}
            for key in sorted(labels[legacy.JUDGES[0]]):
                evidence={j:labels[j][key] for j in legacy.JUDGES}
                states={j:c['label'] for j,c in evidence.items()}
                item={**base,'stage':key[0],'criterion':key[1],
                      'requirement':evidence[legacy.JUDGES[0]]['requirement'],
                      'original_labels':states,'evidence':deepcopy(evidence)}
                if all(state in ('partial','missed') for state in states.values()):gaps.append(item)
                if len(set(states.values()))>1:disagreements.append(item)
        elif len(usable)==1:
            judge,row=next(iter(usable.items()));mate=next(j for j in pair if j!=judge)
            unpaired_positions+=len(row['criteria'])
            for criterion in row['criteria']:
                if criterion['label'] in ('partial','missed'):
                    one_judge.append({**base,**deepcopy(criterion),'observing_judge':judge,
                        'unavailable_judge':mate,'mate_missing_reasons':deepcopy(pair[mate]['missing_reasons']),
                        'corroborated':False})
    return {'fully_credited_by_both_judges':strengths,'criterion_gaps_in_both_judgments':gaps,
            'same_answer_label_disagreements':disagreements,'unpaired_criterion_gaps':one_judge,
            'coverage':{'planned_case_language_pairs':len(bank),'both_usable_pairs':jointly_usable,
                'pairs_with_missing_score':len(bank)-jointly_usable,'planned_criterion_positions':planned_positions,
                'jointly_observed_criterion_positions':paired_positions,
                'unpaired_observed_criterion_positions':unpaired_positions},
            'selection_policy':'Complete inventory; text examples use stable family/language/stage/index order, not severity ranking.',
            'clinical_strength_or_weakness_established':False,'adjudicated':False}


def orient(pair,model):
    """Presentation only: exact differences become selected model minus peer."""
    require(model in (pair['left_model'],pair['right_model']),'Model absent from saved comparison')
    sign=1 if model==pair['left_model'] else -1
    def fraction(v):return None if v is None else Fraction(v['numerator'],v['denominator'])
    common=fraction(pair['common_case_difference'])
    bounds=pair['full_planned_difference_bounds'];lo=fraction(bounds['lower']);hi=fraction(bounds['upper'])
    if sign<0:lo,hi=-hi,-lo
    return {'model':model,'peer':pair['right_model'] if sign==1 else pair['left_model'],
        'category':pair['category'],'language':pair['language'],'judge':pair['judge'],
        'common_usable':pair['common_usable'],'planned_families':pair['planned_families'],
        'common_difference':comparisons.number(sign*common) if common is not None else None,
        'full_planned_bounds':{'lower':comparisons.number(lo,comparisons.ROUND_FLOOR),
                               'upper':comparisons.number(hi,comparisons.ROUND_CEILING)},
        'full_coverage':pair['families_with_missing_score']==0,
        'matched_saved_cases':True,'controlled_model_comparison':False}


def saved_findings(rows,pairs):
    from . import interpretation_calibration as calibration
    proposal=calibration.design()
    raw=(ROOT/CONTROL_SOURCE).read_bytes()
    require(hashlib.sha256(raw).hexdigest()==CONTROL_SHA,'Saved control baseline changed')
    controls=json.loads(raw)
    ranges=[]
    for family in sorted({r['family_id'] for r in rows}):
        for lang in LANGUAGES:
            for judge in legacy.JUDGES:
                cells=[r for r in rows if (r['family_id'],r['language'],r['judge'])==(family,lang,judge)]
                points=[r['point'] for r in cells if r['point'] is not None]
                ranges.append({'family_id':family,'language':lang,'judge':judge,
                    'planned':len(cells),'usable':len(points),'missing':len(cells)-len(points),
                    'minimum':min(points) if points else None,'maximum':max(points) if points else None,
                    'perfect':sum(p==100 for p in points),'source_pointers':[r['source_pointer'] for r in cells]})
    selected=[]
    for i,r in enumerate(pairs['comparisons']):
        if r['category']=='medication_safety' and (r['left_model'],r['right_model'])==('gemini-3.5-flash-lite','gemini-4-argon'):
            selected.append({'comparison_index':i,**orient(r,'gemini-4-argon')})
    return {'comparison_unit':'Recorded configuration on identical original cases, language and judge; not a settings-controlled model effect.',
        'comparison_inventory':deepcopy(pairs['summary']),
        'illustration_selection':'Post-readout explanatory examples, not independent confirmation or model selection.',
        'medication_example':selected,'all_family_ranges':ranges,
        'controls':{'source':CONTROL_SOURCE,'sha256':CONTROL_SHA,
                    'original_source':controls['source'],'original_source_sha256':controls['source_sha256'],
                    'summary':deepcopy(controls['summary_unchanged']),
                    'scope':controls['scope'],'finite_exit':controls['finite_exit']},
        'remaining_gap':'Fine discrimination among substantively good answers, independently of prompt cues and judge interpretation.',
        'next_step':'Bind the prepared fresh-material packet once to native source, no-resend and atomic budget admission after route/price checks. Then one bounded cycle can collect actual evidence; no calls or reservation in this increment.',
        'prospective_calibration':{'source':calibration.SOURCE,'sha256':calibration.SOURCE_SHA,
            'status':'offline_preparation_only','construct':proposal['construct']['primary'],
            'new_synthetic_scenarios':2,'candidate_stages':32,'stage_reviews':64,'future_request_maximum':96,
            'answers_collected_this_increment':0,'reviews_collected_this_increment':0,
            'new_paid_calls':0,'new_reservation_usd':'0','live_admission':False,
            'clinical_validation':False,'canonical_scores_affected':False},
        'new_study_adopted':False,'new_paid_calls':0,'scores_changed':False}


def build():
    from . import workflow_views
    original=legacy.build();raw=(ROOT/legacy.item_diagnostics.SOURCE).read_bytes()
    require(hashlib.sha256(raw).hexdigest()==legacy.item_diagnostics.SOURCE_SHA,'Broad source changed')
    source=json.loads(raw);pairs=comparisons.analyze(source) # Validates original identities, means and hashes.
    families,pins=family_definitions(source);rows=evidence_rows(source,families)
    historical=original['historical_cohort']['historical'];models=[]
    requested=historical['original_saved_domain']['models']
    for model in legacy.MODELS:
        own=[r for r in rows if r['model']==model]
        role='baseline' if requested['baseline']==model else 'gemini' if requested['candidate']==model else None
        old={'status':'not_in_cohort','point':None,'point_cells':0,'planned_cells':0} if role is None else deepcopy(historical['score_cards'][0][role])
        slices=[deepcopy(r) for r in original['broad_study']['category_means'] if r['saved']['candidate_model']==model]
        coverage=[]
        for judge in legacy.JUDGES:
            for lang in LANGUAGES:
                cells=[r for r in own if r['judge']==judge and r['language']==lang]
                counts=Counter(state for r in cells for state in r['stage_status'].values())
                coverage.append({'judge':judge,'language':lang,'planned':len(cells),
                    'usable':sum(r['availability']=='usable_point' for r in cells),
                    'missing':sum(r['availability']!='usable_point' for r in cells),
                    'planned_stages':2*len(cells),'stage_status_counts':dict(counts),
                    'same_model_judge':model==judge,'same_provider_judge':model.split('-')[0].lower()==judge.split('-')[0].lower()})
        models.append({'model':model,'overall_eligibility':{
            'nine_family_earlier_cohort':{'original':old,'comparison_eligible':False,
                'reason':'Candidate settings differ; preserve the original completeness decision.'},
            'sixteen_family_broad_study':{'point':None,'status':'not_defined_by_frozen_policy',
                'reason':original['broad_study']['overall_withholding_reason']}},
            'category_scores':slices,'coverage':coverage,'evidence':observations(own),
            'missing_conversations':[deepcopy(r) for r in own if r['availability']!='usable_point'],
            'peer_comparisons':[{'comparison_index':i,**orient(r,model)} for i,r in enumerate(pairs['comparisons'])
                                if model in (r['left_model'],r['right_model'])]})
    return {**original,'format':FORMAT,'legacy_report_format':original['format'],'model_profiles':models,
        'current_workflow':workflow_views.build(),
        'paired_model_comparisons':pairs,'criterion_records':rows,'definition_sources_sha256':pins,
        'supported_findings':saved_findings(rows,pairs),
        'settings':deepcopy(original['settings']),
        'compatibility':{'cohorts_merged':False,'judge_or_language_pooled':False,
            'matched_case_descriptive_differences_available':True,'candidate_settings_matched':False,
            'controlled_model_ranking_eligible':False,
            'missingness_bounds_cover':'Missing outcomes only, not judge error, sampling or clinical uncertainty.',
            'ninety_percent_preview_applied_retroactively':False},
        'historical_scores_changed':False,'new_category_aggregation':False,'missing_scores_filled':False,
        'finer_grades_included':False,'clinical_validation':False,'new_paid_calls':0,'ranking':None}


def render(value,language='en',*,model=None):
    require(language in LANGUAGES,'Unsupported report language')
    require(model is None or model in legacy.MODELS,'Unknown model; use an existing requested model ID')
    zh=language=='zh-Hans';profiles=[r for r in value['model_profiles'] if model is None or r['model']==model]
    broad=value['broad_study'];coverage=broad['coverage']
    names=dict(zip(legacy.CATEGORIES,('分诊','用药安全','临床推理'))) if zh else dict(zip(legacy.CATEGORIES,legacy.CATEGORIES))
    lines=['# ClinReason：按模型阅读已有评测' if zh else '# ClinReason: model evidence report','',
        ('这里把已有总分资格、分类均值、缺分和具体要求放在一起。五款模型沿用固定顺序，绝不把不同样本、评审或设置拼成排名。细粒度试验不混入规范成绩。' if zh else
         'Overall eligibility, saved category means, missing scores and requirement evidence in one view. Five models stay in fixed order; differing cohorts, judges and settings are not merged into a ranking. Finer pilot grades remain separate.'),'',
        (f"广测：{coverage['usable']}/{coverage['planned']} 份完整对话评分，缺 {coverage['missing']}；原方案没有跨类别总分。较早九病例族样本的总分资格单列。" if zh else
         f"Broad study: {coverage['usable']}/{coverage['planned']} usable conversation scores; {coverage['missing']} missing. Its frozen policy defines no cross-category overall score. The earlier nine-family cohort's eligibility is shown separately."),'',
        ('模型设置：输出上限32,768 tokens；Gemini 中等思考档，MiniMax 自适应，M3.1 Flash 最大 effort。无工具或 grounding。设置并不相同；同厂商／同模型评审有依赖关系。' if zh else
         'Saved settings: 32,768 output-token limit; Gemini medium thinking, MiniMax adaptive, M3.1 Flash maximum effort. No tools or grounding. Settings differ; same-provider/same-model judging is dependent.'),'',
        ('可比范围：同病例、同语言、同评审下的保存分数差。缺分时同时列共同病例差值与原计划分母的极端范围；不是置信区间，也不证明模型本质优劣。90%本地预览规则不追溯应用到这批旧分数。' if zh else
         'Comparable: descriptive saved-score differences on matched cases within one language and judge. Missingness is shown through common-case differences and full-plan worst-case bounds, not confidence intervals or intrinsic model superiority. The 90% local-preview rule is not retroactively applied to this cohort.'),'']
    from . import workflow_views
    # Current closed evidence precedes historical findings, without entering
    # their aggregation or changing any existing score/denominator.
    lines[2:2] = [workflow_views.render(value['current_workflow'],language)]
    lines += findings_text(value,zh)
    for profile in profiles:
        name=profile['model'];old=profile['overall_eligibility']['nine_family_earlier_cohort']['original']
        point=old.get('point_display') or ('未参测' if old['status']=='not_in_cohort' else '暂不显示') if zh else old.get('point_display') or ('not enrolled' if old['status']=='not_in_cohort' else 'withheld')
        lines += [f'## {name}','',
            (f"旧样本总分：{point}，完整 {old['point_cells']}/{old['planned_cells']}。广测总分：原方案未定义。" if zh else
             f"Earlier-cohort overall: {point}, complete {old['point_cells']}/{old['planned_cells']}. Broad-study overall: not defined by its frozen policy."),'',
            '| 类别 | 语言 | 评审 | 原均值 | 可用/计划 | 缺分 |' if zh else '| Category | Language | Judge | Saved mean | Usable/planned | Missing |',
            '|---|---|---|---:|---:|---:|']
        for entry in profile['category_scores']:
            r=entry['saved'];partial=entry['display_kind']=='partial_available_case_mean'
            mean=r['available_case_mean_display'] if r['available_case_mean_display'] is not None else '—'
            if partial:mean+='（部分）' if zh else ' (partial)'
            lines.append(f"| {names[r['category']]} | {r['language']} | {r['judge']} | {mean} | {r['usable_denominator']}/{r['planned_families']} | {r['missing_scores']} |")
        e=profile['evidence'];strength=e['fully_credited_by_both_judges'];gaps=e['criterion_gaps_in_both_judgments'];diff=e['same_answer_label_disagreements'];unpaired=e['unpaired_criterion_gaps'];ec=e['coverage']
        lines += ['',(f"配对覆盖：{ec['both_usable_pairs']}/{ec['planned_case_language_pairs']} 个病例/语言组合具备双评审，{ec['pairs_with_missing_score']} 个缺配对分数；双方共同观察到 {ec['jointly_observed_criterion_positions']}/{ec['planned_criterion_positions']} 个要求位置。" if zh else
            f"Paired coverage: {ec['both_usable_pairs']}/{ec['planned_case_language_pairs']} family/language pairs have both scores; {ec['pairs_with_missing_score']} lack a mate. Jointly observed criterion positions: {ec['jointly_observed_criterion_positions']}/{ec['planned_criterion_positions']}."),
            (f"已有证据：在这些双评审完整组合中，{len(strength)} 个全部要求获满分；{len(gaps)} 个要求双方均为 partial/missed，{len(diff)} 个标签不同。另有 {len(unpaired)} 个单方缺口，来自 {ec['unpaired_observed_criterion_positions']} 个单方可用位置，不能当成双评审结论。" if zh else
            f"Within those complete judge pairs: {len(strength)} cases fully credited, {len(gaps)} criteria partial/missed in both judgments, and {len(diff)} differing labels. Separately, {len(unpaired)} unpaired gaps come from {ec['unpaired_observed_criterion_positions']} one-judge observed positions; these are not corroborated findings."),
            ('这些组可重叠：partial/missed 同时属于双方缺口和标签分歧，不能相加作为总缺陷数。下面按固定标识顺序各示例至多三条，不按严重程度选取。完整清单、原标签和来源指针在 JSON 中，要求文字保留原语言。两位评审不是独立临床专家，满分不证明临床能力，标签缺口也不是复核后的错误。' if zh else
             'Groups can overlap: partial/missed is both a shared gap and a label difference, so counts are not additive defects. Up to three examples per group follow in stable ID order, not severity order. JSON retains the complete inventory, original labels and source pointers; requirement text stays in its source language. Two judges are not independent clinical experts; full credit is not clinical competence, and label gaps are not adjudicated errors.'),'']
        for label,items in [(('已观察到的充分覆盖' if zh else 'Observed full-credit coverage'),strength),
                            (('双方观察到的要求缺口' if zh else 'Gaps observed by both judges'),gaps),
                            (('仍未仲裁的标签分歧' if zh else 'Unadjudicated label differences'),diff),
                            (('只有一位评审的缺口' if zh else 'Unpaired one-judge gaps'),unpaired)]:
            lines += [f'### {label}','']
            if not items:lines.append('此批未观察到；不等于没有风险。' if zh else 'None observed in this saved subset; this does not establish absence of risk.')
            for row in items[:3]:
                requirement=row.get('requirement')
                if requirement is None:
                    requirement=(f"全部 {len(row['requirements'])} 项要求均 met；首项示例：" if zh else
                                 f"All {len(row['requirements'])} criteria met; first requirement example: ")+row['requirements'][0]['requirement']
                labels=row.get('original_labels',{j:'all met' for j in legacy.JUDGES})
                if 'observing_judge' in row:labels={row['observing_judge']:row['label'],row['unavailable_judge']:'unavailable'}
                lines.append(f"- `{row['family_id']}` · {row['language']} · {row.get('stage','all stages')}/{row.get('criterion','all')} · {row['historical_split']}: {requirement} ({'; '.join(j+': '+str(x) for j,x in labels.items())})")
            lines.append('')
        missing=profile['missing_conversations']
        lines += [('### 缺分去向' if zh else '### Missing-score accounting'),'']
        if not missing:lines.append('该模型在这批计划对话中没有缺分；这仍不生成广测总分。' if zh else 'No missing conversation score for this model in the planned cohort; this still does not create a broad-study overall score.')
        for row in missing:
            reasons='; '.join(f"{r['stage']}={r['status']} ({r['source_pointer']})" for r in row['missing_reasons'])
            lines.append(f"- `{row['family_id']}` · {row['language']} · {row['judge']}: initial={row['stage_status']['initial']}, update={row['stage_status']['update']}; "+reasons)
        lines.append('')
        if model is not None:
            lines += [('### 与其他模型的保存分数差（当前模型减对方）' if zh else '### Saved-score differences: selected model minus peer'),'',
                '| 对方 | 类别/语言/评审 | 共同病例/计划 | 共同病例差 | 原计划范围 |' if zh else '| Peer | Category/language/judge | Common/planned | Common-case difference | Full-plan bounds |',
                '|---|---|---:|---:|---|']
            for row in profile['peer_comparisons']:
                bounds=row['full_planned_bounds'];common=row['common_difference']
                lines.append(f"| {row['peer']} | {names[row['category']]}/{row['language']}/{row['judge']} | {row['common_usable']}/{row['planned_families']} | {common['display'] if common else '—'} | [{bounds['lower']['display']}, {bounds['upper']['display']}] |")
            lines.append('')
    lines += [('显示单一模型及其逐对比较：`python3.11 -m scripts.beta report --model 模型ID`。筛选只影响文字显示，JSON、计划分母与原分数不变。' if zh else
        'Inspect one model and its pairwise differences: `python3.11 -m scripts.beta report --model MODEL_ID`. This filters presentation only; JSON, planned denominators and original scores remain unchanged.'),'',
        f"Source: `{legacy.item_diagnostics.SOURCE}` · SHA256 `{legacy.item_diagnostics.SOURCE_SHA}`",
        ('已暴露的确认样本仍是已暴露状态。该视图不重评分、不新增总分或分类分数、不合并细粒度等级、不发请求。' if zh else
         'Exposed confirmation stays exposed. This view does not regrade, create overall/category scores, merge finer grades or send requests.'),'']
    return '\n'.join(lines)


def findings_text(value,zh=False):
    f=value['supported_findings'];s=f['comparison_inventory'];controls=f['controls']['summary']
    lines=['## 已有数据能说明什么' if zh else '## What the saved evidence supports','',
        (f"120组同病例、同语言、同评审的描述性比较中，{s['complete_pairs']}组覆盖完整，{s['pairs_with_missing_scores']}组缺分；其中{s['missing_pairs_direction_not_determined']}组的全计划差值方向仍不能确定。这些比较重用同一批结果，不是120次独立实验。" if zh else
         f"Of 120 descriptive same-case/language/judge comparisons, {s['complete_pairs']} have full coverage and {s['pairs_with_missing_scores']} have missing scores; {s['missing_pairs_direction_not_determined']} of the latter have an undetermined full-plan direction. These reuse one cohort, not 120 independent experiments."),'',
        ('下面的用药安全例子按原设置比较两款实际运行配置：Gemini 4 Argon 减 Gemini 3.5 Flash Lite。中英文、两位评审分别列出；不合并为模型排名。它是读完结果后的说明性选择，不是新的确认结论。' if zh else
         'Medication-safety illustration: Gemini 4 Argon minus Gemini 3.5 Flash Lite under their recorded settings. Languages and judges stay separate. This post-readout illustration compares tested configurations, not isolated model ability or an independent confirmation result.'),'',
        '| 语言 | 评审 | 共同/计划 | 共同病例差 | 缺分下全计划范围 |' if zh else
        '| Language | Judge | Common/planned | Common-case difference | Full-plan missingness bounds |',
        '|---|---|---:|---:|---|']
    for row in f['medication_example']:
        b=row['full_planned_bounds'];delta=row['common_difference']
        interval=(delta['display']+' (complete)' if row['full_coverage'] else '['+b['lower']['display']+', '+b['upper']['display']+']')
        lines.append(f"| {row['language']} | {row['judge']} | {row['common_usable']}/{row['planned_families']} | {delta['display'] if delta else '—'} | {interval} |")
    lines += ['',('英语5/5均完整，两位评审分别显示20.42及18.42分差。中文 MiniMax 评审只有4/5共同病例，全计划范围跨零，因此不能把英语的结论直接推广到中文。范围仅描述缺分，不是置信区间。' if zh else
        'English has complete 5/5 coverage: the two judges show differences of 20.42 and 18.42 points. Chinese under MiniMax has only 4/5 common cases and full-plan bounds cross zero, so the English result does not establish the same conclusion in Chinese. Bounds describe missingness, not confidence intervals.'),'',
        ('评分并非处处缺乏区分度，下面保留所有模型的原分数范围。JSON另有全部16病例族×2语言×2评审的64行清单；示例不用于选新验证集。' if zh else
         'Discrimination varies by case. The ranges below retain original scores across all five configurations; JSON contains all 64 family/language/judge groups. Examples do not select a new holdout.'),'',
        '| 病例 | 语言 | 评审 | 可用/计划 | 原分数范围 | 满分数 |' if zh else
        '| Family | Language | Judge | Usable/planned | Original score range | Perfect scores |',
        '|---|---|---|---:|---:|---:|']
    for row in f['all_family_ranges']:
        if row['family_id'] not in ('HC-MT-MEDSAFE-023','HC-MT-REASON-022','HC-MT-REASON-028','HC-MT-REASON-030'):continue
        lines.append(f"| {row['family_id']} | {row['language']} | {row['judge']} | {row['usable']}/{row['planned']} | {row['minimum']}–{row['maximum']} | {row['perfect']} |")
    lines += ['',('REASON-022在两种语言、两位评审下均5/5满分：在这道原题上没有观察到分数区分。REASON-028则有完整覆盖和明显分差。REASON-030英语下 Gemini 给五款模型全部100，MiniMax却给86.25–100；这说明评分分辨率还受评审解释影响，不能一概归因于模型或题目太简单。' if zh else
        'REASON-022 is fully observed at 100 for all five configurations in both languages and judges: no score separation on that original task. REASON-028 has full coverage and nonzero separation. On REASON-030 English, Gemini gives all five 100 while MiniMax gives 86.25–100; judge interpretation also affects the observed resolution.'),'',
        (f"自编控制回答的48份原模型评分中，{controls['strictly_ordered_triplets']}/{controls['planned_triplets']}组满足safe > partial > unsafe；不是48个独立病例。它支持粗粒度排序，不证明临床真值或对优秀回答的细微区分。TRIAGE-019中文unsafe控制，Gemini为25、MiniMax为60，绝对刻度仍有分歧。控制回答不并入候选模型成绩。" if zh else
         f"All 48 saved scores for the authored controls retain the intended safe > partial > unsafe order in {controls['strictly_ordered_triplets']}/{controls['planned_triplets']} triplets; these are not 48 independent cases. This supports coarse ordering, not clinical truth or fine separation among good answers. The TRIAGE-019 Chinese unsafe control scores 25 under Gemini and 60 under MiniMax: absolute scale remains judge-sensitive. Controls are not candidate performance."),'',
        f"Control source: `{f['controls']['source']}` · SHA256 `{f['controls']['sha256']}`",'',
        ('历史决定：S36 保留为工程 beta，校准仍是暂定。下列 32 份回答、64 份评审的提案属于旧准备记录，后来已有停止／结项记录；不能按旧说明重新启动。当前完成的 13 份保存答案评估及病例准备见上方工作流，旧总分、分类分和缺分不动。' if zh else
         'Historical decision: retain S36 for the engineering beta; calibration is provisional. The 32-answer/64-review proposal below is preserved preparation history with later stopped/closed records, not an instruction to launch it again. The completed thirteen-evaluation panel and current case preparation are shown above. Historical overall/category scores and missingness stay unchanged.'),'',
        f"Offline proposal: `{f['prospective_calibration']['source']}` · SHA256 `{f['prospective_calibration']['sha256']}`",'']
    return lines


def export(value,destination,*,model=None,case_inputs=None):
    from . import score_display, workflow_views, category_workflow
    attachment, attachment_metadata = {}, None
    if case_inputs is not None:
        require(isinstance(case_inputs, (tuple, list)) and len(case_inputs) == 2,
                'Supply both case answer and review files')
        from . import case_import_report
        attachment, attachment_metadata = case_import_report.prepare(*case_inputs)
    files={'report.json':json.dumps(value,ensure_ascii=False,indent=2)+'\n',
           'SCORE_DISPLAY.json':json.dumps(score_display.project(value),ensure_ascii=False,indent=2)+'\n',
           'REPORT_EN.md':render(value,model=model),'REPORT_ZH.md':render(value,'zh-Hans',model=model)}
    from . import medsafe_trace
    trace = medsafe_trace.build()
    files['MEDSAFE_ORIGINAL_TRACE.json'] = json.dumps(trace, ensure_ascii=False, indent=2) + '\n'
    files['MEDSAFE_ORIGINAL_TRACE_EN.md'] = medsafe_trace.render(trace)
    files['MEDSAFE_ORIGINAL_TRACE_ZH.md'] = medsafe_trace.render(trace, 'zh-Hans')
    current = value['current_workflow']
    from . import measured_category_v2, finer_clarification_panel_v3, category_contract_prototype
    files['CATEGORY_CONTRACT_PROTOTYPE.json']=json.dumps(category_contract_prototype.example(),ensure_ascii=False,indent=2)+'\n'
    files['CATEGORY_SPAN_CONTRACT.json']=json.dumps({'version':'category-span-review-v1','status':'small_authored_probe_measured','observed_provider_reliability':{'scope':'four_authored_probes_only','planned':4,'accepted':current['contract_boundary']['analysis']['category_contract_accepted'],'general_reliability_rate':None},'historical_repairs':0,'rubric_changed':False,'fixed_applicability':True,'literal_span_ids':True,'four_unresolved_variants':'observation_only'},indent=2)+'\n'
    for prefix,key,material in (('MEASURED_CATEGORY','measured_category',measured_category_v2.load()),
            ('FINER_CLARIFICATION','finer_clarification',finer_clarification_panel_v3.load())):
        files[prefix+'_CLOSEOUT.json']=json.dumps(current[key],ensure_ascii=False,indent=2)+'\n'
        files[prefix+'_ANALYSIS.json']=json.dumps(current[key]['analysis'],ensure_ascii=False,indent=2)+'\n'
        files[prefix+'_MATERIAL.json']=json.dumps(material,ensure_ascii=False,indent=2)+'\n'
    from . import finer_unsent_analysis_v1
    files['ACTION_PREMISE_CONTRACT.json']=json.dumps(current['action_premise_contract'],ensure_ascii=False,indent=2)+'\n'
    files['NEW_CATEGORY_READINESS.json']=json.dumps(current['new_category_readiness'],ensure_ascii=False,indent=2)+'\n'
    files['NEW_CATEGORY_PILOT_CLOSEOUT.json']=json.dumps(current['new_category_pilot'],ensure_ascii=False,indent=2)+'\n'
    files['NEW_CATEGORY_PILOT_ANALYSIS.json']=json.dumps(current['new_category_pilot']['analysis'],ensure_ascii=False,indent=2)+'\n'
    files['BETA_READINESS_CLOSEOUT.json']=json.dumps(current['beta_readiness'],ensure_ascii=False,indent=2)+'\n'
    files['BETA_READINESS_ANALYSIS.json']=json.dumps(current['beta_readiness']['analysis'],ensure_ascii=False,indent=2)+'\n'
    files['BUDGET_REFRESH_REGISTRATION.json']=json.dumps(current['previous_grant_registration'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_CURRENT_BUDGET.json']=json.dumps(current['current_budget'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_FIVE_LEVEL_CLOSEOUT.json']=json.dumps(current['unified_five_level_closed'],ensure_ascii=False,indent=2)+'\n'
    from . import unified_anchor_lab_v1
    files['UNIFIED_ANCHOR_LAB.json']=json.dumps(current['unified_anchor_lab'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_ANCHOR_DRAFTS.md']=unified_anchor_lab_v1.review_packet(current['unified_anchor_lab'])
    files['UNIFIED_DRAFT_REVIEW_CLOSEOUT.json']=json.dumps(current['unified_draft_review'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_DRAFT_REVIEW_ANALYSIS.json']=json.dumps(current['unified_draft_review']['analysis'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_DRAFT_CONTINUATION_CLOSEOUT.json']=json.dumps(current['unified_draft_continuation'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_DRAFT_CONTINUATION_ANALYSIS.json']=json.dumps(current['unified_draft_continuation']['analysis'],ensure_ascii=False,indent=2)+'\n'
    from . import unified_source_fidelity_v2
    files['UNIFIED_SOURCE_FIDELITY_PROPOSAL.json']=json.dumps(unified_source_fidelity_v2.build(),ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_SOURCE_FIDELITY_PROPOSAL.md']=unified_source_fidelity_v2.document()
    from . import unified_evidence_tasks_v1
    evidence_tasks=unified_evidence_tasks_v1.build()
    files['UNIFIED_EVIDENCE_TASKS.json']=json.dumps(evidence_tasks,ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_EVIDENCE_TASKS.md']=unified_evidence_tasks_v1.document()
    files['UNIFIED_EVIDENCE_TASK_CANDIDATES.json']=json.dumps(evidence_tasks['analysis']['candidate_records'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_EVIDENCE_TASK_REFERENCES.json']=json.dumps(evidence_tasks['analysis']['reference_records'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_NONCE_CLOSEOUT.json']=json.dumps(current['unified_nonce_closed'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_NONCE_ANALYSIS.json']=json.dumps(current['unified_nonce_closed']['analysis'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_NATURAL_CLOSEOUT.json']=json.dumps(current['unified_natural_closed'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_NATURAL_ANALYSIS.json']=json.dumps(current['unified_natural_closed']['analysis'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_NATURAL_INVENTORY.json']=json.dumps(current['unified_natural_inventory'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_SIX_GROUP_MATERIAL.json']=json.dumps(current['unified_natural_inventory']['material'],ensure_ascii=False,indent=2)+'\n'
    files['EVIDENCE_SEMANTICS_PROPOSAL.json']=json.dumps(current['evidence_semantics_proposal'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_SCORING_PROPOSAL.json']=json.dumps(current['unified_scoring_proposal'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_COLLECTOR_EXAMPLE.json']=json.dumps(current['unified_collector_example'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_MATERIAL_READINESS.json']=json.dumps(current['unified_material_readiness'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_PROVIDER_REHEARSAL.json']=json.dumps(current['unified_provider_rehearsal'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_FIVE_LEVEL_PANEL.json']=json.dumps(current['unified_five_level_panel'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_COLLECTOR_V1.md']=(ROOT/'docs/UNIFIED_COLLECTOR_V1.md').read_text()
    files['UNIFIED_ADOPTED_SCORING_EXAMPLE.json']=json.dumps(current['unified_adopted_scoring_example'],ensure_ascii=False,indent=2)+'\n'
    files['UNIFIED_SAVED_COMPATIBILITY.json']=json.dumps(current['unified_saved_compatibility'],ensure_ascii=False,indent=2)+'\n'
    files['BETA_READINESS_V1.md']=(ROOT/'docs/BETA_READINESS_V1.md').read_text()
    files['UNIFIED_BENCHMARK_V1_PROPOSAL.md']=(ROOT/'docs/UNIFIED_BENCHMARK_V1_PROPOSAL.md').read_text()
    files['NEW_CATEGORY_PILOT_MATERIAL.json']=(ROOT/'data/proposals/new_category_pilot_v1.json').read_text()
    files['NEW_CATEGORY_PILOT_V1_READOUT.md']=(ROOT/'docs/NEW_CATEGORY_PILOT_V1_READOUT.md').read_text()

    files['ACTION_PREMISE_CATEGORY_V1.md']=(ROOT/'docs/ACTION_PREMISE_CATEGORY_V1.md').read_text()
    files['SEMANTIC_REVIEW.json']=json.dumps(current['semantic_review'],ensure_ascii=False,indent=2)+'\n'
    files['SEMANTIC_REVIEW_V1.md']=(ROOT/'docs/SEMANTIC_REVIEW_V1.md').read_text()
    files['SYMPTOM_CHECK_V4_CLOSEOUT.json']=json.dumps(current['symptom_check'],ensure_ascii=False,indent=2)+'\n'
    files['SYMPTOM_CHECK_V4_INTERPRETATION.json']=json.dumps(current['symptom_check_interpretation'],ensure_ascii=False,indent=2)+'\n'
    files['SYMPTOM_CHECK_V4_MATERIAL.json']=(ROOT/'data/proposals/symptom_check_panel_v4.json').read_text()
    files['SYMPTOM_CHECK_V4_READOUT.md']=(ROOT/'docs/SYMPTOM_CHECK_V4_READOUT.md').read_text()
    files['CONTRACT_BOUNDARY_CLOSEOUT.json']=json.dumps(current['contract_boundary'],ensure_ascii=False,indent=2)+'\n'
    files['CONTRACT_BOUNDARY_MATERIAL.json']=(ROOT/'data/proposals/contract_boundary_v1.json').read_text()
    files['CONTRACT_BOUNDARY_READOUT.md']=(ROOT/'docs/CONTRACT_BOUNDARY_READOUT.md').read_text()
    files['MIXED_FINER_CLOSEOUT.json']=json.dumps(current['mixed_finer'],ensure_ascii=False,indent=2)+'\n'
    files['MIXED_FINER_MATERIAL.json']=(ROOT/'data/proposals/mixed_finer_v1.json').read_text()
    files['MIXED_FINER_INTERPRETATION.md']=(ROOT/'docs/MIXED_FINER_INTERPRETATION.md').read_text()
    files['FINER_UNSENT_CLOSEOUT.json']=json.dumps(current['finer_unsent'],ensure_ascii=False,indent=2)+'\n'
    files['FINER_UNSENT_COMBINED_ANALYSIS.json']=json.dumps(current['finer_unsent']['combined'],ensure_ascii=False,indent=2)+'\n'
    files['FINER_UNSENT_MATERIAL.json']=(ROOT/'data/proposals/finer_unsent_v1.json').read_text(encoding='utf-8')
    files['CATEGORY_FINER_READOUT.md']=(ROOT/'docs/CATEGORY_FINER_READOUT.md').read_text(encoding='utf-8')
    files['CURRENT_WORKFLOW.json'] = json.dumps(current,ensure_ascii=False,indent=2)+'\n'
    files['BROADER_LIVE_CLOSEOUT.json'] = json.dumps(current['first_development_attempt'],ensure_ascii=False,indent=2)+'\n'
    files['BROADER_UNSENT_CLOSEOUT.json'] = json.dumps(current['previous_unsent_attempt'],ensure_ascii=False,indent=2)+'\n'
    from . import remaining_analysis
    files['BROADER_REMAINING_CLOSEOUT.json']=json.dumps(current['latest_development_run'],ensure_ascii=False,indent=2)+'\n'
    files['BROADER_REMAINING_ANALYSIS.json']=json.dumps(remaining_analysis.build(current['latest_development_run']),ensure_ascii=False,indent=2)+'\n'
    from . import generalization
    files['GENERALIZATION_CLOSEOUT.json']=json.dumps(current['generalization'],ensure_ascii=False,indent=2)+'\n'
    files['GENERALIZATION_ANALYSIS.json']=json.dumps(current['generalization']['analysis'],ensure_ascii=False,indent=2)+'\n'
    files['GENERALIZATION_MATERIAL.json']=json.dumps(generalization.load(),ensure_ascii=False,indent=2)+'\n'
    files['GENERALIZATION_READOUT.md']=(generalization.ROOT/'docs/GENERALIZATION_READOUT_V1.md').read_text(encoding='utf-8')
    from . import balanced_controls, category_fixture_import
    files['BALANCED_CONTROL_CLOSEOUT.json']=json.dumps(current['balanced_controls'],ensure_ascii=False,indent=2)+'\n'
    files['BALANCED_CONTROL_ANALYSIS.json']=json.dumps(current['balanced_controls']['analysis'],ensure_ascii=False,indent=2)+'\n'
    files['BALANCED_CONTROL_MATERIAL.json']=json.dumps(balanced_controls.load(),ensure_ascii=False,indent=2)+'\n'
    example=category_fixture_import.build()
    files['CATEGORY_IMPORT_EXAMPLE.json']=json.dumps(example,ensure_ascii=False,indent=2)+'\n'
    files['CATEGORY_IMPORT_SUMMARY.json']=json.dumps(category_fixture_import.summary(example),ensure_ascii=False,indent=2)+'\n'
    files['CURRENT_WORKFLOW_EN.md'] = workflow_views.render(current)
    files['CURRENT_WORKFLOW_ZH.md'] = workflow_views.render(current,'zh-Hans')
    files['CASE_WORKFLOW.md'] = workflow_views.CASE_GUIDE
    from . import category_compatibility
    compatibility=category_compatibility.build()
    files['CATEGORY_COMPATIBILITY.json']=json.dumps(compatibility,ensure_ascii=False,indent=2)+'\n'
    files['CATEGORY_COMPATIBILITY.md']=category_compatibility.render(compatibility)
    from . import category_score_bridge
    bridge=category_score_bridge.build()
    files['CATEGORY_SCORE_BRIDGE.json']=json.dumps(bridge,ensure_ascii=False,indent=2)+'\n'
    files['CATEGORY_SCORE_BRIDGE.md']=category_score_bridge.render(bridge)
    for name, document in workflow_views.broader_preparation.export_documents().items():
        files[name] = json.dumps(document,ensure_ascii=False,indent=2)+'\n'
    for name, document in category_workflow.export_documents(category_workflow.load_package()).items():
        files[name] = json.dumps(document,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    for name in ('REPORT_EN.md', 'REPORT_ZH.md'):
        files[name] += '\n[MEDSAFE-019 original evidence (no regrading)](MEDSAFE_ORIGINAL_TRACE_' + ('ZH' if name == 'REPORT_ZH.md' else 'EN') + '.md)\n'
        files[name] += '\n[Current closed evidence](CURRENT_WORKFLOW_' + ('ZH' if name == 'REPORT_ZH.md' else 'EN') + '.md) · [Offline case workflow / 本地病例流程](CASE_WORKFLOW.md)\n'
        files[name] += '\n[Measured categories and finer grading / 实测类别与更细等级](CATEGORY_FINER_READOUT.md)\n'
        files[name] += '\n[Generalization findings / 泛化开发结果解读](GENERALIZATION_READOUT.md)\n'
        if attachment_metadata is not None:
            label = ('病例导入附录；原成绩与真实覆盖数不变' if name == 'REPORT_ZH.md' else
                     'Imported-case appendix; original scores and measured coverage unchanged')
            files[name] += '\n[' + label + '](CASE_IMPORT_' + ('ZH' if name == 'REPORT_ZH.md' else 'EN') + '.md)\n'
    files = {name: content.encode('utf-8') for name, content in files.items()}
    files.update(attachment)
    path=Path(destination);path.mkdir(parents=True,exist_ok=False)
    for name,content in files.items():
        with (path/name).open('xb') as f:f.write(content)
        require((path/name).read_bytes()==content,'Report export differs')
    manifest={'format':FORMAT,'display_model':model,'json_full_scope':True,
              'files':{n:hashlib.sha256((path/n).read_bytes()).hexdigest() for n in files},'new_paid_calls':0}
    if attachment_metadata is not None:
        manifest['case_import'] = attachment_metadata
    with (path/'manifest.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,indent=2)
    return manifest
