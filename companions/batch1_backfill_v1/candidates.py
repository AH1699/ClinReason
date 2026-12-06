"""Fixed 44-candidate scope. First actual answer is the availability check."""
from copy import deepcopy
from collections import Counter
from pathlib import Path
import argparse, base64, http.client, json, os, socket, sys, time
from companions.batch1_recovery_v1 import common as c
from companions.batch1_recovery_v1.runtime import Store as PriorStore
from companions.authority_cap_v1.store import AuthorityCapStore
from benchmark.partner_beta.practical_charge_carry_v1 import POLICY_SHA
from companions.openrouter_candidate_v2 import bridge
from companions.strict_transport_timeout_v1.router import Transport

ROOT=c.ROOT;WORK=ROOT/'work/batch1-backfill-v1';BOOK=c.BOOK
read=c.read;save=c.save;digest=c.digest;require=c.require;sha=c.sha;FIELDS=c.FIELDS
UNIT='batch1-deepseek-unsent-v1'


def build():
    require(not (WORK/'DESIGN.json').exists(), 'One bounded build')
    baseline=read(c.BASELINE);require(digest(c.BASELINE)==c.BASELINE_SHA,'Frozen baseline')
    slots=[r for r in baseline['planned_candidate_capture_inventory'] if r['provider_deferred']]
    require(len(slots)==44 and all(not r['capture_present'] and not r['answer_present'] and r['outcome']=='not_dispatched' for r in slots),'44 never-sent answers only')
    profile=next(p for p in read(c.WORK/'prices/PROFILES.json') if p['model']=='deepseek/deepseek-v4-pro-0813')
    authority=read(c.WORK/'FRESH_AUTHORITY.json')
    pins={str(c.BASELINE.relative_to(ROOT)):c.BASELINE_SHA,
        str((c.WORK/'OWNER_SCOPE.json').relative_to(ROOT)):digest(c.WORK/'OWNER_SCOPE.json'),
        str((c.WORK/'prices/PROFILES.json').relative_to(ROOT)):digest(c.WORK/'prices/PROFILES.json')}
    for field,h in [('evidence_file','evidence_sha256'),('catalog_file','catalog_sha256')]:pins[profile[field]]=profile[h]
    requests=[];targets=[]
    for row in slots:
        index=int(row['unit'].split('-')[3]);directory=ROOT/f'work/large-batch1-v1/unit-{index:02d}'
        manifest_path=directory/'run/MANIFEST.json';closed_path=directory/'run/CLOSED.json'
        manifest=read(manifest_path);closed=read(closed_path)
        require(manifest['spec']['unit']==row['unit'],'Exact source unit')
        template=manifest['templates'][row['position']]
        slot=next(s for s in manifest['plan']['candidate_slots'] if s['id']==row['slot_id'])
        reservation=next(r for r in closed['state']['requests'] if r['unit']==row['unit'] and r['position']==row['position'])
        require(reservation['state']=='not_dispatched' and reservation['cost'] is None and reservation['result_hash'] is None,'Never-sent source reservation')
        require(not (directory/f"run/capture-{row['position']:02d}.json").exists() and not (directory/f"run/request-{row['position']:02d}.json").exists(),'No original actual request or capture')
        require(slot['candidate_model']==profile['model'] and all(template[k]==reservation[k] for k in FIELDS),'Exact deferred candidate')
        changed={k for k in profile if profile[k]!=slot['profile'][k]}
        require(changed<= {'observed_at','expires_at','evidence_file','evidence_sha256','catalog_file','catalog_sha256'},'Only genuine evidence renewal')
        short={k:slot[k] for k in ('id','family','language')}
        request=bridge.compile_request(profile,short,slot['system_instruction'],slot['prompt'],time.time())
        original=bridge.compile_request(slot['profile'],short,slot['system_instruction'],slot['prompt'],slot['profile']['observed_at'])
        require(request['body']==original['body'] and request['public_headers']==original['public_headers'],'Frozen route/settings/task bytes')
        require(all(request[k] not in authority['blocked'][k] for k in FIELDS),'No resend of an inherited identity')
        requests.append(request)
        for p in (manifest_path,closed_path):pins[str(p.relative_to(ROOT))]=digest(p)
        targets.append({**row,'position_new':len(requests)-1,'source_manifest':str(manifest_path.relative_to(ROOT)),
            'source_reservation':reservation,'new_identity':{k:request[k] for k in FIELDS},
            'review_slots':[s for s in manifest['plan']['review_slots'] if s['answer_slots']==[slot['id']]],
            'family':slot['family'],'language':slot['language']})
    for field in FIELDS:require(len({r[field] for r in requests})==44,'Distinct actual requests')
    c.verify_files(pins)
    total=sum(r['quote_micro'] for r in requests);hold=(total+9999)//10000*10000
    design=dict(unit=UNIT,maximum_calls=44,maximum_dependent_reviews=88,hold_micro=hold,
        full_quote_micro=total,window_seconds=14400,evidence_expires_at=profile['expires_at'],
        requests_sha256=sha(requests),targets_sha256=sha(targets),source_pins=pins,
        original_candidate_unknowns_excluded=3,original_route_and_payloads_unchanged=True,
        first_real_candidate_is_availability_check=True,stop_on_unknown_without_retry=True,
        no_provider_switch=True,not_an_extra_probe=True)
    save(WORK/'REQUESTS.json',requests);save(WORK/'TARGETS.json',targets);save(WORK/'DESIGN.json',design)
    print(json.dumps({k:v for k,v in design.items() if k!='source_pins'}),flush=True)


