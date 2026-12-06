"""Prospective batch runner: three streams, one writer, automatic checkpoints.

Importing this module is offline. The native command requires explicit M2
review/owner records bound to the seal, then fresh prices and account evidence.
No such launch approval is created by M2 preparation.
"""
import base64
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from contextlib import contextmanager
from multiprocessing import get_context
from pathlib import Path
import time
from .common import ROOT, WORK, PRICE_DIR, PROVIDERS, read, save, sha, digest, require, VerifiedSources
from companions.bank_v2_pilot_c2.store import Store, stop_rule
from . import requests
from companions.bank_v2_pilot_c2 import inherited
from . import preflight
from companions.bank_v2_pilot_c2.transport import native_send
from .verify import verify


from .phase import load_artifacts, authorize, phase_directory, remeasure_gate


class Timers:
    def __init__(self,directory):self.directory=directory;self.index=0
    @contextmanager
    def step(self,name,**fields):
        at=time.time();tick=time.monotonic();ok=False
        try:yield;ok=True
        finally:
            self.index+=1
            save(self.directory/f'{self.index:06d}.json',{'step':name,'started_at':at,
                'finished_at':time.time(),'elapsed_seconds':time.monotonic()-tick,'success':ok,**fields})


def unchanged_rates(prices,profiles,artifacts):
    original=artifacts['prices']
    for provider in ('google','minimax'):
        actual=prices['rates'][provider];expected=original['rates'][provider]
        require(actual['model']==expected['model'],'Judge model changed')
        pair=(actual['input_rate_per_million_usd'],actual['output_rate_per_million_usd'])
        allowed={('2.00','10.00'),('4.00','20.00')} if provider=='google' else {('0.30','1.20')}
        require(pair in allowed,'Unreviewed judge price schedule')
    for model,p in profiles.items():
        old=artifacts['profiles'][model]
        require(p['rates_per_million']==old['rates_per_million'],'Candidate price changed; stop and requote')
        for k in ('canonical_model','provider_slug','supported_parameters','supported_efforts','quantization'):
            require(p.get(k)==old.get(k),'Candidate route/capability changed')


def deadline_guard(plan,now):
    require(now<plan['finish_before_epoch']-plan['closeout_margin_seconds'],'finish_deadline_closeout_margin')


class NativeBoundary:
    def __init__(self,directory,artifacts,balance_directory):
        self.directory=directory;self.artifacts=artifacts;self.balances=balance_directory
        self.admission_native=None;self.admission_hash=None
    def __call__(self,unit,rows):
        deadline_guard(self.artifacts['PLAN.json'],time.time())
        prices,profiles=preflight.refresh_public(self.directory/f'unit-{unit:02d}'/'prices')
        unchanged_rates(prices,profiles,self.artifacts)
        plan=self.artifacts['PLAN.json'];router_balance=preflight.observe_router_credit()
        if self.admission_native is None:
            require(unit==plan['execution_units'][0] and not rows,'One admission observation before any attempt')
            observations={p:read(self.balances/(p+'.json')) for p in ('google','minimax')}
            self.admission_native=preflight.admit_native_balances(observations,plan,time.time())
            self.admission_hash=save(self.directory/'ADMISSION_BALANCES.json',self.admission_native)
        require(digest(self.directory/'ADMISSION_BALANCES.json')==self.admission_hash,'Admission balance receipt changed')
        required=remaining_capacity(plan,rows)
        arithmetic=preflight.native_arithmetic(self.admission_native,plan,rows)
        save(self.directory/f'unit-{unit:02d}'/'BALANCES.json',{
            'unit':unit,'checked_at':time.time(),'plan_sha256':sha(plan),'price_evidence':prices,
            'admission_balances_sha256':self.admission_hash,'attempt_ids':[r['id'] for r in rows],
            'input_rows_sha256':sha(rows),'native_arithmetic':arithmetic,
            'openrouter':router_balance,'openrouter_required_micro':required['openrouter']})
        require(all(v['allowed'] for v in arithmetic.values()),'Native admission allocation below settled cost plus outstanding reserve')
        preflight.guard(prices,router_balance,required['openrouter'],time.time())
        return prices


