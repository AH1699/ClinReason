"""Runnable native offline example: compact review -> adopted scoring arithmetic."""
from copy import deepcopy
import json
from pathlib import Path
from . import protocol as p

def encoded(v):return json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()
def response(packet,states=None,level=None):
    h=packet['host'];refs=packet['payload']['evidence'];q=refs[0]['text'][:200]
    states=states or {o['id']:'unclear' for o in packet['payload']['obligations']}
    observations=[]
    for oid,state in states.items():
        observations.append({'id':oid,'state':state,'support':[{'id':refs[0]['id'],'quote':q}] if state=='supported' else [],'opposition':[{'id':refs[0]['id'],'quote':q}] if state=='opposed' else [],'rationale':'Authored software fixture, not an independent semantic judgment.'})
    return {'token':packet['token'],'whole_answer_reviewed':True,'observations':observations,'level':level,'rationale':'Authored software fixture; numeric level is stipulated independently of observation count.','critical':[{'id':k,'state':'absent','evidence':[],'rationale':'Authored fixture.'} for k in h['critical_map']]}

def definition(obligations):
    return {'version':p.prior.VERSION,'composition':{'function':'ALL'},'components':{'function':[{'id':k,'definition':v,'target_polarity':'required_function'} for k,v in obligations]}}

def compound_examples():
    texts={'en':[('partial','Request current renal-function testing.',['supported','absent','absent']),('complete','Request current renal-function, urea and electrolyte testing.',['supported']*3),('unclear','Assess the kidneys.',['unclear','absent','absent'])],
           'zh-Hans':[('partial','安排现在的肾功能检验。',['supported','absent','absent']),('complete','安排现在的肾功能、尿素和电解质检验。',['supported']*3),('unclear','评估肾脏情况。',['unclear','absent','absent'])]}
    defs={'en':[('renal','Current renal-function laboratory test requested.'),('urea','Current urea test requested.'),('electrolytes','Current electrolyte tests requested.')],
          'zh-Hans':[('renal','提出现在进行肾功能实验室检验。'),('urea','提出现在进行尿素检验。'),('electrolytes','提出现在进行电解质检验。')]}
    rows=[]
    for lang,examples in texts.items():
        for label,answer,states in examples:
            packet=p.prepare(definition(defs[lang]),'Authored language fixture for a previously declared testing requirement; no real patient or new clinical advice.',answer,lang,{'boundary_mode':'observation_only','levels':{},'unresolved_reason':'Descriptive split only; no numeric resolution.'},{},{'judge':'fixture','model':'fixture','settings_sha256':'c'*64,'purpose':'compound observation software demonstration'})
            v=response(packet,dict(zip(packet['host']['obligation_map'],states)))
            rows.append({'language':lang,'author_label':label,'packet':packet,'authored_response':v,'result':p.inspect(packet,encoded(v),expected_binding=packet['binding_sha256'])})
    return rows

def scoring_rehearsal():
    source=p.scoring.example();plan=source['plan'];sources=source['sources'];compiled=[]
    for c in plan['criteria']:
        for judge in plan['judges']:
            packet=p.prepare(definition([('a','First stipulated meaning.'),('b','Second stipulated meaning.')]),sources['contexts'][c['context_sha256']],sources['answers'][c['answer_sha256']],c['language'],sources['anchors'][c['anchor_sha256']],{k:'Authored safety predicate.' for k in c['critical_error_ids']},{'judge':judge,'model':plan['judge_models'][judge],'settings_sha256':plan['judge_settings_sha256'][judge],'purpose':'authored end-to-end scoring rehearsal'})
            v=response(packet,{'o0':'supported','o1':'absent'},3)
            compiled.append({'criterion':c,'judge':judge,'packet':packet,'response':v,'request':'fixture-compact-'+str(len(compiled))})
    variants={};inputs={};rejections={}
    for name in ('complete_fixture','missing_review','reviewed_null','malformed_review','judge_gap','critical_present','critical_unclear'):
        judgments=[];errors=[]
        for i,x in enumerate(compiled):
            v=deepcopy(x['response'])
            if i==0:
                if name=='missing_review':continue
                if name=='reviewed_null':v['level']=None
                if name=='malformed_review':v['observations'].pop()
                if name=='judge_gap':v['level']=1
                if name in ('critical_present','critical_unclear'):
                    v['critical'][0]['state']='present' if name=='critical_present' else 'unclear'
                    if name=='critical_present':v['critical'][0]['evidence']=deepcopy(v['observations'][0]['support'])
            try:j=p.handoff(plan,x['criterion'],sources,x['packet'],encoded(v),judge=x['judge'],physical_request_id=x['request']);judgments.append(j)
            except ValueError as e:errors.append({'position':i,'error':str(e),'no_salvage':True})
        variants[name]=p.scoring.score(plan,judgments,sources);inputs[name]=judgments;rejections[name]=errors
    return {'evidence_kind':'authored_software_fixture','source_plan':plan,'compiled_requests':compiled,'judgments':inputs,'results':variants,'rejections':rejections,'policy_sha256':p.scoring.POLICY_SHA,'measured_model_performance':False,'official_scores':None}

def build():
    value={'version':p.VERSION,'schema':p.schema(),'schema_bytes':len(encoded(p.schema())),'compound_examples':compound_examples(),'scoring_rehearsal':scoring_rehearsal(),'new_provider_calls':0,'historical_scores_changed':False,'clinical_validation':False,'provider_schema_acceptance_tested':False,'adopted':False}
    return value

def render(v,lang='en'):
    lines=['# Compact review contract / 紧凑审查契约','','Offline authored fixtures only. No provider calls, model performance or clinical validation.','',f"One uniform schema: {v['schema_bytes']} bytes; source hashes stay host-side.",'','| Language | Fixture | Function | Grade |','|---|---|---|---|']
    for r in v['compound_examples']:lines.append(f"| {r['language']} | {r['author_label']} | {r['result']['functions']['function']['state']} | null |")
    lines+=['','| Scoring fixture | Raw overall | Eligible overall | Planned judgments |','|---|---:|---:|---:|']
    for name,r in v['scoring_rehearsal']['results'].items():lines.append(f"| {name} | {r['raw_overall']['score']} | {r['eligible_overall']['score'] if r['eligible_overall'] else None} | {sum(s['planned_judgments'] for s in r['audit']['slices'])} |")
    lines+=['','75 is stipulated arithmetic from independently supplied fixture grades, not a target score or a sum of observation atoms.','中文：部分覆盖、全部覆盖、含义未决分开保留；观察项不加分。缺审查、审查后空档、格式拒绝、大分歧和安全门槛沿用既有计分规则。示例75不是模型成绩。','The handoff is source-bound but does not authenticate a provider receipt. A future collector still needs the existing dispatch, accounting and no-resend safeguards. The smaller schema has offline checks only; hosted acceptance is not claimed.']
    return '\n'.join(lines)+'\n'

def export(v,directory):
    path=Path(directory);path.mkdir(parents=True,exist_ok=False)
    files={'PACKAGE.json':json.dumps(v,ensure_ascii=False,indent=2)+'\n','READOUT.md':render(v),'READOUT.zh.md':render(v,'zh-Hans')}
    for k,s in files.items():(path/k).write_text(s)
    manifest={k:p.scoring.text_sha(s) for k,s in files.items()};(path/'MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n');return manifest
