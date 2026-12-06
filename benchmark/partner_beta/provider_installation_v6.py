"""Non-activated account/route preparation for the canonical v5 path.

This module prepares non-secret metadata and validates the same ordinary wire,
durable project claim and report origin. It does not install an account, discover
credentials, create a store, admit a request or grant permission to send.
"""
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
import base64
import hashlib
from types import MappingProxyType
from urllib.parse import urlsplit

from . import canonical_runtime_v5 as canonical
from . import gated_http_v1 as http
from .budget import encoded

p = canonical.p
VERSION = 'provider-installation-v6-unactivated'
SELF = 'benchmark/partner_beta/provider_installation_v6.py'
CLI = 'scripts/provider_installation_v6.py'
RECEIPT = 'data/audit/canonical_runtime_v5_verified.json'
RECEIPT_SHA = 'bcca2c87d068c545efaf26ff73f3c42b9e7019d5ff53a6ee3a754d5fa8e15514'
DATA_SCOPE = ('synthetic_benchmark_cases', 'model_generated_answers', 'reference_labels_and_scoring_instructions')
PLAN_IDS = {name: 'install-v6-' + name + '-unactivated' for name in ('google', 'minimax', 'partner')}
EXTRA_PRESERVED = {
    'CANONICAL_RUNTIME_V4_STOPPED_EN.md': 'b25f5bd0122e47d98f4b1ef9062d7d20f8af842db4521bd6a1f6c17dc2de9d9f',
    'CANONICAL_RUNTIME_V4_STOPPED_ZH.md': '703ac576b4edb42f53bfc3e5803e08f09d9d963e49af7e930eb1a8b083c3638b',
    'CANONICAL_RUNTIME_V5_EN.md': 'b15441aef660a3512ac2fe01034453293ec2a3e3cfc4a90f417fcf46a7e75868',
    'CANONICAL_RUNTIME_V5_ZH.md': 'ff1cbddf566fa416fc60008d9ff78f952634fc2b96288f1265c445a53a8cb118'}
# No registration API, credential provider or persistent installation is exposed.
_APPLICATION_INSTALLATIONS = MappingProxyType({})


def sources():
    return {**canonical.source_profile(), **{name: p.digest(p.ROOT / name) for name in (SELF, CLI)}}


def history():
    old = canonical.audit.history()
    p.require(p.digest(p.ROOT / RECEIPT) == RECEIPT_SHA, 'Accepted v5 receipt changed')
    receipt = p.read(p.ROOT / RECEIPT)
    files = {**old['files'], **receipt['artifact_sha256'], RECEIPT: RECEIPT_SHA, **EXTRA_PRESERVED}
    p.require(all(p.digest(p.ROOT / name) == sha for name, sha in files.items()), 'Frozen v5/history changed')
    return {**old, 'files': files}


def clean_endpoint(value):
    p.require(type(value) is str and value.strip() == value and value.isascii(), 'Exact non-secret HTTPS endpoint required')
    p.require(all(33 <= ord(char) <= 126 for char in value) and '\\' not in value, 'Control characters or ambiguous endpoint')
    u = urlsplit(value)
    p.require(u.scheme == 'https' and u.hostname and not u.username and not u.password and
              not u.query and not u.fragment and not any(x.isspace() for x in value), 'Inline credentials/query/fragment or invalid endpoint')
    p.require(u.port in (None, 443), 'Nonstandard port requires a separate endpoint decision')
    return {'hostname': u.hostname, 'port': u.port or 443, 'path': u.path or '/'}


class ApplicationInstallationResolver:
    def resolve(self, project_id):
        # Intentionally before filesystem, store, credential or network access.
        if project_id not in _APPLICATION_INSTALLATIONS:
            raise PermissionError('Production installation absent; this increment forbids registration and activation')
        raise PermissionError('No reviewed production installation implementation is enabled')


class AccountBoundAttempt:
    """Future entry-point boundary, deliberately not an active HTTP transport.

    Once separately integrated, execution must use the existing HTTPAttempt and
    v5 coordinator, not a new retry/client/accounting path. No caller-provided
    factory, receipt, path or readiness flag can bypass current installation denial.
    """
    def exchange(self, project_id, request_id):
        ApplicationInstallationResolver().resolve(project_id)
        raise PermissionError('No installed account/credential/financial admission')


