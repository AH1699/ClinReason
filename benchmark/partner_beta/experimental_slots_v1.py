"""Finite, installed experimental slots for the maintained shared operator.

This is a pure contract/codec, not a runner or installation API. A grant must be
in the application's immutable installation and independently pinned evidence.
Only duplicates WITHIN that exact finite grant may share payloads. Historical
payload/semantic/logical exclusions are never exempted. No real grant is shipped.
"""
from copy import deepcopy
from decimal import Decimal
import hashlib
from urllib.parse import urlsplit

from . import gated_policy_v1 as p
from benchmark import scoring_s36 as s36
from benchmark import component_evidence_rationale_v1 as variant
from benchmark.multiturn import variant_id

VERSION = 'account-bound-finite-experiment-v1'
SOURCE_DATA_POLICY = 'accepted-source-data-v1'
CASE_IDENTITY_VERSION = 'multiturn-language-variant-v1'
SELF = 'benchmark/partner_beta/experimental_slots_v1.py'
PRIOR = 'data/audit/account_bound_experiment_v1_prior/'
PLAN = 'data/audit/account_bound_experiment_v1_plan.json'


def enabled(plan):
    return plan.get('experiment', {}).get('version') == VERSION


def source_data_reuse(plan):
    # This discriminator is NOT authority by itself. validate() binds it to the
    # independent authorization, installed grant and accepted immutable source.
    return enabled(plan) and plan['experiment'].get('source_reuse_policy') == SOURCE_DATA_POLICY


def source_matches(path, digest):
    if p.shared.runner.digest(p.ROOT / path) == digest:
        return True
    mapping = p.shared.runner.read(p.ROOT / PLAN)['prior_source_sha256']
    if mapping.get(path) == digest and p.shared.runner.digest(p.ROOT / (PRIOR + path)) == digest:
        return True
    # Explicit second preserved implementation generation; no arbitrary paths
    # or supplied digest can register an installation or authorize execution.
    correction=p.shared.runner.read(p.ROOT/'data/audit/financial_uncertainty_stop_v1_plan.json')
    if correction['prior_source_sha256'].get(path)==digest and p.shared.runner.digest(
        p.ROOT/(correction['prior_archive_root']+'/'+path))==digest:
        return True
    reuse=p.shared.runner.read(p.ROOT/'data/audit/source_data_reuse_v1_plan.json')
    if reuse['prior_source_sha256'].get(path)==digest and p.shared.runner.digest(
        p.ROOT/(reuse['prior_archive_root']+'/'+path))==digest:
        return True
    scenario=p.shared.runner.read(p.ROOT/'data/audit/billed_output_scenario_v1_plan.json')
    if scenario['prior_source_sha256'].get(path)==digest and p.shared.runner.digest(
        p.ROOT/(scenario['prior_archive_root']+'/'+path))==digest:
        return True
    identity_plan=p.shared.runner.read(p.ROOT/'data/audit/source_case_identity_v1_plan.json')
    if identity_plan['prior_source_sha256'].get(path)==digest and p.shared.runner.digest(
        p.ROOT/(identity_plan['prior_archive_root']+'/'+path))==digest:
        return True
    finite=p.shared.runner.read(p.ROOT/'data/audit/finite_probe_history_v1_plan.json')
    if finite['prior_source_sha256'].get(path)==digest and p.shared.runner.digest(
        p.ROOT/(finite['prior_archive_root']+'/'+path))==digest:
        return True
    https=p.shared.runner.read(p.ROOT/'data/audit/https_observation_integration_v1_plan.json')
    if https['prior_source_sha256'].get(path)==digest and p.shared.runner.digest(
        p.ROOT/(https['prior_archive_root']+'/'+path))==digest:
        return True
    semantic=p.shared.runner.read(p.ROOT/'data/audit/semantic_unit_integration_v1_plan.json')
    if semantic['prior_source_sha256'].get(path)==digest and p.shared.runner.digest(
        p.ROOT/(semantic['prior_archive_root']+'/'+path))==digest:
        return True
    epoch=p.shared.runner.read(p.ROOT/'data/audit/allowance_enforcement_v1_plan.json')
    return epoch['prior_source_sha256'].get(path)==digest and p.shared.runner.digest(
        p.ROOT/(epoch['prior_archive_root']+'/'+path))==digest


