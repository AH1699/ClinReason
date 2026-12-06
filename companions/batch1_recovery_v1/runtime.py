"""Single-use 35-request runner on the existing atomic store and native transport."""
import argparse, base64, http.client, json, os, platform, socket, time
from collections import Counter
from benchmark.partner_beta.practical_charge_carry_v1 import POLICY_SHA
from companions.authority_cap_v1.store import AuthorityCapStore
from companions.strict_transport_timeout_v1.native import Transport
from .common import *
from . import collection


class Store(AuthorityCapStore):
    def __init__(self, path, authority, *, ready=None, clock=time.time, simulation=False):
        super().__init__(path, authority, clock=clock)
        self.ready = ready
        self.simulation = simulation
        self.full_verified = False

    def verify(self):
        require(platform.python_version() == '3.11.13', 'Maintained Python runtime')
        require(set(self.a['blocked']) == set(FIELDS), 'All inherited identity classes')
        require(self.a['fresh_cap_micro'] == 300000000 and self.a['prior_retained_micro'] == 994320000
                and self.a['older_separate_liabilities_usd'] == '81.253258', 'Exact fresh allowance and prior exposure')
        require(len(set(self.a['shared_lock_paths'])) >= 2, 'Shared sole-writer locks')
        if self.simulation:
            require(self.a['simulation_only'] is True and self.path != BOOK, 'Disposable fixture only')
            return
        require(self.path == BOOK and self.a['simulation_only'] is False, 'Exact native book')
        require(self.ready is not None and self.ready['tested'], 'Native source proof')
        require(digest(WORK/'FRESH_AUTHORITY.json') == self.ready['authority_sha256'], 'Authority file drift')
        require(self.a == read(WORK/'FRESH_AUTHORITY.json'), 'Exact owner authority')
        verify_files(self.ready['source_pins'])
        if not self.full_verified:
            verify_files(self.a['protected_files'])
            self.full_verified = True

    def stop(self, unit, reason):
        with self.transaction() as db:
            self._close(db,unit,reason); self.event(db,'closed_'+reason)

    def admit(self, spec, requests, *, before_commit=lambda:None):
        if not self.simulation:
            design=read(WORK/'DESIGN.json')
            require(requests==read(WORK/'REQUESTS.json') and spec['requests_sha256']==design['requests_sha256'], 'Only prepared target requests')
            require(spec['plan_sha256']==sha(design) and spec['unit']==design['unit'] and spec['hold_micro']==design['hold_micro']
                    and spec['maximum_calls']==35 and spec['window_seconds']==design['window_seconds'], 'Only bounded approved scope')
            require(spec['evidence_expires_at']==read(WORK/'prices/PRICE_EVIDENCE.json')['expires_at'], 'Exact genuine price expiry')
        return super().admit(spec,requests,before_commit=before_commit)


def specification(design, requests, now):
    prices = read(WORK/'prices/PRICE_EVIDENCE.json')
    require(now + design['window_seconds'] <= prices['expires_at'], 'Full fresh price window')
    return dict(unit=design['unit'], maximum_calls=len(requests), hold_micro=design['hold_micro'],
        plan_sha256=sha(design), requests_sha256=sha(requests), deadline=now+design['window_seconds'],
        window_seconds=design['window_seconds'], evidence_expires_at=prices['expires_at'],
        charge_carry_policy_sha256=POLICY_SHA)


