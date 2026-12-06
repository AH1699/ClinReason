"""Closed extension and cumulative accepted evidence, never substituted grades."""
from copy import deepcopy
import base64
from . import saved_extension_v1 as e
from . import saved_judge_report_v1 as previous
from . import analysis_report_v1 as display

r=e.source.r
VERSION='saved-extension-v1-closed-comparison'


def accepted_outcomes(plan,execution):
    snapshot=execution['snapshot'];r.require(snapshot['unit']['closed'] is True and
        snapshot['planned']==len(plan['requests']) and snapshot['unit']['manifest_sha256']==r.sha(plan),
        'Only a closed bound unit can be scored')
    outcomes={x['row']['id']:{'status':'accepted','result':deepcopy(x['result'])}
              for x in plan['import_snapshot']['candidates']};seen=set();criteria=[];safety=[]
    for row in snapshot['requests']:
        pos=row['position'];r.require(type(pos) is int and 0<=pos<len(plan['requests']) and pos not in seen,'Duplicate/invalid result position')
        seen.add(pos);job=plan['requests'][pos]
        r.require(row['id']==job['prospective_request_id'] and row['payload_sha256']==job['payload_sha256'],'Result identity mismatch')
        if row['state']!='accepted':continue
        capture=row['capture'];raw=base64.b64decode(capture['raw_base64'],validate=True)
        r.require(capture['complete'] and capture['status']==200 and e.hashlib.sha256(raw).hexdigest()==capture['raw_sha256'],
            'Accepted complete authentic capture required')
        value,bill,issue=e.old.decode(plan,job,200,raw)
        r.require(issue is None and value==row['value'] and bill==row['billing'],'Accepted captured grade/usage differs')
        outcomes[job['row']['id']]={'status':'accepted','result':value}
        packet=job['packet'];fid=job['row']['cell_id'].split('__')[0];language=packet['language'];stage=packet['scoring_stage']
        proof={'unit_id':execution['unit_id'],'position':pos,'request_id':row['id'],'payload_sha256':row['payload_sha256'],'raw_sha256':capture['raw_sha256']}
        safety.append({'family_id':fid,'language':language,'stage':stage,'state':'accepted',
            'critical_errors':deepcopy(value['critical_errors']),
            'independent_observations':deepcopy(value.get('dimension_observations',[])),'evidence':proof})
        for c in value['criterion_assessments']:
            criteria.append({'criterion_id':f'{fid}/{stage}/{c["requirement_index"]}', 'language':language,
                'state':'valid','status':c['status'],'evidence':proof})
    return outcomes,criteria,safety


def scope_report(card,baseline,keys,bundle):
    new={(x['family_id'],x['language']):x for x in card['case_cells']}
    old={(x['family_id'],x['language']):x for x in baseline['comparison_records']}
    left={};right={};records=[]
    for key in sorted(keys):
        cell=new[key];other=old[key]
        left[key]=cell;right[key]={'eligible':other['score'] is not None,'score':deepcopy(other['score']),
            'reasons':[] if other['score'] is not None else ['baseline_missing'],'category':cell['category']}
        records.append({'family_id':key[0],'language':key[1],'category':cell['category'],'new_complete':cell['eligible'],
            'new_score':deepcopy(cell['score']),'baseline_score':deepcopy(other['score']),
            'difference':previous.delta(cell['score'],other['score'])})
    families={fid:bundle['catalog'][fid]['category'] for fid,_ in keys}
    return {'planned_families':len(families),'planned_conversations':len(keys),
        'complete_conversations':sum(x['new_complete'] for x in records),
        'common_complete_conversations':sum(x['new_complete'] and x['baseline_score'] is not None for x in records),
        'missing_conversation_scores':sum(not x['new_complete'] for x in records),
        'overall':{name:r.reporting.aggregate(bank,families) for name,bank in (('gemini',left),('baseline',right))},
        'categories':{cat:{name:r.reporting.aggregate({k:v for k,v in bank.items() if v['category']==cat},families,cat)
            for name,bank in (('gemini',left),('baseline',right))} for cat in r.reporting.CATEGORIES},'records':records}


