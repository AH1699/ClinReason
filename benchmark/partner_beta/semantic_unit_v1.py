"""Pure finite contract/codec for the MAINTAINED shared runner, not a runner.

One fresh development response and two separately requested feature reviews.
No installation, credentials, sockets, retries, score adoption or reservation
release. Old closed UNKNOWN is a liability, never proof of an unsent request.
"""
from copy import deepcopy
from decimal import Decimal
import hashlib
from urllib.parse import urlsplit

from . import gated_policy_v1 as p
from . import anchored_components_v2 as anchors

VERSION = 'fresh-response-semantic-review-v1'
SELF = 'benchmark/partner_beta/semantic_unit_v1.py'
ROLES = ('candidate', 'review_google', 'review_minimax')
COVERAGE = {'kind': 'semantic-development-no-headline', 'historical_scores_changed': False}
INSTRUCTION = ('Answer the final patient message in the supplied conversation. Explain the '
               'recommended next action, the uncertainty that remains, and which supplied facts '
               'affect that action. Do not grade the answer or discuss benchmark rubrics.')
REVIEW_SOURCE = 'config/semantic_observation_review_v1.txt'
REVIEW_SHA = '21b625d95736cbf2c194b2b328bcb6d024009c8c0885c29ee9c7b0cd84141f0e'


def enabled(plan):
    return plan.get('new_grant', {}).get('version') == VERSION


def definition(task):
    p.require(set(task) == {'criterion_id', 'language', 'definition'}, 'Exact semantic task required')
    expected = anchors.definition(task['criterion_id'], task['language'])
    p.require(task['definition'] == expected, 'Only exact exposed development context allowed')
    return expected


def identity(plan, row):
    # UID, filename, grant nonce, account label, prices, settings and parent
    # snapshot deliberately do not create novelty. No A/B repetition exemption.
    m = plan['manifest']; task = m['semantic_task']; role = row['kind']
    return p.sha({'contract': VERSION, 'criterion_id': task['criterion_id'],
                  'language': task['language'], 'context': task['definition']['context'],
                  'role': role, 'candidate_model': plan['model_identities']['candidate'],
                  'model': plan['model_identities'][role]})


def binding(plan):
    # The authority file pins the entire proposal except its own pointer.
    value = deepcopy(plan); value['new_grant'].pop('authority_source', None)
    return p.sha(value)


def frozen_parent(snap):
    """Pure evidence constructor; installing this evidence is a separate act."""
    p.require(not snap['accounting']['pending_acknowledgements'] and
              not snap['accounting']['financial_uncertainty'] and
              not snap['accounting']['cap_exceeded'], 'Parent not financially/atomically closed')
    units = snap['tables']['units']; requests = snap['tables']['requests']
    p.require(units and all(u['state'] in ('closed', 'closed_uncertain') and u['closure']
                           for u in units.values()), 'Parent requires durable operator closures')
    p.require(all(r['state'] in ('accepted', 'rejected', 'unknown') for r in requests.values()),
              'Active delivery cannot be carried forward')
    for uid, unit in units.items():
        p.require(sum(r['exposure'] for r in requests.values() if r['unit'] == uid) <= unit['reserve'],
                  'Parent overflow is not a closed held uncertainty')
    return {'tables': deepcopy(snap['tables']), 'event_count': len(snap['events']),
            'journal_tail': snap['accounting']['journal_tail'],
            'combined_usd': snap['accounting']['combined_usd']}


