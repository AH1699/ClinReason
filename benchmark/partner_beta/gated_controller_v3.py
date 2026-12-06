"""Versioned operator route composing frozen v2 planning/codecs/scoring.

Only transport/admission and cross-unit storage orchestration are new. No score,
case, rubric, judge, population or exposure-policy changes are introduced.
"""
from collections import Counter
from pathlib import Path
from types import MappingProxyType
import base64
import hashlib

from . import gated_policy_v1 as p
from .intent_ledger_v1 import Registry
from .gated_http_v1 import HTTPAttempt,MockHTTPFactory,profile
from .budget import require,sha,ticks,encoded

EXAMPLE='config/partner_beta_gated_v3.example.json'
FAULTS=p.shared.FAULTS|{'partial','truncated','oversized','fees','credential'}
SECURE_CREDENTIAL_PROVIDERS=MappingProxyType({})


def initialize(directory,config,runtime=None):
    runtime=runtime or p.Runtime('mock_http');runtime.admit();config=p.configuration(config)
    directory=Path(directory).absolute();runtime.storage_path(directory/'project.sqlite')
    require(not directory.exists(),'Existing project cannot be reset or replaced')
    directory.mkdir(mode=0o700)
    reg=Registry.create(directory/'project.sqlite',runtime);iid=reg.intent(config)
    p.shared.runner.write(directory/'project.json',{'intent':iid,'fixture_only':True,'version':p.VERSION})
    return iid


def unit(directory,uid,*,runtime=None,faults=None,credential_supplier=None):
    runtime=runtime or p.Runtime('mock_http');runtime.admit()
    directory=Path(directory).absolute();reg=Registry(directory/'project.sqlite',runtime)
    iid=p.shared.runner.read(directory/'project.json')['intent']
    execute_unit(reg,iid,uid,faults=faults,credential_supplier=credential_supplier)
    return report(directory)


def execute_unit(reg,iid,uid,*,faults=None,credential_supplier=None):
    runtime=reg.runtime;m=reg.get_manifest(iid)
    faults=faults or [];seen=set()
    for f in faults:
        require(set(f)=={'slot','attempt','fault'} and type(f['slot']) is int and 0<=f['slot']<272
                and type(f['attempt']) is int and f['attempt'] in (0,1) and f['fault'] in FAULTS,'Unknown fixture fault')
        require((f['slot'],f['attempt']) not in seen,'Duplicate fixture fault');seen.add((f['slot'],f['attempt']))
        require(runtime.mode=='mock_http','Fault injection forbidden for production')
    reg.start_unit(iid,uid);reason='complete_intent';calls=0
    try:
        while True:
            pending=reg.next_slot(iid)
            if pending is None:break
            slot,attempt=pending;row=m['rows'][slot]
            with reg.connection() as db:ctx=reg.context(m,slot,db)
            fault=next((f['fault'] for f in faults if (f['slot'],f['attempt'])==pending),None)
            factory=MockHTTPFactory(row,ctx,fault) if runtime.mode=='mock_http' else None
            r=HTTPAttempt(reg,connection_factory=factory,credential_supplier=credential_supplier).exchange(iid,uid,slot,attempt,ctx)
            calls+=1
            if reg.snapshot()['halted']:reason='halted_uncertainty_or_rejection';break
            if r['state'] not in ('accepted','malformed'):reason='nonrecoverable_result';break
    except (ValueError,KeyError,TypeError):reason='guard_or_transport_stop'
    finally:reg.close_unit(uid,reason)
    return reason


class ProductionBinding:
    """Resolve reviewed authority/storage/provider references, never caller flags."""
    def resolve(self,directory,intent_digest):
        runtime=p.Runtime('production',intent_digest=intent_digest);runtime.admit()
        record=p.PRODUCTION_INTENTS[intent_digest];m=record['manifest'];runtime.admit(m)
        path=runtime.storage_path(Path(directory).absolute()/'aggregate.sqlite')
        supplier=SECURE_CREDENTIAL_PROVIDERS.get(m['account']['account_ref'])
        require(callable(supplier),'Secure runtime binding unavailable; no ledger write or credential lookup')
        return runtime,path,m,supplier


def run_authorized(directory,intent_digest,uid):
    """Production-facing facade; default resolver denies before I/O today."""
    runtime,path,m,supplier=ProductionBinding().resolve(directory,intent_digest)
    runtime.admit(m);runtime.storage_path(path)
    reg=Registry(path,runtime) if path.exists() else Registry.create(path,runtime)
    iid=sha({'measurement':m['measurement_sha256']})
    with reg.connection() as db:existing=db.execute('SELECT id FROM intents WHERE id=?',(iid,)).fetchone()
    if existing is None:reg.bind_exact_intent(m)
    else:require(reg.get_manifest(iid)==m,'Existing exact production intent changed')
    execute_unit(reg,iid,uid,credential_supplier=supplier)
    return report_registry(Registry(path))


def report(directory):
    directory=Path(directory).absolute()
    paths=[directory/name for name in ('project.sqlite','aggregate.sqlite') if (directory/name).exists()]
    require(len(paths)==1,'One exact saved registry required')
    return report_registry(Registry(paths[0]))