def execute(store, transport, manifest, directory, hook=lambda value:None):
    directory.mkdir()
    save(directory/'MANIFEST.json', manifest)
    spec = manifest['spec']; requests = manifest['requests']
    store.admit(spec, requests)
    save(directory/'ADMITTED.json',dict(pid=os.getpid(), at=time.time(), hold_micro=spec['hold_micro'], manifest_sha256=sha(manifest)))
    for position, request in enumerate(requests):
        claimed = store.claim(spec['unit'])
        if claimed is None: break
        require(claimed['position'] == position and all(claimed[k] == request[k] for k in FIELDS), 'Exact claimed request')
        save(directory/f'request-{position:02d}.json', request)
        transport.authorize(request, {k:claimed[k] for k in FIELDS})
        status=599; raw=b''; complete=False; error=None
        start=dict(wall=time.time(),monotonic=time.monotonic())
        hook(dict(phase='dispatch',position=position,provider=request['provider']))
        try:
            status,raw,complete=transport(request)
        except BaseException as exc:
            error=dict(exception_type=type(exc).__name__, errno=getattr(exc,'errno',None))
            if isinstance(exc,http.client.IncompleteRead): raw=exc.partial[:collection.wire.LIMIT+1]
        captured=collection.capture(request,status,raw,complete)
        e=captured['evaluation']
        saved=dict(capture=captured, transport_error=error,
            timing=dict(start=start,end=dict(wall=time.time(),monotonic=time.monotonic())))
        capture_hash=save(directory/f'capture-{position:02d}.json', saved)
        store.settle(request['id'], e['outcome'],
            e['accounting']['estimate_micro'] if e['accounting_known'] else None,
            capture_hash,usage_consistent=e['accounting_known'])
        hook(dict(phase='settled',position=position,provider=request['provider'],
            outcome=e['outcome'],level=e['review_receipt']['level'] if e['review_receipt'] else None,
            validation_error=e['validation_error']))
        if not e['can_continue']:
            if e['accounting_known']:store.stop(spec['unit'],'provider_guard')
            break
    else:
        require(store.claim(spec['unit']) is None, 'All fixed requests consumed')
    snapshot=store.snapshot()
    require(all(u['state']=='closed' for u in snapshot['state']['units']), 'No unclosed unit')
    save(directory/'CLOSED.json',snapshot)
    return snapshot


def verify_and_report():
    run=WORK/'run'; manifest=read(run/'MANIFEST.json'); ready=read(WORK/'READY.json')
    requests=read(WORK/'REQUESTS.json'); targets=read(WORK/'TARGETS.json'); design=read(WORK/'DESIGN.json')
    require(manifest['requests']==requests and manifest['design']==design, 'Exact prepared scope')
    authority=read(WORK/'FRESH_AUTHORITY.json')
    with Store(BOOK,authority,ready=ready).lease() as store:
        snapshot=store.snapshot()
        require(snapshot==read(run/'CLOSED.json'), 'Closed snapshot/audit differs')
        require(all(u['state']=='closed' for u in snapshot['state']['units']), 'Writer must be closed')
        rows={r['position']:r for r in snapshot['state']['requests'] if r['unit']==UNIT}
        require(len(rows)==len(requests)==35, 'Fixed 35-review denominator')
        findings=[]
        for position,(request,target) in enumerate(zip(requests,targets)):
            row=rows[position]; receipt=None
            require(all(row[k]==request[k] for k in FIELDS), 'Closed identity mismatch')
            path=run/f'capture-{position:02d}.json'
            if path.exists():
                require(read(run/f'request-{position:02d}.json')==request, 'Saved request differs')
                require(row['result_hash']==digest(path), 'Capture hash differs from ledger')
                captured=read(path)['capture']
                rebuilt=collection.capture(request,captured['http_status'],base64.b64decode(captured['raw_base64'],validate=True),captured['complete'])
                require(captured==rebuilt, 'Capture replay differs')
                e=captured['evaluation']
                require(row['state']==e['outcome'], 'Ledger outcome differs')
                require(row['cost']==(e['accounting']['estimate_micro'] if e['accounting_known'] else None), 'Ledger accounting differs')
                receipt=e['review_receipt']
            else:
                require(row['state']=='not_dispatched', 'Missing capture for attempted request')
            findings.append(dict(slot_id=target['slot_id'], original_unit=target['unit'],
                original_position=target['position'], original_outcome=target['outcome'],
                position=position, judge=request['provider'], language=request['language'],
                state=row['state'], level=receipt['level'] if receipt else None,
                reviewed_null=receipt is not None and receipt['level'] is None,
                assessment=receipt, original_score_preserved=True))
        verify_files(authority['protected_files'])
        book_hash=digest(BOOK)
    numeric=sum(type(x['level']) is int for x in findings)
    nulls=sum(x['reviewed_null'] for x in findings)
    outcomes=dict(Counter(x['state'] for x in findings))
    report=dict(version='batch1-judge-recovery-supplement-v1', baseline_report_sha256=BASELINE_SHA,
        baseline_numeric=869, planned_reviews=1008, target_reviews=35,
        additional_numeric=numeric, additional_reviewed_null=nulls,
        supplemental_numeric=869+numeric, supplemental_missing=139-numeric-nulls,
        accepted_answers=457, planned_answers=504, rows=findings, request_outcomes=outcomes,
        retained_micro=snapshot['new_held_micro'], available_micro=snapshot['fresh_available_micro'],
        prior_retained_micro=994320000, older_separate_liabilities_usd='81.253258',
        historical_scores_changed=False, clinical_validation=False,
        protocol_change_requires_separate_reporting=True, closed_book_sha256=book_hash)
    save(WORK/'SUPPLEMENT.json',report)
    save(WORK/'VERIFICATION.json',dict(closed_replay_equal=True, baseline_unchanged=True,
        closed_book_sha256=book_hash,supplement_sha256=digest(WORK/'SUPPLEMENT.json'),
        provider_calls_made_by_verifier=0,verified_at=time.time()))
    text=(f'Batch1 judge recovery: {numeric}/35 additional numeric reviews; {nulls} reviewed nulls.\n\n'
          f'Baseline remains 869/1,008 numeric. Supplemental coverage is {869+numeric}/1,008 numeric, '
          f'{139-numeric-nulls} missing. Candidate coverage remains 457/504.\n\n'
          f'New retained hold ${snapshot["new_held_micro"]/1e6:.2f}; fresh allowance remaining '
          f'${snapshot["fresh_available_micro"]/1e6:.2f}. All prior holds remain protected.\n\n'
          'This is a separately identified assessment with revised serialization instructions. '
          'Original captures and scores remain frozen; no clinical validation or stable ranking is inferred.\n')
    with (WORK/'READOUT.md').open('x') as f:f.write(text)
    print(json.dumps({k:v for k,v in report.items() if k!='rows'}),flush=True)


