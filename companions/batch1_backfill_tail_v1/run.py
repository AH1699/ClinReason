from copy import deepcopy
from collections import Counter
from pathlib import Path
import argparse,base64,http.client,json,os,platform,socket,time
from companions.batch1_recovery_v1 import common as c,collection,runtime
from companions.authority_cap_v1.store import AuthorityCapStore
from benchmark.partner_beta.practical_charge_carry_v1 import POLICY_SHA

ROOT=c.ROOT;PARENT=ROOT/'work/batch1-backfill-reviews-v1'
WORK=ROOT/'work/batch1-backfill-tail-v1';BOOK=WORK/'authority.sqlite'
UNIT='batch1-deepseek-never-sent-tail-v1';PARENT_UNIT='batch1-deepseek-reviews-v1'
read=c.read;save=c.save;digest=c.digest;sha=c.sha;require=c.require;FIELDS=c.FIELDS


def select_untouched(closed,requests):
    require(closed['audit_verified'] and all(u['state']=='closed' for u in closed['state']['units']),'Closed audited predecessor')
    rows={r['position']:r for r in closed['state']['requests'] if r['unit']==PARENT_UNIT}
    require(len(rows)==len(requests)==88 and rows[35]['state']=='unknown','Exact predecessor and protected UNKNOWN')
    positions=[i for i,r in sorted(rows.items()) if r['state']=='not_dispatched']
    require(positions==list(range(36,88)),'Only exact52 untouched positions')
    for i in positions:
        row=rows[i];require(row['cost'] is None and row['result_hash'] is None,'No paid/result-bearing row')
        require(all(row[k]==requests[i][k] for k in FIELDS),'Exact original identities')
    return positions


def verify_origin():
    v=read(PARENT/'VERIFICATION.json');closed=read(PARENT/'run/CLOSED.json');requests=read(PARENT/'REQUESTS.json')
    require(v['closed_replay_equal'] and v['prior_rows_preserved'] and v['closed_book_sha256']==digest(c.BOOK)
        and v['supplement_sha256']==digest(PARENT/'SUPPLEMENT.json'),'Verified immutable predecessor')
    require(read(PARENT/'run/MANIFEST.json')['requests']==requests,'Original exact requests')
    positions=select_untouched(closed,requests)
    for i in positions:
        require(not (PARENT/f'run/request-{i:02d}.json').exists() and not (PARENT/f'run/capture-{i:02d}.json').exists(),'Never claimed or captured')
    return closed,requests,positions


def code_pins():
    pins=deepcopy(read(PARENT/'READY.json')['source_pins'])
    for p in (ROOT/'companions/batch1_backfill_tail_v1').glob('*.py'):pins[str(p.relative_to(ROOT))]=digest(p)
    return pins


def build():
    WORK.mkdir(exist_ok=True);require(not (WORK/'DESIGN.json').exists(),'Single preparation')
    closed,original,positions=verify_origin();requests=[original[i] for i in positions]
    old=read(c.WORK/'FRESH_AUTHORITY.json');a=deepcopy(old)
    excluded={original[i]['id'] for i in positions}
    for k in FIELDS:
        a['blocked'][k]=sorted(set(old['blocked'][k])|{r[k] for r in closed['state']['requests'] if r['id'] not in excluded})
        require(not {r[k] for r in requests}&set(a['blocked'][k]),'No consumed or uncertain identity')
    require(closed['new_held_micro']==26270000 and closed['fresh_available_micro']==273730000,'Exact remaining subbudget')
    a.update(version='batch1-tail-remaining-budget-v1',fresh_cap_micro=273730000,parent_epoch_cap_micro=300000000,
        parent_retained_micro=26270000,prior_retained_micro=1020590000,
        prior_retained_components_micro=[710910000,283410000,26270000],new_owner_allowance=False,
        owner_authorization=str((PARENT/'OWNER_DESTINATION_APPROVAL.json').relative_to(ROOT)))
    pins=code_pins()
    for p in (c.BOOK,PARENT/'run/CLOSED.json',PARENT/'SUPPLEMENT.json',PARENT/'VERIFICATION.json',
              PARENT/'INSPECTION.json',PARENT/'REQUESTS.json',PARENT/'TARGETS.json',PARENT/'OWNER_DESTINATION_APPROVAL.json'):
        pins[str(p.relative_to(ROOT))]=digest(p)
    a['protected_files'].update({str(ROOT/p):h for p,h in pins.items()})
    total=sum(r['quote_micro'] for r in requests);hold=(total+9999)//10000*10000
    require(hold==9720000 and hold<=a['fresh_cap_micro'],'Bounded remaining original scope')
    targets=[{**read(PARENT/'TARGETS.json')[i],'source_review_position':i,'position':j} for j,i in enumerate(positions)]
    d=dict(unit=UNIT,maximum_calls=52,hold_micro=hold,full_quote_micro=total,window_seconds=28800,
        evidence_expires_at=read(c.WORK/'prices/PRICE_EVIDENCE.json')['expires_at'],requests_sha256=sha(requests),
        targets_sha256=sha(targets),parent_book_sha256=digest(c.BOOK),source_pins=pins,
        remaining_subbudget_micro=273730000,parent_retained_micro=26270000,original_epoch_cap_micro=300000000,
        requests_and_all_identities_unchanged=True,no_old_holds_released=True,unknown35_excluded=True)
    save(WORK/'REQUESTS.json',requests);save(WORK/'TARGETS.json',targets);save(WORK/'AUTHORITY.json',a);save(WORK/'DESIGN.json',d)
    print(json.dumps({k:v for k,v in d.items() if k!='source_pins'}),flush=True)


