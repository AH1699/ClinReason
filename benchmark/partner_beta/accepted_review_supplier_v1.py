"""New one-review opaque handle over the existing authorized local source."""
from copy import deepcopy

from . import accepted_review_runner_v1 as r
from . import semantic_suppliers_v1 as old

op,p,c=r.op,r.p,r.c
UID='accepted-source-minimax-review-v1-001'
SELF='benchmark/partner_beta/accepted_review_supplier_v1.py'


def source():
    value=deepcopy(old.sources()[r.ROLE])
    value.update(version='accepted-source-single-review-supplier-v1',run_id=UID,
                 supplier_handle='accepted-review-v1-existing-local-minimax')
    value['source_sha256'][SELF]=p.digest(p.ROOT/SELF)
    return value


class Supplier:
    def __init__(self,project_id,facts):
        p.require(facts==source(),'Exact new scoped supplier facts required')
        self.project_id,self.source=project_id,deepcopy(facts)
    def __repr__(self):return '<AcceptedReviewSupplier one fixed review; secret not cached>'
    def guard(self):
        runtime=op._RUNNING.get(UID)
        p.require(type(runtime) is op.Runtime and runtime.mode=='production' and runtime.entry.uid==UID and
                  runtime.entry.record.project_id==self.project_id and runtime.entry.record.root==p.ROOT and
                  runtime.entry.record.domain=='real-project','No exact real one-review runtime')
        runtime.admit();p.require(source()==self.source,'Scoped local source changed')
        reg=runtime.registry
        p.require(reg is not None and r.selected(reg.plan) and reg.pending_request is not None,'No one-review pre-send claim')
        snap=runtime.store.snapshot();claim=snap['tables']['requests'].get(reg.pending_request)
        p.require(claim is not None and claim['unit']==UID and claim['slot']==0 and claim['state']=='reserved' and
                  not snap['accounting']['financial_uncertainty'] and not snap['accounting']['pending_acknowledgements'] and
                  not snap['accounting']['cap_exceeded'],'No settled one-review reservation')
        expected={k:self.source[k] for k in ('account_ref','provider','model','api_shape','supplier_handle')}
        expected['endpoint']=self.source['profile']['endpoint']
        p.require(claim['account']==expected and reg.manifest['rows'][0]['kind']==r.ROLE and
                  runtime.transport.supplier_handles[expected['supplier_handle']] is self and
                  runtime.entry.record.handles[expected['supplier_handle']] is self,'Exact new supplier handle required')
        r.s.carry_guard(snap,reg.plan,sending=claim['id'])
        r.s.no_resend(runtime.entry.record,snap,reg.plan,reg.manifest['rows'][0],claim['context'],sending=claim['id'])
        unit=snap['tables']['units'][UID]
        p.require(unit['state']=='running' and runtime.entry.record.clock()<r.s.p.timestamp(unit['deadline']),'Closed or expired unit')
    def __call__(self,profile):return old._read_claimed(self.source,profile,self.guard)
