"""Descriptive saved-item diagnostics; never calibrates or changes scores."""
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
from statistics import mean,pstdev

ROOT=Path(__file__).resolve().parents[2]
SOURCE='data/audit/s95_case_category_report.json'
SOURCE_SHA='19790fcedf26e1305d8db7c9f5a92a50bf8b75b3cb192792460505c3390e992a'


def analyze(source):
    groups=defaultdict(list);identities=set()
    for cell in source['cells']:
        record=cell['canonical'];identity=(record['cell_id'],record['judge'])
        if identity in identities:raise ValueError('Duplicate first-score cell; repeats must be analyzed separately')
        identities.add(identity)
        groups[record['family_id'],record['language'],record['judge'],record['split']].append(cell)
    items=[]
    for key,cells in sorted(groups.items()):
        categories={cell['category'] for cell in cells}
        if len(categories)!=1:raise ValueError('Mixed categories within family')
        points=[];criteria=defaultdict(Counter);versions=set();candidates=[];missing=[]
        stages=defaultdict(Counter);stage_only=Counter()
        for cell in cells:
            record=cell['canonical'];candidates.append(record['candidate_model'])
            if set(record['stage_status'])!={'initial','update'}:raise ValueError('Unexpected stage denominator')
            for stage,status in record['stage_status'].items():
                if status not in ('accepted','rejected','excluded'):raise ValueError('Unknown saved stage status')
                stages[stage][status]+=1
                if status=='accepted' and cell['availability']!='usable_point':stage_only[stage]+=1
            if cell['availability']!='usable_point':
                missing.append({'candidate_model':record['candidate_model'],'reasons':cell['missing_reasons']});continue
            score=record['score'];point=score['point_score'];versions.add(score['score_version'])
            if type(point) not in (int,float) or not 0<=point<=100:raise ValueError('Invalid usable point')
            points.append(point)
            seen=set()
            for stage,index,state in record['vector']['criteria']:
                if (stage,index) in seen or state not in ('met','partial','missed'):raise ValueError('Duplicate/unknown criterion observation')
                seen.add((stage,index));criteria[stage,index][state]+=1
        if len(versions)>1:raise ValueError('Mixed scoring versions within item')
        rows=[]
        for (stage,index),counts in sorted(criteria.items()):
            observed=sum(counts.values())
            rows.append({'stage':stage,'criterion':index,'planned_cells':len(cells),'observed':observed,
                'missing':len(cells)-observed,'counts':dict(counts),
                'coverage_basis':'complete_conversation_cells_only_not_all_accepted_stages',
                'uniform_observed_status':next(iter(counts)) if len(counts)==1 else None})
        items.append({'family_id':key[0],'category':next(iter(categories)),
            'language':key[1],'judge':key[2],'historical_split':key[3],
            'candidate_models':sorted(candidates),'planned':len(cells),'usable':len(points),'missing':len(missing),
            'mean_of_observed':mean(points) if points else None,'population_sd_of_observed':pstdev(points) if points else None,
            'perfect_observed':sum(v==100 for v in points),'perfect_share_of_observed':sum(v==100 for v in points)/len(points) if points else None,
            'all_observed_perfect':bool(points) and all(v==100 for v in points),'criteria':rows,'missing_cells':missing,
            'stage_coverage':{stage:{'planned':len(cells),'status_counts':dict(counts),
                'accepted_without_full_score':stage_only[stage]} for stage,counts in sorted(stages.items())},
            'scoring_version':next(iter(versions)) if versions else source['source']['scoring_version']})
    stage_totals=Counter();stage_only_total=0
    for item in items:
        for stage in item['stage_coverage'].values():
            stage_totals.update(stage['status_counts']);stage_only_total+=stage['accepted_without_full_score']
    category_groups=defaultdict(list)
    for item in items:category_groups[item['category'],item['language'],item['judge']].append(item)
    category_coverage=[]
    for (category,language,judge),members in sorted(category_groups.items()):
        counts=Counter();accepted_only=0
        for item in members:
            for stage in item['stage_coverage'].values():
                counts.update(stage['status_counts']);accepted_only+=stage['accepted_without_full_score']
        category_coverage.append({'category':category,'language':language,'judge':judge,
            'planned_conversations':sum(i['planned'] for i in members),
            'complete_conversations':sum(i['usable'] for i in members),
            'missing_conversation_scores':sum(i['missing'] for i in members),
            'planned_stage_judgments':sum(counts.values()),'stage_status_counts':dict(counts),
            'accepted_stages_without_full_score':accepted_only,'new_category_score':None})
    return {'version':'descriptive-item-diagnostics','source_protocol':source['source'],
        'planned':len(source['cells']),'usable':sum(i['usable'] for i in items),'missing':sum(i['missing'] for i in items),
        'stage_coverage':{'planned':2*len(source['cells']),'status_counts':dict(stage_totals),
                          'accepted_without_full_score':stage_only_total},
        'category_coverage':category_coverage,
        'items':items,'judge_and_language_pooled':False,'first_scores_only':True,'repeats_included':False,
        'settings':'Source frozen design; candidate settings may differ. Item spread is descriptive, not matched-model ranking.',
        'scope':'Exposed saved data only; historical confirmation label is not an untouched holdout.',
        'missing_is_zero':False,'scores_changed':False,'anchor_defects_inferred':False,'ranking':None,
        'minimum_detectable_difference':None,'new_paid_calls':0,
        'limitations':['Uniform or perfect observations are review flags, not proof of a defective anchor.',
            'Missing full-score cells are not reconstructed from partial stages. Stage coverage is reported separately.',
            'Criterion counts describe complete conversations only; accepted partial-stage labels require their own source trace.',
            'Small-sample spread does not establish reliability or minimum detectable differences.',
            'No target distribution, subset selection, new repeats or paid study is adopted.']}