def launch():
    ready=read(WORK/'READY.json');verify_files(ready['source_pins'])
    require(not any((WORK/n).exists() for n in ('LAUNCH_CLAIM.json','run','authority.sqlite')), 'Single-use launch only')
    from urllib.parse import urlsplit
    for url in set(r['endpoint'] for r in read(WORK/'REQUESTS.json')):
        socket.getaddrinfo(urlsplit(url).hostname,443,type=socket.SOCK_STREAM)
    design=read(WORK/'DESIGN.json');requests=read(WORK/'REQUESTS.json')
    require(sha(requests)==design['requests_sha256'], 'Frozen requests')
    manifest=dict(design=design,requests=requests,spec=specification(design,requests,time.time()))
    save(WORK/'LAUNCH_CLAIM.json',dict(pid=os.getpid(),at=time.time(),manifest_sha256=sha(manifest)))
    from benchmark.local_settings import read_setting
    def key(provider):
        return read_setting(ROOT/'.env.local','GEMINI_API_KEY' if provider=='google' else 'MINIMAX_API_KEY',environ={},secret=True)
    authority=read(WORK/'FRESH_AUTHORITY.json')
    try:
        with Store(BOOK,authority,ready=ready).lease() as store:
            store.create()
            execute(store,Transport(http.client.HTTPSConnection,key),manifest,WORK/'run',
                hook=lambda value:print(json.dumps(value),flush=True))
    except BaseException as exc:
        save(WORK/'EXECUTOR_ERROR.json',dict(exception_type=type(exc).__name__,no_retry_or_resume=True))
        raise
    print('Writer closed; independent saved-only verification is next.',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['launch','verify'])
    args=parser.parse_args();launch() if args.action=='launch' else verify_and_report()