def google_billed_basis():
    """Saved documentation identity, not fresh pricing or execution authority."""
    return {
        'version':'google-medium-billed-output-scenario-v1',
        'interpretation':'conservative_planning_scenario_not_provider_or_invoice_cap',
        'usage':'total_output_tokens_plus_total_thought_tokens',
        'source_files_sha256':{
            'data/audit/saved_judge_live_v2_price.json':
                'cc6dbbc7944ba19d709c27530cb283f9ad787a4b52d063d45d5bf8f97b0c8c3b',
            'data/audit/partner_beta_recovery_live_prices_v1.json':
                '0de2166fb18bc36fa426ee7b931e017f34a6e9bffe4127ca15e1251e85e1d5b7',
        },
    }


def validate_billed_scenario(record, account, settings):
    """Separate the documented Google planning scenario from the wire limit.

    Opt-in is bound by the existing settings, independent authority and installed
    grant checks. MiniMax and old equal-limit plans retain their prior contract.
    No freshness, invoice, provider ceiling or production readiness is inferred.
    """
    from . import owned_coordinator_v1 as owned
    base={'generation','input_token_ceiling','billed_output_ceiling','bound_evidence_sha256'}
    requested=settings['generation']['max_output_tokens']
    billed=settings['billed_output_ceiling']
    p.require(set(settings) in (base,base|{'billed_output_basis'}) and
              type(settings['input_token_ceiling']) is int and settings['input_token_ceiling']>0 and
              type(requested) is int and requested>0 and type(billed) is int and billed>=requested and
              type(settings['bound_evidence_sha256']) is str and len(settings['bound_evidence_sha256'])==64,
              'Bounded exact generation/settings evidence required')
    if requested==billed and 'billed_output_basis' not in settings:
        return
    basis=google_billed_basis()
    p.require(account['provider']=='google' and account['api_shape']=='google_interactions' and
              account['model']=='gemini-3.8-flash' and
              settings['generation']=={'max_output_tokens':32768,'thinking_level':'medium'} and
              billed==65536 and settings.get('billed_output_basis')==basis and
              settings['bound_evidence_sha256']==p.sha(basis),
              'Independent supported Google billed scenario evidence required')
    p.require(record.domain=='isolated-synthetic-no-real-novelty' or
              account['endpoint']=='https://generativelanguage.googleapis.com/v1beta/interactions',
              'Documented Google route required for billed scenario')
    for path,want in basis['source_files_sha256'].items():
        p.require(hashlib.sha256(owned._read_file(record.root,path)).hexdigest()==want,
                  'Saved billed scenario documentation changed')


def context(plan, row):
    slot = plan['experiment']['slots'][row['experiment_slot']]
    return deepcopy(slot['context'])


def identity(plan, row):
    e = plan['experiment']; slot = e['slots'][row['experiment_slot']]
    return p.sha({'contract': VERSION, 'grant': e['grant_sha256'], 'slot': slot['slot_id'],
                  'source': e['source'], 'account': plan['accounts'][row['kind']],
                  'protocol': slot['protocol'], 'wire': slot['wire_sha256'],
                  'settings': e['settings'], 'model_identity': plan['model_identities']})


def language_case_identity(family_id, language):
    """Explicit existing source-schema mapping; never infer by stripping text."""
    p.require(type(family_id) is str and bool(family_id.strip()) and
              language in ('en','zh-Hans'), 'Typed family and supported source language required')
    return {'version':CASE_IDENTITY_VERSION,'family_id':family_id,'language':language,
            'case_id':variant_id({'family_id':family_id},language)}