def build():
    raw=(ROOT/SOURCE).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:raise ValueError('Saved diagnostic source changed')
    source=json.loads(raw)
    value=analyze(source);value.update(source=SOURCE,source_sha256=SOURCE_SHA)
    if (value['planned'],value['usable'],value['missing'])!=(320,293,27):raise ValueError('Saved coverage changed')
    value['paired_ceilings']=analyze_ceilings(source)
    return value


def ceiling_counts(rows):
    """Inventory counts and logical missing-outcome bounds, not new scores."""
    counts=Counter(row['ceiling_status'] for row in rows)
    both=counts['both_judges_100']
    possible=sum(row['unpaired_could_be_both_100'] for row in rows)
    paired=len(rows)-counts['unpaired']
    return {'planned_pairs':len(rows),'comparable_pairs':paired,
        **{state:counts[state] for state in ('both_judges_100','one_judge_100','neither_judge_100','unpaired')},
        'usable_scores_in_unpaired':sum(sum(p is not None for p in row['original_points'].values())
                                       for row in rows if row['ceiling_status']=='unpaired'),
        'perfect_scores_in_unpaired':sum(sum(p==100 for p in row['original_points'].values())
                                        for row in rows if row['ceiling_status']=='unpaired'),
        'observed_both_ceiling_fraction':{'numerator':both,'denominator':paired} if paired else None,
        'full_planned_both_ceiling_bounds':{
            'lower_count':both,'upper_count':both+possible,'denominator':len(rows)},
        'all_planned_both_100':bool(rows) and both==len(rows),
        'all_comparable_both_100':bool(paired) and both==paired}


