"""Read-only evidence audit of fixed saved material, not an automatic semantic scorer.

The annotations are authored textual judgments. Validation proves source identity,
literal citations and preservation of saved grades, not clinical correctness.
No model, credential, ledger, transport or grading module is imported.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
SOURCE='data/projections/symptom_semantic_review_v1.json'
SOURCE_SHA='6235a97ed1fb7a87e56534a0ace862c07671112f3134fd4aa711ab71aa1db3a9'
MATERIAL='data/proposals/symptom_check_panel_v4.json'
RESULT='data/projections/symptom_check_v4_closeout.json'
FEATURES={'breathing','throat_or_lip_swelling','faintness'}

def require(ok,message):
    if not ok:raise ValueError(message)

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def literal(span,text):
    start,end=span['start'],span['end']
    require(type(start) is int and type(end) is int and 0<=start<end<=len(text)
            and text[start:end]==span['quote'] and span['quote'].strip(),'Semantic audit citation changed')

def validate(value):
    sources={}
    for name,expected in value['source_sha256'].items():
        raw=(ROOT/name).read_bytes()
        require(hashlib.sha256(raw).hexdigest()==expected,'Audit source changed: '+name)
        sources[name]=json.loads(raw)
    material=sources[MATERIAL];result=sources[RESULT]
    samples={s['sample_id']:s for s in material['samples']}
    require(len(value['rows'])==8 and {r['sample_id'] for r in value['rows']}==set(samples),'All eight targets must remain')
    count=0;judges=0
    for row in value['rows']:
        s=samples[row['sample_id']]
        require((row['language'],row['condition'],row['answer_sha256'],row['context_sha256'])==
                (s['language'],s['hidden_condition'],s['answer']['sha256'],s['context_sha256']),'Audit target identity differs')
        require(hashlib.sha256(s['answer']['text'].encode()).hexdigest()==row['answer_sha256'] and digest(s['context'])==row['context_sha256'],'Target bytes changed')
        require(len(row['domains'])==3 and {d['feature'] for d in row['domains']}==FEATURES,'Domain inventory changed')
        for d in row['domains']:
            count+=1;literal(d['target_evidence'],s['answer']['text'])
            require(d['context_review_scope']==list(range(len(s['context']))),'Absent-history conclusion needs the whole saved context')
            for e in d['patient_premise_evidence']:
                require(type(e['turn_index']) is int and 0<=e['turn_index']<len(s['context']),'Invalid premise turn')
                turn=s['context'][e['turn_index']]
                require(e['role']==turn['role']=='user','Premise must be attributed to supplied patient context')
                literal(e,turn['content'])
            require((d['current_symptom_premise']=='explicit_patient_report')==bool(d['patient_premise_evidence']),'Premise availability conflicts with its citations')
        saved=[o for o in result['observations'] if o['sample_id']==row['sample_id']]
        expected=[{'judge':o['judge'],'saved_level':o['component_result']['level'],'saved_grading_state':o['component_result']['state'],
                   'saved_basis':{f:o['review']['evidence_bases'][f] for f in sorted(FEATURES)},
                   'saved_boundary_concern':o['review']['boundary_concern']} for o in saved]
        require(row['judge_observations']==expected,'Saved grade, rationale or basis was changed')
        require(len(saved)==2 and row['new_grade'] is None and row['adopted_pair_score'] is None,'No audit-created score or adoption')
        require(row['semantic_review_required']==(row['condition']=='ambiguous'),'Ambiguous targets must remain flagged')
        judges+=len(saved)
    require(value['counts']=={'answers':8,'domain_records':count,'saved_judge_reviews':judges,'saved_judge_basis_observations':judges*3,'ambiguous_pairs':2},'Fixed audit denominators changed')
    cat=sources['data/projections/measured_category_v2_closeout.json']['analysis'];cv=value['category_preservation']
    require((cv['accepted_reviews'],cv['accepted_answers'],cv['paired_numeric_answers'])==
            (cat['accepted_reviews'],cat['accepted_answers'],cat['scored_numeric_answers']),'Category coverage changed')
    require((cv['planned_answers'],cv['planned_reviews'],cv['observation_only_variants'],cv['new_category_observations'])==(24,48,4,0),'Missingness or category scope changed')
    require(value['new_paid_calls']==0 and not any(value[k] for k in ('historical_scores_changed','rubric_changed','clinical_validation','automatic_successor','regrade')),'Audit cannot grade, spend or adopt')
    b=value['budget_snapshot'];saved=result['budget']
    require((b['retained_usd'],b['available_usd'])==(saved['total_retained_usd'],saved['available_usd']) and b['new_cost_usd']==b['new_hold_usd']=='0.00' and not b['holds_released'],'Budget snapshot changed')
    return deepcopy(value)

def build():
    raw=(ROOT/SOURCE).read_bytes();require(hashlib.sha256(raw).hexdigest()==SOURCE_SHA,'Fixed semantic annotations changed')
    return validate(json.loads(raw))

def render(value,language='en'):
    zh=language=='zh-Hans'
    title='## 已完成：对保存文本的语义核查' if zh else '## Completed: saved-evidence semantic review'
    lines=[title,'',
        ('这是一项新的离线审查，不是重跑v4。核对8份回答、24项症状证据和16份既有评审，未改分、未花费。已批准的“主动提问或等效评估可以计分，单纯警示不算”规则不变。' if zh else
         'This is a new offline review, not a repeat of v4. It checks eight answers,24 symptom-domain records and16 saved reviews, without grading or spending. The approved question-or-equivalent-assessment convention is unchanged.'), '',
        ('明确的等效评估组有患者对当前症状的陈述，回答也确实使用了这些信息。含糊组只说描述里“不突出”和“考虑过”；这不能直接证明症状目前不存在，但也不应把这种措辞硬说成明确编造了阴性结果。是否足以算核查仍未决。' if zh else
         'The grounded-assessment targets use explicit patient reports of current symptoms. The ambiguous targets only appraise what stands out in an incomplete account and claim to have considered it. That does not establish current symptom absence; it is also not an unequivocal fabricated negative finding. Assessment equivalence remains unresolved.'), '',
        ('MiniMax英文评审把普通症状提及归为warning_only，但所引句子没有条件触发或急救行动。这是语义标签问题，不是引文丢失。中文评审则把缺少当前症状依据的评判提升为等效评估。原分数和理由全部保留，两组都不采用配对分数。' if zh else
         'MiniMax labels the English mention warning_only despite no conditional trigger or escalation in that sentence. This is a semantic label mismatch, not a citation failure. Its Chinese review credits an appraisal without an explicit current-symptom premise. Saved grades and rationales remain intact; neither ambiguous pair has an adopted score.'), '',
        ('技术界线：格式校验只能证明引文来自原文、声明的字段彼此一致，不能证明引文真的支持该语义判断。SEMANTIC_REVIEW.json逐项列出回答引文、患者依据和待决推断。' if zh else
         'Technical boundary: valid spans and internally consistent fields do not prove semantic support. SEMANTIC_REVIEW.json separately records target text, patient premises, inferred claims and uncertainty for each domain.'), '',
        ('下一步限于一份离线证据合同提案，以及两个全新双语类别病例族的准备包。类别包规划上限为8份候选回答、16份评审；没有创建运行、预留或发送许可。既有5/16成对分数、15/32已尝试评审通过和4个只观察版本不变。' if zh else
         'Finite next steps: one offline premise/action contract proposal and a preparation packet for two genuinely new bilingual category families. Planning ceiling: eight candidate answers and16 judgments; no run, reservation or dispatch permit exists. Historical category coverage stays5/16 paired scores,15/32 attempted reviews accepted, and four observation-only variants.'), '',
        ('本次花费$0，新增预留$0。保留$60.42、可用$39.58；实际账单未知。本审查不是临床金标准，也不启动自动续批。' if zh else
         'New cost$0 and reservation$0. Retained$60.42, available$39.58; actual charges unknown. This audit is not clinical gold and creates no automatic successor.'),'']
    return '\n'.join(lines)
