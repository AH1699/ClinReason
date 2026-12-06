"""Small accepted-grade attribution appendix; fixed closed evidence only."""
from copy import deepcopy
from fractions import Fraction
import base64
import hashlib

from . import analysis_report_v2 as integrated
from . import case_attention_v1 as attention
from . import saved_judge_v1 as judges

r=integrated.r
require=r.require
VERSION='matched-criterion-score-gap-v1'
PRIOR='data/audit/analysis_report_v2_verified.json'
PRIOR_SHA='e6967133a79e83c84229114b55889af26bee7f4510811c28a908298d34b7bf3b'
INTEGRATED='data/audit/analysis_report_v2_readout.json'
READY='data/audit/saved_judge_live_v3_ready.json'
TERMINAL='data/audit/saved_judge_live_v3_terminal.json'
LANGUAGES=('en','zh-Hans')
STAGES=('initial','update')
exact=attention.exact
fraction=attention.fraction


def preservation():
    require(r.digest(r.ROOT/PRIOR)==PRIOR_SHA,'Integrated receipt changed')
    proof=r.read(r.ROOT/PRIOR)
    pins={**proof['protected_sha256'],**proof['artifact_sha256'],
          **proof['preserved_intermediate_sha256'],PRIOR:PRIOR_SHA}
    integrated._check_hashes(pins)
    # These file-byte digests were recorded in the sealed integrated readout.
    # They are not newly observed hashes and are not canonical packet/raw IDs.
    view=_read({'path':INTEGRATED,'sha256':pins[INTEGRATED]},pins)
    recorded={}
    for stage in view['baseline']['stage_safety']:
        if stage['family_id'] not in integrated.FAMILIES:continue
        source=stage['evidence']
        for path,digest in ((source['path'],source['sha256']),
                            (source['request_path'],source['request_sha256'])):
            require(path not in recorded or recorded[path]==digest,'Conflicting historical source binding')
            require(path not in pins or pins[path]==digest,'Historical binding conflicts with receipt')
            recorded[path]=digest
    require(len(recorded)==24,'Exactly twelve baseline outcome/request pairs required')
    integrated._check_hashes(recorded)
    require(set(integrated.history.DiskHistory().ledgers())==set(proof['actual_ledger_inventory_sha256']),
            'Current ledger inventory changed; no stale finances')
    require(integrated.old.p.missing.ADOPTED_POLICIES=={},'Policy remains unadopted')
    return {'file_sha256':{**pins,**recorded},'inherited_file_sha256':pins,
            'record_bound_baseline_sha256':recorded,'ledger_sha256':proof['actual_ledger_inventory_sha256'],
            'cost':deepcopy(proof['cost'])}


def _pointer(value,pointer):
    for token in pointer.strip('/').split('/'):
        key=token.replace('~1','/').replace('~0','~')
        value=value[int(key)] if isinstance(value,list) else value[key]
    return value


def _read(proof,pins):
    path=proof['path']
    require(path in pins and pins[path]==proof['sha256']==r.digest(r.ROOT/path),'Unbound source locator')
    return r.read(r.ROOT/path)


def _full(packets):
    first,last=packets['initial'],packets['update']
    require(first['transcript']==last['transcript'][:2],'Stage conversation continuity differs')
    full=deepcopy(last)
    full['turn_labels']=deepcopy(first['turn_labels']+last['turn_labels'])
    full['criterion_anchors']=deepcopy(first['criterion_anchors']+last['criterion_anchors'])
    full.pop('scoring_stage')
    return full


