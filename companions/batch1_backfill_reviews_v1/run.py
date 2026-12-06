"""Reuse sealed review protocol, accounting, single-send transport and executor."""
from copy import deepcopy
from collections import Counter
from pathlib import Path
import argparse,base64,http.client,json,os,socket,sys,time
from companions.batch1_recovery_v1 import common as c,collection,protocol,runtime
from companions.authority_cap_v1.store import AuthorityCapStore
from benchmark.partner_beta.practical_charge_carry_v1 import POLICY_SHA

ROOT=c.ROOT;WORK=ROOT/'work/batch1-backfill-reviews-v1';DEEP=ROOT/'work/batch1-backfill-v1'
BOOK=c.BOOK;UNIT='batch1-deepseek-reviews-v1';read=c.read;save=c.save;digest=c.digest;require=c.require;sha=c.sha;FIELDS=c.FIELDS
BANK=ROOT/'work/broader-bank-v1/BANK.json'


def settings():
    return {r['provider']:r['compiled_review']['settings'] for r in read(c.WORK/'REQUESTS.json')}


def compile_review(slot, family, answer, prices, now):
    lang=slot['language'];rubric=family['rubrics'][lang] if 'rubrics' in family else family['rubric']
    require(slot['answer_slots']==[answer['slot_id']] and slot['family']==family['id']
        and answer['family']==family['id'] and answer['language']==lang,'Exact accepted answer dependency')
    require(answer['state']=='accepted' and collection.wire.digest(answer['text'].encode())==answer['answer_sha256'],'Whole accepted answer')
    setting=settings()[slot['judge']]
    parent=protocol.old.base.prepare(rubric['definition'],family['prompts'][lang],answer['text'],lang,
        rubric['anchor'],rubric['critical_definitions'],dict(judge=slot['judge'],model=setting['model'],
            settings_sha256=sha(setting),purpose='Prospective Ling addition on unchanged tasks; no historical pooling or clinical validation'))
    # Same source-bound parent construction as the original Batch1 compiler;
    # only the already-tested serialization contract changes prospectively.
    original=dict(kind='judge',slot_id=slot['id'],provider=slot['judge'],model=setting['model'],language=lang,
        endpoint=collection.wire.ENDPOINTS[slot['judge']],compiled_review=dict(slot=deepcopy(slot),
            settings=setting,compact_packet=protocol.old.upgrade(parent),host_map={answer['slot_id']:{
                'answer_sha256':answer['answer_sha256'],'candidate_request_id':answer['candidate_request_id']}}))
    return collection.compile_review(original,prices,now)


def code_pins():
    pins=deepcopy(read(c.WORK/'READY.json')['source_pins'])
    for module in list(sys.modules.values()):
        path=getattr(module,'__file__',None)
        if path:
            p=Path(path).resolve()
            if p.suffix=='.py' and p.is_relative_to(ROOT):pins[str(p.relative_to(ROOT))]=digest(p)
    for p in (ROOT/'companions/batch1_backfill_reviews_v1').glob('*.py'):pins[str(p.relative_to(ROOT))]=digest(p)
    for p in (BANK,DEEP/'TARGETS.json',c.WORK/'prices/PRICE_EVIDENCE.json'):
        pins[str(p.relative_to(ROOT))]=digest(p)
    return pins


