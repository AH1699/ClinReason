"""One fixed <=24-judge extension using existing journal/HTTP/accounting seams.

Default denied. A separate hash-pinned enrollment must bind the saved selection,
source files, secure local credential metadata, shared lock and fixed deadline.
"""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime,timedelta
from pathlib import Path
import base64,hashlib,json,sqlite3

from . import saved_judge_v1 as old
from . import saved_judge_v2 as persisted
from . import saved_answer_extension_v1 as source
from . import saved_extension_history_v1 as history
from . import exact_file_metadata_v1 as exact

p=old.p
VERSION='saved-extension-v1-bounded-24'
TRUSTED_BINDING=None
SNAPSHOT='data/proposals/saved_answer_extension_v1_snapshot.json'
PLAN='data/proposals/saved_answer_extension_v1_plan.json'
PRICE='data/audit/saved_answer_extension_v1_public_evidence.json'
FILES=('benchmark/partner_beta/saved_extension_v1.py','benchmark/partner_beta/saved_extension_history_v1.py',
       'benchmark/partner_beta/saved_answer_extension_v1.py',source.RULE,PRICE,SNAPSHOT,PLAN)
CAP=old.ticks('50');OUTER=old.ticks('2');BASE=old.ticks('37.923258');HEADROOM=old.ticks('10')


def now():return old.now()
def sources():return {**old.sources(),**{x:p.digest(p.ROOT/x) for x in FILES},
    **{x:p.digest(p.ROOT/x) for x in ('benchmark/partner_beta/saved_judge_v2.py',
      'benchmark/partner_beta/exact_file_metadata_v1.py','benchmark/local_settings.py')}}
def evidence_reader():return history.DiskHistory()


def compile_plan(snapshot,price):
    jobs=[]
    for candidate in snapshot['prospective_judges']:
        ctx=candidate['context']
        p.require(ctx['payload']==old.refs.payload(p.ROOT,ctx['packet']) and
            p.sha(ctx['payload'])==candidate['payload_sha256'],'Original v2 constructor differs')
        jobs.append({'prospective_request_id':candidate['prospective_id'],'payload':deepcopy(ctx['payload']),
            'packet':deepcopy(ctx['packet']),'payload_sha256':candidate['payload_sha256'],
            'row':deepcopy(candidate['row']),'candidate_source_identities':deepcopy(candidate['candidate_source_identities']),
            'proposed_cost':old.request_cost(ctx['payload'],price)})
    p.require(len(jobs) in (12,24) and snapshot['families_per_category']*12==len(jobs), 'Balanced bounded count required')
    return {'version':VERSION,'import_snapshot':deepcopy(snapshot),'requests':jobs,'max_calls':len(jobs),
        'provider':{'model':old.refs.MODEL,'endpoint':old.ENDPOINT},'outer_usd':'2.000000','base_usd':'37.923258',
        'minimum_remaining_usd':'10.000000','price':deepcopy(price),'retry':False,'resume':False,'successor':False}


def reconstitute(plan,anchor):
    """Use original constructors before restoring only packet dictionary order."""
    frozen=p.read(p.ROOT/SNAPSHOT)
    p.require(plan==p.read(p.ROOT/PLAN) and plan['import_snapshot']==frozen,'Frozen extension plan changed')
    p.require(frozen['rule_path']==source.RULE and frozen['rule_sha256']==p.digest(p.ROOT/source.RULE),
        'Predeclared selection rule changed after freezing')
    guard,h,reports=source.original_material();bundle=source.r.panel();fresh=[];candidates=[]
    # The selection has already verified the named original trees. Runtime
    # reconstruction follows the existing importer's selected-file binding:
    # every selected event byte is pinned, then its original trace/capture is
    # validated again. No unrelated historical event needs another tree scan.
    for path,digest in frozen['source_file_sha256'].items():
        p.require(p.digest(p.ROOT/path)==digest,'Frozen selected source bytes changed')
    for path,digest in frozen['authenticated_journal_trees'].items():
        p.require(h['verified_named_journal_trees'].get(path)==digest,'Original tree binding differs')
    checked=set(frozen['authenticated_journal_trees'])
    for selected in frozen['selected']:
        name=selected['history'];fid=selected['family_id']
        material,reason=source.family_material(fid,name,bundle,h,reports[name],h['verified_named_journal_trees'],
            checked,set(anchor['identity_tokens']))
        p.require(reason is None and material is not None,'Selected source became unavailable; no replacement')
        candidates.extend(material['candidates']);fresh.extend(material['prospective_judges'])
    p.require(candidates==frozen['candidates'] and fresh==frozen['prospective_judges'],'Original saved source reconstruction differs')
    restored=deepcopy(plan);evidence=[]
    for job,expected in zip(restored['requests'],fresh):
        packet=expected['context']['packet'];wire=old.refs.payload(p.ROOT,packet)
        p.require(job['packet']==packet and job['payload']==wire==expected['context']['payload'] and
            job['payload_sha256']==p.sha(wire)==expected['payload_sha256'] and
            job['prospective_request_id']==expected['prospective_id'],'Original v2 wire identity differs')
        before=p.encoded(job['payload']).encode();job['packet']=deepcopy(packet)
        p.require(p.encoded(wire).encode()==before,'Wire changed during packet-order restoration')
        evidence.append({'id':job['prospective_request_id'],'payload_sha256':job['payload_sha256'],
            'wire_bytes_sha256':hashlib.sha256(before).hexdigest(),'packet_sha256':p.sha(packet)})
    p.require(restored==plan and len(evidence)==plan['max_calls'],'Semantic data changed during restoration')
    return restored,evidence