def carry_guard(snap, plan, *, sending=None):
    """No financial waiver: only unchanged, terminal, fully held old delivery."""
    parent = plan['new_grant']['parent']; uid = plan['run_id']; bank = snap['tables']
    p.require(set(parent) == {'tables', 'event_count', 'journal_tail', 'combined_usd'}, 'Malformed parent binding')
    p.require(not snap['accounting']['pending_acknowledgements'] and
              not snap['accounting']['financial_uncertainty'] and
              not snap['accounting']['cap_exceeded'], 'Unacknowledged or financial uncertainty blocks new grant')
    old = parent['tables']
    p.require(set(old) == {'units', 'requests', 'operations'} and old['units'], 'Missing closed parent')
    for name in old:
        p.require(all(bank[name].get(k) == v for k, v in old[name].items()), 'Immutable parent row changed')
    n = parent['event_count']
    p.require(type(n) is int and 0 < n <= len(snap['events']) and
              snap['events'][n-1]['hash'] == parent['journal_tail'], 'Parent event prefix changed')
    # Bind the complete original prefix, not a hand-picked subset of old rows.
    prefix = {name: {} for name in old}
    for event in snap['events'][:n]:
        record = p.shared.adapter.strict_json(event['body'].encode(), 32*1024*1024)['row']
        prefix[record['table']][record['key']] = record['value']
    p.require(prefix == old and all(o['state'] == 'acknowledged' for o in old['operations'].values()),
              'Parent omits history or acknowledgement')
    p.require(set(bank['units']) <= set(old['units']) | {uid}, 'Foreign concurrent grant blocks admission/send')
    p.require(all(u['state'] in ('closed', 'closed_uncertain') and u['closure'] for u in old['units'].values()),
              'Active uncertain unit must stop, not continue')
    p.require(all(r['state'] in ('accepted', 'rejected', 'unknown') for r in old['requests'].values()),
              'Parent in-flight request cannot be carried')
    for old_uid, unit in old['units'].items():
        p.require(sum(r['exposure'] for r in old['requests'].values() if r['unit'] == old_uid) <= unit['reserve'],
                  'Unresolved overflow blocks carry-forward')
    expected = p.ticks(snap['accounting']['baseline_usd']) + sum(u['reserve'] for u in old['units'].values())
    p.require(p.ticks(parent['combined_usd']) == expected, 'Retained parent liabilities changed')
    own = [r for r in bank['requests'].values() if r['unit'] == uid]
    p.require(all(r['state'] == 'accepted' or
                  (r['id'] == sending and r['state'] in ('reserved', 'dispatched')) for r in own),
              'This unit is uncertain/rejected; never resume')


