"""Four-stage canonical transaction integration, currently isolated/offline only.

This binds the maintained sender/archive, but is not a real installation,
history clearance or price attestation.
The scoped compatibility binding exercises the existing coordinator and epoch
transactions without modifying their frozen source or any real ledger. It
dispatches an explicit new contract, not a renamed semantic-review experiment.
"""
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from collections import Counter
from decimal import Decimal
import base64
import hashlib
from types import FunctionType, SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlsplit

from benchmark import scoring_s36 as scorer
from . import allowance_enforcement_v1 as epoch
from . import allowance_epoch_v1 as allowance
from . import shared_operator_v1 as operator
from . import submission_preview as preview
from . import shared_archive_v1 as archive
from . import semantic_quote_provider_v3 as provider_codec

c = operator.owned
s, p = c.semantic, c.policy
VERSION = 'bounded-canonical-four-stage-v1-offline'
SELF = 'benchmark/partner_beta/bounded_canonical.py'
DOMAIN = 'isolated-synthetic-no-real-novelty'
_enabled, _identity, _context = s.enabled, s.identity, s.context
_validate, _quote, _evaluate = c.validate_plan, c.quote, c.evaluate
_bound, _sources = epoch.bound, operator.sources
_profile, _capture, _exchanges, _report = (operator.request_profile, operator.Registry.capture_wire,
                                         archive.exchanges, archive.report)
COVERAGE = {'kind': 'bounded-canonical-conversation-no-headline', 'historical_scores_changed': False}


def selected(plan):
    return plan.get('new_grant', {}).get('version') == VERSION


def sources():
    return {**_sources(), **preview.SOURCES, preview.SCOPE: preview.SCOPE_SHA,
            preview.CONTRACT: preview.CONTRACT_SHA, SELF: p.shared.runner.digest(p.ROOT / SELF),
            'benchmark/partner_beta/semantic_quote_provider_v3.py':
                '915de0580828e0325641de8fcf64e64763db6da4bcc58bb3985605df6ea592db',
            'benchmark/partner_beta/submission_preview.py':
                p.shared.runner.digest(p.ROOT / 'benchmark/partner_beta/submission_preview.py')}


def task_entry(task):
    p.require(set(task) == {'family_id', 'language', 'case_hash'}, 'Exact canonical task required')
    p.require(task['language'] in preview.LANGUAGES, 'Unknown canonical language')
    entry = preview.catalog()[task['family_id']]
    p.require(task['case_hash'] == entry['binding']['case_hashes'][task['language']], 'Canonical case drift')
    return entry


def identity(plan, row):
    if not selected(plan):
        return _identity(plan, row)
    task = plan['manifest']['canonical_task']
    models = {'candidate': plan['model_identities']['candidate']}
    if row['kind'] == 'judge_first':
        models['judge_first'] = plan['model_identities']['judge_first']
    # EXACT old canonical namespace: no novelty from version, wire, settings,
    # UID, time, budget or a changed case hash. History still needs provenance.
    return p.sha({'contract': 'frozen-partner-panel-v2', 'family': task['family_id'],
                  'language': task['language'], 'stage': row['stage'], 'kind': row['kind'], 'models': models})


def rows(plan):
    task = plan['manifest']['canonical_task']; result = []
    for kind, stage in (('candidate', 'initial'), ('candidate', 'update'),
                        ('judge_first', 'initial'), ('judge_first', 'update')):
        row = {'kind': kind, 'stage': stage}
        row.update(id='canonical__' + identity(plan, row), cell_id=task['family_id'],
                   model=plan['accounts'][kind]['model'])
        deps = [] if not result else [result[0]['id']]
        if kind == 'judge_first' and stage == 'update':
            deps.append(result[1]['id'])
        row['dependencies'] = deps; result.append(row)
    return result


