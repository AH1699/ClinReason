"""Versioned qv3 seams in the existing runner; NOT an installer or sender.

Legacy plans keep their original codecs, identities and source generations.
Activation here only selects maintained local code. An independently installed
plan, complete finite history, opaque scoped suppliers and atomic admission are
still required; this module cannot create any of them or modify a ledger.
"""
from contextlib import contextmanager
from copy import deepcopy
import base64
import hashlib
from types import FunctionType
from urllib.parse import urlsplit
from unittest.mock import patch

from . import shared_operator_v1 as op
from . import shared_archive_v1 as archive
from . import semantic_quote_provider_v3 as codec
from . import semantic_pair_view_v1 as pair

c,s,p=op.owned,op.owned.semantic,op.p
VERSION='maintained-prospective-quote-runner-v1'
SELF='benchmark/partner_beta/quote_runner_v1.py'
RECEIPT='data/audit/semantic_quote_provider_v3_verified.json'
RECEIPT_SHA='20b074ab4000c7147628922be4066d64d27c74876c0c79aed310c480078cb1ed'
MODES={'review_google':'schema','review_minimax':'prompt_only'}
HEADERS={'review_google':{'Content-Type':'application/json','Api-Revision':'2026-05-20'},
         'review_minimax':{'Content-Type':'application/json'}}
_sources,_context,_evaluate,_validate=op.sources,s.context,s.evaluate,s.validate
_capture,_exchanges,_report=op.Registry.capture_wire,archive.exchanges,archive.report


def bindings():
    p.require(p.digest(p.ROOT/RECEIPT)==RECEIPT_SHA,'Accepted quote codec receipt changed')
    proof=p.read(p.ROOT/RECEIPT)
    p.require(all(p.digest(p.ROOT/n)==h for n,h in proof['artifact_sha256'].items()),'Accepted quote codec artifacts changed')
    return {**_sources(),RECEIPT:RECEIPT_SHA,**proof['artifact_sha256'],
            SELF:p.digest(p.ROOT/SELF),'benchmark/partner_beta/semantic_pair_view_v1.py':
            'ad6c6c9077f78a96cb9beb96c4896b1ff7f55257299751267d7b43268c2ee0ef'}


def descriptor():
    return {'version':VERSION,'codec_version':codec.VERSION,'modes':deepcopy(MODES),
            'nonsecret_headers':deepcopy(HEADERS),'codec_receipt_sha256':RECEIPT_SHA,
            'identity_policy':'unchanged_semantic_v1_identity_no_version_or_wire_novelty',
            'historical_reinterpretation':False,'score_adoption':False}


def selected(plan):
    return 'quote_contract' in plan or 'quote_contract_version' in plan.get('manifest',{})


def ensure(plan):
    p.require(plan.get('quote_contract')==descriptor() and
              plan['manifest'].get('quote_contract_version')==VERSION and
              plan['sources_sha256']==bindings() and s.enabled(plan), 'Exact versioned quote plan required')


def prepare_plan(plan):
    """Pure proposal transform, NOT authority, history, installation or novelty."""
    p.require(not selected(plan),'Cannot overwrite/upgrade an existing quote plan')
    value=deepcopy(plan);value['quote_contract']=descriptor()
    value['manifest']['quote_contract_version']=VERSION;value['sources_sha256']=bindings()
    # Independent binding/authority evidence must be constructed by the actual
    # plan producer afterwards. Old plans/rows are never passed to this function.
    return value


def context(plan,row,accepted):
    if not selected(plan):return _context(plan,row,accepted)
    ensure(plan)
    if row['kind']=='candidate':return _context(plan,row,accepted)
    m=plan['manifest'];role=row['kind'];a=plan['accounts'][role]
    candidate=accepted[m['rows'][0]['id']]['value'];task=m['semantic_task']
    item=c._load(p.encoded(s.anchors.template(task['criterion_id'],task['language'],candidate['text'])))
    reviewer=plan['model_identities'][role]
    request=codec.compose(item,reviewer,a['provider'],a['model'],mode=MODES[role],
                          max_output_tokens=m['semantic_settings'][role]['generation']['max_output_tokens'])
    p.require(request['headers_without_auth']==HEADERS[role],'Fixed quote headers changed')
    return {'payload':request['body'],'provider':a['provider'],'model':a['model'],
            'endpoint_descriptor':a['endpoint'],'item':item,'reviewer_id':reviewer,
            'quote_request':request,'quote_contract_version':VERSION}


