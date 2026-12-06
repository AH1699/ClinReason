"""Saved-data-only closed-unit replay. No credentials, network or runtime start."""
from collections import Counter
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
import json
import sqlite3

from benchmark.partner_beta import finer_live_v3 as l


def executor_timing(emitted, snapshot, journal_events):
    """Authenticate console markers against the closed journal, without liveness claims."""
    l.p.require(all(x['unit_id']==l.UNIT_ID for x in emitted),'Executor log unit mismatch')
    allowed={'paid_admission','durable_dispatch_intent','request_captured','closed'}
    l.p.require(all(x['event'] in allowed for x in emitted),'Unknown executor marker')
    admissions=[x for x in emitted if x['event']=='paid_admission']
    closes=[x for x in emitted if x['event']=='closed']
    l.p.require(len(admissions)==len(closes)==1 and emitted[0]==admissions[0] and emitted[-1]==closes[0]
        and closes[0]['dispatches']==snapshot['dispatches'],'Executor/closed journal disagreement')
    meta=snapshot['unit'];rows={x['position']:x for x in snapshot['requests']}
    l.p.require(closes[0]['reason']==meta['stop_reason'],'Console/journal stop reason differs')
    stamps=[datetime.fromisoformat(x['at']) for x in emitted]
    l.p.require(all(x.tzinfo is not None for x in stamps) and stamps==sorted(stamps),'Invalid/reversed console timestamp')
    groups={}
    for event in ('durable_dispatch_intent','request_captured'):
        selected=[x for x in emitted if x['event']==event]
        l.p.require(len({x['position'] for x in selected})==len(selected),'Duplicate console request marker')
        groups[event]={x['position']:x for x in selected}
        for x in selected:
            l.p.require(x['position'] in rows and x['request_id']==rows[x['position']]['id'],'Console request identity differs')
    intents,captures=groups['durable_dispatch_intent'],groups['request_captured']
    dispatched={x['value']['position'] for x in journal_events if x['action']=='dispatched'}
    l.p.require(set(intents)==dispatched and set(captures)<=set(intents),'Dispatch markers differ from journal')
    for pos,capture in captures.items():
        row=rows[pos]
        l.p.require(row['capture'] is not None and capture['state']==row['state'] and
            capture['http_status']==row['capture']['status'] and capture['failure']==row['failure'] and
            capture['estimated_exposure_usd']==l.prior.dollars(row['exposure']), 'Capture marker differs from journal')
    seconds=lambda later,earlier:(datetime.fromisoformat(later)-datetime.fromisoformat(earlier)).total_seconds()
    timeline=[]
    for row in snapshot['requests']:
        pos=row['position'];events=[x for x in journal_events if x['action'] not in ('admitted','closed') and x['value']['position']==pos]
        timeline.append({'position':pos,'id':row['id'],'journal_events':[{k:x[k] for k in ('at','action')} for x in events],
            'intent_emitted_at':intents.get(pos,{}).get('at'),'capture_emitted_at':captures.get(pos,{}).get('at'),
            'intent_to_capture_seconds':seconds(captures[pos]['at'],intents[pos]['at']) if pos in captures else None,
            'previous_capture_to_intent_seconds':seconds(intents[pos]['at'],captures[pos-1]['at']) if pos in intents and pos-1 in captures else None})
    return {'admission_emitted_at':admissions[0]['at'],'unit_started_at':meta['started_at'],
        'unit_deadline':meta['deadline'],'unit_closed_at':meta['closed_at'],
        'admission_to_first_intent_seconds':seconds(intents[0]['at'],admissions[0]['at']) if 0 in intents else None,
        'first_intent_to_capture_seconds':seconds(captures[0]['at'],intents[0]['at']) if 0 in captures and 0 in intents else None,
        'per_check_runtime_timings_persisted':False,'pure_provider_latency_available':False,
        'interpretation':'Pre-dispatch time is local checking/coordination, not Google latency. Intent-to-capture also includes pre/post transport integrity checks. Only existing console/journal markers are available; no invented per-check or pure provider latency.',
        'requests':timeline}