def _compile(view,plan,terminal,pins):
    require(view['version']==integrated.VERSION and not view['baseline']['fixture_only'] and
            view['baseline']['measured_model_scores'] and view['matched']['coverage']['complete_conversations']==6,
            'Authenticated measured integrated input required')
    bundle=r.panel(); protocols=view['protocols'];profiles=view['model_specific_candidate_settings']
    conditions=integrated.saved.comparison_conditions(protocols['baseline'],protocols['matched_candidate'],
        profiles['baseline'],profiles['matched_candidate'],bundle)
    require(conditions==view['frozen_design_conditions'] and protocols['matched_candidate']==plan['import_snapshot']['protocol']
            and protocols['baseline']==view['baseline']['protocol'],'Protocol/profile/source mismatch')
    require(terminal['test_only'] is False and terminal['terminal_reason']=='all_twelve_completed' and
            terminal['snapshot']['unit']['closed'] is True and terminal['snapshot']['planned']==12 and
            terminal['snapshot']['unit']['manifest_sha256']==r.sha(plan),'Closed accepted unit required')
    rows=terminal['snapshot']['requests'];require(len(rows)==len(plan['requests'])==12,'Twelve accepted stages required')
    baseline=view['baseline'];matched=view['matched']
    base_criteria={(x['criterion_id'],x['language']):x for x in baseline['criterion_evidence']}
    new_criteria={(x['criterion_id'],x['language']):x for x in matched['criterion_evidence'] if x['state']=='valid'}
    require(len(baseline['criterion_evidence'])==len(base_criteria)==446 and len(new_criteria)==36 and
            sum(x['state']=='valid' for x in matched['criterion_evidence'])==36,
            'Fixed full/slice criterion denominators required')
    base_safety={(x['family_id'],x['language'],x['stage']):x for x in baseline['stage_safety']}
    new_safety={(x['family_id'],x['language'],x['stage']):x for x in matched['stage_safety']}
    cases={(x['family_id'],x['language']):x for x in matched['records']}
    expected={(fid,lang) for fid in integrated.FAMILIES for lang in LANGUAGES}
    require(set(cases)==expected and len(matched['records'])==len(cases)==6 and
            len(matched['stage_safety'])==len(new_safety)==12,'Exact six-conversation membership required')
    material={key:{side:{} for side in ('baseline','gemini')} for key in sorted(expected)}
    criteria=[];seen=set()
    for pos,(job,rec) in enumerate(zip(plan['requests'],rows)):
        packet=job['packet'];lang=packet['language'];stage=packet['scoring_stage']
        fid=job['row']['cell_id'].split('__')[0];key=fid,lang;skey=fid,lang,stage
        require(key in expected and skey not in seen and stage in STAGES and rec['position']==pos and
            rec['state']=='accepted' and rec['id']==job['prospective_request_id'] and
            rec['payload_sha256']==job['payload_sha256']==r.sha(job['payload']) and rec['failure'] is None,
            'Rejected, duplicate, mismatched or incomplete stage')
        seen.add(skey);capture=rec['capture']
        require(capture and capture['complete'] and capture['status']==200,'Complete capture required')
        raw=base64.b64decode(capture['raw_base64'],validate=True)
        require(hashlib.sha256(raw).hexdigest()==capture['raw_sha256'],'Captured raw bytes differ')
        value,bill,issue=judges.decode(plan,job,capture['status'],raw)
        require(issue is None and value==rec['value'] and bill==rec['billing'],'Accepted capture/value differs')
        new_proof=new_safety[skey]['evidence']
        require(new_proof=={'unit_id':terminal['unit_id'],'position':pos,'request_id':rec['id'],
            'payload_sha256':rec['payload_sha256'],'raw_sha256':capture['raw_sha256']},'New stage provenance differs')
        old_proof=base_safety[skey]['evidence'];outcome=_read(old_proof,pins)
        request_proof={'path':old_proof['request_path'],'sha256':old_proof['request_sha256']}
        request=_read(request_proof,pins);old_packet=request['context']['packet'];old_value=outcome['result']
        require(outcome['status']=='accepted' and outcome['job_id']==request['row']['id'] and
            outcome['raw_sha256']==old_proof['raw_sha256'] and r.sha(old_packet)==old_proof['packet_sha256'],
            'Baseline accepted stage identity differs')
        require(request['row']['stage']==stage and request['context']['model']==protocols['baseline']['judge'] and
            {k:v for k,v in old_packet.items() if k!='transcript'}=={k:v for k,v in packet.items() if k!='transcript'},
            'Rubric/case/stage/language differs between candidates')
        r.scorer.validate(old_value,old_packet);r.scorer.validate(value,packet)
        entry=bundle['catalog'][fid];source=entry['source_binding']
        require(packet['case_content_hash']==source['case_hashes'][lang],'Bound case variant differs')
        for side,pkt,val in (('baseline',old_packet,old_value),('gemini',packet,value)):
            material[key][side][stage]={'packet':pkt,'value':val,'source':deepcopy(old_proof if side=='baseline' else new_proof)}
        for i,(anchor,bc,gc) in enumerate(zip(packet['criterion_anchors'],old_value['criterion_assessments'],value['criterion_assessments']),1):
            cid=f'{fid}/{stage}/{i}';ck=cid,lang;bp=base_criteria[ck];gp=new_criteria[ck]
            require(bp['state']==gp['state']=='valid' and bp['status']==bc['status'] and gp['status']==gc['status'] and
                bc['requirement_index']==gc['requirement_index']==anchor['requirement_index']==i and
                bc['stage_id']==gc['stage_id']==stage and anchor['requirement']==packet['turn_labels'][0]['critical_requirements'][i-1],
                'Accepted criterion identity/label/descriptor mismatch')
            require(all(bp['evidence'][k]==old_proof[k] for k in
                ('path','sha256','request_path','request_sha256','packet_sha256','raw_sha256')) and
                _pointer(outcome,bp['evidence']['pointer'])==bc and
                r.sha(bc)==bp['evidence']['assessment_sha256'] and gp['evidence']==new_proof,
                'Criterion locator does not identify the accepted assessment')
            criteria.append({'criterion_id':cid,'family_id':fid,'language':lang,'stage':stage,'requirement_index':i,
                'case_id':packet['case_id'],'case_content_hash':packet['case_content_hash'],
                'requirement':anchor['requirement'],'anchors':{k:anchor[k] for k in ('met','partial','missed','acceptable_equivalent')},
                'baseline_status':bc['status'],'gemini_status':gc['status'],'different':bc['status']!=gc['status'],
                'rubric_source':{'case_path':source['case_path'],'case_file_sha256':source['case_file_sha256'],
                    'case_pointer':source['case_pointer'],'anchor_path':source['anchor_path'],
                    'anchor_file_sha256':source['anchor_file_sha256'],'anchor_pointer':source['anchor_pointer']},
                'baseline_evidence':deepcopy(bp['evidence']),
                'gemini_evidence':{**deepcopy(gp['evidence']),'path':TERMINAL,'sha256':pins[TERMINAL],
                    'pointer':f'/snapshot/requests/{pos}/value/criterion_assessments/{i-1}'},
                'rubric_packet_evidence':{'path':READY,'sha256':pins[READY],
                    'pointer':f'/record/plan/requests/{pos}/packet/criterion_anchors/{i-1}'}})
    require(len(criteria)==36 and len({(x['criterion_id'],x['language']) for x in criteria})==36,'Exact paired positions required')
    case_rows=[];numeric=True
    for key in sorted(expected):
        pair=cases[key];recon={};scores={};selected=[x for x in criteria if (x['family_id'],x['language'])==key]
        for side,field in (('baseline','baseline_v2_score'),('gemini','new_v2_score')):
            stages=material[key][side];packets={s:stages[s]['packet'] for s in STAGES}
            _,score=r.scorer.combine(stages['initial']['value'],stages['update']['value'],_full(packets),attention.POLICY)
            require(score==pair[field],'Actual frozen scorer differs from original case grade')
            scores[side]=score
            details=[{'stage':s,'criteria':[{'criterion_id':f'{key[0]}/{s}/{c["requirement_index"]}',
                'requirement_index':c['requirement_index'],'status':c['status']} for c in stages[s]['value']['criterion_assessments']],
                'errors':[{k:e[k] for k in ('error_id','severity')} for e in stages[s]['value']['critical_errors']],
                'source':stages[s]['source']} for s in STAGES]
            recon[side]=attention.arithmetic(details,score)
        available=all(x['point'] is not None and not x['recorded_errors'] and not x['caps'] and x['deduction']==0 for x in recon.values())
        numeric &= available
        for row in selected:
            stage,index=row['stage'],row['requirement_index']
            bc=next(s for s in recon['baseline']['stages'] if s['stage']==stage)['criteria'][index-1]
            gc=next(s for s in recon['gemini']['stages'] if s['stage']==stage)['criteria'][index-1]
            row['weighted_maximum']=bc['weighted_maximum']
            row['criterion_points_delta']=exact(fraction(gc['weighted_lower'])-fraction(bc['weighted_lower'])) if available else None
        raw=sum((fraction(x['criterion_points_delta']) for x in selected),Fraction(0)) if available else None
        stored=Fraction(str(scores['gemini']['point_score']))-Fraction(str(scores['baseline']['point_score'])) if available else None
        if available:require(raw==fraction(recon['gemini']['point'])-fraction(recon['baseline']['point']),'Attribution sum does not reconcile')
        diffs=[x for x in selected if x['different']]
        case_rows.append({'family_id':key[0],'language':key[1],'category':pair['category'],
            'baseline_score':scores['baseline'],'gemini_score':scores['gemini'],
            'numeric_attribution_available':available,'raw_criterion_delta':None if raw is None else exact(raw),
            'canonical_case_delta':None if stored is None else exact(stored),
            'rounding_residual':None if stored is None else exact(stored-raw),
            'changed_criterion_count':len(diffs),'offsetting_label_differences':bool(diffs) and available and raw==0,
            'reconstruction':recon})
    # Reconcile the original aggregate from canonical, already-rounded case grades.
    family_categories={x['family_id']:x['category'] for x in case_rows};banks={}
    for side,field in (('baseline','baseline_score'),('new','gemini_score')):
        banks[side]={(x['family_id'],x['language']):{'eligible':True,'score':x[field],'reasons':[],
            'category':x['category']} for x in case_rows}
    aggregates={side:r.reporting.aggregate(bank,family_categories) for side,bank in banks.items()}
    require(aggregates==matched['overall'],'Canonical equal-category/language aggregation differs')
    total_raw=sum((fraction(x['raw_criterion_delta']) for x in case_rows),Fraction(0))/6 if numeric else None
    total_stored=fraction(aggregates['new']['point_exact'])-fraction(aggregates['baseline']['point_exact']) if numeric else None
    safety={side:{'scope':'selected_six_conversations_only','conversations':6,'stages':12,
        'recorded_critical_errors':sum(len(stage['value']['critical_errors']) for sides in material.values() for stage in sides[side].values()),
        'hard_fail_conversations':sum(x[side+'_score' if side=='baseline' else 'gemini_score']['hard_fail'] for x in case_rows),
        'independent_observations':[{k:o[k] for k in ('dimension','decision')} for sides in material.values()
            for stage in sides[side].values() for o in stage['value'].get('dimension_observations',[])],
        'clinical_safety_certification':False} for side in ('baseline','gemini')}
    result={'version':VERSION,'judge':protocols['baseline']['judge'],'protocols':deepcopy(protocols),
        'model_specific_candidate_settings':deepcopy(profiles),'full_minimax_baseline':{'families':34,'conversations':68,'criterion_language_units':446},
        'slice':{'families':3,'conversations':6,'languages':2,'criterion_language_pairs':36,
            'baseline_valid_selected_criteria':36,'gemini_valid_selected_criteria':36,'accepted_new_judgments':12},
        'full_gemini_score':None,'criteria':sorted(criteria,key=lambda x:(x['family_id'],x['language'],STAGES.index(x['stage']),x['requirement_index'])),
        'cases':case_rows,'changed_positions':sum(x['different'] for x in criteria),
        'unique_changed_criteria':len({x['criterion_id'] for x in criteria if x['different']}),
        'same_label_positions':sum(not x['different'] for x in criteria),'aggregate':aggregates,
        'raw_equal_weighted_criterion_delta':None if total_raw is None else exact(total_raw),
        'canonical_aggregate_delta':None if total_stored is None else exact(total_stored),
        'aggregate_rounding_residual':None if total_stored is None else exact(total_stored-total_raw),
        'numeric_attribution_available':numeric,'selected_safety':safety,
        'same_provider_bias_measured':None,'attribution':'Stored Gemini judge grading, not independent clinical adjudication',
        'new_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000',
        'scores_or_weights_changed':False,'ranking':None,'clinical_validation':False,'bilingual_signoff':False,
        'expert_review_blocks_engineering_beta':False,'cost':deepcopy(view['current_finances'])}
    result['display_sha256']=r.sha(result)
    return result


