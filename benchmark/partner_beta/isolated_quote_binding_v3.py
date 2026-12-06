"""Temporary isolated binding of qv3 into the maintained runner, not a sender.

HTTPAttempt.exchange, connection observation, controller, coordinator and original
archive loader stay intact. Only the explicitly pinned observation-contract seams
change. The fixed Google revision is added at the existing per-instance capture
boundary, checked/journalled there, and forwarded to the same inert connection.
No production installation, credentials, alternate factory or retrospective use.
"""
from contextlib import contextmanager
from copy import deepcopy
import base64
import hashlib
from pathlib import Path
import tempfile
from unittest.mock import patch
from urllib.parse import urlsplit

from . import shared_operator_v1 as op
from . import shared_archive_v1 as archive
from . import semantic_quote_provider_v3 as codec

c, s, p = op.owned, op.owned.semantic, op.p
VERSION = 'isolated-maintained-quote-binding-v3'
SELF = 'benchmark/partner_beta/isolated_quote_binding_v3.py'
RECEIPT = 'data/audit/semantic_quote_provider_v3_verified.json'
RECEIPT_SHA = '20b074ab4000c7147628922be4066d64d27c74876c0c79aed310c480078cb1ed'
MODES = {'review_google': 'schema', 'review_minimax': 'prompt_only'}


