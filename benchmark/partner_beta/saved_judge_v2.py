"""Serialization preservation through one default-denied persisted real route.

Reconstitute ONLY authenticated packet mapping order once at initialization.
Frozen wire strings, canonical packet DATA, arrays, scorer, decoder, journal,
budget and fresh boundary logic are unchanged. Tests supply fictional trusted
file metadata, then exercise the actual loader, runtime and credential route.
There is no real enrollment, credential discovery or automatic successor.
"""
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
import hashlib
import json
import os

from . import saved_judge_v1 as prior
from . import saved_judge_live_v1 as failed

p = prior.p
VERSION = 'saved-judge-v2-serialization-offline'
PRODUCTION_ENABLED = False
# One pinned unit, deliberately EMPTY. No caller-supplied path or generic registry.
# Offline tests inject fictional trusted metadata, never a registration callback.
TRUSTED_BINDING = None
PROOF = 'data/audit/saved_judge_v1_verified.json'
PROOF_SHA = 'ffa2212daa651f776160a8af04710d3446e80010aff0825a5ba2d32e166f314d'
READY_SHA = '4a05974ebf5bfebd765259ddcd2cae5833fc5fb3d06f8306af4bedde5fff8856'
BINDING = 'benchmark/partner_beta/saved_judge_binding_v1.py'
BINDING_SHA = '2c8395bd970be8864540db8aa4184505880cce9d8cf8ce4e0d262b94625f6bc4'
PLAN = 'data/proposals/saved_judge_v1_plan.json'
UNIT_ID = 'a4fa76d7-d379-4045-9ea4-ba4e861302e9'
REGISTRATION = 'a8f9746725a85307e0293daa4519cecf1197264a085bdbe5910375cf15d36e31'
SOURCES = ('benchmark/partner_beta/saved_judge_v2.py', 'scripts/saved_judge_v2.py',
           'benchmark/local_settings.py')


def sources(): return {**prior.sources(), **{x:p.digest(p.ROOT/x) for x in SOURCES}}
def now(): return prior.now()
def evidence_reader(): return prior.evidence_reader()


def trusted_binding(identity=None):
    # Denial precedes ALL path, history, credential or storage I/O.
    if TRUSTED_BINDING is None:
        raise PermissionError('No trusted saved-judge v2 enrollment; no I/O permitted')
    binding = deepcopy(TRUSTED_BINDING)
    p.require(type(binding) is dict and set(binding) == {'registration_sha256','ready_path','ready_sha256',
              'plan_path','plan_sha256','unit_id','storage','account','authorization','credential_file','test_only'},
              'Exact single-unit trusted file metadata required')
    p.require(identity is None or identity == binding['registration_sha256'], 'Wrong enrolled identity')
    return binding


def credential_identity(path):
    path = Path(path); identity = prior.file_identity(path); st = path.stat()
    return {'path':str(path),'device':identity[0],'inode':identity[1],'owner_uid':st.st_uid,
            'mtime_ns':st.st_mtime_ns,'size':st.st_size}


def canonical_path(value):
    p.require(type(value) is str, 'Pinned path must be literal text')
    path = Path(value)
    p.require(path.is_absolute() and str(path) == value and
              not any(x.is_symlink() for x in (path,*path.parents)) and
              str(path.resolve(strict=True)) == value, 'Pinned path must be canonical, absolute and non-symlink')
    return path


def secure_credential(profile, runtime):
    p.require(type(runtime) is Runtime and trusted_binding(runtime.identity) == runtime.enrollment and
              runtime.resolver.registration(runtime.identity) == runtime.record, 'Credential enrollment changed')
    p.require(profile == runtime.record['account'], 'Credential destination changed')
    expected = runtime.enrollment['credential_file']; path = canonical_path(expected['path'])
    p.require(credential_identity(path) == expected, 'Pinned credential file changed')
    from benchmark.local_settings import read_setting
    # No environment fallback, alternate account, provider or credential discovery.
    # Registration/file I/O may have consumed the room established by fresh().
    runtime.time_guard()
    key = read_setting(path,'GEMINI_API_KEY',environ={},secret=True)
    p.require(credential_identity(path) == expected and type(key) is str and bool(key), 'Credential read invalid')
    return key