def source_pins():
    pins=deepcopy(read(c.WORK/'READY.json')['source_pins'])
    pins.update(read(WORK/'DESIGN.json')['source_pins'])
    for p in (ROOT/'companions/batch1_backfill_v1').glob('*.py'):pins[str(p.relative_to(ROOT))]=digest(p)
    for module in list(sys.modules.values()):
        path=getattr(module,'__file__',None)
        if path:
            p=Path(path).resolve()
            if p.suffix=='.py' and p.is_relative_to(ROOT):pins[str(p.relative_to(ROOT))]=digest(p)
    for name in ('REQUESTS.json','TARGETS.json','DESIGN.json'):
        p=WORK/name;pins[str(p.relative_to(ROOT))]=digest(p)
    return pins


class Store(PriorStore):
    def __init__(self,*args,scope=None,**kwargs):
        super().__init__(*args,**kwargs);self.scope=scope

    def verify(self):
        super().verify()
        if not self.simulation:
            require(self.scope is not None and self.scope['tested'],'Backfill focused proof')
            c.verify_files(self.scope['source_pins'])

    def admit(self,spec,requests,*,before_commit=lambda:None):
        if not self.simulation:
            design=read(WORK/'DESIGN.json')
            require(requests==read(WORK/'REQUESTS.json') and spec['plan_sha256']==sha(design),'Exact backfill manifest')
            require(spec['unit']==UNIT and spec['maximum_calls']==44 and spec['hold_micro']==design['hold_micro']
                and spec['window_seconds']==design['window_seconds'] and spec['evidence_expires_at']==design['evidence_expires_at'],'Bounded funded backfill')
        return AuthorityCapStore.admit(self,spec,requests,before_commit=before_commit)


def seal():
    proof=read(WORK/'TEST_PROOF.json');pins=source_pins()
    require(proof['passed'] and digest(WORK/proof['test_log'])==proof['test_log_sha256'],'Focused proof')
    require(all(proof['source_pins'].get(k)==v for k,v in pins.items()),'Tested source changed')
    c.verify_files(proof['source_pins'])
    predecessor=read(c.WORK/'VERIFICATION.json')
    require(predecessor['closed_replay_equal'] and digest(BOOK)==predecessor['closed_book_sha256'],'Verified closed judge recovery')
    save(WORK/'READY.json',dict(tested=True,source_pins=proof['source_pins'],
        before_book_sha256=digest(BOOK),predecessor_verification_sha256=digest(c.WORK/'VERIFICATION.json'),
        test_proof_sha256=digest(WORK/'TEST_PROOF.json'),paid_calls=0,created_at=time.time()))
    print('44-candidate source-bound scope ready; no new call or hold.',flush=True)


