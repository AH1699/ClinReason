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


def build():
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
        'paired_model_comparisons':pairs,'criterion_records':rows,'definition_sources_sha256':pins,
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


def export(value,destination,*,model=None):
    files={'report.json':json.dumps(value,ensure_ascii=False,indent=2)+'\n',
           'REPORT_EN.md':render(value,model=model),'REPORT_ZH.md':render(value,'zh-Hans',model=model)}
    path=Path(destination);path.mkdir(parents=True,exist_ok=False)
    for name,content in files.items():
        with (path/name).open('x',encoding='utf-8') as f:f.write(content)
        require((path/name).read_text()==content,'Report export differs')
    manifest={'format':FORMAT,'display_model':model,'json_full_scope':True,
              'files':{n:hashlib.sha256((path/n).read_bytes()).hexdigest() for n in files},'new_paid_calls':0}
    with (path/'manifest.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,indent=2)
    return manifest