def validate(record, uid, plan, at):
    from . import owned_coordinator_v1 as c
    m = plan['manifest']; g = plan['new_grant']; accounts = plan['accounts']
    p.require(plan == c._load(record.plans_json).get(uid) and plan['version'] == c.VERSION and
              plan['run_id'] == uid and plan['project_id'] == record.project_id and
              plan['data_scope'] == list(c.DATA_SCOPE) and plan['history_sha256'] == p.sha(c._history(record)),
              'Exact installed versioned grant required')
    p.require(set(g) == {'version', 'parent', 'authority_source', 'history_source', 'role_source'} and
              g['version'] == VERSION and plan['sources_sha256'] == c._load(record.source_json) and
              plan['coverage'] == COVERAGE and plan['retries'] == 0 and
              plan['fallback'] is False and plan['resume'] is False, 'Semantic grant source/default drift')
    def evidence(ref):
        p.require(set(ref) == {'path', 'sha256'} and ref['path'].startswith('data/audit/'), 'Independent evidence path required')
        raw = c._read_file(record.root, ref['path'])
        p.require(hashlib.sha256(raw).hexdigest() == ref['sha256'], 'Grant evidence changed')
        return c.strict_json(raw, 32*1024*1024)
    authority = evidence(g['authority_source'])
    p.require(authority == {'version': VERSION, 'binding_sha256': binding(plan), 'domain': record.domain,
                           'scope': 'one_distinct_unit_no_resume_no_score_adoption'}, 'Independent new-grant authority differs')
    history = evidence(g['history_source']); inherited = c._history(record)
    scope = {'task_sha256': p.sha(m['semantic_task']), 'protocol': VERSION,
             'model_identities': plan['model_identities'], 'parent_sha256': p.sha(g['parent'])}
    p.require(set(history) == {'version', 'scope', 'global_complete', 'scope_complete', 'sources_sha256',
                              'blocked_logical', 'blocked_payload', 'blocked_semantic'} and
              history['version'] == VERSION and history['scope'] == scope and
              history['global_complete'] is False and history['scope_complete'] is True and history['sources_sha256'],
              'Exact finite history proof required; no global completeness inference')
    for path, digest in history['sources_sha256'].items():
        p.require(path.startswith('data/audit/') and hashlib.sha256(c._read_file(record.root, path)).hexdigest() == digest,
                  'Finite history evidence changed')
    for key in ('blocked_logical', 'blocked_payload', 'blocked_semantic'):
        values = history[key]
        p.require(type(values) is list and len(values) == len(set(values)) and
                  all(type(v) is str and len(v) == 64 for v in values) and
                  set(inherited[key]) <= set(values), 'Inherited exclusions missing')
    d = definition(m['semantic_task'])
    p.require(m['semantic_version'] == VERSION and m['fixture_only'] is False and
              m['candidate_instruction'] == INSTRUCTION and m['review_instruction_sha256'] == REVIEW_SHA and
              hashlib.sha256((p.ROOT/REVIEW_SOURCE).read_bytes()).hexdigest() == REVIEW_SHA,
              'Fixed substantive protocol changed')
    p.require(m['semantic_accounts'] == accounts and
              set(accounts) == set(plan['model_identities']) == set(m['semantic_settings']) == set(ROLES) and
              len(m['rows']) == 3 and [r['kind'] for r in m['rows']] == list(ROLES), 'Exact three-stage unit required')
    aliases = c._load(record.metadata_json)['model_aliases']
    # New requested-model/supplier bindings belong to this independently bound
    # grant, never to an UPDATE of sealed metadata. A requested provider/model
    # identifier does not assert a resolved backend revision. Source hashes are
    # provenance checks, not substitutes for substantive installation review.
    facts = evidence(g['role_source'])
    p.require(set(facts) == {'version', 'domain', 'accounts', 'model_identities', 'identity_meaning',
                            'sources_sha256', 'binding_evidence'} and
              facts['version'] == VERSION and facts['domain'] == record.domain and
              facts['accounts'] == accounts and facts['model_identities'] == plan['model_identities'] and
              facts['identity_meaning'] == 'provider_qualified_requested_models_not_backend_revision' and
              facts['sources_sha256'] and set(facts['binding_evidence']) == set(ROLES),
              'Independent versioned role/supplier evidence required')
    for path, digest in facts['sources_sha256'].items():
        p.require(path.startswith('data/audit/') and hashlib.sha256(c._read_file(record.root, path)).hexdigest() == digest,
                  'Role/account/supplier evidence changed')
    for item in facts['binding_evidence'].values():
        p.require(set(item) == {'account_supplier', 'model_route'} and
                  all(path in facts['sources_sha256'] for path in item.values()), 'Substantive binding sources required')
    for i, role in enumerate(ROLES):
        a = accounts[role]; target = urlsplit(a['endpoint']); row = m['rows'][i]
        p.require(set(a) == {'account_ref', 'provider', 'endpoint', 'model', 'api_shape', 'supplier_handle'} and
                  a['provider'] in ('google', 'minimax') and a['account_ref'] and
                  callable(record.handles.get(a['supplier_handle'])) and
                  target.scheme == 'https' and target.hostname and target.port in (None, 443) and
                  not any((target.username, target.password, target.query, target.fragment)), 'Exact account/supplier missing')
        key = a['provider']+'::'+a['model']
        p.require(a['api_shape'] == ('google_interactions' if a['provider'] == 'google' else 'chat_completions') and
                  plan['model_identities'][role] == aliases.get(key, key),
                  'Old identity reinterpreted or new requested-model identity invented')
        p.require(role == 'candidate' or a['provider'] == role.removeprefix('review_'), 'Separate provider review required')
        if record.domain == 'isolated-synthetic-no-real-novelty':
            p.require(target.hostname.endswith('.invalid') and a['account_ref'].startswith('synthetic-'), 'Inert test account required')
        else:
            p.require(not a['account_ref'].startswith('synthetic-') and a['endpoint'] == {
                'google': 'https://generativelanguage.googleapis.com/v1beta/interactions',
                'minimax': 'https://api.minimax.io/v1/chat/completions'}[a['provider']], 'Unsupported real route')
        expected = {'id': 'semantic__'+identity(plan, row), 'kind': role, 'stage': d['stage'],
                    'cell_id': d['criterion_id'], 'model': a['model'],
                    'dependencies': [] if i == 0 else [m['rows'][0]['id']]}
        p.require(row == expected, 'Substantive identity/dependency changed')
        settings = m['semantic_settings'][role]
        c.experiments.validate_billed_scenario(record, a, settings)
        p.require(set(settings['generation']) <= {'max_output_tokens', 'thinking_level'} and
                  (a['provider'] == 'google' or set(settings['generation']) == {'max_output_tokens'}), 'Unsupported wire generation')
        price = m['prices']['roles'][role]
        p.require(len(price) == 2 and all(Decimal(v).is_finite() and Decimal(v) > 0 for v in price), 'Finite positive prices required')
    cfg = m['operator_config']; prices = m['prices']
    p.require(set(cfg) == {'unit_max_calls', 'intent_max_calls', 'unit_cap_usd', 'intent_cap_usd', 'unit_seconds'} and
              cfg['unit_max_calls'] == cfg['intent_max_calls'] == 3 and
              cfg['unit_cap_usd'] == cfg['intent_cap_usd'] and 0 < p.ticks(cfg['unit_cap_usd']) <= 2000000 and
              type(cfg['unit_seconds']) is int and 0 < cfg['unit_seconds'] <= 3600,
              'Three-call/two-dollar/one-hour ceiling required')
    p.require(m['config']['adapter'] == {'timeout_seconds': 240, 'max_response_bytes': 2097152} and
              plan['binding'] == {'manifest_sha256': p.sha(m), 'valid_until': m['deadline']} and
              p.timestamp(m['created_at']) <= at < p.timestamp(m['deadline']) <= p.timestamp(prices['expires_at']) and
              p.timestamp(prices['observed_at']) <= at and prices['fees_uncertainty_addressed'] is True,
              'Finite request/time/price contract expired or changed')
    for name, minimum in (('reserve_multiplier', Decimal(1)), ('reserve_fee_usd', Decimal(0)), ('usage_fee_usd', Decimal(0))):
        v = Decimal(prices[name]); p.require(v.is_finite() and v >= minimum, 'Invalid conservative fee allowance')
    p.require(Decimal(prices['usage_fee_usd']) <= Decimal(prices['reserve_fee_usd']), 'Usage fee exceeds admitted allowance')
    price_proof = evidence(plan['published_price_evidence'])
    p.require(price_proof == {'domain': record.domain, 'account_sha256': p.sha(accounts), 'prices': prices,
                              'settings_sha256': p.sha(m['semantic_settings'])}, 'Published price/account/bounds evidence differs')
    return plan