def evaluate(m,row,ctx,response):
    legacy=_evaluate(m,row,ctx,response)  # Original conservative usage attribution.
    if 'quote_contract_version' not in m:return legacy
    p.require(m['quote_contract_version']==VERSION,'Unknown quote protocol; no fallback')
    if row['kind']=='candidate':return legacy
    p.require(ctx.get('quote_contract_version')==VERSION,'Unbound quote context')
    decoded=codec.decode(ctx['quote_request'],ctx['item'],ctx['reviewer_id'],response['http_status'],response['raw'])
    if not decoded['machine_checkable']:return None,legacy[1],'quote_contract_rejected',False
    item=deepcopy(ctx['item']);item['review']=decoded['compiled_review']
    return {'review':item['review'],'component_result':s.anchors.evaluate(item),
            'quote_decode':decoded,'adopted':False},legacy[1],None,False


def validate(record,uid,plan,at):
    result=_validate(record,uid,plan,at)
    if selected(plan):
        ensure(plan)
        for role in MODES:
            a=plan['accounts'][role];target=urlsplit(a['endpoint'])
            p.require(a['model'] in codec.MODELS[a['provider']] and
                      target.path==urlsplit(codec.ENDPOINTS[a['provider']]).path,'Exact quote route/model required')
            if record.domain=='real-project':p.require(a['endpoint']==codec.ENDPOINTS[a['provider']],'Exact real quote route required')
    return result


def capture(reg,connection,method,path,body,headers):
    if not selected(reg.plan):return _capture(reg,connection,method,path,body,headers)
    ensure(reg.plan)
    runtime=reg.runtime
    p.require(runtime.mode=='production','Quote contract requires the maintained account-bound path')
    isolated=op.bound_authority(runtime.entry,runtime.transport)
    p.require(type(connection) is runtime.transport.connection_type and
              (isolated or type(connection) is op._ORIGINAL_HTTPS is op.observation.STANDARD_HTTPS),
              'Exact owned connection class required')
    claim=reg.store.snapshot()['tables']['requests'][reg.pending_request]
    row=reg.manifest['rows'][claim['slot']];ctx=claim['context']
    if row['kind']=='candidate':return _capture(reg,connection,method,path,body,headers)
    role=row['kind'];prof=s.profile(reg.manifest,row);rid=claim['id'];obs=reg.observations[rid]
    request=codec.compose(ctx['item'],ctx['reviewer_id'],ctx['provider'],ctx['model'],mode=MODES[role],
                          max_output_tokens=reg.manifest['semantic_settings'][role]['generation']['max_output_tokens'])
    p.require(codec.encoded(ctx['quote_request'])==codec.encoded(request) and ctx['payload']==request['body'] and
              request['headers_without_auth']==HEADERS[role],'Quote body/mode/header drift')
    p.require(runtime._credential is not None and runtime._credential[0]==rid,'No matching ephemeral scoped supplier')
    secret=runtime._credential[1];expected={'Content-Type':'application/json'}
    expected['x-goog-api-key' if prof['auth_style']=='google_api_key' else 'Authorization']=(
        secret if prof['auth_style']=='google_api_key' else 'Bearer '+secret)
    target=urlsplit(prof['endpoint'])
    p.require(claim['state']=='sent' and claim['account']==reg.plan['accounts'][role] and obs['wire'] is None and
              method=='POST' and path==target.path and type(headers) is dict and headers==expected and
              body==p.encoded(ctx['payload']).encode() and claim['payload_sha256']==p.sha(ctx['payload']),
              'Exact owned claim/account/header/transport bytes required')
    p.require(connection.observed_route==[{'host':target.hostname,'port':target.port or 443,
              'timeout':op.policy.request_limits(reg.manifest,row)['timeout_seconds']}],'Exact observed route required')
    actual={**headers,**request['headers_without_auth']}
    wire={'method':method,'path':path,'profile':prof,'body_base64':base64.b64encode(body).decode(),
          'body_sha256':hashlib.sha256(body).hexdigest(),'headers_contract':'existing_secure_supplier_value_not_persisted',
          'account':claim['account'],'settings_sha256':p.sha(reg.manifest['config']['adapter']),
          'plan_sha256':p.sha(reg.plan),'source_sha256':p.sha(bindings()),'quote_wire_version':VERSION,
          'nonsecret_headers':deepcopy(request['headers_without_auth']),'quote_mode':request['mode'],
          'quote_body_sha256':request['body_sha256']}
    obs['wire']=wire;reg.event('wire_entered',rid,wire);runtime._credential=None
    # Same instance and original class request. No alternate sender/factory.
    return runtime.transport.connection_type.request(connection,method,path,body=body,headers=actual)