def replay():
    l.preserved();plan,_=l.prior.read_inputs()
    ready=l.p.read(l.p.ROOT/l.READY)
    l.p.require(ready['implementation_sha256']==l.source_hashes(),'Live sources changed')
    for path,sha in ready['verification_sha256'].items():
        l.p.require(l.p.digest(l.p.ROOT/path)==sha,'Ready proof changed: '+path)
    directory=l.p.ROOT/l.STORE_DIRECTORY;child=directory/'finer-execution.sqlite'
    claims=directory/'claims.sqlite';terminal=l.p.ROOT/l.DIRECTORY/'terminal.json'
    executor_log=l.p.ROOT/'data/audit/finer_live_v3_executor_events.jsonl'
    paths=(claims,child,terminal,executor_log);before={str(x):l.p.digest(x) for x in paths}
    with sqlite3.connect(child.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        meta=json.loads(db.execute("SELECT value FROM meta WHERE key='unit'").fetchone()[0])
        journal_events=[json.loads(r[0]) for r in db.execute('SELECT data FROM events ORDER BY seq')]
    l.p.require(meta['closed'] is True,'Not a closed unit; no final replay or liveness inference')
    record=meta['registration'];identity=l.p.sha(record)
    preflight=l.p.read(l.p.ROOT/'data/audit/finer_live_v3_preflight.json')
    l.p.require(record==preflight['record'] and meta['registration_sha256']==identity and
        meta['manifest_sha256']==l.p.sha(plan),'Recorded intent/source mismatch')
    store=l.Store(record,identity);owned=store.inventory()
    reader=l.v.OwnedEvidence(l.atomic.liability.DiskEvidence(),store)
    history=l.atomic.liability.collect(reader)['liabilities']
    writer=l.Writer(store,reader)
    with sqlite3.connect(claims.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.row_factory=sqlite3.Row;anchor,rows=writer.audit(db)
    l.p.require(anchor['inspection']['liabilities']==history,'Historical liability anchor differs')
    claim=rows[l.UNIT_ID]
    l.p.require(claim['state'] in ('fixture_completed','uncertain'),'Outer claim not terminal; no final replay')
    rt=SimpleNamespace(record=record,identity=identity,store=store,path=child,plan=plan,
        inode=owned['finer-execution.sqlite'],outer=claim['reserve'],
        outer_total=l.prior.ticks(history['estimated_reserved_usd'])+sum(r['reserve'] for r in rows.values()))
    rt.storage_guard=lambda:l.prior.FixtureRuntime.storage_guard(rt)
    snapshot=l.Unit(rt).snapshot();saved=l.p.read(terminal)
    l.p.require(snapshot==saved['snapshot'] and saved['unit_id']==l.UNIT_ID and saved['no_resume'] is True,'Terminal/journal mismatch')
    import base64
    known_tokens=Decimal(0);known_estimate=Decimal(0);uncertain_reserves=0;not_sent_reserves=0;requests=[];records={}
    for row in snapshot['requests']:
        capture=row['capture'];job=plan['requests'][row['position']]
        if capture and capture['complete']:
            value,bill,failure=l.prior.decode(plan,job,capture['status'],base64.b64decode(capture['raw_base64'],validate=True))
            l.p.require(value==row['value'] and bill==row['billing'],'Saved decode or usage differs')
            if row['state']=='accepted':l.p.require(failure is None,'Accepted row fails unchanged decoder')
        if row['billing'] is not None:
            known_tokens+=Decimal(row['billing']['token_estimate_usd'])
            known_estimate+=Decimal(row['billing']['estimated_reserved_usd'])
            if row['billing']['unexpected']:uncertain_reserves+=row['exposure']
        elif row['state']=='not_sent':not_sent_reserves+=row['exposure']
        else:uncertain_reserves+=row['exposure']
        records[row['position']]={'state':{'not_sent':'not_dispatched','reserved':'unknown','dispatched':'unknown'}.get(row['state'],row['state']),
            'value':row['value'],'payload_sha256':row['payload_sha256']}
        requests.append({'position':row['position'],'id':row['id'],'state':row['state'],'failure':row['failure'],
            'payload_sha256':row['payload_sha256'],'capture_sha256':capture['raw_sha256'] if capture else None,
            'http_status':capture['status'] if capture else None,'reported_usage':row['billing']['reported'] if row['billing'] else None,
            'estimated_exposure_usd':l.prior.dollars(row['exposure'])})
    # Closure, journal chain/order and exact terminal equality are proven above.
    # This tail was never reached by this closed writer; it is not permission to resend.
    for pos in range(len(snapshot['requests']),len(plan['requests'])):
        records[pos]={'state':'not_dispatched','value':None,'payload_sha256':plan['requests'][pos]['payload_sha256']}
    analysis=l.prior.proposal.inspect_results(plan,records,semantic_review_complete=False)
    if 'diagnostic' in analysis:analysis['diagnostic']['fixture_only']=False
    states=Counter(r['state'] for r in snapshot['requests'])
    emitted=[json.loads(line) for line in executor_log.read_text().splitlines() if line.strip()]
    timing=executor_timing(emitted,snapshot,journal_events)
    after={str(x):l.p.digest(x) for x in paths};l.p.require(before==after,'Closed records changed during replay')
    return {'version':'finer-live-v3-closed-replay','unit_id':l.UNIT_ID,'closed_verified':True,
        'terminal_reason':saved['terminal_reason'],'started_at':meta['started_at'],'closed_at':meta['closed_at'],
        'planned':16,'dispatched':snapshot['dispatches'],'accepted':states['accepted'],'rejected':states['rejected'],
        'uncertain':sum(states[k] for k in ('unknown','reserved','dispatched')),'known_not_sent':states['not_sent'],
        'never_reached':16-len(snapshot['requests']),'missing_judgments':16-states['accepted'],
        'missing_is_zero':False,'requests':requests,'acceptance_analysis':analysis,'timing':timing,
        'unit_known_token_estimate_usd':l.p.money(known_tokens),'unit_known_margin_fee_estimate_usd':l.p.money(known_estimate),
        'unit_request_unknown_reserves_usd':l.prior.dollars(uncertain_reserves),
        'unit_known_not_sent_retained_reserves_usd':l.prior.dollars(not_sent_reserves),
        'reserve_scope':'Both are inside the retained outer envelope; known-not-sent holds are not unknown provider charges. Unexpected-usage exposure can overlap the reported token estimate and must not be added twice.',
        'unit_outer_retained_usd':snapshot['outer_retained_reserve_usd'],'child_cost_is_inside_outer_not_added_twice':True,
        'historical_base_usd':history['estimated_reserved_usd'],'historical_holds_usd':history['historical_holds_usd'],
        'estimated_reserved_total_usd':snapshot['simulated_total_usd'],'remaining_usd':snapshot['simulated_remaining_usd'],
        'invoice_claim':False,'no_resend':True,'no_successor':True,'clinical_validation_claim':False,
        'source_sha256':{**ready['implementation_sha256'],str(Path(__file__).resolve().relative_to(l.p.ROOT)):l.p.digest(Path(__file__))},
        'record_sha256':before,'new_calls_during_replay':0}


if __name__=='__main__':print(json.dumps(replay(),ensure_ascii=False,sort_keys=True,indent=2))
