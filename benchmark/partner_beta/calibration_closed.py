"""Read-only verification of the one closed corrected calibration archive.

Assemble the complete recorded catalogue before archive verification; never
construct a live writer through an older, incomplete catalogue. The original
execution/replay sources and its failed cold-replay result remain preserved.
"""
from contextlib import ExitStack
from dataclasses import replace
from types import MappingProxyType
from unittest.mock import patch

from . import calibration_recovery as recovery

n=recovery.n
CLOSED_SHA='67c1faa25acb3520fac63019a70cb613737d03623e582a1d147f5767fa5629ce'
ANALYSIS_SHA='361747606d67d1ef1c072123d230040b75f6d6685780cd8b3dec6254262d7b2d'


def denied(*args,**kwargs):
    raise PermissionError('Closed calibration reader: no writer, credentials or network')


def replay():
    p=n.p;op=n.op;c=n.c;prior=n.previous
    p.require(not op._RUNNING and not op._MUTEX.locked(),'No archive replay while an operator is active')
    package,origin=op.BASE/recovery.UID,op.ORIGINS/recovery.UID
    p.require(p.digest(origin/'closed.json')==CLOSED_SHA and p.digest(package/'analysis.json')==ANALYSIS_SHA,
              'Exact known closed calibration evidence required')
    before=p.digest(p.ROOT/c.OWNED)
    with ExitStack() as stack:
        for name in ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting',
                     'benchmark.partner_beta.semantic_suppliers_v1._read_claimed'):
            stack.enter_context(patch(name,side_effect=denied))
        for obj,name in ((op,'run'),(op,'_execute'),(op.JoinedStore,'__init__'),(op.Runtime,'__init__')):
            stack.enter_context(patch.object(obj,name,side_effect=denied))
        stack.enter_context(recovery.binding())
        registration=p.read(package/'registration.json');plan=registration['plan'];n.ensure(plan)
        previous_plan=n.facts()['parent']['tables']['units'][prior.UID]['plan'];prior.ensure(previous_plan)
        stack.enter_context(prior.original.active())
        base=stack.enter_context(prior.original.installed_reader(
            prior.facts()['parent']['tables']['units'][n.h.UID]['plan'],guarded=False))
        plans=c._load(base.plans_json);handles=dict(base.handles)
        for uid,added in ((prior.UID,previous_plan),(n.UID,plan)):
            p.require(uid not in plans,'No replaced catalogue entry');plans[uid]=added
            for account in added['accounts'].values():handles[account['supplier_handle']]=denied
        record=replace(base,plans_json=p.encoded(plans),source_json=p.encoded(n.sources()),
                       handles=MappingProxyType(handles))
        # Equality is checked before the unchanged authenticated archive loader.
        p.require(record.plans_json==registration['plans_json'] and
                  record.source_json==registration['source_json'] and
                  record.metadata_json==registration['metadata_json'],
                  'Read catalogue differs from the original producer')
        stack.enter_context(patch.object(c,'_APPLICATION_INSTALLATIONS',MappingProxyType({record.project_id:record})))
        stack.enter_context(prior.hooks(record,previous_plan))
        stack.enter_context(n.hooks(record,plan))
        entry=op._Entry(n.UID,record,consumed=True)
        transport=op._TransportAuthority(record.project_id,n.UID,p.encoded(plan['accounts']),record.handles,record.source_json)
        stack.enter_context(patch.object(op,'_PRODUCTION_OPERATORS',MappingProxyType({(record.project_id,n.UID):entry})))
        stack.enter_context(patch.object(op,'_PRODUCTION_TRANSPORTS',MappingProxyType({(record.project_id,n.UID):transport})))
        value=n.report(n.UID)
        p.require(value==p.read(package/'analysis.json'),'Independent replay differs from the closed report')
    p.require(p.digest(p.ROOT/c.OWNED)==before,'Read-only verification changed the ledger')
    return value


if __name__=='__main__':
    import json
    value=replay()
    print(json.dumps({k:v for k,v in value.items() if k not in ('calibration','budget')},sort_keys=True))