def original_identity(source, aliases, *, domain=None):
    original=source['original_identity']; packet=source['packet']
    candidate=aliases[original['candidate_provider']+'::'+original['candidate_model']]
    judge=aliases[original['judge_provider']+'::'+original['judge_model']]
    if 'case_identity' in source:
        mapping=language_case_identity(original['family_id'],original['language'])
        p.require(source['case_identity']==mapping and mapping['case_id']==packet['case_id'],
                  'Explicit source family/language/case mapping differs')
    else:
        # Older unsuffixed mechanical fixtures have an explicit isolated domain.
        # This is never a fallback for a real source or an account-bound grant.
        p.require(domain=='isolated-synthetic-no-real-novelty' and original['family_id']==packet['case_id'],
                  'Explicit language-variant source mapping required outside legacy isolated fixtures')
    p.require((original['language'],original['stage'])==(packet['language'],packet['scoring_stage']),
              'Original semantic source scope differs')
    expected='judge_first__'+original['family_id']+'__'+original['language']+'__'+original['candidate_model']+'__'+original['stage']+'__'+original['judge_model']
    p.require(original['job_id']==expected and original['payload']['model']==original['judge_model'],
              'Original logical/payload identity not bound to source')
    semantic=p.sha({'contract':'frozen-partner-panel-v2','family':original['family_id'],'language':original['language'],
                   'stage':original['stage'],'kind':'judge_first','models':{'candidate':candidate,'judge_first':judge}})
    return {'semantic':semantic,'logical':p.logical_id(expected),'payload':p.sha(original['payload'])}


def payload_key(plan, row, payload_hash):
    # Does not alter the original payload hash, old history, or cross-grant checks.
    return (plan['experiment']['grant_sha256'], row['experiment_slot'], payload_hash) if enabled(plan) else payload_hash