def exchanges(folder,registration,coordinator):
    observed=_exchanges(folder,registration,coordinator);plan=registration['plan']
    if not selected(plan):return observed
    ensure(plan)
    for rid,obs in observed.items():
        claim=coordinator['tables']['requests'][rid];role=plan['manifest']['rows'][claim['slot']]['kind'];wire=obs['wire']
        if role not in MODES or wire is None:continue
        request=claim['context']['quote_request']
        p.require(wire['quote_wire_version']==VERSION and wire['nonsecret_headers']==request['headers_without_auth']==HEADERS[role] and
                  wire['quote_mode']==request['mode']==MODES[role] and wire['quote_body_sha256']==request['body_sha256'],
                  'Archived quote header/mode/body drift')
    return observed


def report(uid):
    result=_report(uid);folder,_=op.paths(uid);registration=p.read(folder/'registration.json');plan=registration['plan']
    if not selected(plan):return result
    ensure(plan);_,_,_,snap,_,_,_,_=archive._load(archive.reference(uid))
    rows={plan['manifest']['rows'][r['slot']]['kind']:r for r in snap['requests']}
    candidate=rows.get('candidate');comparison=None
    if candidate and candidate['state']=='accepted':
        task=plan['manifest']['semantic_task']
        item=c._load(p.encoded(s.anchors.template(task['criterion_id'],task['language'],candidate['value']['text'])))
        protocol={**pair.PROTOCOL,'version':'supplied-quote-observations-v3',
                  'review_instructions':'benchmark/partner_beta/semantic_quote_provider_v3.py',
                  'review_instructions_sha256':bindings()['benchmark/partner_beta/semantic_quote_provider_v3.py']}
        compare=FunctionType(pair.compare.__code__,{**pair.compare.__globals__,'PROTOCOL':protocol},'compare_quote_v3')
        slots={r:{'state':rows[r]['state'] if r in rows else 'not_dispatched',
                  'item':{**deepcopy(item),'review':rows[r]['value']['review']} if r in rows and rows[r]['state']=='accepted' else None,
                  'protocol':protocol if r in rows and rows[r]['state']=='accepted' else None} for r in MODES}
        comparison=compare(item,{r:{'reviewer_id':plan['model_identities'][r],'reviewer_kind':'model'} for r in MODES},slots)
    result.update(quote_contract=descriptor(),observation_comparison=comparison,
                  raw_records_preserved=True,protocol_migration=False)
    return result


@contextmanager
def active():
    """No catalogue/storage/supplier activation; preserve legacy dispatch paths."""
    p.require(not op._RUNNING and not op._MUTEX.locked() and
              (op.sources,s.context,s.evaluate,s.validate,op.Registry.capture_wire,archive.exchanges,archive.report)==
              (_sources,_context,_evaluate,_validate,_capture,_exchanges,_report),'No nested/foreign runner binding')
    with patch.object(op,'sources',bindings),patch.object(s,'context',context),patch.object(s,'evaluate',evaluate), \
         patch.object(s,'validate',validate),patch.object(op.Registry,'capture_wire',capture), \
         patch.object(archive,'exchanges',exchanges),patch.object(archive,'report',report):
        try:yield
        finally:p.require(not op._RUNNING and not op._MUTEX.locked(),'Runner must close before leaving quote binding')