def build():
    require(not (WORK/'DESIGN.json').exists(),'One preparation only')
    close=read(DEEP/'CLOSEOUT.json');v=read(DEEP/'VERIFICATION.json')
    require(v['closed_replay_equal'] and v['closeout_sha256']==digest(DEEP/'CLOSEOUT.json')
        and v['closed_book_sha256']==digest(BOOK),'Verified candidate predecessor')
    answers=close['answers'];require(0<len(answers)<=44,'Accepted answers required')
    bank=read(BANK);families={f['id']:f for f in bank['families']}
    prices=read(c.WORK/'prices/PRICE_EVIDENCE.json');now=time.time()
    closed=read(DEEP/'run/CLOSED.json');authority=read(c.WORK/'FRESH_AUTHORITY.json')
    blocked={k:set(authority['blocked'][k])|{r[k] for r in closed['state']['requests']} for k in FIELDS}
    targets=[];requests=[];pins=code_pins()
    for t in read(DEEP/'TARGETS.json'):
        if t['slot_id'] not in answers:continue
        require(len(t['review_slots'])==2 and {s['judge'] for s in t['review_slots']}=={'google','minimax'},'Two original judges')
        original_manifest=read(ROOT/t['source_manifest'])
        require(original_manifest['plan']['bank_sha256']==sha(bank),'Same frozen bank')
        for slot in t['review_slots']:
            require(slot in original_manifest['plan']['review_slots'],'Original planned slot')
            request=compile_review(slot,families[t['family']],answers[t['slot_id']],prices,now)
            require(all(request[k] not in blocked[k] for k in FIELDS),'Inherited actual/uncertain identity must not resend')
            requests.append(request);targets.append(dict(slot_id=slot['id'],candidate_slot=t['slot_id'],
                source_candidate_position=t['position_new'],judge=slot['judge'],language=slot['language']))
        for p in (ROOT/t['source_manifest'],DEEP/f"run/request-{t['position_new']:02d}.json",DEEP/f"run/capture-{t['position_new']:02d}.json"):
            pins[str(p.relative_to(ROOT))]=digest(p)
    require(len(requests)==2*len(answers),'Exactly two reviews per accepted backfill answer')
    for k in FIELDS:require(len({r[k] for r in requests})==len(requests),'Distinct eligible actual requests')
    total=sum(r['quote_micro'] for r in requests);hold=(total+9999)//10000*10000
    require(closed['new_held_micro']+hold<=300000000,'Aggregate fresh allowance')
    for p in (DEEP/'CLOSEOUT.json',DEEP/'VERIFICATION.json',DEEP/'run/CLOSED.json',c.WORK/'OWNER_SCOPE.json'):
        pins[str(p.relative_to(ROOT))]=digest(p)
    design=dict(unit=UNIT,maximum_calls=len(requests),planned_original_dependent_reviews=88,
        accepted_backfill_answers=len(answers),hold_micro=hold,full_quote_micro=total,window_seconds=28800,
        evidence_expires_at=prices['expires_at'],before_book_sha256=digest(BOOK),
        requests_sha256=sha(requests),targets_sha256=sha(targets),source_pins=pins,
        existing_holds_micro=closed['new_held_micro'],prior_holds_released=False)
    save(WORK/'REQUESTS.json',requests);save(WORK/'TARGETS.json',targets);save(WORK/'DESIGN.json',design)
    print(json.dumps({k:v for k,v in design.items() if k!='source_pins'}),flush=True)


def seal():
    proof=read(WORK/'TEST_PROOF.json');require(proof['passed'] and digest(WORK/proof['test_log'])==proof['test_log_sha256'],'Focused proof')
    require(all(proof['source_pins'].get(k)==v for k,v in code_pins().items()),'Tested code changed')
    c.verify_files(proof['source_pins']);design=read(WORK/'DESIGN.json');c.verify_files(design['source_pins'])
    require(digest(BOOK)==design['before_book_sha256'],'Unchanged verified predecessor')
    requests=read(WORK/'REQUESTS.json');targets=read(WORK/'TARGETS.json');require(sha(requests)==design['requests_sha256'] and sha(targets)==design['targets_sha256'],'Frozen scope')
    # Recompile every actual payload once under the tested compiler before seal.
    answers=read(DEEP/'CLOSEOUT.json')['answers'];families={f['id']:f for f in read(BANK)['families']};prices=read(c.WORK/'prices/PRICE_EVIDENCE.json')
    for r,t in zip(requests,targets):
        slot=r['compiled_review']['slot'];require(r==compile_review(slot,families[slot['family']],answers[t['candidate_slot']],prices,time.time()),'Actual request differs')
    pins={**proof['source_pins'],**design['source_pins']}
    for name in ('REQUESTS.json','TARGETS.json','DESIGN.json'):
        p=WORK/name;pins[str(p.relative_to(ROOT))]=digest(p)
    save(WORK/'READY.json',dict(tested=True,source_pins=pins,before_book_sha256=design['before_book_sha256'],
        test_proof_sha256=digest(WORK/'TEST_PROOF.json'),paid_calls=0,created_at=time.time()))
    print('Dependent judge scope sealed; no paid call or hold.',flush=True)


class Store(runtime.Store):
    def __init__(self,*args,scope=None,**kwargs):super().__init__(*args,**kwargs);self.scope=scope
    def verify(self):
        super().verify()
        if not self.simulation:
            require(self.scope is not None and self.scope['tested'],'Dependent judge proof')
            c.verify_files(self.scope['source_pins'])
    def admit(self,spec,requests,*,before_commit=lambda:None):
        if not self.simulation:
            design=read(WORK/'DESIGN.json')
            require(requests==read(WORK/'REQUESTS.json') and spec['plan_sha256']==sha(design),'Only exact accepted-answer reviews')
            require(spec['unit']==UNIT and spec['maximum_calls']==design['maximum_calls']<=88
                and spec['hold_micro']==design['hold_micro'] and spec['window_seconds']==design['window_seconds']
                and spec['evidence_expires_at']==design['evidence_expires_at'],'Exact bounded review scope')
        return AuthorityCapStore.admit(self,spec,requests,before_commit=before_commit)