def remaining_capacity(plan,rows):
    return preflight.remaining_capacity(plan,rows)


def execute(store,directory,artifacts,pool,send,boundary,independent_verify=verify,initial_prices=None):
    """Store is exclusively leased by the parent; workers only send or read."""
    directory=Path(directory);timers=Timers(directory/'timers');plan=artifacts['PLAN.json']
    bank=artifacts['BANK.json'];prices=artifacts['prices'];profiles=artifacts['profiles']
    prior=inherited.load(artifacts.get('INHERITED.json'))
    answers={**artifacts['ANCHOR_INPUTS.json'],**prior['answers']};records=list(prior['control_records']);audit=None;verification_error=None
    pending={};queued_replacements=[];done_slots=set();skips={};max_inflight={p:0 for p in PROVIDERS}
    # A fallback does not reset incident counters or the transport-error tail.
    for provider,tail in plan.get('prior_transport_error_tail',{}).items():
        records.extend({'provider':provider,'kind':'historical','outcome':'historical_transport_tail',
            'transport_error':value,'cost':0} for value in tail)
    initial_stop=stop_rule(records,plan['forecast_conservative_spend_micro'],plan.get('prior_content_blocks'),plan.get('prior_transport_unknowns'))
    if initial_stop:store.stop(initial_stop)

    def stopped():return store.db.execute('SELECT stop FROM meta').fetchone()[0]
    def settle(future,info):
        slot,r,attempt=info
        try:wire=future.result()
        except BaseException as exc:
            wire={'status':0,'raw_base64':'','complete':False,'error_class':type(exc).__name__}
        with timers.step('capture',slot=slot['id'],request=r['id']):
            result=requests.capture(r,wire['status'],base64.b64decode(wire['raw_base64'],validate=True),wire['complete'],wire.get('transport_evidence'))
            capture_hash=save(attempt/'CAPTURE.json',{'wire':wire,'result':result})
        with timers.step('settle',slot=slot['id'],request=r['id']):store.settle(r['id'],result,capture_hash)
        records.append({'slot':slot['id'],'replacement':bool(r.get('replacement_of')),
            'provider':slot['provider'],'kind':slot['kind'],'language':slot['language'],
            **{k:result[k] for k in ('outcome','cost','format_reject','transport_error')}})
        reason=stop_rule(records,plan['forecast_conservative_spend_micro'],plan.get('prior_content_blocks'),plan.get('prior_transport_unknowns'))
        if reason:store.stop(reason)
        done_slots.add(slot['id'])
        if result['answer'] is not None:answers[slot['id']]=result['answer']
        if result['format_reject'] and not r.get('replacement_of'):
            queued_replacements.append((slot,requests.replacement(r,r['id'])))

    def checkpoint(unit):
        nonlocal audit
        with timers.step('independent_verify',unit=unit):audit=independent_verify(directory,artifacts)
        save(directory/f'unit-{unit:02d}'/'VERIFICATION.json',audit)
        save(directory/f'unit-{unit:02d}'/'HANDOFF.json',{'unit':unit,'verified':True,
            'stop':stopped(),'automatic_successor_permitted':not bool(stopped()),
            'verification_sha256':digest(directory/f'unit-{unit:02d}'/'VERIFICATION.json'),
            'missing_slots':audit['missing_slots'],'skips':skips})

    try:
        for unit in plan['execution_units']:
            if stopped():break
            deadline_guard(plan,time.time())
            with timers.step('boundary_preflight',unit=unit):
                live_prices=initial_prices if unit==plan['execution_units'][0] and initial_prices is not None else boundary(unit,store.rows())
                require(live_prices['observed_at']<=time.time()<live_prices['expires_at'],'price_evidence_expired')
            slots=[s for s in plan['slots'] if s['unit']==unit]
            while True:
                skipped_in_cycle=False
                busy={info[0]['provider'] for info in pending.values()}
                if not stopped():
                    deadline_guard(plan,time.time())
                    require(time.time()<live_prices['expires_at'],'price_evidence_expired')
                    for provider in PROVIDERS:
                        if provider in busy:continue
                        replacement=next(((s,r) for s,r in queued_replacements if s['provider']==provider),None)
                        chosen=None
                        if replacement:
                            chosen,r=replacement;queued_replacements.remove(replacement)
                        else:
                            for s in slots:
                                if s['provider']!=provider or s['id'] in done_slots or any(i[0]['id']==s['id'] for i in pending.values()):continue
                                if s['kind']=='judge' and s['answer_slot'] not in answers:continue
                                chosen=s;break
                            if chosen:
                                with timers.step('compile',slot=chosen['id']):
                                    if chosen['kind']=='candidate':r=artifacts['CANDIDATE_REQUESTS.json'][chosen['id']]
                                    elif chosen['lane'] in ('anchor','format_remeasure'):r=artifacts['ANCHOR_REQUESTS.json'][chosen['id']]
                                    else:
                                        family=next(f for f in bank['families'] if f['id']==chosen['family'])
                                        r=requests.review(chosen,family,answers[chosen['answer_slot']],prices,prices['observed_at'])
                        if chosen is None:continue
                        if not r.get('replacement_of'):
                            duplicate=next((x for x in store.rows() if all(x[k]==r[k] for k in ('id','logical','semantic','payload_sha256'))),None)
                            if duplicate:
                                require(duplicate['state'] in ('accepted','rejected') and duplicate['cost'] is not None,'Uncertain duplicate cannot dispatch or copy a score')
                                skips[chosen['id']]={'reason':'exact_known_current_duplicate_unsent_missing','source_request':duplicate['id']}
                                save(directory/'skips'/(sha(chosen['id'])+'.json'),{'slot':chosen['id'],**skips[chosen['id']]})
                                done_slots.add(chosen['id']);skipped_in_cycle=True;continue
                        deadline_guard(plan,time.time())
                        attempt=directory/'attempts'/r['id']
                        with timers.step('intent',slot=chosen['id'],request=r['id']):
                            # Save before claiming, and commit before process dispatch.
                            save(attempt/'REQUEST.json',r)
                            store.claim(chosen['id'],r)
                        with timers.step('dispatch',slot=chosen['id'],request=r['id']):
                            future=pool.submit(send,r);pending[future]=(chosen,r,attempt)
                        max_inflight[provider]=max(max_inflight[provider],sum(i[0]['provider']==provider for i in pending.values()))
                if not pending:
                    if skipped_in_cycle and not stopped():continue
                    break
                finished,_=wait(pending,timeout=1,return_when=FIRST_COMPLETED)
                for future in finished:settle(future,pending.pop(future))
            for s in slots:
                if s['id'] not in done_slots:skips[s['id']]='batch_stopped' if stopped() else 'accepted_candidate_answer_unavailable'
            checkpoint(unit)
    except BaseException as exc:
        store.stop('runner_stop:'+type(exc).__name__+':'+str(exc)[:180])
    finally:
        # Drain already-dispatched work even after a stop. Never send new work.
        for future,info in list(pending.items()):
            try:settle(future,info)
            except BaseException:store.stop('capture_or_settlement_failure')
        def witness(row):
            attempt=directory/'attempts'/row['id']
            if (attempt/'CAPTURE.json').exists():
                cap=read(attempt/'CAPTURE.json')
                # Preserve a known saved response after a transaction failure;
                # settle from it once, without another transport invocation.
                store.settle(row['id'],cap['result'],digest(attempt/'CAPTURE.json'))
                return None
            wire={'status':0,'raw_base64':'','complete':False,'error_class':'UnresolvedCommittedIntent'}
            r=read(attempt/'REQUEST.json');result=requests.capture(r,0,b'',False)
            return save(attempt/'CAPTURE.json',{'wire':wire,'result':result})
        for row in store.rows():
            if row['state']=='intent':
                h=witness(row)
                if h is not None:store.settle(row['id'],{'outcome':'unknown','cost':None,'format_reject':False,'transport_error':True},h)
        try:
            with timers.step('final_independent_verify'):audit=independent_verify(directory,artifacts)
            save(directory/'VERIFICATION.json',audit)
        except BaseException as exc:
            verification_error=type(exc).__name__+':'+str(exc)[:180];store.stop('independent_verification_failed')
        handoff={'verified':verification_error is None,'verification_error':verification_error,
            'stop':stopped(),'automatic_successor_permitted':False,'max_inflight_by_provider':max_inflight,
            'single_ledger_writer':True,'planned_slots':len(plan['slots']),
            'finish_before_local':plan['finish_before_local'],'finished_before_deadline':time.time()<plan['finish_before_epoch'],
            'predecessor_preserved':True,'continuation_complete':not bool(stopped()) and verification_error is None,
            'physical_attempts':len(store.rows()),'no_agent_wait_between_units':True,
            'verification_sha256':digest(directory/'VERIFICATION.json') if (directory/'VERIFICATION.json').exists() else None}
        save(directory/'HANDOFF.json',handoff)
    return handoff