def analyze_ceilings(source):
    """Use the existing same-answer pairing, keeping unpaired scores visible.

    A missing mate of a known score below 100 cannot make a *joint* ceiling.
    A missing mate of 100 (or two missing scores) leaves that event unresolved.
    These bounds never fill either missing score or change category means.
    """
    # Lazy reuse avoids a module initialization cycle. The saved report keeps
    # its existing analyze() output and historical export byte contract.
    from .evidence_report import paired_judgments
    paired=paired_judgments(source['cells'])
    records=[]
    for row in paired['records']:
        points=list(row['original_points'].values())
        if any(p is not None and (type(p) not in (int,float) or not 0<=p<=100) for p in points):
            raise ValueError('Invalid original ceiling point')
        if row['both_usable'] != all(p is not None for p in points):
            raise ValueError('Ceiling availability differs from original points')
        perfect=sum(p==100 for p in points)
        state=('unpaired' if not row['both_usable'] else
               'both_judges_100' if perfect==2 else 'one_judge_100' if perfect==1 else 'neither_judge_100')
        records.append({**row,'ceiling_status':state,
            'perfect_judges':[judge for judge,p in row['original_points'].items() if p==100],
            'unpaired_could_be_both_100':state=='unpaired' and all(p is None or p==100 for p in points)})

    def grouped(fields):
        groups=defaultdict(list)
        for row in records:groups[tuple(row[f] for f in fields)].append(row)
        return [{**dict(zip(fields,key)),**ceiling_counts(rows)} for key,rows in sorted(groups.items())]

    return {'judges':paired['judges'],'summary':ceiling_counts(records),'records':records,
        'strata':grouped(('category','language','candidate_model','historical_split')),
        'category_coverage':grouped(('category','language','historical_split')),
        'family_coverage':grouped(('category','family_id','language','historical_split')),
        'same_answer_pairing':'existing canonical first-score cell identity; no new answer/judgment joins',
        'scoring_version':source['source']['scoring_version'],
        'source_protocol':source['source'],
        'candidate_settings_matched':False,'new_category_score':None,'ranking':None,
        'clinical_validation':False,'scores_changed':False,'missing_scores_filled':False,
        'new_paid_calls':0,'reliability_estimate':None,
        'limitations':[
            'Counts describe exposed saved first-score cells, not independent trials or clinical judge accuracy.',
            'A joint ceiling is an observed lack of score separation, not proof of an easy case or defective rubric.',
            'Missing-outcome bounds are logical counts over the full planned inventory, not confidence intervals.',
            'Known non-ceiling scores exclude a joint ceiling even when the other judgment is missing.',
            'Category/language/split/candidate strata remain explicit. No judge averaging or model ranking.',
            'Candidates and judges may share providers/models. Candidate settings differ.',
            'No repeats, control arms or later one-case results are merged. Exposed confirmation is not a new holdout.']}