def trusted_binding(identity=None):
    if TRUSTED_BINDING is None:raise PermissionError('No trusted bounded extension enrollment; no I/O')
    binding=deepcopy(TRUSTED_BINDING)
    p.require(identity is None or identity==binding['registration_sha256'],'Wrong bounded unit identity')
    return binding


def load_registration(identity):
    b=trusted_binding(identity)
    ready_path=persisted.canonical_path(b['ready_path']);plan_path=persisted.canonical_path(b['plan_path'])
    for path in (b['storage']['directory'],b['storage']['lock_path'],b['credential_file']['path']):persisted.canonical_path(path)
    marks=old.file_identity(ready_path),old.file_identity(plan_path)
    p.require(p.digest(ready_path)==b['ready_sha256'] and p.digest(plan_path)==b['plan_sha256'],'Frozen ready/plan bytes differ')
    ready=p.read(ready_path);record=ready['record'];plan=p.read(plan_path)
    p.require(set(ready)=={'record','plan_file_sha256'} and ready['plan_file_sha256']==b['plan_sha256'] and
        plan==record['plan'] and marks==(old.file_identity(ready_path),old.file_identity(plan_path)) and
        p.digest(ready_path)==b['ready_sha256'] and p.digest(plan_path)==b['plan_sha256'],'Persisted registration read-back differs')
    p.require(p.sha(record)==identity==b['registration_sha256'] and record['version']==VERSION and
        type(record['test_only']) is bool and record['test_only']==b['test_only'] and record['unit_id']==b['unit_id'] and
        record['storage']==b['storage'] and record['authorization']==b['authorization'] and
        record['account']==b['account']=={'endpoint':old.ENDPOINT,'auth_style':'google_api_key','model':old.refs.MODEL},
        'Exact registration/account/storage/authority binding required')
    return record


def secure_credential(profile,rt):
    p.require(type(rt) is Runtime and trusted_binding(rt.identity)==rt.enrollment and
        load_registration(rt.identity)==rt.record and profile==rt.record['account'],'Pinned credential/account binding changed')
    expected=rt.enrollment['credential_file'];path=persisted.canonical_path(expected['path'])
    p.require(exact.verify(str(path),exact.dumps(expected))==expected,'Credential metadata changed')
    from benchmark.local_settings import read_setting
    rt.time_guard();key=read_setting(path,'GEMINI_API_KEY',environ={},secret=True)
    p.require(exact.verify(str(path),exact.dumps(expected))==expected and type(key) is str and bool(key),'Secure key read invalid')
    return key