def main():
    import argparse
    import sys
    parser=argparse.ArgumentParser(description='Sealed Round2 phase; separate Claude check and owner go required')
    parser.add_argument('--phase',choices=('remeasure','pilot'),required=True)
    parser.add_argument('--go',required=True,type=Path)
    parser.add_argument('--balances',type=Path)
    args=parser.parse_args()
    require(sys.version_info[:3]==(3,11,13),'Python 3.11.13 required')
    # Validate the seal and approval before creating any execution directory.
    approval=read(args.go);seal=read(WORK/'SEAL.json');authorize(args.phase,approval)
    VerifiedSources().verify(seal['sources'])
    artifacts=load_artifacts(args.phase,for_native=True)
    deadline_guard(artifacts['PLAN.json'],time.time())
    run=phase_directory(args.phase);require(not run.exists(),'Existing phase is consumed; never relaunch')
    require(not phase_directory('pilot').exists() or args.phase=='pilot','Pilot phase already exists')
    if args.phase=='remeasure':require(args.balances is not None,'Native admission observations required')
    run.mkdir(parents=True)
    save(run/'ADMISSION_ARTIFACTS.json',artifacts)
    if args.phase=='pilot':
        # The owner observations are carried once from re-measure admission;
        # full combined commitment was checked there. No new console receipt.
        observations=read(phase_directory('remeasure')/'ADMISSION_BALANCES.json')['observations']
        balance_directory=run/'carried-owner-observations'
        for provider,value in observations.items():save(balance_directory/(provider+'.json'),value)
    else:balance_directory=args.balances
    boundary=NativeBoundary(run,artifacts,balance_directory)
    try:initial_prices=boundary(artifacts['PLAN.json']['execution_units'][0],[])
    except BaseException as exc:
        save(run/'HANDOFF.json',{'admitted':False,'paid_calls':0,'stop':type(exc).__name__+':'+str(exc)[:180]});return
    with ProcessPoolExecutor(max_workers=3,mp_context=get_context('spawn')) as pool:
        def independent(directory,material):return pool.submit(verify,directory,material).result()
        store=Store(run/'authority.sqlite',artifacts['AUTHORITY_PROPOSAL.json'],artifacts['PLAN.json'])
        with store.lease():
            store.create()
            execute(store,run,artifacts,pool,native_send,boundary,independent,initial_prices)
    if args.phase=='remeasure':
        gate=remeasure_gate()
        save(run/'CONTRACT_SELECTION.json',{k:gate[k] for k in ('selection','control_agreement','closed_book_sha256','remeasure_stop','analysis_sha256','paid_calls_by_reporter')})
    # Always end this process. Either selected variant needs its separate go.


if __name__=='__main__':main()