def prepare_plan(provider, snapshot):
    """Pure local initialization: a draft artifact, NOT an installation record."""
    p.require(provider in PLAN_IDS, 'Explicit Google, MiniMax or unknown partner route required')
    canonical.audit.historical_snapshot(snapshot)
    return {'version': VERSION, 'plan_id': PLAN_IDS[provider], 'state': 'unactivated_draft_not_authority',
        'provider': provider, 'account_ref': None, 'endpoint': None, 'model': None, 'api_shape': None,
        'credential_binding': None, 'current_price_evidence': None, 'account_readiness': 'not_verified',
        'data_scope': list(DATA_SCOPE), 'source_sha256': sources(),
        'benchmark': {'families': 34, 'conversations': 68, 'stage_rows': 272,
            'coverage_policy_sha256': canonical.g.policy.POLICY_SHA256,
            'minimum_each_language': {'triage': 7, 'medication_safety': 12, 'clinical_reasoning': 13},
            'missing_is_zero': False, 'interval_midpoint_used': False},
        'budget_snapshot': deepcopy(snapshot), 'budget_is_read_only_estimate_not_invoice': True,
        'standing_user_authority': 'Google/MiniMax synthetic project material within the SAME additional $50'
            if provider != 'partner' else 'Specific partner account/endpoint/data access not established',
        'current_increment_allows_activation': False, 'installation_registered': False,
        'credentials_read': False, 'financial_admission': False, 'dispatch_authorized': False,
        'new_cost_usd': '0.000000', 'new_reservation_usd': '0.000000',
        'required_before_future_activation': [
            'Application-owned exact project/store/account installation authority; no caller flags or hashes',
            'Verified provider/account/model/endpoint/API/authentication/settings and data scope',
            'Fresh official prices, token accounting, fees/uncertainty and account readiness',
            'Secure credential-provider binding through a separately permitted access step',
            'Fresh actual liabilities and retained holds under the SAME $50 cap',
            'Original full plan, atomic eligibility/claim, no-resend and report-origin integration',
            'Separately permitted activation increment; no redundant approval for routine calls within standing authority'],
        'compatibility_status': 'UNVERIFIED: provider name and historical calls do not prove this canonical account/codec route'}


def plan_blockers(plan, *, at):
    """Structural preflight only. Even complete caller data never authorizes use."""
    p.require(plan['version'] == VERSION and plan['plan_id'] == PLAN_IDS[plan['provider']] and
              plan['state'] == 'unactivated_draft_not_authority', 'Not an exact unactivated draft')
    p.require(plan['source_sha256'] == sources() and tuple(plan['data_scope']) == DATA_SCOPE,
              'Source/data authorization scope changed')
    p.require(all(plan[k] is False for k in ('current_increment_allows_activation', 'installation_registered',
              'credentials_read', 'financial_admission', 'dispatch_authorized')), 'Caller authority flags forbidden')
    canonical.audit.historical_snapshot(plan['budget_snapshot'])
    blockers = ['actual_application_installation_absent', 'activation_forbidden_in_this_increment',
                'account_and_credential_binding_not_verified', 'fresh_liabilities_required_at_financial_admission']
    for key in ('account_ref', 'endpoint', 'model', 'api_shape'):
        if plan[key] is None: blockers.append('missing_' + key)
    if plan['endpoint'] is not None: clean_endpoint(plan['endpoint'])
    if plan['api_shape'] not in (None, 'chat_completions', 'google_interactions'):
        blockers.append('unsupported_api_shape_requires_codec_decision')
    if plan['api_shape'] == 'google_interactions':
        blockers.append('native_google_candidate_not_wired_into_canonical_chat_candidate_adapter')
    price = plan['current_price_evidence']
    if price is None: blockers.append('fresh_official_pricing_and_usage_evidence_missing')
    else:
        p.require(set(price) == {'provider', 'model', 'source_url', 'observed_at', 'expires_at', 'currency',
                  'input_per_million', 'output_per_million', 'thought_cache_and_fees_note'}, 'Exact non-secret price evidence schema')
        clean_endpoint(price['source_url'])
        p.require(price['provider'] == plan['provider'] and price['model'] == plan['model'], 'Price provider/model mismatch')
        for key in ('input_per_million', 'output_per_million'):
            p.require(type(price[key]) is str, 'Decimal-text rates required')
            rate = Decimal(price[key])
            p.require(rate.is_finite() and rate >= 0, 'Finite nonnegative rate required')
        p.require(type(price['thought_cache_and_fees_note']) is str and price['thought_cache_and_fees_note'].strip(),
                  'Token categories and uncertain fees must be addressed')
        if price['currency'] != 'USD': blockers.append('currency_conversion_policy_not_established')
        begin, end = (datetime.fromisoformat(price[k]) for k in ('observed_at', 'expires_at'))
        p.require(begin.tzinfo is not None and end.tzinfo is not None and at.tzinfo is not None, 'Timezone-aware evidence required')
        if not begin <= at < end: blockers.append('price_evidence_stale_or_not_yet_valid')
        blockers.append('price_contents_and_account_applicability_not_independently_verified')
    if plan['provider'] == 'partner': blockers.append('partner_endpoint_model_spec_capabilities_and_data_terms_unavailable')
    return {'version': VERSION, 'plan_id': plan['plan_id'], 'blocking_items': blockers,
            'structural_inspection_only': True, 'ready_to_install': False, 'dispatch_authorized': False,
            'financial_admission': False, 'actual_provider_compatibility_verified': False}