def context(plan, row, accepted):
    if not selected(plan):
        return _context(plan, row, accepted)
    m = plan['manifest']; task = m['canonical_task']; entry = task_entry(task)
    p.require(row in rows(plan), 'Unknown canonical row')
    a = plan['accounts'][row['kind']]; settings = m['canonical_settings'][row['kind']]
    initial, update = m['rows'][:2]; lang = task['language']
    texts = [accepted[r['id']]['value']['text'] for r in (initial, update) if r['id'] in accepted]
    turns = entry['family']['variants'][lang]['turns']
    packet = None
    if row['kind'] == 'candidate':
        messages = [{'role': 'user', 'content': turns[0]['user']}]
        if row['stage'] == 'update':
            p.require(initial['id'] in accepted, 'Update requires accepted initial answer')
            messages += [{'role': 'assistant', 'content': texts[0]}, {'role': 'user', 'content': turns[1]['user']}]
        payload = {'model': a['model'], 'messages': messages,
                   'max_completion_tokens': settings['generation']['max_output_tokens'],
                   'stream': False, 'reasoning_split': True}
    else:
        needed = 1 if row['stage'] == 'initial' else 2
        p.require(len(texts) >= needed, 'Judgment requires accepted answer context')
        packet = scorer.stage_packet(preview._packet(entry, lang, texts[:needed]), row['stage'], entry['anchors']['levels'])
        payload = {'model': a['model'], 'store': False, 'stream': False, 'input': p.encoded(packet),
                   'system_instruction': scorer.instruction(p.ROOT, packet),
                   'response_format': {'type': 'text', 'mime_type': 'application/json', 'schema': scorer.schema(packet)},
                   'generation_config': deepcopy(settings['generation'])}
    return {'payload': payload, 'provider': a['provider'], 'model': a['model'],
            'endpoint_descriptor': a['endpoint'], 'packet': packet}


def quote(m, row, ctx):
    if m.get('canonical_version') != VERSION:
        return _quote(m, row, ctx)
    # Reuse the maintained conservative byte/token/fee estimator unchanged.
    return s.quote({**m, 'semantic_settings': m['canonical_settings']}, row, ctx)


def evaluate(m, row, ctx, response):
    if m.get('canonical_version') != VERSION:
        return _evaluate(m, row, ctx, response)
    role = row['kind']
    # Parse attributable provider usage and visible text with the existing
    # codec, retaining the bill even when the subsequent S36 judgment rejects.
    adapted = {**m, 'semantic_settings': {'candidate': m['canonical_settings'][role]},
               'prices': {**m['prices'], 'roles': {'candidate': m['prices']['roles'][role]}}}
    value, bill, failure, flag = s.evaluate(adapted, {**row, 'kind': 'candidate'}, ctx, response)
    if value is not None:
        try:
            data = preview.decode(response['raw'])
            # Strict final-message checks are independent of clinical scoring;
            # tool/refusal/error/partial outputs cannot become accepted answers.
            p.require(provider_codec._text(ctx['provider'], data) == value['text'], 'Ambiguous final text')
            p.require('<think>' not in value['text'] and '</think>' not in value['text'], 'Visible text only')
            if role == 'judge_first':
                judgment = preview.decode(value['text'].encode())
                scorer.validate(judgment, ctx['packet'])
                value = {'judgment': judgment}
        except (ValueError, KeyError, TypeError, IndexError, AttributeError):
            value, failure = None, 'format'
    return value, bill, failure, flag


def _evidence(record, ref):
    p.require(type(ref) is dict and set(ref) == {'path', 'sha256'} and ref['path'].startswith('data/audit/'),
              'Bound canonical evidence required')
    raw = c._read_file(record.root, ref['path'])
    p.require(hashlib.sha256(raw).hexdigest() == ref['sha256'], 'Canonical evidence changed')
    return c.strict_json(raw, 32 * 1024 * 1024)