def analyze(plan,terminal,baseline,old_plan,old_terminal):
    bundle=r.panel();cells,_=r.schedule(bundle,e.source.MODEL)
    imported=plan['import_snapshot'];old_import=old_plan['import_snapshot']
    r.require(not baseline['fixture_only'] and terminal['test_only'] is False and old_terminal['test_only'] is False,
        'Real closed measured records required')
    for key in ('planned','measurement_sources_sha256','mapping_sha256'):
        r.require(imported[key]==old_import[key]==baseline[key],'Candidate panel/source/mapping differs: '+key)
    r.require(imported['protocol']==old_import['protocol'] and imported['candidate_settings']==old_import['candidate_settings'],
        'Exact prior/new Gemini protocol required')
    compatibility=e.source.old.comparison_conditions(baseline['protocol'],imported['protocol'],
        e.source.old.expected_candidate_settings(bundle,baseline['protocol']['candidate_model']),imported['candidate_settings'],bundle)
    outcomes,criteria,safety=accepted_outcomes(plan,terminal)
    former,old_criteria,old_safety=accepted_outcomes(old_plan,old_terminal)
    r.require(not set(outcomes)&set(former),'Previous consumed measurements cannot be replaced')
    cards=lambda bank:next(x for x in r.scorecards(cells,bank,bundle,e.source.MODEL) if x['judge']==e.old.refs.MODEL)
    extension_card=cards(outcomes);combined_card=cards({**former,**outcomes})
    keys={(x['cell']['family_id'],x['cell']['language']) for x in imported['candidates']}
    old_keys={(x['cell']['family_id'],x['cell']['language']) for x in old_import['candidates']}
    r.require(not keys&old_keys,'Extension overlaps previous selected conversations')
    extension=scope_report(extension_card,baseline,keys,bundle)
    cumulative=scope_report(combined_card,baseline,keys|old_keys,bundle)
    snap=terminal['snapshot'];rows=snap['requests'];accepted=sum(x['state']=='accepted' for x in rows)
    counts={state:sum(x['state']==state for x in rows) for state in ('accepted','rejected','unknown','not_sent','reserved','dispatched')}
    counts.update(unreached=len(plan['requests'])-len(rows),physical_dispatch_intents=snap['dispatches'],planned=len(plan['requests']))
    r.require(combined_card['headline']['point'] is None,'A partial panel cannot acquire a full-panel point score')
    return {'version':VERSION,'fixture_only':False,'terminal_reason':terminal['terminal_reason'],'unit_id':terminal['unit_id'],
        'selection':deepcopy(imported['selected']),'protocol':imported['protocol'],'comparison_conditions':compatibility,
        'extension':extension,'cumulative':cumulative,'full_panel':combined_card,
        'coverage':{'full_families':34,'full_conversations':68,'full_criterion_language_units':446,
            'extension_planned_criterion_language_units':imported['criterion_language_units'],
            'extension_valid_criterion_language_units':len(criteria),'cumulative_valid_criterion_language_units':len(criteria)+len(old_criteria),
            'extension_missing_judgments':len(plan['requests'])-accepted,'prior_accepted_judgments':12,
            'cumulative_accepted_judgments':12+accepted},
        'execution_counts':counts,'accepted_criteria':criteria,'accepted_stage_safety':safety,
        'prior_evidence_preserved_separately':True,'cost':{k:snap[k] for k in
            ('estimated_reserved_total_usd','remaining_usd','outer_retained_reserve_usd','child_estimated_reserved_usd','child_excess_usd','child_counted_twice')},
        'token_estimate_usd':e.old.dollars(sum(e.old.ticks(x['billing']['token_estimate_usd']) for x in rows if x['billing'])),
        'unknown_or_unsent_child_reserve_usd':e.old.dollars(sum(x['exposure'] for x in rows if x['billing'] is None)),
        'historical_holds_usd':'23.000000','previous_envelopes_usd':['7.100000','2.000000'],
        'candidate_generation':False,'missing_is_zero':False,'ranking':None,'same_provider_bias_measured':None,
        'coverage_policy_adopted':False,'clinical_validation':False,'bilingual_signoff':False,
        'confirmation_remains_exposed':True,'tuning':False,'no_successor':True}