@contextmanager
def bind(env):
    root = Path(env.root)
    p.require(root == root.resolve() and root.is_relative_to(Path(tempfile.gettempdir()).resolve()) and
              not root.is_relative_to(p.ROOT) and env.record.root == root and
              env.record.domain == 'isolated-synthetic-no-real-novelty' and
              c._ISOLATED_INSTALLATIONS.get(env.project) is env.record,
              'Exact maintained temporary isolated installation required')
    p.require(not c._APPLICATION_INSTALLATIONS and not op._PRODUCTION_OPERATORS and
              not op._PRODUCTION_TRANSPORTS and not op._RUNNING and not op._MUTEX.locked(),
              'No binding during an actual installation or active runner')
    p.require(p.digest(p.ROOT/RECEIPT) == RECEIPT_SHA, 'Verified codec receipt changed')
    old_sources, old_context, old_evaluate, old_validate = op.sources, s.context, s.evaluate, s.validate
    old_capture, old_exchanges = op.Registry.capture_wire, archive.exchanges
    base_sources = old_sources()
    receipt = p.read(p.ROOT/RECEIPT)
    pins = {SELF: p.digest(p.ROOT/SELF), RECEIPT: RECEIPT_SHA,
            **receipt['artifact_sha256']}
    facts = {'version': VERSION, 'codec_version': codec.VERSION, 'modes': MODES,
             'root': str(root), 'run_id': env.uid, 'domain': env.record.domain,
             'documented_endpoints_not_contacted': codec.ENDPOINTS,
             'actual_routes': {r:a['endpoint'] for r,a in env.plan['accounts'].items()},
             'nonsecret_headers': {'review_google': {'Content-Type':'application/json','Api-Revision':'2026-05-20'},
                                   'review_minimax': {'Content-Type':'application/json'}},
             'sources_sha256': pins, 'production_adoption': False,
             'input_object_order': 'canonical JSON key order before composition; text untouched',
             'billing_scenarios': 'inert existing fixture scenarios, not live token/cost bounds'}

    def selected(plan):
        return plan.get('offline_quote_binding', {}).get('version') == VERSION

    def ensure(plan):
        p.require(selected(plan) and plan['offline_quote_binding'] == facts and plan['run_id'] == env.uid and
                  plan['project_id'] == env.project and c._ISOLATED_INSTALLATIONS.get(env.project) is env.record,
                  'Foreign/changed isolated quote binding')

    def sources():
        p.require(op.sources is sources and s.context is context and s.evaluate is evaluate and
                  s.validate is validate and op.Registry.capture_wire is capture and archive.exchanges is exchanges,
                  'Isolated integration seam replaced')
        p.require(old_sources() == base_sources and all(p.digest(p.ROOT/n)==h for n,h in pins.items()), 'Integrated source changed')
        return {**base_sources, **pins}

    def validate(record, uid, plan, at):
        result = old_validate(record, uid, plan, at)
        if selected(plan):
            ensure(plan)
            p.require(record.root == root and record.domain == env.record.domain, 'Only isolated quote validation')
            for role in MODES:
                a = plan['accounts'][role]
                p.require(a['model'] in codec.MODELS[a['provider']] and
                          a['endpoint'] == facts['actual_routes'][role] and
                          urlsplit(a['endpoint']).path == urlsplit(codec.ENDPOINTS[a['provider']]).path,
                          'Exact isolated route/model projection required')
        return result

    def context(plan, row, accepted):
        if not selected(plan) or row['kind'] == 'candidate': return old_context(plan, row, accepted)
        ensure(plan)
        m, role = plan['manifest'], row['kind']; a = plan['accounts'][role]
        candidate = accepted[m['rows'][0]['id']]['value']
        task = m['semantic_task']
        # The existing journal serializes object keys in canonical order. Build
        # schema required-arrays from that SAME order before the first claim,
        # so replay does not reinterpret insertion order as wire drift. No text
        # normalization or change to the input/answer hash or definition.
        item = c._load(p.encoded(s.anchors.template(task['criterion_id'], task['language'], candidate['text'])))
        reviewer = plan['model_identities'][role]
        request = codec.compose(item, reviewer, a['provider'], a['model'], mode=MODES[role],
                                max_output_tokens=m['semantic_settings'][role]['generation']['max_output_tokens'])
        p.require(request['headers_without_auth'] == facts['nonsecret_headers'][role], 'Fixed headers changed')
        return {'payload': request['body'], 'provider': a['provider'], 'model': a['model'],
                'endpoint_descriptor': a['endpoint'], 'item': item, 'reviewer_id': reviewer,
                'quote_request': request, 'offline_quote_binding': VERSION}

    def evaluate(m, row, ctx, response):
        # Reuse the unchanged cost attribution/uncertainty rules. Its old review
        # value is deliberately discarded, never converted or admitted as qv3.
        legacy = old_evaluate(m, row, ctx, response)
        if ctx.get('offline_quote_binding') != VERSION: return legacy
        p.require(m.get('offline_quote_binding_version') == VERSION and row['kind'] in MODES, 'Unbound quote evaluation')
        decoded = codec.decode(ctx['quote_request'], ctx['item'], ctx['reviewer_id'], response['http_status'], response['raw'])
        if not decoded['machine_checkable']: return None, legacy[1], 'quote_contract_rejected', False
        item = deepcopy(ctx['item']); item['review'] = decoded['compiled_review']
        component = s.anchors.evaluate(item)
        return {'review': item['review'], 'component_result': component, 'quote_decode': decoded,
                'adopted': False}, legacy[1], None, False

    def capture(reg, connection, method, path, body, headers):
        if not selected(reg.plan): return old_capture(reg, connection, method, path, body, headers)
        ensure(reg.plan)
        p.require(reg.runtime.entry is env.entry and reg.runtime.transport is env.transport and
                  reg.runtime.mode == 'production' and type(connection) is env.transport.connection_type,
                  'Only bound inert account transport, never real HTTPS')
        claim = reg.store.snapshot()['tables']['requests'][reg.pending_request]
        row = reg.manifest['rows'][claim['slot']]; ctx = claim['context']
        if row['kind'] == 'candidate': return old_capture(reg, connection, method, path, body, headers)
        prof = s.profile(reg.manifest, row); rid = claim['id']; obs = reg.observations[rid]
        request = codec.compose(ctx['item'], ctx['reviewer_id'], ctx['provider'], ctx['model'],
            mode=MODES[row['kind']], max_output_tokens=reg.manifest['semantic_settings'][row['kind']]['generation']['max_output_tokens'])
        p.require(codec.encoded(ctx['quote_request']) == codec.encoded(request) and
                  ctx['payload'] == request['body'] and request['headers_without_auth'] == facts['nonsecret_headers'][row['kind']],
                  'Quote body/mode/header contract drift')
        p.require(reg.runtime._credential is not None and reg.runtime._credential[0] == rid, 'No matching ephemeral inert supplier')
        credential = reg.runtime._credential[1]
        expected = {'Content-Type':'application/json'}
        expected['x-goog-api-key' if prof['auth_style']=='google_api_key' else 'Authorization'] = (
            credential if prof['auth_style']=='google_api_key' else 'Bearer '+credential)
        target = urlsplit(prof['endpoint'])
        p.require(claim['state']=='sent' and claim['account']==reg.plan['accounts'][row['kind']] and
                  obs['wire'] is None and method=='POST' and path==target.path and
                  type(headers) is dict and headers==expected and body==p.encoded(ctx['payload']).encode() and
                  claim['payload_sha256']==p.sha(ctx['payload']), 'Exact owned claim/account/transport bytes required')
        p.require(connection.observed_route == [{'host':target.hostname,'port':target.port or 443,
                  'timeout':op.policy.request_limits(reg.manifest,row)['timeout_seconds']}], 'Exact isolated observed route required')
        # A closed allowlist, not caller headers. No redirect/recipient rewrite.
        actual = {**headers, **request['headers_without_auth']}
        wire = {'method':method, 'path':path, 'profile':prof, 'body_base64':base64.b64encode(body).decode(),
                'body_sha256':hashlib.sha256(body).hexdigest(), 'headers_contract':'existing_secure_supplier_value_not_persisted',
                'account':claim['account'], 'settings_sha256':p.sha(reg.manifest['config']['adapter']),
                'plan_sha256':p.sha(reg.plan), 'source_sha256':p.sha(sources()),
                'quote_wire_version':VERSION, 'nonsecret_headers':deepcopy(request['headers_without_auth']),
                'quote_mode':request['mode'], 'quote_body_sha256':request['body_sha256']}
        obs['wire'] = wire; reg.event('wire_entered', rid, wire); reg.runtime._credential = None
        return reg.runtime.transport.connection_type.request(connection, method, path, body=body, headers=actual)

    def exchanges(folder, registration, coordinator):
        observed = old_exchanges(folder, registration, coordinator)
        if not selected(registration['plan']): return observed
        ensure(registration['plan'])
        for rid, obs in observed.items():
            claim = coordinator['tables']['requests'][rid]; role = registration['plan']['manifest']['rows'][claim['slot']]['kind']
            wire = obs['wire']
            if role not in MODES or wire is None: continue
            request = claim['context']['quote_request']
            p.require(wire['quote_wire_version']==VERSION and wire['nonsecret_headers']==facts['nonsecret_headers'][role] and
                      wire['nonsecret_headers']==request['headers_without_auth'] and wire['quote_mode']==MODES[role] and
                      wire['quote_body_sha256']==request['body_sha256'], 'Archived quote headers/mode/body drift')
        return observed

    with patch.object(op, 'sources', sources), patch.object(s, 'context', context), \
            patch.object(s, 'evaluate', evaluate), patch.object(s, 'validate', validate), \
            patch.object(op.Registry, 'capture_wire', capture), patch.object(archive, 'exchanges', exchanges):
        from tests.test_allowance_enforcement_v1 import install
        plan = deepcopy(env.plan); plan['sources_sha256'] = sources()
        plan['offline_quote_binding'] = facts; plan['manifest']['offline_quote_binding_version'] = VERSION
        install(env, plan)
        try: yield facts
        finally:
            p.require(not op._RUNNING and not op._MUTEX.locked(), 'Isolated runner must release runtime')