def report_registry(reg):
    snap=reg.snapshot();require(snap['units'] and all(u['state']=='closed' for u in snap['units'].values()),'No final verification of active/unstarted units')
    with reg.connection() as db:manifests={iid:reg.get_manifest(iid,db) for iid in snap['intents']}
    cards=[];counts=Counter();per_intent={};answers={};outcomes={}
    for iid,m in manifests.items():
        require(sha(reg.anchor)==m['anchor_sha256'] and p.shared.schedule(reg.bundle,m['config'])==(m['cells'],m['rows']),'Frozen panel/config binding')
        require(m['judge_contract']==p.shared.refs.VERSION and m['max_recoveries']==6 and m['coverage_proposal_effective'] is False,'Protocol change')
        per_intent[iid]=[];answers[iid]={};outcomes[iid]={}
    for r in snap['requests']:
        iid=r['intent'];m=manifests[iid];row=m['rows'][r['slot']];local=answers[iid]
        a={s:local[row['cell_id'],s] for s in p.shared.runner.STAGES if (row['cell_id'],s) in local}
        ctx=p.shared.context(m,reg.bundle,row,a)
        require(ctx==r['context'] and p.quote(m,row,ctx)==r['quote'],'Saved request or pricing binding changed')
        require(r['logical']==p.logical_id(row['id']) and r['id']==sha({'logical':r['logical'],'attempt':r['attempt']})
                and r['job_id']==row['id'],'Stable identity changed')
        prior=per_intent[iid]
        require(all(any(x['slot']==s and x['state']=='accepted' for x in prior) for s in range(r['slot'])),'Replayed order changed')
        same=[x for x in prior if x['logical']==r['logical']]
        if r['attempt']:
            require(len(same)==1 and same[0]['recoverable'] and same[0]['state']=='malformed'
                    and r['linked']==same[0]['id'] and r['context']==same[0]['context']
                    and row['kind']=='judge_first' and sum(x['attempt'] for x in prior)<6,'Recovery binding/limit changed')
        else:require(not same and r['linked'] is None,'Duplicate primary')
        prior.append(r);cap=r['capture']
        if cap is not None:
            raw=base64.b64decode(cap['body_base64'],validate=True)
            require(hashlib.sha256(raw).hexdigest()==cap['body_sha256'] and len(raw)==cap['bytes'],'Capture bytes changed')
            require(cap['profile']==profile(m,row) and cap['limits']==p.request_limits(m,row),'Capture destination/limits changed')
        if r['state'] in ('unknown','reserved','dispatched','not_sent'):
            require(r['exposure']==ticks(r['quote']['maximum_usd']),'Uncertain reserve released')
        else:
            require(cap is not None and cap['complete'],'Completed body missing')
            value,bill,failure,recoverable=p.evaluate(m,row,ctx,{'raw':raw,'http_status':cap['http_status']})
            state='accepted' if value is not None else ('malformed' if recoverable else 'rejected')
            amount=ticks(r['quote']['maximum_usd']) if bill is None else ticks(bill['estimated_reserved_usd'])
            if bill is None or bill['unexpected']:amount=max(ticks(r['quote']['maximum_usd']),amount)
            require((value,bill,failure,recoverable,state,amount)==(r['value'],r['billing'],r['failure'],r['recoverable'],r['state'],r['exposure']),
                    'Outcome/accounting replay changed')
            if state=='accepted':
                require(row['id'] not in outcomes[iid],'First valid already selected')
                outcomes[iid][row['id']]={'status':'accepted','result':value}
                if row['kind']=='candidate':local[row['cell_id'],row['stage']]=value['text']
        counts[r['state']]+=1
    for iid,m in manifests.items():
        card=next(c for c in p.shared.runner.scorecards(m['cells'],outcomes[iid],reg.bundle,m['config']['adapter']['model']) if c['judge']==p.shared.refs.MODEL)
        cards.append({'intent':iid,'fixture_scorecard':card,'primary_dispatched':sum(r['attempt']==0 and r['id'] in snap['dispatch_ids'] for r in per_intent[iid]),
                      'recovery_dispatched':sum(r['attempt']==1 and r['id'] in snap['dispatch_ids'] for r in per_intent[iid]),'planned_primary':272})
    return {'version':p.VERSION,'final_closed_replay':True,'fixture_only':snap['fixture_only'],'measured_model_scores':not snap['fixture_only'],
            'live_gate_enabled':False,'paid_calls_this_milestone':0,'clinical_validation':False,'coverage_proposal_effective':False,
            'shared_scoring_route':'controller_gemini_v2.context + frozen decode + runner.scorecards/S36/S99',
            'states':dict(counts),'dispatches':snap['dispatches'],'scorecards':cards,'budget':snap,
            'source_anchor_sha256':sha(reg.anchor),'historical_scores_mixed':False,'saved_answers_imported':0}


def compact(result):
    b={k:v for k,v in result['budget'].items() if k not in ('requests','units','intents','dispatch_ids')}
    return {**{k:v for k,v in result.items() if k not in ('budget','scorecards')},'budget':b,
            'cards':[{'candidate':c['fixture_scorecard']['candidate'],'point_cells':c['fixture_scorecard']['headline']['point_cells'],
                      'planned_cells':68,'primary_dispatched':c['primary_dispatched'],'recovery_dispatched':c['recovery_dispatched']} for c in result['scorecards']]}