def validate(record, uid, plan, at):
    from . import owned_coordinator_v1 as owned
    e = plan['experiment']; m = plan['manifest']; cfg = m['operator_config']
    meta = owned._load(record.metadata_json)
    p.require(plan == owned._load(record.plans_json).get(uid) and plan['version'] == owned.VERSION and
              plan['run_id'] == uid and plan['project_id'] == record.project_id and
              tuple(plan['data_scope']) == owned.DATA_SCOPE and plan['history_sha256'] == p.sha(owned._history(record)),
              'Exact installed experiment/project/history binding required')
    grant = {k: v for k, v in e.items() if k != 'grant_sha256'}
    p.require(e['version'] == VERSION and e['grant_sha256'] == p.sha(grant) and
              meta.get('experimental_grants', {}).get(e['grant_sha256']) == grant,
              'No exact application-owned finite experimental grant')
    evidence = owned.strict_json(owned._read_file(record.root, e['authority_source']['path']), 8*1024*1024)
    p.require(p.sha(evidence) == e['authority_source']['sha256'] and evidence == e['authorization'],
              'Independent finite authorization evidence changed')
    reuse_fields=()
    if 'source_reuse_policy' in e:
        p.require(e['source_reuse_policy']==SOURCE_DATA_POLICY, 'Unknown source reuse policy')
        reuse_fields=('source_reuse_policy',)
    p.require(e['authorization'] == {k: deepcopy(e[k]) for k in (
        'study_id', 'source', 'settings', 'arms', 'slot_schedule', 'account_sha256',
        'model_identities', 'maximum_usd', 'expires_at', 'data_scope')+reuse_fields}, 'Authorization must bind substantive study scope')
    p.require(e['account_sha256'] == p.sha(plan['accounts']) and e['model_identities'] == plan['model_identities'] and
              e['data_scope'] == plan['data_scope'] and plan['sources_sha256'] == owned._load(record.source_json) and
              plan['retries'] == 0 and plan['fallback'] is False and plan['resume'] is False,
              'Account/source/no-resend scope changed')
    p.require(set(plan['accounts']) == {'judge_first'} and len(e['slots']) == len(m['rows']) == len(e['slot_schedule']) == 4 and
              e['slot_schedule'] == ['A1', 'B1', 'B2', 'A2'], 'Only exact four-slot A/B development probe supported')
    a = plan['accounts']['judge_first']; target = urlsplit(a['endpoint'])
    p.require(set(a) == {'account_ref','provider','endpoint','model','api_shape','supplier_handle'} and
              a['provider'] in ('google','minimax') and a['account_ref'] and
              a['supplier_handle'] in record.handles and callable(record.handles[a['supplier_handle']]) and
              target.scheme == 'https' and target.hostname and target.port in (None,443) and
              not any((target.username,target.password,target.query,target.fragment)), 'Unresolved account/supplier/route')
    p.require(a['api_shape'] == ('google_interactions' if a['provider']=='google' else 'chat_completions') and
              meta['model_aliases'].get(a['provider']+'::'+a['model']) == plan['model_identities']['judge_first'],
              'Exact resolved provider/model/codec identity required')
    if record.domain == 'isolated-synthetic-no-real-novelty':
        p.require(a['account_ref'].startswith('synthetic-') and target.hostname.endswith('.invalid'), 'Isolated route must be inert')
    else:
        p.require(not a['account_ref'].startswith('synthetic-') and not target.hostname.endswith('.invalid'), 'Actual account unresolved')
    source = owned.strict_json(owned._read_file(record.root, e['source']['path']), 8*1024*1024)
    packet = source['packet']; s36.check_packet(packet)
    original=original_identity(source,meta['model_aliases'],domain=record.domain)
    p.require(p.sha(source) == e['source']['sha256'] and source['status']=='accepted' and source['split']=='development' and
              source['historical_semantic']==e['source']['historical_semantic']==original['semantic'] and
              e['source']['original_logical']==original['logical'] and e['source']['original_payload']==original['payload'] and
              e['source']['packet_sha256']==p.sha(packet) and
              e['source']['answer_sha256']==hashlib.sha256(packet['transcript'][-1]['content'].encode()).hexdigest(),
              'Accepted development answer/packet provenance changed')
    settings = e['settings']
    p.require(m['experimental_settings']==settings, 'Manifest/grant settings differ')
    allowed_settings=({'max_output_tokens','thinking_level'} if a['provider']=='google' else {'max_output_tokens'})
    p.require(set(settings['generation'])<=allowed_settings and 'max_output_tokens' in settings['generation'],
              'Unsupported generation settings must not be silently omitted')
    validate_billed_scenario(record,a,settings)
    p.require(plan['binding']=={'manifest_sha256':p.sha(m),'valid_until':e['expires_at']} and
              m['experimental_profile']=={'endpoint':a['endpoint'],'auth_style':'google_api_key' if a['provider']=='google' else 'bearer','model':a['model']} and
              cfg['unit_max_calls']==cfg['intent_max_calls']==4 and
              cfg['unit_cap_usd']==cfg['intent_cap_usd']==e['maximum_usd'] and
              0<p.ticks(e['maximum_usd'])<=50000000 and 240<cfg['unit_seconds']<=3600 and
              m['judge_model']==a['model'] and m['judge_endpoint']==a['endpoint'] and
              plan['coverage']=={'kind':'stage-experiment-no-headline','historical_scores_changed':False}, 'Finite limits/report scope changed')
    price=m['prices']; pe=plan['published_price_evidence']
    p.require(pe['account_sha256']==p.sha(a) and pe['profile_sha256']==p.sha(price) and pe['scope']==record.domain and
              pe['bounds_sha256']==settings['bound_evidence_sha256'] and pe['source_url'].startswith('https://') and
              len(pe['evidence_sha256'])==64 and price['fees_uncertainty_addressed'] is True and
              Decimal(price['reserve_multiplier'])>=Decimal('1.30') and Decimal(price['reserve_fee_usd'])>=Decimal('.10') and
              Decimal(price['usage_fee_usd'])>=Decimal('.01') and
              all(Decimal(x).is_finite() and Decimal(x)>0 for x in price['judge_first']), 'Exact conservative price/bounds evidence required')
    p.require(p.timestamp(m['created_at'])<=at<min(p.timestamp(m['deadline']),p.timestamp(price['expires_at']),p.timestamp(e['expires_at'])) and
              p.timestamp(price['observed_at'])<=at, 'Experiment evidence/deadline expired')
    arms={'A':s36.instruction(p.ROOT,packet),'B':variant.instruction(p.ROOT,packet,protocol=variant.VERSION)}
    p.require(e['arms']=={arm:hashlib.sha256(text.encode()).hexdigest() for arm,text in arms.items()}, 'Original/variant prompt changed')
    for index,(slot,row) in enumerate(zip(e['slots'],m['rows'])):
        arm=slot['slot_id'][0]; instruction=arms[arm]
        payload = {'model':a['model'],'system_instruction':instruction,'input':p.encoded(packet),
                   'store':False,'generation_config':settings['generation']} if a['provider']=='google' else {
                   'model':a['model'],'messages':[{'role':'system','content':instruction},{'role':'user','content':p.encoded(packet)}],
                   'max_tokens':settings['generation']['max_output_tokens']}
        ctx={'packet':packet,'payload':payload,'model':a['model'],'provider':a['provider'],'endpoint_descriptor':a['endpoint']}
        p.require(slot['slot_id']==e['slot_schedule'][index] and slot['context']==ctx and
                  slot['protocol']==(s36.VERSION if arm=='A' else variant.VERSION) and
                  slot['wire_sha256']==hashlib.sha256(p.encoded(payload).encode()).hexdigest() and
                  slot['settings_sha256']==p.sha(settings) and row=={
                    'id':'experiment__'+e['grant_sha256']+'__'+slot['slot_id'],'kind':'judge_first','stage':packet['scoring_stage'],
                    'model':a['model'],'cell_id':packet['case_id'],'experiment_slot':index,'dependencies':[]},
                  'Exact approved slot/prompt/wire/settings binding changed')
        p.require(4*len(p.encoded(payload).encode())+8192<=settings['input_token_ceiling'], 'Input planning bound exceeded')
    p.require(sum(p.ticks(quote(m,r,context(plan,r))['maximum_usd']) for r in m['rows'])<=p.ticks(e['maximum_usd']), 'Finite grant cannot fund all slots')
    return plan


