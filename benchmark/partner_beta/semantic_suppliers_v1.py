"""New, exact semantic-unit handles over the EXISTING local credential file.

No enrollment/activation/sender. Preparation checks nonsecret saved provenance
and file metadata only. Secret values are read only after a durable, admitted,
exact pre-send claim in the maintained real runtime. The old triage supplier is
not modified or reused with wider scope. Cloud account identity is not inferred.
"""
from copy import deepcopy
import hashlib
from pathlib import Path

from . import shared_operator_v1 as op
from . import existing_google_supplier_v1 as old_google
from . import exact_file_metadata_v1 as exact

p=op.p
SELF='benchmark/partner_beta/semantic_suppliers_v1.py'
FREEZE='data/proposals/semantic_development_unit_v1_freeze.json'
UID='semantic-development-unit-v1-001'
MINIMAX_CLOSEOUT='data/audit/partner_beta_single_minimax_closeout_v1.json'
MINIMAX_CLOSEOUT_SHA='b9e77b7d7a2bfc49367501175ecd777d83ba212434ab754f419f7e0853fa4eae'
MINIMAX_BINDING='work/partner-beta-v1/reference-002-initial-operational-001/binding.json'
MINIMAX_BINDING_SHA='c134e4924c8e5c27102202cbfbd691a81f0c892e23fd544bd2a1291beb64a328'
MINIMAX_READER='scripts/partner_beta_single_minimax.py'
MINIMAX_READER_SHA='3d1e22af274b6a6cdd2ad553c325efbe58e4fd6ca8d10be218c270cabf1ba253'
READERS={
    'benchmark/partner_beta/existing_google_supplier_v1.py':'b88d9e38877f3a4096ec2c800275eee594809762cd06360b7de6616c47f8027f',
    'benchmark/local_settings.py':'16240cec5ff8d90ad134293cdc04ebba28ac8224955a24c7efe80ebe2885b3b2',
    'benchmark/partner_beta/exact_file_metadata_v1.py':'a9f0bb7f20a6eca461326529345298067f611c99a26ef5e5d3e37f11a616c556',
}
ROLE_MODELS={'candidate':('minimax','MiniMax-M3.1-Flash'),
             'review_google':('google','gemini-3.8-flash'),
             'review_minimax':('minimax','MiniMax-M3')}


def _pinned(path, digest):
    raw=op.owned._read_file(p.ROOT,path)
    p.require(hashlib.sha256(raw).hexdigest()==digest,'Existing nonsecret source changed: '+path)
    return op.owned.strict_json(raw,4*1024*1024)


def sources():
    """Nonsecret provenance/metadata, not balance, key validity or admission."""
    for name,digest in READERS.items():
        p.require(p.digest(p.ROOT/name)==digest,'Credential reader implementation changed')
    old=old_google.existing_source()
    closed=_pinned(MINIMAX_CLOSEOUT,MINIMAX_CLOSEOUT_SHA)
    binding=_pinned(MINIMAX_BINDING,MINIMAX_BINDING_SHA)
    p.require(closed['artifact_sha256'][MINIMAX_BINDING]==MINIMAX_BINDING_SHA and
              closed['status']=='one_approved_initial_candidate_request_completed_no_successor' and
              closed['physical_posts']==1 and closed['endpoint']=='https://api.minimax.io/v1/chat/completions' and
              closed['model']=='MiniMax-M3.1-Flash' and binding['execution_source_sha256']==MINIMAX_READER_SHA and
              p.digest(p.ROOT/MINIMAX_READER)==MINIMAX_READER_SHA,
              'Existing MiniMax local-reader/route lineage changed')
    freeze=p.read(p.ROOT/FREEZE)
    p.require(freeze['run_id']==UID and freeze['model_roles']=={
        role:{'provider':provider,'model':model} for role,(provider,model) in ROLE_MODELS.items()},'Frozen role scope differs')
    pins={**READERS,MINIMAX_READER:MINIMAX_READER_SHA,MINIMAX_CLOSEOUT:MINIMAX_CLOSEOUT_SHA,
          MINIMAX_BINDING:MINIMAX_BINDING_SHA,old_google.LEGACY:old_google.LEGACY_SHA,
          SELF:p.digest(p.ROOT/SELF),FREEZE:p.digest(p.ROOT/FREEZE)}
    result={}
    for role,(provider,model) in ROLE_MODELS.items():
        setting='GEMINI_API_KEY' if provider=='google' else 'MINIMAX_API_KEY'
        endpoint='https://generativelanguage.googleapis.com/v1beta/interactions' if provider=='google' else 'https://api.minimax.io/v1/chat/completions'
        result[role]={'version':'semantic-existing-local-supplier-v1','run_id':UID,'role':role,
            'provider':provider,'model':model,'setting_name':setting,
            'account_ref':'local-credential-source:.env.local#'+setting,
            'supplier_handle':'semantic-v1-existing-local-'+role,
            'api_shape':'google_interactions' if provider=='google' else 'chat_completions',
            'profile':{'endpoint':endpoint,'model':model,'auth_style':'google_api_key' if provider=='google' else 'bearer'},
            'metadata':deepcopy(old['metadata']),'source_sha256':dict(pins),
            'old_closed_unit_reactivated':False,'cloud_account_identity_known':False,
            'credential_value_read':False,'key_validity_or_funds_checked':False,
            'meaning':'Existing authorized local credential source, not a cloud account ID or backend model revision.'}
    return result