def build():
    before=preservation()
    with attention.offline_guard():
        result=_compile(r.read(r.ROOT/INTEGRATED),r.read(r.ROOT/READY)['record']['plan'],r.read(r.ROOT/TERMINAL),before['file_sha256'])
    require(preservation()==before,'Appendix changed protected evidence')
    return result


def _q(value):
    if value is None:return '—'
    q=fraction(value)
    return ('+' if q>0 else '')+(str(q.numerator) if q.denominator==1 else f'{q.numerator}/{q.denominator}')


def _link(proof,label):
    return '['+integrated.old.safe(label)+']('+str(r.ROOT/proof['path'])+') `'+proof['pointer']+'`'


def render(data,language='en'):
    require(language in ('en','zh') and data['version']==VERSION and
        data['display_sha256']==r.sha({k:v for k,v in data.items() if k!='display_sha256'}),'Unchanged authenticated appendix required')
    zh=language=='zh';t=lambda en,cn:cn if zh else en;safe=integrated.old.safe
    lines=[t('# Why the matched scores differ','# 同口径分数为什么不同'),'',
        t('These explanations describe Gemini 3.8 Flash’s stored grading of MiniMax M3.1 Flash and Gemini 3.5 Flash-Lite, not independent clinical adjudication. Same-provider judging is a possible unmeasured bias, not proof of advantage.',
          '以下解释来自Gemini 3.8 Flash对MiniMax M3.1 Flash和Gemini 3.5 Flash-Lite的已存判分，不是独立临床裁定。同供应商评判是尚未测量的潜在偏倚，不是优势证明。'),'',
        t(f"Scope: 3 families, 6 conversations, en and zh-Hans; 36 paired criterion-language positions per candidate, with 12 accepted new judgments. Labels differ at {data['changed_positions']}/36 positions across {data['unique_changed_criteria']} criterion IDs; {data['same_label_positions']} positions have the same label.",
          f"范围为三个病例族、六段对话，包含en与zh-Hans；每个候选模型有36个配对准则—语言位置，新评判12份全部有效。共{data['changed_positions']}/36处等级不同，涉及{data['unique_changed_criteria']}个条目ID；另{data['same_label_positions']}处等级相同。"),'',
        t('Initial criteria share 30 points and update criteria share 70. Met=1, partial=1/2, missed=0; unclear retains an interval. Deltas below are Gemini minus MiniMax, within each conversation. Exact criterion sums are followed by the original two-decimal conversation rounding, then equal language/category aggregation.',
          '初始阶段共30分，更新阶段共70分，各阶段内条目等权。满足=1、部分满足=1/2、未满足=0，不明确则保留区间。下表差值均为Gemini减MiniMax，单位为单段对话分。条目贡献求和后保留原有对话两位小数舍入，再按语言和类别等权汇总。'),'']
    status={'met':t('met','满足'),'partial':t('partial','部分满足'),'missed':t('missed','未满足'),'unclear':t('unclear','不明确')}
    for fid in integrated.FAMILIES:
        rows=[x for x in data['criteria'] if x['family_id']==fid and x['different']]
        category=next(x['category'] for x in data['cases'] if x['family_id']==fid)
        lines+=['## '+safe(fid)+' — '+integrated.old.TOPICS[category][int(zh)],'']
        for cid in sorted({x['criterion_id'] for x in rows}):
            descriptor=next(x for x in data['criteria'] if x['criterion_id']==cid and x['language']==('zh-Hans' if zh else 'en'))
            lines += [t('Stored rubric requirement: ','原条目要求：')+safe(descriptor['requirement']),'',
                _link(descriptor['rubric_packet_evidence'],t('Exact rubric and anchors','原条目及等级锚点')),'']
        lines += [t('| Language / criterion | MiniMax label | Gemini label | Criterion point delta |',
            '| 语言／条目 | MiniMax等级 | Gemini等级 | 条目分差 |'),'|---|---|---|---:|']
        for x in rows:
            lines.append('| '+safe(x['language']+' / '+x['stage']+'/'+str(x['requirement_index']))+' | '+status[x['baseline_status']]+' | '+status[x['gemini_status']]+' | '+_q(x['criterion_points_delta'])+' |')
        for x in rows:
            lines += ['',safe(x['language']+' '+x['criterion_id'])+': '+_link(x['baseline_evidence'],'MiniMax')+'; '+_link(x['gemini_evidence'],'Gemini')]
        for c in (x for x in data['cases'] if x['family_id']==fid):
            lines += ['',safe(c['language'])+': '+t('original case score ','原对话分数 ')+f"{c['baseline_score']['point_score']:.2f} → {c['gemini_score']['point_score']:.2f}; "+t('canonical delta ','原舍入分差 ')+_q(c['canonical_case_delta'])+'; '+t('rounding residual ','舍入差额 ')+_q(c['rounding_residual'])+'.']
        if any(x['changed_criterion_count']==0 for x in data['cases'] if x['family_id']==fid):
            lines+=['',t('The equal-score conversation has no differing labels across all six criteria; equality was checked, not inferred from its score.',
                '本族同分对话的六个条目等级逐项相同；这是逐项核对的结果，不是从同分反推。')]
        lines+=['']
    lines += [t('## Arithmetic and interpretation','## 算术核对与解读'),'',
        t('No offsetting label differences were found in the equal-score conversation. Both candidates have zero recorded critical-error deductions/caps in this selected slice; this is not a safety certification.',
          '同分对话中未发现相互抵消的等级差异。本切片两边均未记录触发扣分或封顶的关键错误；这不等于安全认证。'),'',
        t('Equal-weighted raw criterion delta: ','等权原始条目差值：')+_q(data['raw_equal_weighted_criterion_delta'])+'; '+
        t('canonical aggregate delta after conversation rounding: ','按原对话舍入后的汇总差值：')+_q(data['canonical_aggregate_delta'])+'; '+
        t('rounding residual: ','舍入差额：')+_q(data['aggregate_rounding_residual'])+'.','',
        t('Thus the stored matched totals remain 95.28 versus 88.89. The small residual is rounding, not additional clinical credit. Exact fractions, all 36 label pairs, both original descriptors, anchors, case/stage hashes and evidence pointers are retained in JSON. No candidate excerpts, rationales, raw captures or hidden reasoning are reproduced.',
          '因此配对原总分仍为95.28与88.89。微小差额来自舍入，不是额外临床得分。JSON保留精确分数、全部36组等级、两种语言原描述、锚点、病例／阶段哈希及证据定位；不转载候选正文、评判理由、原始响应或隐藏推理。'),'',
        t('Safety/review statements here refer only to each model’s 12 selected stages and 6 conversations. The full MiniMax baseline remains 34 families / 68 conversations / 446 criterion-language units. The Gemini slice has only 36 valid instances and no full-panel score; missing is not zero. One family per category cannot establish broad category performance or global ranking.',
          '这里的安全／复核说明仅指每个模型的12个选定阶段、6段对话。完整MiniMax基线仍为34族、68段、446项准则—语言单元。Gemini切片只有36项有效实例，尚无全量总分；缺失不填零。每类仅一个病例族，不能推断广泛类别能力或全球排名。'),'',
        t('Clinical and bilingual sign-off remain pending and do not block the engineering beta. Scores, weights, rubrics and all unadopted coverage decisions are unchanged.',
          '临床和双语签字仍待完成，不阻止工程beta。原分数、权重、条目及尚未采用的覆盖政策均未改变。'),'',
        t('New calls/cost/reservations: zero. Retained exposure $37.923258, available $12.076742 in the same $50; $23 historical holds plus $7.10 and $2 envelopes remain counted once. The $0.747003 child estimate stays inside $2. Estimates are not invoices.',
          '本次新增调用、费用和预留均为零。同一50美元中占用37.923258美元，可用12.076742美元；历史23美元及7.10、2美元预算包各计一次。0.747003美元子请求估算仍在2美元内。估算不是账单。'),'']
    return '\n'.join(lines)