class Runtime(old.Runtime):
    def __init__(self,identity):
        self.enrollment=trusted_binding(identity);self.record=load_registration(identity);self.identity=identity
        self.clock=now;self.started=self.clock();self.last_checked=self.started
        a=self.record['authorization'];count=self.record['plan']['max_calls']
        start,end=map(datetime.fromisoformat,(a['not_before'],a['valid_until']))
        p.require(count in (12,24) and a['max_calls']==count and a['reserve_usd']=='2.000000' and
            a['cap_usd']=='50.000000' and a['minimum_remaining_usd']=='10.000000' and
            a['unit_seconds']==7200 and a['local_work_room_seconds']==180 and end-start==timedelta(seconds=7200) and
            all(a[k] is True for k in ('no_successor','no_retry','no_resume','no_refill','no_fallback','no_replacement')),
            'Exact new bounded authorization required')
        self.deadline=end;self.evidence=self.record['plan']['price'];old.price_guard(self.evidence,self.clock)
        p.require(start<=self.started and end<=datetime.fromisoformat(self.evidence['valid_until']),'Fixed enrollment/evidence deadline invalid')
        self.store=old.Store(self.record);self.reader=evidence_reader();self.active=False
        self.anchor,self.binding=history.inspect(self.reader,self.clock,self.store.own())
        p.require(old.ticks(self.anchor['budget']['estimated_reserved_total_usd'])==BASE and
            CAP-BASE-OUTER>=HEADROOM,'Changed liabilities threaten protected headroom')
        history.check_jobs(self.anchor,self.record['plan']['requests'])
        self.plan,self.reconstitution=reconstitute(self.record['plan'],self.anchor)
        self.implementation=deepcopy(self.record['implementation']);self.uid=self.record['unit_id']
        self.outer=OUTER;self.outer_total=BASE+OUTER;self.path=self.store.directory/'judge-execution.sqlite'
        self.inode=None;self.checks=[]
        self.transport_manifest={'rows':[{'kind':'judge_first','model':old.refs.MODEL} for _ in range(count)],
            'judge_endpoint':old.ENDPOINT,'fixture_only':self.record['test_only']}
        self.fresh()

    def admit(self,manifest=None,*,before_dispatch=True):
        p.require(trusted_binding(self.identity)==self.enrollment and load_registration(self.identity)==self.record and
            self.plan==self.record['plan'] and self.implementation==sources(),'Frozen enrollment/implementation changed')
        p.require(manifest is None or manifest==self.transport_manifest,'Transport manifest changed')
        old.price_guard(self.evidence,self.clock,before_dispatch=before_dispatch)
        p.require(datetime.fromisoformat(self.record['authorization']['not_before'])<=self.clock(),'Future authority')
        p.require(len(self.plan['requests'])==self.record['authorization']['max_calls']<=24,'Request scope changed')
        for path,digest in self.plan['import_snapshot']['source_file_sha256'].items():
            p.require(p.digest(p.ROOT/path)==digest,'Frozen original source changed: '+path)
        for job,candidate in zip(self.plan['requests'],self.plan['import_snapshot']['prospective_judges']):
            p.require(job['payload']==candidate['context']['payload']==old.refs.payload(p.ROOT,job['packet']) and
                job['packet']==candidate['context']['packet'] and job['payload_sha256']==p.sha(job['payload'])==candidate['payload_sha256'] and
                job['prospective_request_id']==candidate['prospective_id'] and job['row']==candidate['row'] and
                job['candidate_source_identities']==candidate['candidate_source_identities'] and
                job['proposed_cost']==old.request_cost(job['payload'],self.evidence),'Exact v2 request binding changed')

    def fresh(self,*,before_dispatch=True):
        start=self.clock();self.admit(before_dispatch=before_dispatch);self.store.guard()
        anchor,binding=history.inspect(self.reader,self.clock,self.store.own())
        p.require(anchor==self.anchor,'Current liabilities or consumed identities changed')
        self.binding=binding;history.check_jobs(anchor,self.plan['requests'])
        if self.active:self.execution_guard()
        self.last_checked=self.time_guard(before_dispatch=before_dispatch)
        self.checks.append({'started_at':start.isoformat(),'at':self.last_checked.isoformat(),
            'before_dispatch':before_dispatch,'inspection_expires':binding['expires_at'],'deadline':self.deadline.isoformat()})

    def execution_guard(self):
        p.require(self.active,'Durable execution claim required')
        with Writer(self).transaction() as db:
            anchor,rows=Writer(self).audit(db)
            p.require(anchor==self.anchor and len(rows)==1 and rows[self.uid]['state']=='claimed' and
                rows[self.uid]['reserve']==OUTER and BASE+sum(x['reserve'] for x in rows.values())==self.outer_total and
                CAP-self.outer_total>=HEADROOM,'Own accounting/headroom drift')


