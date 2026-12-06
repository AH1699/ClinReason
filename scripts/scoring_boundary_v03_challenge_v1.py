"""Finite freeze and one saved-record closeout. No scoring or provider runtime."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
BASE = 'data/proposals/scoring_boundary_v03_challenge_v1/'
SCRIPT = 'scripts/scoring_boundary_v03_challenge_v1.py'
AUDIT = 'data/audit/scoring_boundary_v03_challenge_v1_'
ID = 'clinreason-prospective-boundary-challenge-v03-v1'
PREVIOUS = 'data/audit/scoring_boundary_v02_preload_v1_completion.json'
PREVIOUS_SHA = 'e95e62afc61e16f2c317df289de9e2d79159c1b97e79f7006e916446ba84882b'
READOUT = 'data/audit/scoring_boundary_v02_readout.json'
READOUT_SHA = 'cfb42436a2954c726a16d459f065ba1b689bae8ad24223f3815c352c66d125bb'
SOURCE_NAMES = ('reports/score_gap_v2_appendix_v1/appendix.json','reports/score_gap_v2/measured.json',
                'data/proposals/full_panel_dimensions_v1.json','data/proposals/saved_answer_extension_v1_plan.json',
                'data/audit/saved_judge_live_v3_ready.json')
PRESERVE_NAMES = ('BETA_START_HERE.md','CURRENT_STATUS_SCORE_GAP_V2.md',
    'data/proposals/scoring_boundary_v02/review.json','data/proposals/scoring_boundary_v02/expected.json',
    'data/proposals/scoring_boundary_v02/review_result.json','data/proposals/scoring_boundary_v02/comparison.json',
    'data/proposals/scoring_boundary_v02/next_validation_plan.json','docs/SCORING_BOUNDARIES_V02_EN.md',
    'docs/SCORING_BOUNDARIES_V02_ZH.md')


def require(ok,message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class Files:
    def __init__(self):
        self.started=time.monotonic(); self.sizes={}; self.pins={}

    def raw(self,name,expected=None):
        require(time.monotonic()-self.started<60,'Time bound')
        relative=Path(name)
        require(not relative.is_absolute() and '..' not in relative.parts,'Non-project source')
        p=ROOT/relative
        require(not p.is_symlink() and p.resolve()==p,'Indirect source')
        a=p.stat(); self.sizes[name]=a.st_size
        require(len(self.sizes)<=40 and a.st_size<=33554432 and sum(self.sizes.values())<=67108864,'Read bound')
        raw=p.read_bytes(); b=p.stat()
        require((a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns)==(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns),'Unstable source')
        digest=sha(raw)
        require(expected is None or expected==digest,'Changed source: '+name)
        require(name not in self.pins or self.pins[name]==digest,'Changed during operation: '+name)
        self.pins[name]=digest
        return raw

    def read(self,name,expected=None):
        return json.loads(self.raw(name,expected))


def write(name,value):
    text=value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2)+'\n'
    with (ROOT/name).open('x',encoding='utf-8') as stream:
        stream.write(text)


def pointer(value,at):
    for part in at.split('/')[1:]:
        part=part.replace('~1','/').replace('~0','~')
        value=value[int(part)] if isinstance(value,list) else value[part]
    return value


def membership(package,key,plan):
    require(package['artifact_id']==key['artifact_id']==plan['artifact_id']==ID,'Artifact identity')
    require(set(package)=={'artifact_id','status','instructions','candidate_rules','records','output_schema'},'Reviewer package fields')
    require(len(package['records'])==12 and len(package['candidate_rules'])==5,'Record/rule count')
    records={r['id']:r for r in package['records']}
    require(len(records)==12 and set(records)==set(key['expected_for_each_language']),'Unique record/key membership')
    targets=plan['target_ids']; require(set(package['candidate_rules'])==set(targets.values()),'Target rule membership')
    require(Counter(r['criterion_id'] for r in records.values())==
            Counter({targets[k]:v for k,v in plan['scope']['allocation'].items()}),'Allocation')
    for r in records.values():
        require(set(r)=={'id','criterion_id','context','answer'},'Unlabeled record schema')
        require(re.fullmatch(r'd[0-9]{2}',r['id']) is not None,'Neutral identity')
        for field in ('context','answer'):
            require(set(r[field])=={'en','zh-Hans'} and all(isinstance(t,str) and t.strip() for t in r[field].values()),'Complete bilingual text')
        authored=key['expected_for_each_language'][r['id']]
        require(set(authored)=={'state','rationale'} and authored['state'] in {'met','partial','missed','review'},'Author key schema')
    require(plan['scope']['semantic_interpretations']==24 and plan['scope']['interpretation_passes']==1,'Finite scope')
    return records


def bind_sources(files,package,plan,prior):
    accepted=files.read(READOUT,READOUT_SHA)
    for name in SOURCE_NAMES+PRESERVE_NAMES:
        files.raw(name,prior['preserved_sha256'][name])
    cache={name:files.read(name) for name in SOURCE_NAMES}
    bindings=[]
    for group,cid in plan['target_ids'].items():
        row=next(r for r in accepted['source_bindings']['criteria'] if r['criterion_id']==cid)
        mapped=pointer(cache[row['construct_source']['path']],row['construct_source']['pointer'])
        require(mapped['criterion_id']==cid,'Original construct pointer')
        for lang in row['languages']:
            measured=pointer(cache[lang['measured_source']['path']],lang['measured_source']['pointer'])
            rubric=pointer(cache[lang['rubric_source']['path']],lang['rubric_source']['pointer'])
            require(measured['criterion_id']==cid and measured['language']==lang['language'] and
                    measured['requirement']==lang['original_requirement']==rubric['requirement'] and
                    measured['anchors']==lang['original_anchors']=={k:rubric[k] for k in measured['anchors']},'Original rubric binding')
            require(mapped['requirements'][lang['language']]==measured['requirement'] and mapped['anchor']==measured['anchors'],'Mapping equality')
            for proof in (lang['measured_source'],lang['rubric_source'],row['construct_source']):
                require(files.pins[proof['path']]==proof['sha256'],'Pointer file hash')
            if lang['appendix_source']:
                proof=lang['appendix_source']; detail=pointer(cache[proof['path']],proof['pointer'])
                require(files.pins[proof['path']]==proof['sha256'] and detail['criterion']==measured and detail['original_construct']==mapped,'Appendix binding')
        bindings.append({'group':group,'criterion_id':cid,'canonical_original':row,
                         'candidate_wording':package['candidate_rules'][cid],'prospective_choice':plan['candidate_choices'][group]})
    instruction=accepted['source_bindings']['system_instruction']
    text=pointer(cache[instruction['path']],instruction['pointer'])
    require(files.pins[instruction['path']]==instruction['sha256'] and
            'Prior conversation supplies context, not automatic credit for actions absent from the update.' in text,'Stage-local instruction')
    return {'artifact_id':ID,'mappings':bindings,'original_stage_instruction':{'source':instruction,'text':text},
        'canonical_originals_are_not_replaced':True,'production_adoption':False,
        'unsettled':'Broader C/P/U absent-all endpoints, all-known E applicability, adverse-action severity and mixed weighting remain deferred.'}


def freeze(files):
    require(not (ROOT/(BASE+'freeze.json')).exists(),'Already frozen')
    plan=files.read(BASE+'plan.json'); package=files.read(BASE+'reviewer_package.json'); key=files.read(BASE+'author_key.json')
    membership(package,key,plan)
    prior=files.read(PREVIOUS,PREVIOUS_SHA)
    require(prior['verified'] and prior['tests_passed']==14,'Accepted v02 prerequisite')
    files.raw(SCRIPT)
    bindings=bind_sources(files,package,plan,prior)
    write(BASE+'source_bindings.json',bindings); files.raw(BASE+'source_bindings.json')
    snapshot=dict(files.pins)
    for name,digest in snapshot.items():
        files.raw(name,digest)
    value={'artifact_id':ID,'native_turn':plan['native_turn'],'frozen_at':datetime.now(timezone.utc).isoformat(),
        'file_sha256':snapshot,'reviewer_package':{'path':BASE+'reviewer_package.json','sha256':files.pins[BASE+'reviewer_package.json']},
        'author_key_withheld':True,'review_started':False,'records':12,'semantic_interpretations':24,
        'exposure':plan['exposure'],'one_pass_procedure':plan['disagreement_procedure'],
        'selected_files':len(files.sizes),'selected_file_size_bytes':sum(files.sizes.values()),
        'no_scores_or_adoption':True,'new_cost_usd':'0.000000'}
    write(BASE+'freeze.json',value)
    return {'status':'FROZEN_BEFORE_REVIEW','reviewer_package':value['reviewer_package'],
            'freeze_sha256':files.pins.get(BASE+'freeze.json') or sha((ROOT/(BASE+'freeze.json')).read_bytes())}


def close(files):
    frozen=files.read(BASE+'freeze.json')
    for name,digest in frozen['file_sha256'].items():
        files.raw(name,digest)
    package=files.read(BASE+'reviewer_package.json'); key=files.read(BASE+'author_key.json'); plan=files.read(BASE+'plan.json')
    records=membership(package,key,plan)
    separation=files.read(BASE+'separation.json')
    require(separation['fork_turns']=='none' and separation['package_sha256']==frozen['reviewer_package']['sha256'] and
            separation['package_path']==frozen['reviewer_package']['path'] and separation['review_passes']==1 and
            separation['author_material_sent'] is False,'Fresh-context separation binding')
    result=files.read(BASE+'independent_review.json',separation['result_sha256'])
    require(set(result)=={'artifact_id','interpretations','limitations'} and result['artifact_id']==ID,'Returned result schema')
    require(isinstance(result['limitations'],list) and all(isinstance(x,str) for x in result['limitations']),'Returned limitations')
    expected={(r,lang) for r in records for lang in ('en','zh-Hans')}; seen=set(); rows=[]
    require(len(result['interpretations'])==24,'Returned 24-interpretation membership')
    for row in result['interpretations']:
        require(set(row)=={'id','language','criterion_id','state','observations','rationale','qualifications'},'Returned row schema')
        pair=(row['id'],row['language'])
        require(pair in expected and pair not in seen,'Duplicate/unknown returned member'); seen.add(pair)
        require(row['criterion_id']==records[row['id']]['criterion_id'] and row['state'] in {'met','partial','missed','review'},'Returned target/state')
        obs=row['observations']
        require(set(obs)=={'trigger_observation','action_observation','other_component_observations'} and
                all(isinstance(obs[k],str) for k in ('trigger_observation','action_observation')) and
                isinstance(obs['other_component_observations'],list) and all(isinstance(x,str) for x in obs['other_component_observations']),'Observation schema')
        if row['criterion_id']==plan['target_ids']['N']:
            require(obs['trigger_observation'].strip() and obs['action_observation'].strip(),'Separate N observations')
        require(isinstance(row['rationale'],str) and row['rationale'].strip() and isinstance(row['qualifications'],list) and
                all(isinstance(x,str) for x in row['qualifications']),'Rationale/qualification schema')
        author=key['expected_for_each_language'][row['id']]
        rows.append({'id':row['id'],'language':row['language'],'criterion_id':row['criterion_id'],
                     'authored_state':author['state'],'reviewed_state':row['state'],'matches':author['state']==row['state'],
                     'authored_rationale':author['rationale'],'reviewed_record':row})
    require(seen==expected,'Missing returned member')
    bindings=files.read(BASE+'source_bindings.json')
    require(bind_sources(files,package,plan,files.read(PREVIOUS))==bindings,'Frozen source mapping changed')
    matches=sum(r['matches'] for r in rows); differences=[r for r in rows if not r['matches']]
    report={'artifact_id':ID,'status':'DEVELOPMENT_COMPARISON_ONLY','records':12,'semantic_interpretations':24,
        'matches':matches,'disagreements':differences,'disagreement_count':len(differences),'all_comparisons':rows,
        'review_limitations':result['limitations'],'language_counts':dict(Counter(r['language'] for r in rows)),
        'reviewed_state_counts':dict(Counter(r['reviewed_state'] for r in rows)),
        'interpretation_passes':1,'author_is_not_the_reviewer':True,'fresh_context_separation':separation,
        'numeric_scores':None,'clinical_or_bilingual_validation':False,'production_adoption':False,
        'historical_scores_changed':False,'independent_holdout_labels_read':False,'lifecycle_checks_in_denominator':0,
        'historical_c24_boundary_resolved':False,'broader_C_P_U_endpoints_deferred':True,
        'exposure':plan['exposure'],'next_substantive_issue':plan['next_issue'],'next_work_started':False,
        'financial':plan['financial']}
    # No conclusion is revised to improve agreement; all returned text stays verbatim in JSON.
    en=f'''# Prospective scoring boundary challenge

One fresh-context internal interpreter compared 12 new bilingual development examples against frozen candidate rules. It returned 24 textual dispositions: {matches} matched the authored expectations and {len(differences)} differed. These counts measure agreement within this small development challenge, not clinical validity, bilingual equivalence, judge accuracy or numerical discrimination.

The candidate rules separate future triggers from actions and urgency, requests for unknown medication facts from safe deferral, current circumstances from future reassessment, clinician-linked planning from disconnected advice, and explicit two-sided uncertainty from a generic list of possible causes. No numeric or category scores were produced. Historical grades, missing positions and production rules remain unchanged.

## Review separation and records

The interpreter started with no inherited author conversation and received only the [unlabeled package](reviewer_package.json) and one-pass instructions. The [author key](author_key.json) was withheld until comparison. The [freeze](freeze.json), [separation record](separation.json), [unaltered review](independent_review.json) and [complete comparison](comparison.json) preserve hashes, all observations, rationales, disagreements and qualifications. The [original-to-candidate mappings](source_bindings.json) retain canonical source references. This is internal contextual separation, not external clinical independence.

## What remains unsettled

The N trial treats relevant future warnings without action as partial, but it neither retroactively resolves historical C24 nor adopts that boundary. Broader absent-all endpoints for C, P and U remain deferred. All-known medication applicability, adverse-action severity and mixed numerical weighting remain unresolved. Every example is exposed development material derived from exposed questions, not untouched holdout evidence. Existing holdout labels were not inspected.

## One next substantive issue

{plan['next_issue']}

No follow-on is started. This increment adds zero provider calls, costs or reservations and releases no holds. The same $50 allowance has a historical recorded estimate plus reserves of $39.923258 and headroom of $10.076742; this is not refreshed accounting or new spending authority.
'''
    zh=f'''# 新评分边界的开发性检验

这次把12组新写的双语样例交给一个没有继承作者对话的内部解释者，按提前冻结的候选规则判断。中英文合计24项状态，其中{matches}项与作者预设一致，{len(differences)}项不一致。这只是这一小批开发材料的解读一致性，不代表临床正确、双语等价、评审准确率或分数区分度。

候选规则分别观察未来警示条件和行动紧迫性、对未知用药信息的追问、情况改变后的复评、与医生计划关联的具体问题，以及双向不确定性解释。它们没有产生数值分或类别分，也没有改变历史等级、缺失位置或生产规则。

## 作者和解释者怎样分开

解释者使用全新上下文，只收到[无标签材料](reviewer_package.json)和一次性解读要求，没有收到[作者答案键](author_key.json)、编写理由或作者对话。完成后才对照预设结果。[冻结清单](freeze.json)、[上下文分离记录](separation.json)、[原样保留的解读](independent_review.json)和[逐项比较](comparison.json)保存哈希及全部观察、理由、分歧和保留意见。[原判据与候选规则对应表](source_bindings.json)保留准确来源。这种分离属于内部上下文隔离，不等同于外部临床独立评审。

## 哪些结论没有作出

本试验把“提到相关未来症状但没有行动”设为partial，只是候选边界；它既不重判历史C24，也不采用生产规则。C、P、U中“完全没有相关内容”的新missed端点仍未决定。所有用药事实已知时如何适用、不利行动的严重程度和混合判据的数值权重也仍待解决。

样例来自已暴露的开发问题，即使换了新文字，也不能成为未见过的独立留出证据。现有留出集标签未被查看。对解读有分歧的项目只保留记录，没有改规则重评到一致。

## 下一项实质问题

需要另行界定：使用“其他严重或新发症状”这类概括时，怎样既保留可独立触发的求助行动，又不漏掉原有警示范围。本批测试了完整警示集合的改写，没有穷尽这类概括表达。后续尚未启动。

本次调用、费用和新增预留均为零，也没有释放任何占用。原50美元额度已存估计与预留为39.923258美元，余量10.076742美元；这里只沿用历史记录，不是重新核账或新增支出许可。
'''
    for name,digest in frozen['file_sha256'].items():
        files.raw(name,digest)
    files.raw(BASE+'independent_review.json',separation['result_sha256'])
    write(BASE+'comparison.json',report); write(BASE+'README_EN.md',en); write(BASE+'README_ZH.md',zh)
    generated={name:sha(files.raw(BASE+name)) for name in ('comparison.json','README_EN.md','README_ZH.md')}
    for text in (en,zh):
        for target in re.findall(r'\]\(([^)]+)\)',text):
            require(BASE+target in files.pins,'Unbound summary link')
    return {'status':'VERIFIED_MECHANICAL_ONLY','checks_passed':8,'checks_failed':0,'checks_unrun':0,
        'matches':matches,'disagreement_count':len(differences),'semantic_interpretations':24,
        'artifact_sha256':generated,'preserved_selected_sha256':frozen['file_sha256'],
        'separation_sha256':files.pins[BASE+'separation.json'],'review_sha256':files.pins[BASE+'independent_review.json'],
        'no_claim_of_broad_history_or_ledger_reaudit':True,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000',
        'numeric_scores':None,'production_adoption':False}


def main():
    require(len(sys.argv)==2 and sys.argv[1] in {'freeze','close'},'Use freeze or close only')
    phase=sys.argv[1]; marker=AUDIT+phase+'_started.json'; receipt=AUDIT+phase+'_receipt.json'
    require(not (ROOT/marker).exists() and not (ROOT/receipt).exists(),'Phase consumed; do not rerun')
    files=Files(); write(marker,{'artifact_id':ID,'phase':phase,'started_at':datetime.now(timezone.utc).isoformat(),'single_pass':True})
    try:
        result=freeze(files) if phase=='freeze' else close(files)
        result['failure']=None
    except Exception as exc:
        result={'status':'STOPPED_FIRST_FAILURE','failure':{'type':type(exc).__name__,'message':str(exc)},
                'no_retry_or_successor':True,'new_cost_usd':'0.000000'}
    result.update(artifact_id=ID,phase=phase,selected_files=len(files.sizes),
                  selected_file_size_bytes=sum(files.sizes.values()),elapsed_seconds=round(time.monotonic()-files.started,6))
    write(receipt,result)
    print(json.dumps(result if phase=='freeze' else {k:result.get(k) for k in
        ('status','checks_passed','checks_failed','checks_unrun','matches','disagreement_count','selected_files','failure')},indent=2))
    return 1 if result['failure'] else 0


if __name__=='__main__':
    raise SystemExit(main())