def _isolated(record):
    p.require(record.domain == DOMAIN and record.root != p.ROOT and record.project_id.startswith('isolated-owned-'),
              'Canonical binding is offline only; no real admission')
    p.mock_location(record.root / c.OWNED)
    p.require(c._ISOLATED_INSTALLATIONS.get(record.project_id) is record, 'Exact isolated installation required')


def bound(record, plan):
    if not selected(plan):
        return _bound(record, plan)
    if not isinstance(record, c._Installation):
        # The immutable archive reader has no live handles or clock. Bind its
        # exact producer attributes to the installed isolated origin; never
        # authenticate a caller-supplied domain flag or make a writable store.
        installed = c._ISOLATED_INSTALLATIONS.get(record.project_id)
        p.require(installed is not None and all(getattr(record, k) == getattr(installed, k)
            for k in ('root', 'owner', 'project_id', 'metadata_json', 'plans_json', 'source_json')),
            'Unrecognized canonical archive producer')
        record = installed
    _isolated(record)
    p.require(plan == c._load(record.plans_json).get(plan['run_id']) and
              c._load(record.source_json) == sources(), 'Exact source-bound canonical installation required')
    proof = _evidence(record, plan['allowance_cutover']); authority = allowance.authority()
    metadata = c._load(record.metadata_json); parent = proof['parent']
    p.require(set(proof) == {'version', 'domain', 'project_id', 'authority_sha256', 'metadata_sha256', 'parent'} and
              proof['version'] == epoch.VERSION and proof['domain'] == DOMAIN and
              proof['project_id'] == record.project_id and proof['authority_sha256'] == allowance.AUTHORITY_SHA and
              proof['metadata_sha256'] == p.sha(metadata) and metadata['history']['domain'] == DOMAIN,
              'Canonical cutover identity differs')
    authority = deepcopy(authority)
    authority['cutover'].update(parent_sha256=p.sha(parent), metadata_sha256=p.sha(metadata))
    p.require(plan.get('allowance_epoch') == {'epoch_id': authority['epoch_id'],
              'authority_sha256': allowance.AUTHORITY_SHA, 'cutover_parent_sha256': p.sha(parent)} and
              parent['combined_usd'] == authority['cutover']['prior_estimated_reserved_usd'], 'Canonical epoch/old holds differ')
    cfg = plan['manifest']['operator_config']
    p.require(cfg['unit_max_calls'] == cfg['intent_max_calls'] == 4 and
              0 < p.ticks(cfg['unit_cap_usd']) == p.ticks(cfg['intent_cap_usd']) <= 2000000,
              'Canonical four-call/two-dollar envelope required')
    p.require(p.timestamp(plan['manifest']['created_at']) >= p.timestamp(authority['effective_at']), 'Plan predates epoch')
    return authority, parent