def _read_claimed(source, profile, guard):
    p.require(profile==source['profile'],'Credential recipient/profile mismatch')
    path=Path(source['metadata']['path']);expected=exact.dumps(exact.unpack(source['metadata']))
    guard();exact.verify(str(path),expected)
    from benchmark.local_settings import read_setting
    try:
        value=read_setting(path,source['setting_name'],environ={},secret=True)
    except Exception:
        raise ValueError('Existing scoped credential source unavailable or malformed') from None
    exact.verify(str(path),expected);guard()
    p.require(type(value) is str and value and value.isascii() and not any(c.isspace() for c in value),
              'Existing scoped credential source unavailable or malformed')
    return value


class SemanticSupplier:
    def __init__(self, project_id, role, source):
        p.require(role in ROLE_MODELS and source==sources()[role],'Exact nonsecret role source required')
        self.project_id,self.role,self.source=project_id,role,deepcopy(source)

    def __repr__(self):return '<SemanticSupplier exact frozen role; secret not cached>'

    def _guard(self):
        runtime=op._RUNNING.get(UID)
        p.require(type(runtime) is op.Runtime and runtime.mode=='production' and
                  runtime.entry.record.project_id==self.project_id and runtime.entry.uid==UID and
                  runtime.entry.record.root==p.ROOT and runtime.entry.record.domain=='real-project',
                  'No exact real semantic runtime')
        runtime.admit()
        p.require(sources()[self.role]==self.source,'Scoped credential source changed')
        reg=runtime.registry
        p.require(reg is not None and reg.pending_request is not None and op.owned.semantic.enabled(reg.plan),
                  'No exact semantic pre-send claim')
        snap=runtime.store.snapshot();claim=snap['tables']['requests'].get(reg.pending_request)
        p.require(claim is not None and claim['unit']==UID and claim['state']=='reserved' and
                  not snap['accounting']['financial_uncertainty'] and not snap['accounting']['pending_acknowledgements'] and
                  not snap['accounting']['cap_exceeded'],'No settled pre-send reservation')
        planned=reg.manifest['rows'][claim['slot']];a=claim['account'];source=self.source
        expected={k:source[k] for k in ('account_ref','provider','model','api_shape','supplier_handle')}
        expected['endpoint']=source['profile']['endpoint']
        p.require(planned['kind']==self.role and a==expected and
                  runtime.transport.supplier_handles[a['supplier_handle']] is self and
                  runtime.entry.record.handles[a['supplier_handle']] is self,
                  'Claim role/account/opaque handle mismatch')
        # Re-run the finite parent's uncertainty gate with this pending claim
        # exempted only for its own pre-send reserved phase; no old request is.
        op.owned.semantic.carry_guard(snap,reg.plan,sending=claim['id'])
        op.owned.semantic.no_resend(runtime.entry.record,snap,reg.plan,planned,claim['context'],sending=claim['id'])
        unit=snap['tables']['units'][UID]
        p.require(unit['state']=='running' and runtime.entry.record.clock()<op.policy.timestamp(unit['deadline']),
                  'Semantic unit closed/expired')

    def __call__(self, profile):return _read_claimed(self.source,profile,self._guard)