def render(v,language='en'):
    r.require(language in ('en','zh'),'English or Chinese only');zh=language=='zh';t=lambda a,b:b if zh else a
    metric=lambda x:x['point_display'] if x['point_display'] is not None else (
        x['scoring_interval']['lower_display']+'–'+x['scoring_interval']['upper_display'] if x['scoring_interval'] else t('Unavailable','尚无分数'))
    def score(x):
        if x is None:return t('Missing','缺失')
        point,lo,hi=r.reporting.score_bounds(x)
        return f'{float(point):.2f}' if point is not None else f'{float(lo):.2f}–{float(hi):.2f}'
    n=v['execution_counts'];cost=v['cost'];coverage=v['coverage']
    lines=[t('# Broader saved answer comparison','# 扩展病例的实测比较'),'',
        t(f"This extension accepted {n['accepted']} of {n['planned']} planned new Gemini judgments. It reuses original saved candidate answers; no candidate was regenerated.",
          f"本次计划新增{n['planned']}份Gemini评判，其中{n['accepted']}份通过校验。所有候选回答均来自原始已保存结果，没有重新生成回答。"),'',
        t('Gemini 3.8 Flash judges both Gemini 3.5 Flash-Lite and MiniMax M3.1 Flash. Possible same-provider bias remains unmeasured. These descriptive results are not a global ranking or clinical validation.',
          'Gemini 3.8 Flash同时评判Gemini 3.5 Flash-Lite和MiniMax M3.1 Flash。同供应商偏倚尚未测量；本页是限定样本的结果，不是全球排名或临床认证。'),'']
    for key,title in (('extension',t('New selected cases','本次新增范围')),('cumulative',t('Combined compatible evidence','合并后的同协议范围'))):
        s=v[key];lines+=['## '+title,'',
            t(f"{s['planned_families']} families, {s['planned_conversations']} planned conversations; {s['common_complete_conversations']} complete paired conversations and {s['missing_conversation_scores']} missing Gemini scores.",
              f"计划覆盖{s['planned_families']}族、{s['planned_conversations']}段对话；双方结果齐全的对话为{s['common_complete_conversations']}段，Gemini缺少{s['missing_conversation_scores']}段分数。"),'',
            t('| Scope | Gemini | MiniMax baseline |','| 范围 | Gemini | MiniMax基线 |'),'|---|---:|---:|',
            '| '+t('Overall','范围内总分')+' | '+metric(s['overall']['gemini'])+' | '+metric(s['overall']['baseline'])+' |']
        for cat,grades in s['categories'].items():
            lines.append('| '+display.TOPICS[cat][int(zh)]+' | '+metric(grades['gemini'])+' | '+metric(grades['baseline'])+' |')
        lines+=['']
    lines += [t('## Individual new conversations','## 新增对话明细'),'',
        t('| Family / language | Gemini | MiniMax |','| 病例族／语言 | Gemini | MiniMax |'),'|---|---:|---:|']
    for row in v['extension']['records']:
        lines.append('| '+row['family_id']+' / '+row['language']+' | '+score(row['new_score'])+' | '+score(row['baseline_score'])+' |')
    lines+=['',t(f"Valid criterion-language positions: {coverage['extension_valid_criterion_language_units']}/{coverage['extension_planned_criterion_language_units']} in this extension; {coverage['cumulative_valid_criterion_language_units']}/446 cumulatively. The full panel remains 34 families / 68 conversations. Gemini has no full-panel headline. Missing is unavailable, not zero; intervals retain scoring ambiguity, not statistical confidence.",
        f"有效条目—语言位置：本次{coverage['extension_valid_criterion_language_units']}/{coverage['extension_planned_criterion_language_units']}，累计{coverage['cumulative_valid_criterion_language_units']}/446。完整基准仍为34族、68段对话；Gemini仍没有全量总分。缺失保留为不可用，不填零；分数区间表示评分歧义，不是统计置信区间。"),'',
        t(f"Stop reason: {v['terminal_reason']}. Rejected {n['rejected']}; unknown {n['unknown']}; not sent {n['not_sent']}; unreached {n['unreached']}. Completed and uncertain requests will not be resent.",
          f"停止原因：{v['terminal_reason']}。拒收{n['rejected']}项、结果不明{n['unknown']}项、未发送{n['not_sent']}项、未到达{n['unreached']}项。已完成和不确定请求均不重发。"),'',
        t(f"Token-based estimate ${v['token_estimate_usd']}; cushioned child exposure ${cost['child_estimated_reserved_usd']}, including unresolved/unsent allocation ${v['unknown_or_unsent_child_reserve_usd']}. The new $2 envelope remains reserved. Total estimated/reserved exposure ${cost['estimated_reserved_total_usd']}; available ${cost['remaining_usd']} of the same $50. Prior $23 holds and $7.10/$2 envelopes remain counted once. Estimates are not invoices.",
          f"按用量计算的估算为{v['token_estimate_usd']}美元；本单元含余量的子项占用为{cost['child_estimated_reserved_usd']}美元，其中不明／未发送分配为{v['unknown_or_unsent_child_reserve_usd']}美元。新增2美元预算包继续保留。同一50美元中，累计估算及预留为{cost['estimated_reserved_total_usd']}美元，可用{cost['remaining_usd']}美元。历史23美元及7.10、2美元预算包各计一次，不重复加算子项；这些不是账单。"),'',
        t('Previous six-conversation results remain separately preserved. Clinical and bilingual sign-off are pending, not engineering-beta blockers. No scoring/weight change, coverage cutoff, tuning, fresh-holdout claim or follow-on paid unit is introduced.',
          '此前六段对话的结果继续单独保留。临床审核和双语签字仍待完成，不阻止工程beta。本次未改分数、权重或覆盖门槛，未调分，也没有把已暴露数据当成新留出集，且不自动启动后续付费单元。'),'']
    return '\n'.join(lines)