class Writer(old.Writer):
    def claim_locked(self):
        rt=self.rt;rt.fresh();history.check_jobs(rt.anchor,rt.plan['requests'])
        with self.transaction() as db:
            anchor,rows=self.audit(db);p.require(anchor is None and not rows,'One new admission only')
            db.execute('INSERT INTO meta VALUES (?,?)',('anchor',p.encoded(rt.anchor)))
            row={'unit_id':rt.uid,'request_id':p.sha({'unit':rt.identity}),
                'logical_id':p.sha([x['prospective_request_id'] for x in rt.plan['requests']]),
                'payload_sha256':p.sha([x['payload_sha256'] for x in rt.plan['requests']]),
                'reserve':OUTER,'state':'reserved','anchor_sha256':p.sha(rt.anchor),'fixture_only':rt.record['test_only'],
                'inspection_sha256':p.sha(rt.binding),'admission_checked_at':rt.clock().isoformat(),
                'inspection_issued_at':rt.binding['issued_at'],'inspection_expires_at':rt.binding['expires_at']}
            p.require(CAP-BASE-OUTER>=HEADROOM,'Protected remaining budget at risk')
            db.execute('INSERT INTO claims VALUES (?,?,?,?,?,?,?)',tuple(row[k] for k in
                ('unit_id','request_id','logical_id','payload_sha256','reserve','state'))+(p.encoded(row),))
            self.event(db,'admitted',row);claimed=self._transition(db,row,'claimed','execution_claimed')
            self.audit(db);rt.fresh()
        rt.active=True;return claimed


class Unit(old.Unit):
    def reserve(self,pos):
        p.require(type(pos) is int and 0<=pos<len(self.m['requests'])<=24,'Bounded planned slots only')
        self.rt.execution_guard();self.rt.fresh();self.snapshot()
        with self.transaction() as db:
            meta,rows=self.meta(db),self.records(db)
            p.require(not meta['closed'] and pos==len(rows) and all(x['state']=='accepted' for x in rows),
                'Closed/consumed/uncertain/order boundary')
            job=self.m['requests'][pos];amount=old.ticks(job['proposed_cost']['proposed_request_reserve_usd'])
            p.require(sum(x['exposure'] for x in rows)+amount<=self.rt.outer,'Next allocation cannot fit retained envelope')
            row={'position':pos,'id':job['prospective_request_id'],'payload_sha256':job['payload_sha256'],
                'state':'reserved','exposure':amount,'billing':None,'value':None,'capture':None,'failure':None}
            db.execute('INSERT INTO requests VALUES (?,?,?)',(pos,row['id'],p.encoded(row)))
            self.event(db,'reserved',row);self.rt.time_guard()
        return row

    def snapshot(self):
        # Same existing bounded journal grammar, with the new frozen <=24 count.
        self.rt.storage_guard();count=len(self.m['requests']);p.require(count in (12,24),'Exact bounded journal count')
        with sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True) as db:
            db.execute('BEGIN');meta,rows=self.meta(db),self.records(db)
            p.require(meta['registration_sha256']==p.sha(meta['registration'])==self.rt.identity and
                meta['registration']==self.rt.record,'Durable registration binding changed')
            last,previous,seen,sent={},'genesis',None,[]
            grammar={'dispatched':{'reserved'},'not_sent':{'reserved'},'accepted':{'dispatched'},
                'rejected':{'dispatched'},'unknown':{'dispatched'}}
            for data,prev,digest in db.execute('SELECT data,prev,hash FROM events ORDER BY seq'):
                event=old.strict_json(data.encode(),8*1024*1024);action,value=event['action'],event['value']
                p.require(prev==previous and p.sha({'event':event,'previous':prev})==digest,'Journal chain changed');previous=digest
                p.require(seen is None or not seen['closed'],'Event after closure')
                if action=='admitted':p.require(seen is None,'Duplicate admission');seen=value
                elif action=='closed':
                    p.require(seen is not None and not seen['closed'],'Duplicate closure')
                    clean=lambda x:{k:v for k,v in x.items() if k not in ('closed','closed_at','stop_reason')}
                    p.require(clean(value)==clean(seen),'Closure identity changed');seen=value
                else:
                    pos=value['position'];prior=last.get(pos)
                    p.require(type(pos) is int and 0<=pos<count,'Invalid journal position')
                    job=self.m['requests'][pos]
                    p.require(value['id']==job['prospective_request_id'] and value['payload_sha256']==job['payload_sha256'],
                        'Journal request identity changed')
                    if action=='reserved':p.require(prior is None and pos==len(last) and all(x['state']=='accepted' for x in last.values()),'Replay/order violation')
                    else:p.require(prior is not None and prior['state'] in grammar.get(action,set()),'Invalid journal transition')
                    p.require(value['state']==action,'Journal state differs');last[pos]=value
                    if action=='dispatched':sent.append(value['id'])
            p.require(meta==seen and last=={x['position']:x for x in rows} and len(sent)==len(set(sent))<=count,'Journal/table/dispatch mismatch')
            for row in rows:
                capture=row['capture']
                if capture is not None:
                    raw=base64.b64decode(capture['raw_base64'],validate=True)
                    p.require(len(raw)<=2097152 and hashlib.sha256(raw).hexdigest()==capture['raw_sha256'] and
                        len(raw)==capture['captured_bytes'],'Capture bytes changed')
            child=sum(x['exposure'] for x in rows);excess=max(0,child-self.rt.outer);total=self.rt.outer_total+excess
            return {'unit':meta,'requests':rows,'dispatches':len(sent),'planned':count,'journal_tail':previous,
                'child_estimated_reserved_usd':old.dollars(child),'outer_retained_reserve_usd':old.dollars(self.rt.outer),
                'child_excess_usd':old.dollars(excess),'estimated_reserved_total_usd':old.dollars(total),
                'remaining_usd':old.dollars(max(0,CAP-total)),'all_outer_claims_included':True,'child_counted_twice':False}


