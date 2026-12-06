"""One offline optimization: coherent evidence within EACH existing boundary.

No cross-boundary cache, activation, enrollment or production dispatcher. Reuses
the sealed liability snapshot/derivation and existing runtime/HTTP/accounting.
The small identity projection below is differential-tested against atomic.evidence.
"""
from copy import deepcopy
from datetime import timedelta

from . import finer_production_v2 as base

atomic=base.atomic
liability=atomic.liability
p=base.p
VERSION='finer-boundary-v1-offline'
SOURCES=('benchmark/partner_beta/finer_boundary_v1.py',)


def sources():return {name:p.digest(p.ROOT/name) for name in SOURCES}


def _identities(reader, hashes):
    """Same bound identity/exclusion projection as the sealed atomic.evidence.

No supplied summary, metadata-only fingerprint or cached raw data is trusted.
This reads and hashes each required source. It adds no authority or cost credit.
"""
    previous,mark=atomic._bound_json(reader,atomic.PRIOR,atomic.PRIOR_SHA)
    observed={atomic.PRIOR:mark}
    for rel,want in previous['artifact_sha256'].items():
        raw,mark=reader.read(rel)
        p.require(liability.digest(raw)==want,'Prior preflight/source changed: '+rel)
        observed[rel]=mark
    excluded,mark=atomic._bound_json(reader,atomic.EXCLUDED,atomic.EXCLUDED_SHA)
    observed[atomic.EXCLUDED]=mark
    manifest,mark=atomic._bound_json(reader,atomic.MANIFEST,hashes[atomic.MANIFEST])
    observed[atomic.MANIFEST]=mark
    blocked=set(manifest['prior_banned_ids'])
    logical=lambda job:p.sha({'measurement_contract':'frozen-partner-panel-v2','job_id':job})
    for row in manifest['rows']:blocked.update((row['id'],logical(row['id'])))
    for job in manifest['saved_candidates']:blocked.update((job,logical(job)))
    p.require(len(excluded['excluded_unknown'])==1,'Unknown history changed')
    for row in excluded['excluded_unknown']:
        p.require(row['reason']=='source_470_unresolved_never_resend','Unknown470 exclusion changed')
        blocked.update((row['job_id'],logical(row['job_id'])))
    payloads=set()
    for rel in (liability.BASE_TERMINAL,*(pair[1] for pair in liability.OVERLAYS)):
        record,mark=atomic._bound_json(reader,rel,hashes[rel]);observed[rel]=mark
        rows=record['budget']['requests'] if rel==liability.BASE_TERMINAL else record['requests']
        for row in rows:
            blocked.add(row['id']);payloads.add(row.get('payload_hash',row.get('payload_sha256')))
    for rel in atomic.PILOT_MANIFESTS:
        record,mark=atomic._bound_json(reader,rel,hashes[rel]);observed[rel]=mark
        for row in record['requests']:
            blocked.add(row['request_id']);payloads.add(row['payload_sha256'])
    p.require(None not in payloads,'Unbound historical payload')
    return {'source_marks_sha256':p.sha(observed),'blocked':sorted(blocked),'payloads':sorted(payloads)}


def coherent_boundary(reader, at, clock):
    """Fresh two-pass history AND identity read; nothing reusable is retained.

The snapshots preserve full file hashes/identities and before/after inventory
enumeration. Both identity projections also must agree. No side effect occurs
inside this function. The caller still performs its live deadline/own-store gate.
"""
    at=liability._clock(at)
    first=liability._snapshot(reader)
    ids1=_identities(reader,first[2])
    second=liability._snapshot(reader)
    ids2=_identities(reader,second[2])
    p.require(first==second and ids1==ids2,'Concurrent boundary evidence mutation')
    policy,data,hashes,marks=first
    inspected={'version':liability.VERSION,'liabilities':liability._derive(policy,data),
        'evidence_sha256':hashes,'state_sha256':p.sha({'hashes':hashes,'file_identity':marks}),
        'ledger_files_guarded':len(policy['ledger_inventory_sha256']),'not_a_spend_permit':True}
    expires=at+timedelta(seconds=liability.TTL_SECONDS)
    finished=liability._clock(clock())
    p.require(at<=finished<expires,'Boundary evidence expired or clock reversed')
    core={'inspection':inspected,'issued_at':at.isoformat(),'expires_at':expires.isoformat()}
    binding=dict(core,integrity_sha256=p.sha(core))
    return binding,{'inspection':deepcopy(inspected),**ids1}


class Runtime(base.Runtime):
    """Tested additive runtime; inherited trusted resolver remains disabled.

Constructor/source consistency is not production authority. A future trusted
registration would need to bind this version explicitly; none is supplied here.
"""
    def __init__(self,*args,**kwargs):
        self.optimization_sha256=sources()
        super().__init__(*args,**kwargs)

    def admit(self,manifest=None):
        super().admit(manifest)
        p.require(self.optimization_sha256==sources(),'Optimization source changed')

    def fresh(self,*,before_dispatch=True):
        self.admit();self.store.guard()
        at=self.clock()
        p.require(at>=self.last_checked and base.datetime.fromisoformat(self.evidence['observed_at'])<=at,
            'Future evidence/reversed clock')
        binding,anchor=coherent_boundary(self.reader,at,self.clock)
        p.require(anchor==self.anchor,'Current liabilities/history drift')
        self.binding=binding
        # Keep own accounting live, not in the historical projection. Additional
        # audit at each active boundary catches changes after a credential or
        # connection constructor too; no new claim/reservation is created here.
        if self.active:self.execution_guard()
        finished=self.time_guard(before_dispatch=before_dispatch)
        self.last_checked=finished
        self.checks.append({'at':at.isoformat(),'verified_at':finished.isoformat(),
            'before_dispatch':before_dispatch,'inspection_expires':binding['expires_at'],
            'unit_deadline':self.deadline.isoformat(),'optimization':VERSION})


class ProductionResolver:
    def resolve(self,*args,**kwargs):
        raise PermissionError('Offline optimization only; no production binding, I/O or activation')


def run_authorized(*args,**kwargs):return ProductionResolver().resolve(*args,**kwargs)