def quote(m,row,ctx):
    settings=m['experimental_settings']; price=m['prices']
    inp,out=settings['input_token_ceiling'],settings['billed_output_ceiling']
    ri,ro=map(Decimal,price['judge_first'])
    amount=(inp*ri+out*ro)/1000000*Decimal(price['reserve_multiplier'])+Decimal(price['reserve_fee_usd'])
    return {'maximum_usd':p.dollars(p.ticks(amount)),'payload_sha256':p.sha(ctx['payload']),
            'input_scenario':inp,'output_scenario':out,'price_sha256':p.sha(price),
            'invoice_verified':False,'interpretation':'conservative_estimate_not_invoice'}


def evaluate(m,row,ctx,response):
    value=bill=None; failure='format'
    try:
        raw=p.shared.adapter.strict_json(response['raw'],2097152)
        p.require(raw.get('model')==row['model'],'Unattributable response model')
        u=raw['usage']; google=ctx['provider']=='google'
        inp=u['total_input_tokens' if google else 'prompt_tokens']
        visible=u['total_output_tokens' if google else 'completion_tokens']
        thought=u['total_thought_tokens'] if google else 0
        total=u['total_tokens']
        p.require(all(type(n) is int and n>=0 for n in (inp,visible,thought,total)) and
                  inp+visible+thought==total,'Unknown billed usage')
        out=visible+thought
        price=m['prices']; ri,ro=map(Decimal,price['judge_first']); estimate=(inp*ri+out*ro)/1000000
        amount=p.ticks(estimate*Decimal(price['reserve_multiplier'])+Decimal(price['usage_fee_usd']))
        q=quote(m,row,ctx)
        bill={'token_estimate_usd':p.dollars(p.ticks(estimate)),'estimated_reserved_usd':p.dollars(amount),
              'unexpected':response['http_status']!=200 or raw.get('fees_uncertain',False) is not False or
                  inp>q['input_scenario'] or out>q['output_scenario'] or
                  visible>m['experimental_settings']['generation']['max_output_tokens'] or
                  amount>p.ticks(q['maximum_usd']),
              'invoice_verified':False}
        p.require(response['http_status']==200,'Provider rejection')
        if google:
            p.require(raw.get('status')=='completed','Incomplete response')
            texts=[c['text'] for step in raw['steps'] if step.get('type')=='model_output' for c in step['content'] if c.get('type')=='text']
            p.require(len(texts)==1,'Ambiguous text'); text=texts[0]
        else:
            p.require(len(raw['choices'])==1 and raw['choices'][0]['finish_reason']=='stop','Incomplete response')
            text=raw['choices'][0]['message']['content']
        judged=p.shared.adapter.strict_json(text.encode(),2097152);s36.validate(judged,ctx['packet']);value=judged;failure=None
    except (ValueError,KeyError,TypeError,AttributeError,IndexError):
        pass
    return value,bill,failure,False