def validate(record, uid, plan, at):
    if not selected(plan):
        return _validate(record, uid, plan, at)
    bound(record, plan); m = plan['manifest']; task_entry(m['canonical_task'])
    p.require(plan['run_id'] == uid and plan['project_id'] == record.project_id and plan['version'] == c.VERSION and
              plan['sources_sha256'] == c._load(record.source_json) and plan['history_sha256'] == p.sha(c._history(record)) and
              plan['data_scope'] == list(c.DATA_SCOPE), 'Canonical installation/source identity differs')
    p.require(m.get('canonical_version') == VERSION and 'semantic_version' not in m and m['rows'] == rows(plan) and
              plan['coverage'] == COVERAGE and m['canonical_accounts'] == plan['accounts'] and
              m['measurement_sha256'] == measurement(plan) and
              plan['retries'] == 0 and plan['fallback'] is False and plan['resume'] is False,
              'Canonical stages or no-retry policy differ')
    p.require(_evidence(record, plan['new_grant']['authority_source']) == {
        'version': VERSION, 'binding_sha256': s.binding(plan), 'domain': DOMAIN, 'live_admission': False},
        'Exact offline contract binding required')
    h = _evidence(record, plan['new_grant']['history_source']); inherited = c._history(record)
    p.require(h['version'] == VERSION and h['domain'] == DOMAIN and h['fixture_only'] is True and
              h['global_complete'] is False and h['scope_complete'] is True and
              h['task'] == m['canonical_task'] and h['model_identities'] == plan['model_identities'] and
              h['parent_sha256'] == p.sha(plan['new_grant']['parent']), 'Exact synthetic history scope required')
    for key in ('blocked_logical', 'blocked_semantic', 'blocked_payload'):
        p.require(set(inherited[key]) <= set(h[key]), 'Inherited exclusion omitted')
    parent_requests = plan['new_grant']['parent']['tables']['requests'].values()
    blocked_semantic = set(h['blocked_semantic']) | {r['semantic'] for r in parent_requests}
    blocked_logical = set(h['blocked_logical']) | {r['logical'] for r in parent_requests}
    p.require(all(identity(plan, r) not in blocked_semantic and p.logical_id(r['id']) not in blocked_logical
                  for r in m['rows']), 'Consumed canonical identity; no admission or resend')
    roles = {'candidate', 'judge_first'}
    p.require(set(plan['accounts']) == set(plan['model_identities']) == set(m['canonical_settings']) ==
              set(m['prices']['roles']) == roles, 'Exact canonical roles required')
    for role, a in plan['accounts'].items():
        url = urlsplit(a['endpoint'])
        p.require(url.scheme == 'https' and url.hostname and url.hostname.endswith('.invalid') and
                  not any((url.username, url.password, url.query, url.fragment)) and url.port in (None, 443) and
                  a['account_ref'].startswith('synthetic-') and callable(record.handles.get(a['supplier_handle'])) and
                  plan['model_identities'][role] == a['provider'] + '::' + a['model'], 'Only fictional canonical recipients allowed')
        provider, shape = ('minimax', 'chat_completions') if role == 'candidate' else ('google', 'google_interactions')
        p.require((a['provider'], a['api_shape']) == (provider, shape), 'Canonical provider route differs')
        c.experiments.validate_billed_scenario(record, a, m['canonical_settings'][role])
        settings = m['canonical_settings'][role]
        p.require(set(settings['generation']) == {'max_output_tokens'}, 'Exact offline generation bound required')
        rates = m['prices']['roles'][role]
        p.require(len(rates) == 2 and all(Decimal(x).is_finite() and Decimal(x) > 0 for x in rates), 'Invalid rates')
    prices = m['prices']; cfg = m['operator_config']
    p.require(_evidence(record, plan['published_price_evidence']) == {
        'domain': DOMAIN, 'account_sha256': p.sha(plan['accounts']), 'prices': prices,
        'settings_sha256': p.sha(m['canonical_settings'])}, 'Synthetic price/bounds evidence differs')
    p.require(plan['binding'] == {'manifest_sha256': p.sha(m), 'valid_until': m['deadline']} and
              p.timestamp(m['created_at']) <= at < p.timestamp(m['deadline']) <= p.timestamp(prices['expires_at']) and
              p.timestamp(prices['observed_at']) <= at and prices['fees_uncertainty_addressed'] is True and
              type(cfg['unit_seconds']) is int and 240 < cfg['unit_seconds'] <= 3600 and
              m['config']['adapter'] == {'timeout_seconds': 240, 'max_response_bytes': 2097152}, 'Expired or changed limits')
    for name, minimum in (('reserve_multiplier', 1), ('reserve_fee_usd', 0), ('usage_fee_usd', 0)):
        value = Decimal(prices[name]); p.require(value.is_finite() and value >= minimum, 'Invalid fees')
    p.require(Decimal(prices['usage_fee_usd']) <= Decimal(prices['reserve_fee_usd']), 'Uncovered fees')
    return plan