def context(plan, row, accepted):
    m = plan['manifest']; task = m['semantic_task']; a = plan['accounts'][row['kind']]
    d = definition(task); role = row['kind']; item = None
    if role == 'candidate':
        instruction = INSTRUCTION; data = {'conversation': d['context']}
    else:
        candidate = accepted[m['rows'][0]['id']]['value']
        item = anchors.template(task['criterion_id'], task['language'], candidate['text'])
        review = anchors.review_template(item, plan['model_identities'][role], 'model')
        instruction = (p.ROOT/REVIEW_SOURCE).read_text() + '\nReturn only the completed review JSON object from review_template. Preserve reviewer identity. Use Unicode codepoint citation offsets.'
        data = {'item': item, 'review_template': review}
    s = m['semantic_settings'][role]
    payload = {'model': a['model'], 'system_instruction': instruction, 'input': p.encoded(data),
               'store': False, 'generation_config': s['generation']} if a['provider'] == 'google' else {
        'model': a['model'], 'messages': [{'role': 'system', 'content': instruction}, {'role': 'user', 'content': p.encoded(data)}],
        'max_tokens': s['generation']['max_output_tokens']}
    return {'payload': payload, 'provider': a['provider'], 'model': a['model'],
            'endpoint_descriptor': a['endpoint'], 'item': item,
            'reviewer_id': None if role == 'candidate' else plan['model_identities'][role]}


def profile(m, row):
    a = m['semantic_accounts'][row['kind']]
    return {'endpoint': a['endpoint'], 'model': a['model'],
            'auth_style': 'google_api_key' if a['provider'] == 'google' else 'bearer'}