def family_detail(value, family, language='en'):
    """Display existing strata only; focus never changes analysis or JSON."""
    if language not in ('en', 'zh-Hans'):raise ValueError('Unsupported diagnostic language')
    items=[i for i in value['items'] if i['family_id']==family]
    if not items:raise ValueError('Unknown diagnostic family: '+str(family))
    zh=language=='zh-Hans'
    number=lambda n:'—' if n is None else f'{n:.2f}'
    lines=[f'## {family}', '',
        ('只缩小文字显示，不改分析范围或 JSON。以下均为已有首轮分数；按类别、语言、评审与历史分组分别列出。'
         '不同候选模型的设置可能不同，不把观察到的离散度当成评审可靠性或模型排名。' if zh else
         'Display focus only; full analysis and JSON are unchanged. Saved first scores remain separated by '
         'category, language, judge and historical split. Candidate settings may differ; observed spread '
         'is not judge reliability or a model ranking.'), '',
        f"S36: {value['source_protocol']['scoring_version']}; source: {value['source']}", '',
        '| 类别 / 语言 / 评审 / 分组 | 可用 / 计划 | 缺分 | 观察均分 | 观察总体标准差 | 满分 / 可用 |' if zh else
        '| Category / language / judge / split | Usable / planned | Missing | Observed mean | Observed population SD | Perfect / usable |',
        '|---|---:|---:|---:|---:|---:|']
    notes=[]
    for i in items:
        lines.append(f"| {i['category']} / {i['language']} / {i['judge']} / {i['historical_split']} | "
                     f"{i['usable']}/{i['planned']} | {i['missing']} | {number(i['mean_of_observed'])} | "
                     f"{number(i['population_sd_of_observed'])} | {i['perfect_observed']}/{i['usable']} |")
    lines+=['', ('逐条要求的状态计数，仅来自完整对话分数。缺失评审不是 missed；已接受但属于不完整对话的阶段不在下表内。'
                '状态单一不证明规则有缺陷；先查看原回答和引用依据。' if zh else
                'Criterion counts use complete-conversation scores only. Missing judgments are not missed labels; '
                'accepted stages in incomplete conversations are outside this table. Uniform labels do not prove '
                'a defective anchor; inspect the original answer and evidence first.'), '',
            '| 语言 / 评审 / 阶段 / 要求 | met | partial | missed | 未进入计数 / 计划 |' if zh else
            '| Language / judge / stage / criterion | met | partial | missed | Unobserved here / planned |',
            '|---|---:|---:|---:|---:|']
    for i in items:
        for c in i['criteria']:
            counts=c['counts']
            lines.append(f"| {i['language']} / {i['judge']} / {c['stage']} / {c['criterion']} | "
                         f"{counts.get('met',0)} | {counts.get('partial',0)} | {counts.get('missed',0)} | {c['missing']}/{c['planned_cells']} |")
        for stage, coverage in i['stage_coverage'].items():
            if coverage['accepted_without_full_score']:
                notes+=['', (f"{i['language']} / {i['judge']} / {stage}：另有 {coverage['accepted_without_full_score']} 条阶段评审已接受，"
                             '但对话还没有完整分数；缺分仍不填补。' if zh else
                             f"{i['language']} / {i['judge']} / {stage}: {coverage['accepted_without_full_score']} accepted stage(s) "
                             'remain outside complete-conversation counts; missing scores stay missing.')]
    lines+=notes
    judges=value['paired_ceilings']['judges'];left,right=judges
    lines+=['',('同一回答、两位评审的原分数（不平均、不重新判定）：' if zh else
                'Original scores from two judges of the same answer (no averaging or adjudication):'), '',
            f"| {'语言 / 候选模型' if zh else 'Language / candidate'} | {left} | {right} | "
            f"{'绝对差 / 可比性' if zh else 'Absolute gap / comparability'} | "
            f"{'要求标签不同数' if zh else 'Different criterion labels'} |", '|---|---:|---:|---|---:|']
    for row in value['paired_ceilings']['records']:
        if row['family_id']!=family:continue
        a,b=(row['original_points'][j] for j in judges)
        gap=number(abs(a-b)) if row['both_usable'] else ('缺少配对，无法比较' if zh else 'unpaired; unavailable')
        differences=str(len(row['criterion_differences'])) if row['both_usable'] else '—'
        lines.append(f"| {row['language']} / {row['candidate_model']} | {number(a)} | {number(b)} | {gap} | {differences} |")
    lines+=['', ('— 表示缺分，不是零。同分不一定代表要求标签一致。使用 --json 查看精确数值、缺分原因、来源指针与协议绑定；'
                '文字小数只用于展示，不改原分。历史验证组已经暴露，不能当成新的留出集。' if zh else
                '— means missing, not zero. Equal totals need not mean equal criterion labels. Use --json for exact values, '
                'missing reasons, source pointers and protocol bindings; text rounding changes no stored score. '
                'Historical confirmation is already exposed, not a new holdout.')]
    return '\n'.join(lines)


