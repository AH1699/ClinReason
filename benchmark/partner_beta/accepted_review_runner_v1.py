"""Single saved-source review contract in the maintained atomic runner.

Not an installer, supplier, permission grant or alternate sender. Legacy
three-stage/four-slot contracts and their archived source generations are kept.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from decimal import Decimal
import hashlib
from types import FunctionType
from urllib.parse import urlsplit
from unittest.mock import patch

from . import quote_runner_v1 as q
from . import accepted_review_source_v1 as source

p,c,s,op,archive=q.p,q.c,q.s,q.op,q.archive
VERSION='accepted-source-single-review-v1'
SELF='benchmark/partner_beta/accepted_review_runner_v1.py'
ROLE='review_minimax'
_enabled,_identity=s.enabled,s.identity


def selected(plan):return plan.get('new_grant',{}).get('version')==VERSION
def enabled(plan):return selected(plan) or _enabled(plan)


def bindings():
    return {**q.bindings(),SELF:p.digest(p.ROOT/SELF),source.SELF:p.digest(p.ROOT/source.SELF),
            source.RECEIPT:source.RECEIPT_SHA,
            'benchmark/partner_beta/accepted_review_supplier_v1.py':p.digest(p.ROOT/'benchmark/partner_beta/accepted_review_supplier_v1.py'),
            'benchmark/partner_beta/accepted_review_live_v1.py':p.digest(p.ROOT/'benchmark/partner_beta/accepted_review_live_v1.py'),
            'data/audit/accepted_review_v1_public_prices.json':p.digest(p.ROOT/'data/audit/accepted_review_v1_public_prices.json'),
            'scripts/assess_saved_minimax_review_v1.py':p.digest(p.ROOT/'scripts/assess_saved_minimax_review_v1.py')}


def ensure(plan):
    facts=source.load();m=plan['manifest']
    p.require(selected(plan) and plan['sources_sha256']==bindings() and
              plan.get('accepted_source')==facts['descriptor'] and m.get('accepted_review_version')==VERSION and
              m.get('quote_contract_version')==q.VERSION and plan.get('quote_contract')==q.descriptor() and
              m['semantic_task']==facts['task'] and m['semantic_version']==s.VERSION,
              'Exact single-review source/protocol required')
    p.require(plan['model_identities']=={ROLE:facts['descriptor']['reviewer_id']} and
              m['rows']==[{**facts['row'],'dependencies':[]}] and
              m['semantic_settings']=={ROLE:facts['settings']},'Original intended review identity/settings changed')
    return facts


def identity(plan,row):
    if not selected(plan):return _identity(plan,row)
    facts=ensure(plan)
    p.require(row==plan['manifest']['rows'][0],'Only the original single review is allowed')
    return facts['descriptor']['original_semantic']


def context(plan,row,accepted):
    if not selected(plan):return q.context(plan,row,accepted) if q.selected(plan) else q._context(plan,row,accepted)
    facts=ensure(plan);p.require(row==plan['manifest']['rows'][0] and not accepted,'No candidate or local dependency')
    a=plan['accounts'][ROLE];request=facts['request']
    return {'payload':request['body'],'provider':a['provider'],'model':a['model'],
            'endpoint_descriptor':a['endpoint'],'item':facts['item'],'reviewer_id':facts['descriptor']['reviewer_id'],
            'quote_request':request,'quote_contract_version':q.VERSION}


def history_scope(plan):
    return {'protocol':VERSION,'source':plan['accepted_source'],'task_sha256':p.sha(plan['manifest']['semantic_task']),
            'model_identities':plan['model_identities'],'parent_sha256':p.sha(plan['new_grant']['parent']),
            'meaning':'exact_original_unattempted_review_not_global_novelty'}


def history_proof(record,plan):
    """Finite original-intent closure, not a renamed task or global clearance."""
    facts=ensure(plan);old=c._history(record);parent=plan['new_grant']['parent']
    result={'version':VERSION,'scope':history_scope(plan),'global_complete':False,'scope_complete':True,
            'sources_sha256':{source.RECEIPT:source.RECEIPT_SHA,
                source.assessment.CLOSEOUT:source.assessment.CLOSEOUT_SHA,
                source.assessment.REGISTER:source.assessment.REGISTER_SHA}}
    for key,field in (('logical','logical'),('semantic','semantic'),('payload','payload_sha256')):
        result['blocked_'+key]=sorted(set(old['blocked_'+key])|set(facts['blocked'][key])|
                                      {r[field] for r in parent['tables']['requests'].values()})
    for key in ('logical','semantic'):
        p.require(facts['descriptor']['original_'+key] not in result['blocked_'+key],'Original intended review is consumed/blocked')
    p.require(facts['descriptor']['qv3_body_sha256'] not in result['blocked_payload'] and
              facts['descriptor']['original_unsent_payload_sha256'] not in result['blocked_payload'],'Review payload already consumed/blocked')
    return result


def validate(record,uid,plan,at):
    if not selected(plan):return q.validate(record,uid,plan,at) if q.selected(plan) else q._validate(record,uid,plan,at)
    facts=ensure(plan);m=plan['manifest'];g=plan['new_grant'];accounts=plan['accounts']
    p.require(plan==c._load(record.plans_json).get(uid) and plan['version']==c.VERSION and plan['run_id']==uid and
              plan['project_id']==record.project_id and plan['data_scope']==list(c.DATA_SCOPE) and
              plan['history_sha256']==p.sha(c._history(record)) and plan['sources_sha256']==c._load(record.source_json),
              'Exact installed single-review grant required')
    p.require(set(g)=={'version','parent','authority_source','history_source','role_source'} and
              plan['coverage']==s.COVERAGE and plan['retries']==0 and plan['fallback'] is False and plan['resume'] is False,
              'No retry/fallback/resume or score adoption')
    def evidence(ref):
        p.require(set(ref)=={'path','sha256'} and ref['path'].startswith('data/audit/'),'Independent evidence path required')
        raw=c._read_file(record.root,ref['path'])
        p.require(hashlib.sha256(raw).hexdigest()==ref['sha256'],'Single-review evidence changed')
        return c.strict_json(raw,32*1024*1024)
    p.require(evidence(g['authority_source'])=={'version':VERSION,'binding_sha256':s.binding(plan),'domain':record.domain,
              'scope':'one_saved_source_review_no_resume_no_backfill_no_score_adoption'},'Independent single-review authority differs')
    p.require(evidence(g['history_source'])==history_proof(record,plan),'Exact retained finite-history scope differs')
    p.require(set(accounts)==set(m['semantic_settings'])=={ROLE} and m['semantic_accounts']==accounts and
              m['fixture_only'] is False and m['measurement_sha256']==p.sha(history_scope(plan)),
              'Single review only; no candidate or Google role')
    account=accounts[ROLE];target=urlsplit(account['endpoint'])
    p.require(set(account)=={'account_ref','provider','endpoint','model','api_shape','supplier_handle'} and
              account['provider']=='minimax' and account['model']=='MiniMax-M3' and account['api_shape']=='chat_completions' and
              account['account_ref'] and callable(record.handles.get(account['supplier_handle'])) and
              target.scheme=='https' and target.port in (None,443) and target.hostname and
              target.path=='/v1/chat/completions' and not any((target.username,target.password,target.query,target.fragment)),
              'Exact MiniMax account/route/opaque supplier required')
    if record.domain=='real-project':
        p.require(account['endpoint']==q.codec.ENDPOINTS['minimax'] and not account['account_ref'].startswith('synthetic-'),
                  'Exact real MiniMax route required')
    else:
        p.require(record.domain=='isolated-synthetic-no-real-novelty' and target.hostname.endswith('.invalid') and
                  account['account_ref'].startswith('synthetic-'),'Isolated synthetic account required')
    aliases=c._load(record.metadata_json)['model_aliases']
    p.require(plan['model_identities'][ROLE]==aliases.get('minimax::MiniMax-M3','minimax::MiniMax-M3'),'Old identity alias changed')
    roles=evidence(g['role_source'])
    p.require(set(roles)=={'version','domain','accounts','model_identities','identity_meaning','sources_sha256','binding_evidence'} and
              roles['version']==VERSION and roles['domain']==record.domain and roles['accounts']==accounts and
              roles['model_identities']==plan['model_identities'] and
              roles['identity_meaning']=='provider_qualified_requested_models_not_backend_revision' and
              roles['sources_sha256'] and set(roles['binding_evidence'])=={ROLE},'Exact independent one-role evidence required')
    for name,want in roles['sources_sha256'].items():evidence({'path':name,'sha256':want})
    binding=roles['binding_evidence'][ROLE]
    p.require(set(binding)=={'model_route','account_supplier'} and all(n in roles['sources_sha256'] for n in binding.values()),
              'Source-bound role and supplier required')
    c.experiments.validate_billed_scenario(record,account,m['semantic_settings'][ROLE])
    prices=m['prices'];cfg=m['operator_config']
    p.require(set(cfg)=={'unit_max_calls','intent_max_calls','unit_cap_usd','intent_cap_usd','unit_seconds'} and
              cfg['unit_max_calls']==cfg['intent_max_calls']==1 and cfg['unit_cap_usd']==cfg['intent_cap_usd'] and
              0<s.p.ticks(cfg['unit_cap_usd'])<=2000000 and type(cfg['unit_seconds']) is int and 0<cfg['unit_seconds']<=3600,
              'One-call/two-dollar/one-hour maximum required')
    p.require(m['config']['adapter']=={'timeout_seconds':240,'max_response_bytes':2097152} and
              plan['binding']=={'manifest_sha256':p.sha(m),'valid_until':m['deadline']} and
              s.p.timestamp(m['created_at'])<=at<s.p.timestamp(m['deadline'])<=s.p.timestamp(prices['expires_at']) and
              s.p.timestamp(prices['observed_at'])<=at and prices['fees_uncertainty_addressed'] is True,
              'Finite time/price/settings binding expired or changed')
    p.require(set(prices['roles'])=={ROLE} and len(prices['roles'][ROLE])==2 and
              all(Decimal(v).is_finite() and Decimal(v)>0 for v in prices['roles'][ROLE]),'Finite positive price required')
    for name,minimum in (('reserve_multiplier',1),('reserve_fee_usd',0),('usage_fee_usd',0)):
        value=Decimal(prices[name]);p.require(value.is_finite() and value>=minimum,'Invalid conservative fee allowance')
    p.require(Decimal(prices['usage_fee_usd'])<=Decimal(prices['reserve_fee_usd']),'Usage fee exceeds allowance')
    p.require(evidence(plan['published_price_evidence'])=={'domain':record.domain,'account_sha256':p.sha(accounts),
              'prices':prices,'settings_sha256':p.sha(m['semantic_settings'])},'Published price/account/bounds evidence differs')
    ctx=context(plan,m['rows'][0],{})
    p.require(s.p.ticks(s.quote(m,m['rows'][0],ctx)['maximum_usd'])<=s.p.ticks(cfg['unit_cap_usd']),'Quote exceeds reserved envelope')
    return plan


def _wire_ensure(plan):
    return ensure(plan) if selected(plan) else q.ensure(plan)


# Same maintained capture code and HTTPS instance; only the fixed plan/source
# validator is version-dispatched. No sender factory or arbitrary callbacks.
capture=FunctionType(q.capture.__code__,{**q.capture.__globals__,'ensure':_wire_ensure,
                    'bindings':bindings},'single_review_capture')
exchanges=FunctionType(q.exchanges.__code__,{**q.exchanges.__globals__,'ensure':_wire_ensure},'single_review_exchanges')


def report(uid):
    result=q._report(uid);folder,_=op.paths(uid);plan=p.read(folder/'registration.json')['plan']
    if not selected(plan):return q.report(uid) if q.selected(plan) else result
    ensure(plan)
    observations=[r for r in result['review_coverage']['observations'] if r['role']==ROLE]
    p.require(len(observations)==1,'Single-review reporting scope differs')
    result.update(experiment_version=VERSION,accepted_source=plan['accepted_source'],quote_contract=q.descriptor(),
        scope='One targeted provider-contract development review of an exposed accepted answer; no backfill, comparison or score adoption',
        review_coverage={'planned':1,'observations':observations,'determinate':sum(r['level'] is not None for r in observations),
            'unresolved_or_missing':sum(r['level'] is None for r in observations),'missing_is_zero':False,
            'independent_clinical_validation':False},old_unit_backfilled=False,protocols_pooled=False)
    return result


@contextmanager
def active():
    p.require(not op._RUNNING and not op._MUTEX.locked() and s.enabled is _enabled and s.identity is _identity and
              op.sources is q._sources and s.context is q._context and s.validate is q._validate and s.evaluate is q._evaluate and
              op.Registry.capture_wire is q._capture and archive.exchanges is q._exchanges and archive.report is q._report,
              'No nested/foreign runner binding')
    with ExitStack() as stack:
        for obj,name,value in ((s,'enabled',enabled),(s,'identity',identity),(s,'validate',validate),(s,'context',context),
                (s,'evaluate',q.evaluate),(op,'sources',bindings),(op.Registry,'capture_wire',capture),
                (archive,'exchanges',exchanges),(archive,'report',report)):
            stack.enter_context(patch.object(obj,name,value))
        try:yield
        finally:p.require(not op._RUNNING and not op._MUTEX.locked(),'Runner must close before leaving binding')