def measurement(plan):
    return p.sha({'contract': VERSION, 'task': plan['manifest']['canonical_task'],
                  'model_identities': plan['model_identities'], 'scorer': scorer.VERSION})


def profile(m, row):
    if m.get('canonical_version') != VERSION:
        return _profile(m, row)
    a = m['canonical_accounts'][row['kind']]
    return {'endpoint': a['endpoint'], 'model': a['model'],
            'auth_style': 'google_api_key' if a['provider'] == 'google' else 'bearer'}


def headers(m, row):
    value = {'Content-Type': 'application/json'}
    if m['canonical_accounts'][row['kind']]['provider'] == 'google':
        value['Api-Revision'] = '2026-05-20'
    return value


def capture(reg, connection, method, path, body, supplied_headers):
    if not selected(reg.plan):
        return _capture(reg, connection, method, path, body, supplied_headers)
    runtime = reg.runtime
    p.require(runtime.mode == 'production', 'Canonical route requires maintained account-bound transport')
    isolated = operator.bound_authority(runtime.entry, runtime.transport)
    p.require(type(connection) is runtime.transport.connection_type and
              (isolated or type(connection) is operator._ORIGINAL_HTTPS is operator.observation.STANDARD_HTTPS),
              'Foreign canonical connection implementation')
    saved = reg.store.snapshot()['tables']['requests'][reg.pending_request]
    row = reg.manifest['rows'][saved['slot']]; ctx = saved['context']; prof = profile(reg.manifest, row)
    rid = saved['id']; obs = reg.observations[rid]; route = urlsplit(prof['endpoint'])
    p.require(runtime._credential is not None and runtime._credential[0] == rid, 'No matching ephemeral supplier')
    key = runtime._credential[1]
    expected = {'Content-Type': 'application/json'}
    expected['x-goog-api-key' if prof['auth_style'] == 'google_api_key' else 'Authorization'] = (
        key if prof['auth_style'] == 'google_api_key' else 'Bearer ' + key)
    p.require(saved['state'] == 'sent' and saved['account'] == reg.plan['accounts'][row['kind']] and
              obs['wire'] is None and method == 'POST' and path == route.path and supplied_headers == expected and
              body == p.encoded(ctx['payload']).encode() and saved['payload_sha256'] == p.sha(ctx['payload']) and
              connection.observed_route == [{'host': route.hostname, 'port': route.port or 443,
                  'timeout': p.request_limits(reg.manifest, row)['timeout_seconds']}], 'Canonical owned wire differs')
    extra = headers(reg.manifest, row)
    wire = {'method': method, 'path': path, 'profile': prof, 'body_base64': base64.b64encode(body).decode(),
            'body_sha256': hashlib.sha256(body).hexdigest(), 'headers_contract': 'existing_secure_supplier_value_not_persisted',
            'account': saved['account'], 'settings_sha256': p.sha(reg.manifest['config']['adapter']),
            'plan_sha256': p.sha(reg.plan), 'source_sha256': p.sha(sources()),
            'canonical_wire_version': VERSION, 'nonsecret_headers': extra}
    obs['wire'] = wire; reg.event('wire_entered', rid, wire); runtime._credential = None
    # Same HTTPAttempt and observed HTTPS instance; no SDK retry/fallback.
    return runtime.transport.connection_type.request(connection, method, path, body=body, headers={**supplied_headers, **extra})


def exchanges(folder, registration, coordinator):
    result = _exchanges(folder, registration, coordinator)
    if selected(registration['plan']):
        m = registration['plan']['manifest']
        for rid, obs in result.items():
            if obs['wire'] is not None:
                row = m['rows'][coordinator['tables']['requests'][rid]['slot']]
                p.require(obs['wire']['canonical_wire_version'] == VERSION and
                          obs['wire']['nonsecret_headers'] == headers(m, row), 'Archived canonical headers differ')
    return result