def sealed_inputs():
    """Small additional seal, not a second historical liability derivation."""
    p.require(p.digest(p.ROOT/PROOF) == PROOF_SHA and p.digest(p.ROOT/failed.READY) == READY_SHA and
              p.digest(p.ROOT/BINDING) == BINDING_SHA, 'Failed attempt proof/ready/binding changed')
    proof = p.read(p.ROOT/PROOF)
    for rel, want in proof['artifact_sha256'].items():
        p.require(p.digest(p.ROOT/rel) == want, 'Failed attempt artifact changed: '+rel)
    ready = p.read(p.ROOT/failed.READY)
    p.require(p.sha(ready['record']) == REGISTRATION and ready['record']['unit_id'] == UNIT_ID,
              'Failed registration identity changed')
    directory = p.ROOT/failed.DIRECTORY; st = directory.stat(); binding = ready['record']['storage']
    p.require(directory.is_dir() and not directory.is_symlink() and not list(directory.iterdir()) and
              (st.st_dev, st.st_ino, st.st_uid) == (binding['device'], binding['inode'], binding['owner_uid']) and
              not (p.ROOT/failed.TERMINAL).exists(), 'Known no-admission state changed; do not repair/recreate')
    plan = p.read(p.ROOT/PLAN)
    p.require(plan == ready['record']['plan'] and p.sha(plan) == proof['plan_sha256'], 'Sealed plan changed')
    return proof, plan


def reconcile():
    proof, plan = sealed_inputs()
    for rel, want in proof['protected_sha256'].items():
        p.require(p.digest(p.ROOT/rel) == want, 'Protected original source changed: '+rel)
    ledgers = {rel:p.digest(p.ROOT/rel) for rel in prior.history.DiskHistory().ledgers()}
    p.require(ledgers == proof['actual_ledger_inventory_sha256'], 'Actual liability inventory changed')
    protected = {**proof['protected_sha256'], **proof['artifact_sha256'], PROOF:PROOF_SHA,
                 failed.READY:READY_SHA, BINDING:BINDING_SHA}
    return {'failed_unit':UNIT_ID, 'failed_registration':REGISTRATION, 'failed_ready_sha256':READY_SHA,
        'recorded_executor_exit':1, 'recorded_executor_seconds':0.384,
        'recorded_stop':'Runtime.__init__ -> fresh -> admit, before claim/key/network',
        'current_own_store_empty':True, 'current_terminal_absent':True,
        'basis':'Recorded native executor failure plus unchanged implementation, empty own store and exact historical ledger hashes; absence alone is not a delivery inference.',
        'actual_new_provider_calls':0, 'actual_new_reservations_usd':'0.000000', 'actual_new_api_cost_usd':'0.000000',
        'budget':deepcopy(proof['budget']), 'actual_ledger_inventory_sha256':ledgers,
        'protected_sha256':protected, 'preserved_payload_sha256':[x['payload_sha256'] for x in plan['requests']],
        'proposed_two_dollars_was_never_claimed':True, 'uncertain_send_to_recover':False}