def seal():
    proof=read(WORK/'TEST_PROOF.json');require(proof['passed'] and digest(WORK/proof['test_log'])==proof['test_log_sha256'],'Focused continuation proof')
    require(proof['source_pins']==code_pins(),'Tested code differs');c.verify_files(proof['source_pins'])
    d=read(WORK/'DESIGN.json');c.verify_files(d['source_pins']);_,original,positions=verify_origin()
    require(read(WORK/'REQUESTS.json')==[original[i] for i in positions],'Same exact never-sent wires')
    require(not BOOK.exists(),'No native installation yet')
    pins={**d['source_pins'],**proof['source_pins']}
    for name in ('AUTHORITY.json','REQUESTS.json','TARGETS.json','DESIGN.json','TEST_PROOF.json'):
        p=WORK/name;pins[str(p.relative_to(ROOT))]=digest(p)
    save(WORK/'READY.json',dict(tested=True,source_pins=pins,authority_sha256=digest(WORK/'AUTHORITY.json'),paid_calls=0))
    print('Exact52-request continuation sealed; no calls or new hold.',flush=True)


class Store(AuthorityCapStore):
    def __init__(self,*args,ready=None,simulation=False,**kwargs):
        super().__init__(*args,**kwargs);self.ready=ready;self.simulation=simulation;self.full_verified=False
    def verify(self):
        require(self.a['fresh_cap_micro']==273730000 and self.a['parent_retained_micro']==26270000
            and self.a['fresh_cap_micro']+self.a['parent_retained_micro']==300000000,'No allowance refresh or hold release')
        require(self.a['prior_retained_micro']==1020590000 and self.a['older_separate_liabilities_usd']=='81.253258','Carried liabilities')
        require(set(self.a['blocked'])==set(FIELDS) and len(set(self.a['shared_lock_paths']))>=2,'Complete no-resend/shared lease guards')
        if self.simulation:
            require(self.a['simulation_only'] and self.path!=BOOK,'Disposable proof only');return
        require(platform.python_version()=='3.11.13' and self.path==BOOK and not self.a['simulation_only'],'Exact native runtime/book')
        require(self.ready and self.ready['tested'] and self.a==read(WORK/'AUTHORITY.json')
            and digest(WORK/'AUTHORITY.json')==self.ready['authority_sha256'],'Sealed source-bound authority')
        c.verify_files(self.ready['source_pins'])
        if not self.full_verified:c.verify_files(self.a['protected_files']);self.full_verified=True
    def admit(self,spec,requests,*,before_commit=lambda:None):
        if not self.simulation:
            d=read(WORK/'DESIGN.json');_,original,positions=verify_origin()
            require(requests==read(WORK/'REQUESTS.json')==[original[i] for i in positions],'Only52 proven-unsent original requests')
            require(spec['unit']==UNIT and spec['maximum_calls']==52 and spec['hold_micro']==d['hold_micro']
                and spec['plan_sha256']==sha(d) and spec['window_seconds']==d['window_seconds']
                and spec['evidence_expires_at']==d['evidence_expires_at'],'Exact bounded continuation')
        return super().admit(spec,requests,before_commit=before_commit)
    def stop(self,unit,reason):
        with self.transaction() as db:self._close(db,unit,reason);self.event(db,'closed_'+reason)