def launch():
    ready=read(WORK/'READY.json');c.verify_files(ready['source_pins'])
    require(not (WORK/'LAUNCH_CLAIM.json').exists() and not (WORK/'run').exists(),'Single launch')
    socket.getaddrinfo('openrouter.ai',443,type=socket.SOCK_STREAM)
    design=read(WORK/'DESIGN.json');requests=read(WORK/'REQUESTS.json');now=time.time()
    require(now+design['window_seconds']<=design['evidence_expires_at'],'Full fresh evidence window')
    spec=dict(unit=UNIT,maximum_calls=44,hold_micro=design['hold_micro'],plan_sha256=sha(design),
        requests_sha256=sha(requests),deadline=now+design['window_seconds'],window_seconds=design['window_seconds'],
        evidence_expires_at=design['evidence_expires_at'],charge_carry_policy_sha256=POLICY_SHA)
    manifest=dict(design=design,requests=requests,spec=spec)
    save(WORK/'LAUNCH_CLAIM.json',dict(pid=os.getpid(),at=now,manifest_sha256=sha(manifest)))
    from companions.openrouter_candidate_v1.credentials import read_api_key
    transport=Transport(http.client.HTTPSConnection,read_api_key)
    authority=read(c.WORK/'FRESH_AUTHORITY.json')
    store=Store(BOOK,authority,ready=read(c.WORK/'READY.json'),scope=ready)
    try:
        with store.lease():
            require(digest(BOOK)==ready['before_book_sha256'],'No intervening writer')
            run=WORK/'run';run.mkdir();save(run/'MANIFEST.json',manifest)
            store.admit(spec,requests);save(run/'ADMITTED.json',dict(at=time.time(),pid=os.getpid(),hold_micro=spec['hold_micro']))
            for position,request in enumerate(requests):
                claimed=store.claim(UNIT)
                if claimed is None:break
                require(claimed['position']==position and all(claimed[k]==request[k] for k in FIELDS),'Exact sole pending claim')
                save(run/f'request-{position:02d}.json',request)
                transport.authorize(request,{k:claimed[k] for k in FIELDS})
                start=dict(wall=time.time(),monotonic=time.monotonic());status=599;raw=b'';complete=False;error=None
                print(json.dumps(dict(phase='dispatch',position=position,provider='openrouter/deepseek')),flush=True)
                try:status,raw,complete=transport(request)
                except BaseException as exc:
                    error=dict(exception_type=type(exc).__name__,errno=getattr(exc,'errno',None))
                    if isinstance(exc,http.client.IncompleteRead):raw=exc.partial[:bridge.LIMIT+1]
                capture=bridge.capture(request,status,raw,complete)
                known=complete and capture['accounting'] is not None
                h=save(run/f'capture-{position:02d}.json',dict(capture=capture,transport_error=error,
                    timing=dict(start=start,end=dict(wall=time.time(),monotonic=time.monotonic()))))
                store.settle(request['id'],capture['state'],capture['accounting']['conservative_estimate_micro'] if known else None,h,usage_consistent=known)
                print(json.dumps(dict(phase='settled',position=position,outcome=capture['state'],http_status=status,error=capture['error'])),flush=True)
                if not known:break
                if position==0 and capture['state']!='accepted':store.stop(UNIT,'availability_check_failed');break
            else:require(store.claim(UNIT) is None,'All planned candidates consumed')
            closed=store.snapshot();require(all(x['state']=='closed' for x in closed['state']['units']),'Closed candidate unit')
            save(run/'CLOSED.json',closed)
    except BaseException as exc:
        save(WORK/'EXECUTOR_ERROR.json',dict(exception_type=type(exc).__name__,no_retry_or_resume=True));raise
    print('Candidate writer closed; saved-only verification next.',flush=True)


def verify():
    ready=read(WORK/'READY.json');authority=read(c.WORK/'FRESH_AUTHORITY.json')
    run=WORK/'run';manifest=read(run/'MANIFEST.json');requests=read(WORK/'REQUESTS.json')
    require(manifest['requests']==requests and manifest['design']==read(WORK/'DESIGN.json'),'Exact scope')
    with Store(BOOK,authority,ready=read(c.WORK/'READY.json'),scope=ready).lease() as store:
        closed=store.snapshot();require(closed==read(run/'CLOSED.json'),'Closed audit snapshot')
        rows={r['position']:r for r in closed['state']['requests'] if r['unit']==UNIT}
        answers={};findings=[]
        for i,r in enumerate(requests):
            row=rows[i];p=run/f'capture-{i:02d}.json';capture=None
            require(all(row[k]==r[k] for k in FIELDS),'Exact ledger identities')
            if p.exists():
                require(read(run/f'request-{i:02d}.json')==r and digest(p)==row['result_hash'],'Bound request/capture')
                capture=read(p)['capture']
                require(capture==bridge.capture(r,capture['http_status'],base64.b64decode(capture['raw_base64'],validate=True),capture['complete']),'Capture replay')
                require(capture['state']==row['state'],'Ledger outcome')
                if row['state']=='accepted':answers[r['slot']['id']]={**capture['answer'],'slot_id':r['slot']['id'],'stage':'single','state':'accepted'}
            else:require(row['state']=='not_dispatched','Missing attempted capture')
            findings.append(dict(position=i,slot_id=r['slot']['id'],state=row['state'],error=capture['error'] if capture else None))
        require(len(rows)==44,'Original planned 44 candidates')
        c.verify_files(authority['protected_files'])
        book_hash=digest(BOOK)
    report=dict(planned_candidates=44,accepted_candidates=len(answers),outcomes=dict(Counter(r['state'] for r in findings)),
        rows=findings,answers=answers,closed_book_sha256=book_hash,closed_replay_equal=True,
        retained_micro=closed['new_held_micro'],available_micro=closed['fresh_available_micro'],
        original_unknowns_untouched=True,provider_calls_by_verifier=0)
    save(WORK/'CLOSEOUT.json',report)
    save(WORK/'VERIFICATION.json',dict(closed_replay_equal=True,closed_book_sha256=book_hash,closeout_sha256=digest(WORK/'CLOSEOUT.json')))
    print(json.dumps({k:v for k,v in report.items() if k not in ('rows','answers')}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['build','seal','launch','verify'])
    args=parser.parse_args();globals()[args.action]()