def reconstitute(plan):
    """Independent real constructor, authenticated before restoring map order.

    JSON map order is restored locally, never scoring/array order or wire bytes.
    No canonicalization or semantic-equality substitute for a wire comparison.
    """
    _, sealed = sealed_inputs()
    p.require(plan == sealed, 'Only exact existing plan data is supported')
    original = prior.saved.load_saved()
    p.require(plan['import_snapshot'] == original, 'Persisted candidate/history/source metadata changed')
    restored = deepcopy(plan); evidence = []
    for job, source in zip(restored['requests'], original['prospective_judges']):
        packet = source['context']['packet']; expected = prior.refs.payload(p.ROOT, packet)
        p.require(job['packet'] == packet and job['payload'] == expected == source['context']['payload'] and
                  job['payload_sha256'] == p.sha(expected) == source['payload_sha256'] and
                  job['prospective_request_id'] == source['prospective_id'] and job['row'] == source['row'] and
                  job['candidate_source_identities'] == source['candidate_source_identities'],
                  'Original constructor/data/wire identity mismatch')
        before = p.encoded(job['payload']).encode()
        job['packet'] = deepcopy(packet)
        p.require(p.encoded(expected).encode() == before and p.encoded(job['payload']).encode() == before,
                  'Wire bytes changed while restoring representation')
        evidence.append({'id':job['prospective_request_id'], 'payload_sha256':job['payload_sha256'],
            'wire_bytes_sha256':hashlib.sha256(before).hexdigest(),
            'input_bytes_sha256':hashlib.sha256(job['payload']['input'].encode()).hexdigest(),
            'packet_data_sha256':p.sha(packet), 'candidate_source_identities':deepcopy(job['candidate_source_identities']),
            'original_order_sha256':hashlib.sha256(json.dumps(packet,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()})
    p.require(len(evidence) == 12 and restored == plan and p.sha(restored) == p.sha(plan),
              'Representation correction altered semantic/scoring plan data')
    return restored, evidence


def load_registration(binding, identity):
    """Actual future production loader; tests do not replace this function."""
    p.require(binding == trusted_binding(identity), 'Trusted enrollment metadata changed')
    ready_path, plan_path = canonical_path(binding['ready_path']), canonical_path(binding['plan_path'])
    # Resolve every pinned execution/credential path before any storage creation.
    for value in (binding['storage']['directory'],binding['storage']['lock_path'],binding['credential_file']['path']):
        canonical_path(value)
    ready_identity, plan_identity = prior.file_identity(ready_path), prior.file_identity(plan_path)
    p.require(p.digest(ready_path) == binding['ready_sha256'] and p.digest(plan_path) == binding['plan_sha256'],
              'Persisted ready or plan bytes changed')
    ready = p.read(ready_path); record = ready['record']; plan = p.read(plan_path)
    p.require(set(ready) == {'record','plan_file_sha256'} and ready['plan_file_sha256'] == binding['plan_sha256'] and
              plan == record['plan'] and p.digest(ready_path) == binding['ready_sha256'] and
              p.digest(plan_path) == binding['plan_sha256'] and prior.file_identity(ready_path) == ready_identity and
              prior.file_identity(plan_path) == plan_identity, 'Persisted plan/registration read-back mismatch')
    p.require(p.sha(record) == identity == binding['registration_sha256'] and record['version'] == VERSION and
              type(record['test_only']) is bool and record['test_only'] == binding['test_only'] and
              record['unit_id'] == binding['unit_id'] != UNIT_ID and record['storage'] == binding['storage'] and
              record['account'] == binding['account'] == {'endpoint':prior.ENDPOINT,'auth_style':'google_api_key',
                  'model':prior.refs.MODEL} and record['authorization'] == binding['authorization'],
              'Exact new unit/storage/account/authority binding required')
    p.require(Path(record['storage']['directory']) != p.ROOT/failed.DIRECTORY and
              ready_path != p.ROOT/failed.READY, 'Failed unit cannot be reused')
    return record


class ProductionResolver:
    def registration(self, identity): return load_registration(trusted_binding(identity),identity)
    def resolve(self, identity=None):
        binding = trusted_binding(identity); identity = binding['registration_sha256']
        return Runtime(self.registration(identity),identity,self)


class Runtime(prior.Runtime):
    def __init__(self, record, identity, resolver):
        p.require(type(resolver) is ProductionResolver and record == resolver.registration(identity), 'Persisted trusted registration required')
        self.enrollment = trusted_binding(identity)
        self.resolver = resolver; self.record = deepcopy(record); self.identity = identity; self.clock = now
        # The only representation change, once, before storage/credential work.
        self.plan, self.reconstitution = reconstitute(record['plan'])
        self.evidence = self.plan['price']; self.implementation = deepcopy(record['implementation']); self.uid = record['unit_id']
        self.started = self.clock(); self.last_checked = self.started; a = record['authorization']
        p.require(a['max_calls'] == 12 and a['reserve_usd'] == '2.000000' and a['cap_usd'] == '50.000000'
                  and a['unit_seconds'] == 3600 and a['no_successor'] is True, 'Unchanged finite limits')
        self.deadline = min(self.started+timedelta(seconds=3600),datetime.fromisoformat(a['valid_until']),
                            datetime.fromisoformat(self.evidence['valid_until']))
        self.store = prior.Store(record); self.reader = evidence_reader(); self.active = False
        self.outer = prior.OUTER; self.outer_total = prior.BASE+prior.OUTER
        self.path = self.store.directory/'judge-execution.sqlite'; self.inode = None
        self.anchor = None; self.binding = None; self.checks = []
        self.transport_manifest = {'rows':[{'kind':'judge_first','model':prior.refs.MODEL} for _ in range(12)],
                                   'judge_endpoint':prior.ENDPOINT,'fixture_only':record['test_only']}
        self.fresh()

    def admit(self, manifest=None, *, before_dispatch=True):
        p.require(trusted_binding(self.identity) == self.enrollment and
                  self.resolver.registration(self.identity) == self.record and p.sha(self.record) == self.identity and
                  self.plan == self.record['plan'], 'Frozen persisted registration/plan drift')
        p.require(self.implementation == sources(), 'Corrected implementation changed')
        sealed_inputs()  # Small additional seals only; inherited fresh() derives historical liabilities once.
        p.require(manifest is None or manifest == self.transport_manifest, 'Transport manifest changed')
        p.require(len(self.plan['requests']) == 12 and self.plan['import_receipt_sha256'] == prior.history.PRIOR_SHA,
                  'Exact importer/count required')
        prior.price_guard(self.evidence,self.clock,before_dispatch=before_dispatch)
        p.require(datetime.fromisoformat(self.record['authorization']['not_before']) <= self.clock(), 'Future authority')
        # Same exact comparisons as v1, now using the authenticated constructor-order packet.
        for job, source in zip(self.plan['requests'],self.plan['import_snapshot']['prospective_judges']):
            p.require(job['payload'] == source['context']['payload'] == prior.refs.payload(p.ROOT,job['packet']) and
                      job['packet'] == source['context']['packet'] and
                      job['payload_sha256'] == p.sha(job['payload']) == source['payload_sha256'] and
                      job['prospective_request_id'] == source['prospective_id'] and job['row'] == source['row'] and
                      job['candidate_source_identities'] == source['candidate_source_identities'] and
                      job['proposed_cost'] == prior.request_cost(job['payload'],self.evidence), 'Exact v2 judge binding changed')

    def credential(self, profile):
        self.fresh(); self.execution_guard()
        return secure_credential(profile,self)


class HTTPAttempt(prior.HTTPAttempt):
    def __init__(self, unit):
        p.require(type(unit) is prior.Unit and type(unit.rt) is Runtime, 'Exact corrected runtime required')
        prior.base.HTTPAttempt.__init__(self,prior.Registry(unit,prior.phases.Trace()))
        self.credential_supplier = self._credential
    def _credential(self, profile):
        prior.phases.enter(self.registry.trace,'pre_credential_guard'); self.runtime.fresh()
        p.require(profile == {k:self.runtime.record['account'][k] for k in ('endpoint','auth_style','model')}, 'Credential destination changed')
        prior.phases.enter(self.registry.trace,'credential_lookup')
        return secure_credential(profile,self.runtime)


def run_authorized(identity=None):
    """Public entry. Default production denial happens before ALL reads/writes."""
    rt = ProductionResolver().resolve(identity); identity = rt.identity; writer = prior.Writer(rt)
    with writer.locked():
        rt.fresh(); rt.store.prepare(); claimed = writer.claim_locked()
        try:
            unit = prior.Unit.create(rt); reason = 'all_twelve_completed'
            for pos,job in enumerate(rt.plan['requests']):
                try: row = HTTPAttempt(unit).exchange(identity,rt.uid,pos,0,{'payload':job['payload']})
                except (ValueError,KeyError,TypeError,OSError): reason = 'boundary_or_transport_stop'; break
                if row['state'] != 'accepted': reason = 'rejected_or_unresolved'; break
            unit.close(reason); result = unit.snapshot()
            with writer.transaction() as db:
                writer.audit(db)
                writer._transition(db,claimed,'fixture_completed' if reason == 'all_twelve_completed' else 'uncertain',
                    'callback_completed' if reason == 'all_twelve_completed' else 'callback_uncertain')
                writer.audit(db)
            return {'version':VERSION,'unit_id':rt.uid,'test_only':rt.record['test_only'],'terminal_reason':reason,'snapshot':result,
                'checks':rt.checks,'store_inodes':deepcopy(rt.store.inodes),'reconstitution':rt.reconstitution,
                'source_authenticated_reconstitutions':1,'no_resume':True,'automatic_successor':False,
                'actual_provider_calls':0 if rt.record['test_only'] else None,
                'mechanical_fixture_only':rt.record['test_only']}
        except BaseException:
            try:
                with writer.transaction() as db:
                    _,rows = writer.audit(db)
                    if rows[rt.uid]['state'] == 'claimed': writer._transition(db,rows[rt.uid],'uncertain','callback_uncertain')
            except BaseException: pass
            raise ValueError('Unit stopped; preserve claims and journal, no retry') from None
        finally: rt.active = False


def inspect():
    preserved = reconcile(); _,plan = sealed_inputs(); restored,evidence = reconstitute(plan)
    return {'version':VERSION,'preservation':preserved,'exact_wire_evidence':evidence,
            'restored_plan_data_sha256':p.sha(restored),'plan_data_unchanged':restored==plan,
            'production_enabled':TRUSTED_BINDING is not None,'no_paid_authority_exercised':True,'new_measurements':0,
            'registration_route':'ProductionResolver -> load_registration -> Runtime -> authenticated reconstitution',
            'real_enrollment_present':TRUSTED_BINDING is not None}