def launch():
    ready=read(WORK/'READY.json');c.verify_files(ready['source_pins'])
    require(not (WORK/'LAUNCH_CLAIM.json').exists() and not (WORK/'run').exists(),'Single-use review launch')
    from urllib.parse import urlsplit
    for url in set(r['endpoint'] for r in read(WORK/'REQUESTS.json')):socket.getaddrinfo(urlsplit(url).hostname,443,type=socket.SOCK_STREAM)
    design=read(WORK/'DESIGN.json');requests=read(WORK/'REQUESTS.json');now=time.time()
    require(now+design['window_seconds']<=design['evidence_expires_at'],'Full fresh price window')
    spec=dict(unit=UNIT,maximum_calls=len(requests),hold_micro=design['hold_micro'],plan_sha256=sha(design),requests_sha256=sha(requests),
        deadline=now+design['window_seconds'],window_seconds=design['window_seconds'],evidence_expires_at=design['evidence_expires_at'],charge_carry_policy_sha256=POLICY_SHA)
    manifest=dict(design=design,requests=requests,spec=spec)
    save(WORK/'LAUNCH_CLAIM.json',dict(pid=os.getpid(),at=now,manifest_sha256=sha(manifest)))
    from benchmark.local_settings import read_setting
    def key(provider):return read_setting(ROOT/'.env.local','GEMINI_API_KEY' if provider=='google' else 'MINIMAX_API_KEY',environ={},secret=True)
    try:
        with Store(BOOK,read(c.WORK/'FRESH_AUTHORITY.json'),ready=read(c.WORK/'READY.json'),scope=ready).lease() as store:
            require(digest(BOOK)==ready['before_book_sha256'],'No intervening writer')
            runtime.execute(store,runtime.Transport(http.client.HTTPSConnection,key),manifest,WORK/'run',hook=lambda x:print(json.dumps(x),flush=True))
    except BaseException as exc:
        save(WORK/'EXECUTOR_ERROR.json',dict(exception_type=type(exc).__name__,no_retry_or_resume=True));raise
    print('Dependent judge writer closed; saved-only verification next.',flush=True)


def verify():
    ready=read(WORK/'READY.json');run=WORK/'run';requests=read(WORK/'REQUESTS.json');targets=read(WORK/'TARGETS.json')
    m=read(run/'MANIFEST.json');require(m['requests']==requests and m['design']==read(WORK/'DESIGN.json'),'Exact manifest')
    with Store(BOOK,read(c.WORK/'FRESH_AUTHORITY.json'),ready=read(c.WORK/'READY.json'),scope=ready).lease() as store:
        snapshot=store.snapshot();require(snapshot==read(run/'CLOSED.json'),'Closed audit snapshot')
        before=read(DEEP/'run/CLOSED.json')['state']
        for table in ('units','requests'):
            prior={r['id']:r for r in before[table]}
            require(all(prior[r['id']]==r for r in snapshot['state'][table] if r['id'] in prior),'Prior rows changed')
        ledger={r['position']:r for r in snapshot['state']['requests'] if r['unit']==UNIT};require(len(ledger)==len(requests),'Fixed review denominator')
        rows=[]
        for i,(r,t) in enumerate(zip(requests,targets)):
            l=ledger[i];require(all(l[k]==r[k] for k in FIELDS),'Identity mismatch');p=run/f'capture-{i:02d}.json';receipt=None
            if p.exists():
                require(read(run/f'request-{i:02d}.json')==r and digest(p)==l['result_hash'],'Bound capture')
                capture=read(p)['capture'];e=capture['evaluation']
                require(capture==collection.capture(r,capture['http_status'],base64.b64decode(capture['raw_base64'],validate=True),capture['complete']),'Capture replay differs')
                require(l['state']==e['outcome'] and l['cost']==(e['accounting']['estimate_micro'] if e['accounting_known'] else None),'Outcome/accounting differs')
                receipt=e['review_receipt']
            else:require(l['state']=='not_dispatched','Missing attempted capture')
            rows.append(dict(slot_id=t['slot_id'],position=i,judge=t['judge'],language=t['language'],state=l['state'],
                level=receipt['level'] if receipt else None,assessment=receipt,reviewed_null=receipt is not None and receipt['level'] is None))
        book_hash=digest(BOOK);c.verify_files(store.a['protected_files'])
    report=dict(version='batch1-deepseek-review-supplement-v1',planned_original_reviews=88,
        eligible_reviews=len(rows),numeric=sum(type(r['level']) is int for r in rows),reviewed_null=sum(r['reviewed_null'] for r in rows),
        request_outcomes=dict(Counter(r['state'] for r in rows)),rows=rows,retained_micro=snapshot['new_held_micro'],available_micro=snapshot['fresh_available_micro'],
        closed_book_sha256=book_hash,historical_scores_changed=False,clinical_validation=False)
    save(WORK/'SUPPLEMENT.json',report);save(WORK/'VERIFICATION.json',dict(closed_replay_equal=True,prior_rows_preserved=True,closed_book_sha256=book_hash,supplement_sha256=digest(WORK/'SUPPLEMENT.json')))
    print(json.dumps({k:v for k,v in report.items() if k!='rows'}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['build','seal','launch','verify']);args=parser.parse_args();globals()[args.action]()