class Registry(old.Registry):
    def reserve(self,iid,uid,slot,attempt,ctx):
        rt=self.runtime
        p.require(iid==rt.identity and uid==rt.uid and type(attempt) is int and attempt==0,'No retries/alternate unit')
        p.require(type(slot) is int and 0<=slot<len(self.unit.m['requests'])<=24 and
            ctx=={'payload':self.unit.m['requests'][slot]['payload']},'Exact frozen request context required')
        return self.unit.reserve(slot)['id']


class HTTPAttempt(old.phases.HTTPAttempt):
    def __init__(self,unit):
        p.require(type(unit) is Unit and type(unit.rt) is Runtime,'Exact bounded extension runtime required')
        old.base.HTTPAttempt.__init__(self,Registry(unit,old.phases.Trace()))
        self.credential_supplier=self._credential
    def _credential(self,profile):
        old.phases.enter(self.registry.trace,'pre_credential_guard');self.runtime.fresh()
        p.require(profile==self.runtime.record['account'],'Credential destination changed')
        old.phases.enter(self.registry.trace,'credential_lookup')
        return secure_credential(profile,self.runtime)


def run_authorized(identity=None):
    binding=trusted_binding(identity);identity=binding['registration_sha256'];rt=Runtime(identity);writer=Writer(rt)
    with writer.locked():
        rt.fresh();rt.store.prepare();claimed=writer.claim_locked()
        if not rt.record['test_only']:old.emit('paid_admission',rt,reserve_usd='2.000000',estimated_reserved_usd='39.923258')
        try:
            unit=Unit.create(rt);reason='all_planned_completed'
            for pos,job in enumerate(rt.plan['requests']):
                try:row=HTTPAttempt(unit).exchange(identity,rt.uid,pos,0,{'payload':job['payload']})
                except (ValueError,KeyError,TypeError,OSError):reason='boundary_or_transport_stop';break
                if row['state']!='accepted':reason='rejected_or_unresolved';break
            unit.close(reason);result=unit.snapshot()
            with writer.transaction() as db:
                writer.audit(db);writer._transition(db,claimed,'fixture_completed' if reason=='all_planned_completed' else 'uncertain',
                    'callback_completed' if reason=='all_planned_completed' else 'callback_uncertain');writer.audit(db)
            return {'version':VERSION,'unit_id':rt.uid,'test_only':rt.record['test_only'],'terminal_reason':reason,
                'snapshot':result,'checks':rt.checks,'store_inodes':deepcopy(rt.store.inodes),
                'reconstitution':rt.reconstitution,'no_resume':True,'automatic_successor':False}
        except BaseException:
            try:
                with writer.transaction() as db:
                    _,rows=writer.audit(db)
                    if rows[rt.uid]['state']=='claimed':writer._transition(db,rows[rt.uid],'uncertain','callback_uncertain')
            except BaseException:pass
            raise ValueError('Bounded unit stopped; preserve journal and claims, no retry') from None
        finally:rt.active=False