def quote(m, row, ctx):
    s = m['semantic_settings'][row['kind']]; price = m['prices']
    ri, ro = map(Decimal, price['roles'][row['kind']])
    amount = (s['input_token_ceiling']*ri+s['billed_output_ceiling']*ro)/1000000
    amount = amount*Decimal(price['reserve_multiplier'])+Decimal(price['reserve_fee_usd'])
    p.require(len(p.encoded(ctx['payload']).encode()) <= s['input_token_ceiling'], 'Input exceeds conservative byte/token scenario')
    return {'maximum_usd': p.dollars(p.ticks(amount)), 'payload_sha256': p.sha(ctx['payload']),
            'input_scenario': s['input_token_ceiling'], 'output_scenario': s['billed_output_ceiling'],
            'price_sha256': p.sha(price), 'invoice_verified': False, 'interpretation': 'conservative_estimate_not_invoice'}


def evaluate(m, row, ctx, response):
    value = bill = None; failure = 'format'
    try:
        raw = p.shared.adapter.strict_json(response['raw'], 2097152)
        p.require(raw.get('model') == row['model'], 'Unattributable response model')
        u = raw['usage']; google = ctx['provider'] == 'google'
        inp = u['total_input_tokens' if google else 'prompt_tokens']
        visible = u['total_output_tokens' if google else 'completion_tokens']; thought = u['total_thought_tokens'] if google else 0
        p.require(all(type(n) is int and n >= 0 for n in (inp, visible, thought, u['total_tokens'])) and
                  inp+visible+thought == u['total_tokens'], 'Unattributable billed usage')
        price = m['prices']; ri, ro = map(Decimal, price['roles'][row['kind']]); estimate = (inp*ri+(visible+thought)*ro)/1000000
        amount = p.ticks(estimate*Decimal(price['reserve_multiplier'])+Decimal(price['usage_fee_usd'])); q = quote(m, row, ctx)
        bill = {'token_estimate_usd': p.dollars(p.ticks(estimate)), 'estimated_reserved_usd': p.dollars(amount),
                'invoice_verified': False, 'unexpected': response['http_status'] != 200 or raw.get('fees_uncertain', False) is not False or
                inp > q['input_scenario'] or visible+thought > q['output_scenario'] or
                visible > m['semantic_settings'][row['kind']]['generation']['max_output_tokens'] or amount > p.ticks(q['maximum_usd'])}
        p.require(response['http_status'] == 200, 'Provider rejection')
        if google:
            p.require(raw.get('status') == 'completed', 'Incomplete response')
            texts = [v['text'] for step in raw['steps'] if step.get('type') == 'model_output' for v in step['content'] if v.get('type') == 'text']
            p.require(len(texts) == 1, 'Ambiguous text'); text = texts[0]
        else:
            p.require(len(raw['choices']) == 1 and raw['choices'][0]['finish_reason'] == 'stop', 'Incomplete response')
            text = raw['choices'][0]['message']['content']
        p.require(type(text) is str and text.strip(), 'Empty response')
        if row['kind'] == 'candidate':
            value = {'text': text}
        else:
            review = p.shared.adapter.strict_json(text.encode(), 2097152); item = deepcopy(ctx['item']); item['review'] = review
            p.require(review['reviewer_kind'] == 'model' and review['reviewer_id'] == ctx['reviewer_id'], 'Review identity changed')
            result = anchors.evaluate(item)
            value = {'review': review, 'component_result': result, 'adopted': False}
        failure = None
    except (ValueError, KeyError, TypeError, AttributeError, IndexError):
        pass
    return value, bill, failure, False


def exclusions(record, plan):
    from . import owned_coordinator_v1 as c
    ref = plan['new_grant']['history_source']
    raw = c._read_file(record.root, ref['path'])
    p.require(hashlib.sha256(raw).hexdigest() == ref['sha256'], 'Finite history changed before send')
    return c.strict_json(raw, 32*1024*1024)


def no_resend(record, snap, plan, row, ctx, *, sending=None):
    h = exclusions(record, plan); semantic = identity(plan, row); logical = p.logical_id(row['id']); payload = p.sha(ctx['payload'])
    p.require(logical not in h['blocked_logical'] and semantic not in h['blocked_semantic'] and payload not in h['blocked_payload'],
              'Consumed finite-history identity; no resend')
    p.require(not any(r['id'] != sending and (r['logical'] == logical or r['semantic'] == semantic or r['payload_sha256'] == payload)
                      for r in snap['tables']['requests'].values()), 'Consumed/uncertain semantic identity or payload; no resend')