def report(uid):
    ref = archive.reference(uid); folder, _ = archive._check(ref)
    registration = operator.p.read(folder / 'registration.json'); plan = registration['plan']
    if not selected(plan):
        return _report(uid)
    # Reuse the original authenticated archive loader, changing only the
    # expected finite-scope coverage descriptor, not its closure/hash checks.
    facade = SimpleNamespace(**{**vars(c), 'semantic': SimpleNamespace(enabled=s.enabled, COVERAGE=COVERAGE)})
    load = FunctionType(archive._load.__code__, {**archive._load.__globals__, 'owned': facade}, 'load_canonical_archive')
    _, m, _, snap, _, _, _, _ = load(ref)
    bank = {r['slot']: r for r in snap['requests']}; task = m['canonical_task']; entry = task_entry(task)
    score = None; missing = []
    for i, row in enumerate(m['rows']):
        r = bank.get(i)
        if r is None or r['state'] != 'accepted':
            missing.append({'slot': i, 'stage': row['stage'], 'role': row['kind'],
                            'state': r['state'] if r else 'not_dispatched'})
    if not missing:
        full = preview._packet(entry, task['language'], [bank[i]['value']['text'] for i in (0, 1)])
        _, score = scorer.combine(bank[2]['value']['judgment'], bank[3]['value']['judgment'], full,
                                  {'version': scorer.VERSION, **scorer.ARITHMETIC})
    closed = operator.p.read(folder / 'closure.json')
    return {'version': VERSION, 'run_id': uid, 'closed_verified': True,
            'fixture_only': archive.producer_domain(registration), 'task': task,
            'models': plan['model_identities'], 'settings': m['canonical_settings'],
            'category': entry['binding']['category'], 'conversation_score': score,
            'planned_requests': 4, 'dispatches': snap['dispatches'],
            'request_states': dict(Counter(r['state'] for r in snap['requests'])), 'missing': missing,
            'terminal_reason': closed['terminal_reason'], 'budget': snap['owned_accounting'],
            'overall_score': None, 'category_scores': None, 'ranking': None,
            'headline_withheld_reason': 'one_bounded_conversation_is_not_the_full_beta_panel',
            'missing_is_zero': False, 'clinical_validation': False, 'historical_scores_changed': False,
            'source_sha256': registration['source_sha256'], 'plan_sha256': p.sha(plan),
            'new_provider_calls': 0, 'new_reservations_usd': '0.000000',
            'zero_new_cost_scope': 'archive_replay_only_not_original_execution', 'resume_supported': False}


@contextmanager
def isolated_binding():
    """Maintained sender/archive in isolated tests; real admission refuses.

    Existing code uses the semantic extension seam for carry-forward/history.
    Only that compatibility predicate is widened here. The new manifest,
    identity, validation, codec and epoch dispatch remain explicitly canonical.
    All legacy contracts delegate unchanged; no frozen sources are rewritten.
    """
    p.require(not operator._RUNNING and not operator._MUTEX.locked() and s.enabled is _enabled and
              c.validate_plan is _validate and epoch.bound is _bound and operator.sources is _sources,
              'Nested/foreign binding refused')
    with ExitStack() as stack:
        for obj, name, value in ((s, 'enabled', lambda plan: selected(plan) or _enabled(plan)),
            (s, 'identity', identity), (s, 'context', context), (c, 'validate_plan', validate),
            (c, 'quote', quote), (c, 'evaluate', evaluate), (epoch, 'bound', bound), (operator, 'sources', sources)):
            stack.enter_context(patch.object(obj, name, value))
        for obj, name, value in ((operator, 'request_profile', profile), (operator.Registry, 'capture_wire', capture),
                                 (archive, 'exchanges', exchanges), (archive, 'report', report)):
            stack.enter_context(patch.object(obj, name, value))
        try:
            yield
        finally:
            p.require(not operator._RUNNING and not operator._MUTEX.locked(), 'Running operator at binding exit')