def render(value,language='en',*,family=None):
    if language not in ('en','zh-Hans'):raise ValueError('Unsupported diagnostic language')
    if family is not None:return family_detail(value,family,language)
    zh=language=='zh-Hans';p=value['paired_ceilings'];s=p['summary'];b=s['full_planned_both_ceiling_bounds']
    lines=[('已有首轮评分的离线诊断' if zh else 'Offline diagnostics of saved first scores'),'',
        (f"对话分数可用 {value['usable']}/{value['planned']}，缺失 {value['missing']}。阶段评审可用 "
         f"{value['stage_coverage']['status_counts']['accepted']}/{value['stage_coverage']['planned']}；"
         f"其中 {value['stage_coverage']['accepted_without_full_score']} 条属于尚不完整的对话，不能据此补分。" if zh else
         f"Usable scores: {value['usable']}/{value['planned']}; {value['missing']} missing. Accepted stages: "
         f"{value['stage_coverage']['status_counts']['accepted']}/{value['stage_coverage']['planned']}; "
         f"{value['stage_coverage']['accepted_without_full_score']} are in incomplete conversations and do not fill missing scores."),'',
        (f"同一回答的双评审配对可比较 {s['comparable_pairs']}/{s['planned_pairs']}：双方满分 {s['both_judges_100']}，"
         f"仅一方满分 {s['one_judge_100']}，双方均非满分 {s['neither_judge_100']}。另有 {s['unpaired']} 对因缺分无法比较；"
         f"这些不完整配对中仍有 {s['perfect_scores_in_unpaired']} 条已保存的满分，但不能算双方一致。" if zh else
         f"Same-answer judge pairs: {s['comparable_pairs']}/{s['planned_pairs']} comparable: "
         f"{s['both_judges_100']} both 100, {s['one_judge_100']} only one 100, {s['neither_judge_100']} neither 100. "
         f"{s['unpaired']} pairs are unpaired; their {s['perfect_scores_in_unpaired']} observed perfect scores are not joint agreement."),'',
        (f"保持全部 {b['denominator']} 对的计划分母，双方满分的可能数量为 {b['lower_count']}–{b['upper_count']}。"
         '这只是缺失结果的逻辑范围，不是置信区间，也不是新分数。' if zh else
         f"Across all {b['denominator']} planned pairs, the joint-ceiling count is bounded by "
         f"{b['lower_count']}–{b['upper_count']}. These are missing-outcome bounds, not confidence intervals or new scores."),'',
        ('满分集中在哪些类别（两位评审共同达到 100）：' if zh else 'Joint ceilings by category, language and historical split:'),'',
        '| 类别 / 语言 / 历史分组 | 双方满分 / 可比较 / 计划 |' if zh else
        '| Category / language / historical split | Both 100 / comparable / planned |','|---|---:|']
    for row in p['category_coverage']:
        lines.append(f"| {row['category']} / {row['language']} / {row['historical_split']} | "
                     f"{row['both_judges_100']} / {row['comparable_pairs']} / {row['planned_pairs']} |")
    lines+=['',('完整覆盖且全部双方满分的病例族：' if zh else 'Fully observed family/language panels with every pair at 100:')]
    complete=[r for r in p['family_coverage'] if r['all_planned_both_100']]
    for row in complete:
        lines.append(f"- {row['family_id']} / {row['language']} / {row['historical_split']}: "
                     f"{row['both_judges_100']}/{row['planned_pairs']}")
    if not complete:lines.append('无。' if zh else 'None.')
    lines+=['',('不完整但已观察配对全部双方满分的病例族（不能当作全覆盖）：' if zh else
                'Incomplete panels with every observed pair at 100 (not complete coverage):')]
    for row in p['family_coverage']:
        if row['all_comparable_both_100'] and not row['all_planned_both_100']:
            lines.append(f"- {row['family_id']} / {row['language']} / {row['historical_split']}: "
                         f"{row['both_judges_100']}/{row['planned_pairs']}")
    lines+=['',('这里只说明当前评分在这些回答上未拉开差距，不能断言病例太简单、评审正确或模型更强。'
                '没有更改旧分数、标签或缺失值。模型设置不同；验证组已暴露。逐模型分层及原始标签见 --json。' if zh else
                'Observed score saturation does not establish easy cases, correct judges or model superiority. '
                'No scores, labels or missing values changed. Candidate settings differ; confirmation is exposed. '
                'Use --json for candidate strata, original labels and source pointers.')]
    return '\n'.join(lines)