def launch():
    from urllib.parse import urlsplit
    ready=read(WORK/'READY.json');c.verify_files(ready['source_pins']);verify_origin()
    require(not (WORK/'LAUNCH_CLAIM.json').exists() and not BOOK.exists() and not (WORK/'run').exists(),'Single use only')
    requests=read(WORK/'REQUESTS.json');d=read(WORK/'DESIGN.json');now=time.time()
    require(now+d['window_seconds']<=d['evidence_expires_at'],'Full fresh price window')
    for endpoint in {r['endpoint'] for r in requests}:socket.getaddrinfo(urlsplit(endpoint).hostname,443,type=socket.SOCK_STREAM)
    spec=dict(unit=UNIT,maximum_calls=52,hold_micro=d['hold_micro'],plan_sha256=sha(d),requests_sha256=sha(requests),
        deadline=now+d['window_seconds'],window_seconds=d['window_seconds'],evidence_expires_at=d['evidence_expires_at'],charge_carry_policy_sha256=POLICY_SHA)
    manifest=dict(spec=spec,design=d,requests=requests)
    save(WORK/'LAUNCH_CLAIM.json',dict(pid=os.getpid(),at=now,manifest_sha256=sha(manifest)))
    from benchmark.local_settings import read_setting
    def key(provider):return read_setting(ROOT/'.env.local','GEMINI_API_KEY' if provider=='google' else 'MINIMAX_API_KEY',environ={},secret=True)
    try:
        with Store(BOOK,read(WORK/'AUTHORITY.json'),ready=ready).lease() as store:
            store.create();runtime.execute(store,runtime.Transport(http.client.HTTPSConnection,key),manifest,WORK/'run',hook=lambda x:print(json.dumps(x),flush=True))
    except BaseException as exc:
        save(WORK/'EXECUTOR_ERROR.json',dict(exception_type=type(exc).__name__,no_retry_or_resume=True));raise
    print('Untouched tail writer closed; saved-only verification next.',flush=True)


def verify():
    ready=read(WORK/'READY.json');run=WORK/'run';requests=read(WORK/'REQUESTS.json');targets=read(WORK/'TARGETS.json')
    with Store(BOOK,read(WORK/'AUTHORITY.json'),ready=ready).lease() as store:
        snapshot=store.snapshot();require(snapshot==read(run/'CLOSED.json'),'Closed audited snapshot');verify_origin()
        require(read(run/'MANIFEST.json')['requests']==requests,'Exact manifest')
        ledger={r['position']:r for r in snapshot['state']['requests']};require(len(ledger)==52,'Fixed tail denominator');rows=[]
        for i,(r,t) in enumerate(zip(requests,targets)):
            l=ledger[i];p=run/f'capture-{i:02d}.json';receipt=None;require(all(l[k]==r[k] for k in FIELDS),'Identity binding')
            if p.exists():
                require(read(run/f'request-{i:02d}.json')==r and digest(p)==l['result_hash'],'Bound saved request/capture')
                capture=read(p)['capture'];e=capture['evaluation']
                require(capture==collection.capture(r,capture['http_status'],base64.b64decode(capture['raw_base64'],validate=True),capture['complete']),'Capture replay')
                require(l['state']==e['outcome'] and l['cost']==(e['accounting']['estimate_micro'] if e['accounting_known'] else None),'Accounting/outcome')
                receipt=e['review_receipt']
            else:require(l['state']=='not_dispatched','No missing attempted result')
            rows.append(dict(slot_id=t['slot_id'],position=i,source_review_position=t['source_review_position'],judge=t['judge'],language=t['language'],state=l['state'],level=receipt['level'] if receipt else None,assessment=receipt,reviewed_null=receipt is not None and receipt['level'] is None))
        book_hash=digest(BOOK)
    report=dict(version='batch1-exact-never-sent-review-tail-v1',eligible_reviews=52,numeric=sum(type(r['level']) is int for r in rows),
        reviewed_null=sum(r['reviewed_null'] for r in rows),request_outcomes=dict(Counter(r['state'] for r in rows)),rows=rows,
        retained_micro=26270000+snapshot['new_held_micro'],tail_retained_micro=snapshot['new_held_micro'],available_micro=snapshot['fresh_available_micro'],
        closed_book_sha256=book_hash,parent_book_sha256=digest(c.BOOK),historical_scores_changed=False,clinical_validation=False)
    save(WORK/'SUPPLEMENT.json',report);save(WORK/'VERIFICATION.json',dict(closed_replay_equal=True,all_prior_files_preserved=True,closed_book_sha256=book_hash,supplement_sha256=digest(WORK/'SUPPLEMENT.json')))
    print(json.dumps({k:v for k,v in report.items() if k!='rows'}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['build','seal','launch','verify']);args=parser.parse_args();globals()[args.action]()