@dataclass(frozen=True)
class PreparedWire:
    """Exact ordinary bytes with an immutable non-secret binding, never a permit."""
    body: bytes = field(repr=False)
    binding_json: str

    def metadata(self):
        import json
        return json.loads(self.binding_json)


def bind_wire(registration, project_snapshot, request_id, context, wire):
    """Reusable pure account/project/request join; does not authenticate a caller.

    Public saved inspection obtains provenance from the accepted canonical reader.
    An eventual live caller must obtain it from application-owned installation and
    the durable v5 transaction. This function's return value is not that authority.
    """
    registration, project_snapshot, context, wire = map(deepcopy, (registration, project_snapshot, context, wire))
    c = canonical.audit.coordinator
    accounting = c.ProjectStore.validate_snapshot(project_snapshot)
    p.require(accounting == project_snapshot['accounting'], 'Project snapshot accounting changed')
    claims = project_snapshot['tables']['requests']; claim = claims[request_id]
    unit = project_snapshot['tables']['units'][claim['unit']]; contract = unit['contract']
    m = registration['manifest']; row = m['rows'][claim['slot']]
    p.require(contract['registration'] == registration and claim['unit_contract_sha256'] == p.sha(contract) and
              contract['accounts'] == project_snapshot['metadata']['accounts'] and
              claim['account'] == contract['accounts'][row['kind']] and claim['model'] == row['model'] and
              claim['intent'] == registration['manifest_sha256'] == p.sha(m), 'Account/project/plan/claim origin differs')
    p.require(claim['context_sha256'] == p.sha(context) and claim['payload_sha256'] == p.sha(context['payload']) and
              claim['quote'] == canonical.g.operator.p.quote(m, row, context), 'Payload or quote differs from durable claim')
    expected_profile = http.profile(m, row)
    p.require(claim['profile'] == wire['profile'] == expected_profile and wire['model'] == row['model'] and
              wire['protocol'] == registration['policy_binding']['protocol'] and
              wire['policy_binding_sha256'] == p.sha(registration['policy_binding']) and
              wire['stage_origin'] == registration['stage_origins'][row['id']], 'Provider/model/protocol/transport substitution')
    endpoint = clean_endpoint(expected_profile['endpoint']); body = encoded(context['payload']).encode()
    p.require(wire['method'] == 'POST' and wire['path'] == endpoint['path'] and
              base64.b64decode(wire['body_base64'], validate=True) == body and wire['bytes'] == len(body) and
              wire['body_sha256'] == hashlib.sha256(body).hexdigest(), 'Ordinary serialized wire differs')
    meta = {'version': VERSION, 'project_identity': project_snapshot['metadata']['installation_id'],
        'unit_id': claim['unit'], 'request_id': request_id, 'claim_state': claim['state'],
        'account': deepcopy(claim['account']), 'profile': expected_profile, 'endpoint_parts': endpoint,
        'api_shape': 'chat_completions' if row['kind'] == 'candidate' else 'google_interactions',
        'authentication_header_name': 'Authorization' if expected_profile['auth_style'] == 'bearer' else 'x-goog-api-key',
        'credential_value_present': False, 'headers_without_credential': {'Content-Type': 'application/json'},
        'method': 'POST', 'body_sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body),
        'limits': canonical.g.operator.p.request_limits(m, row), 'unit_contract_sha256': p.sha(contract),
        'registration_sha256': p.sha(registration), 'source_sha256': deepcopy(contract['producer_sources']),
        'policy_binding_sha256': p.sha(registration['policy_binding']), 'price_sha256': p.sha(m['prices']),
        'data_scope': list(DATA_SCOPE), 'fixture_only': m['fixture_only'],
        'provider_account_compatibility_verified': False, 'dispatch_authorized': False,
        'consumed_identity_cannot_be_resent': True, 'real_financial_admission': False}
    return PreparedWire(body=body, binding_json=encoded(meta))


def inspect_saved(run_id, request_id):
    """Read-only provenance entry point. Never recreates a v5 runtime/claim."""
    view = canonical.report(run_id)
    regdir, folder = canonical.paths(run_id)
    registration = p.read(regdir / 'generic-registration.json')
    snapshot = p.read(folder / 'project-snapshot.json')
    outcomes = {r['request_id']: r for r in view['wire_outcomes']}
    p.require(request_id in outcomes, 'Request absent from this verified saved origin')
    with canonical.g.archive._readonly(folder / 'archive/execution.sqlite') as db:
        import json
        row = json.loads(db.execute('SELECT data FROM requests WHERE id=?', (request_id,)).fetchone()[0])
    prepared = bind_wire(registration, snapshot, request_id, row['context'], outcomes[request_id]['wire'])
    return {**prepared.metadata(), 'saved_origin_verified': True, 'saved_analysis_sha256': p.sha(view),
            'historical_snapshot_not_current_headroom': True, 'reenrollment': False, 'new_claims': 0, 'provider_calls': 0}
