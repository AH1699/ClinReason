"""Exact finite producer closure for the prepared semantic development unit.

Read-only. No private/global inventory, credential access, admission or sender.
Unlike a caller-supplied completeness flag, the result is rebuilt from original
source-bound ledgers, request manifests, declarations and constructor evidence.
Opaque exclusions remain blocked; they are not asserted to be unsent.
"""
from collections import Counter
from copy import deepcopy
import hashlib
import json
import sqlite3

from . import semantic_handoff_v1 as h
from scripts import semantic_producer_mapping_v1 as mapping

p, op, s = h.p, h.op, h.semantic
VERSION = 'semantic-finite-producer-closure-v1'
SELF = 'benchmark/partner_beta/semantic_scope_closure_v1.py'
RECEIPT = 'data/audit/saved_extension_report_v2_verified.json'
RECEIPT_SHA = '1b88f807b89d8c07088b530a4e58946c29286730bda3e92edfe1275bbb25892d'
JUDGES = {
    'work/finer-anchor-pilot-v1/exposure.sqlite': 'data/audit/finer_anchor_pilot_v1_manifest.json',
    'work/finer-representation-v2/exposure.sqlite': 'data/audit/finer_representation_v2_execution_manifest.json',
    'work/finer-stage-v3-coordinator/finer-execution.sqlite': 'data/proposals/finer_stage_v3_validation_plan_v1.json',
    'work/saved-extension-v1-994c6dc0-1543-4f50-9371-29569368c0bf/judge-execution.sqlite': None,
    'work/saved-judge-v3-bccc8246-66ab-4898-8016-d198a37294b0/judge-execution.sqlite': None,
}


def ledger(path, digest):
    """Only these five public benchmark ledgers; never execute saved code."""
    p.require(path in JUDGES, 'Unscoped ledger lookup')
    mapping.pinned(path, digest)
    with sqlite3.connect((p.ROOT/path).as_uri()+'?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        meta = json.loads(db.execute("SELECT value FROM meta WHERE key='unit'").fetchone()[0])
        rows = [(pos, rid, json.loads(data)) for pos, rid, data in db.execute('SELECT pos,id,data FROM requests ORDER BY pos')]
    mapping.pinned(path, digest)
    return meta, rows


def join_requests(path, meta, rows, manifest, registered):
    """Pure exact-position/ID/hash join, including rejected/UNKNOWN outcomes."""
    requests = manifest['requests']
    p.require(meta['closed'] is True and len({r[1] for r in rows}) == len(rows), 'Closed unique original rows required')
    p.require({r[1] for r in rows} == {r['evidence']['row_id'] for r in registered}, 'Ledger/register membership changed')
    result = []
    for pos, rid, row in rows:
        p.require(type(pos) is int and 0 <= pos < len(requests), 'Original request position missing')
        job = requests[pos]; payload = job['payload']
        expected_id = job.get('request_id', job.get('prospective_request_id'))
        if expected_id is None:
            expected_id = job.get('id')
        p.require(expected_id == rid == row['id'] and row['position'] == pos and
                  row['payload_sha256'] == job['payload_sha256'] == p.sha(payload), 'Original request ID/payload join differs')
        p.require(payload['model'] == 'gemini-3.8-flash' and 'response_format' in payload and
                  set(payload) != mapping.GOOGLE_KEYS, 'Potentially matching saved review producer')
        result.append({'source': path, 'position': pos, 'request_id': rid,
                       'payload_sha256': row['payload_sha256'], 'state': row['state'],
                       'keys': sorted(payload), 'relation': 'exact_original_envelope_nonmatch',
                       'eligibility': 'unchanged_blocked'})
    return result


def original_judges(inputs):
    receipt = h.read(p.ROOT, RECEIPT, RECEIPT_SHA)
    pins = receipt['inherited_protected_sha256']; inventory = receipt['actual_ledger_inventory_sha256']
    result, sources = [], {RECEIPT: RECEIPT_SHA}
    for path, external in JUDGES.items():
        digest = inventory[path]; sources[path] = digest
        meta, rows = ledger(path, digest)
        registered = [r for r in inputs['register']['records'] if r['source'] == path]
        if external:
            manifest = h.read(p.ROOT, external, pins[external]); sources[external] = pins[external]
            if 'registration' in meta:
                p.require(meta['registration']['plan_sha256'] == pins[external], 'Original plan registration differs')
                manifest = manifest['plan']
                p.require(meta['manifest_sha256'] == p.sha(manifest), 'Original embedded plan binding differs')
            else:
                p.require(meta['admission']['manifest_sha256'] == pins[external] and
                          meta['manifest_sha256'] == p.sha(manifest),
                          'Original manifest admission differs')
        else:
            registration = meta['registration']; manifest = registration['plan']
            p.require(meta['registration_sha256'] == p.sha(registration) and
                      meta['manifest_sha256'] == p.sha(manifest), 'Original embedded registration changed')
        result.extend(join_requests(path, meta, rows, manifest, registered))
    p.require(len(result) == 57, 'Original five-ledger membership changed')
    return result, sources


def forward_aliases(inputs):
    """Known declaration IDs, not speculative hashes/aliases or unsent proof."""
    value = inputs['evidence']['data/audit/forward_bank_binding_v1_readout.json']
    declarations = value['original_declarations']
    # Original forward.identity contract, NOT the later policy.logical_id.
    # File identity, canonical payload and logical-ID hashes are separate.
    first = declarations[0]
    manifest = h.read(p.ROOT, first['source']+'/manifest.json', first['evidence_sha256']['manifest.json'])
    pins = manifest['source_sha256']
    producer = 'benchmark/partner_beta/forward_mock.py'
    raw = mapping.pinned(producer, pins[producer]).decode()
    p.require("sha({'run_manifest': imported.MANIFEST_HASH, 'job_id': row['id']})" in raw,
              'Original forward identity contract changed')
    lookup = {p.sha({'run_manifest': manifest['original_manifest_sha256'], 'job_id': r['identity']['job_id']}): r
              for r in declarations}
    paths = ('work/partner-beta-v1/budget.sqlite',
             'work/partner-beta-v1/reference-002-forward-mock-v1/simulation-budget.sqlite')
    result = []
    known = {r.get('canonical_payload_sha256') for r in inputs['register']['records']
             if r.get('canonical_payload_sha256')}
    for r in inputs['register']['records']:
        if r['source'] not in paths or r.get('original_payload_hash') in known:
            continue
        rid = r['evidence']['row_id']; original = lookup.get(rid)
        p.require(original is not None and original['identity']['family'] == 'HC-MT-MEDSAFE-013' and
                  original['identity']['stage'] == 'update', 'Unresolved potentially matching ledger reference: '+r['record_id'])
        result.append({'record_id': r['record_id'], 'original_declaration': original['record_id'],
                       'family': original['identity']['family'], 'stage': original['identity']['stage'],
                       'relation': 'different_declared_context_not_unsent_or_payload_reconstruction',
                       'eligibility': 'unchanged_blocked'})
    p.require(len(result) == 4, 'Forward reference membership changed')
    return result


def assemble(inputs, handoff, producers, judges, aliases, extra_pins):
    """Require a named relation for every member of the finite source universe."""
    s.definition(handoff['scope']['task'])
    p.require(handoff['scope']['task']['criterion_id'] == 'HC-MT-MEDSAFE-019/initial/3' and
              handoff['scope']['task']['language'] == 'en', 'Only the prepared task is covered')
    p.require(len(producers['exact_captured_bank_requests']) == 320 and len(judges) == 57 and len(aliases) == 4,
              'Missing exact original relations')
    p.require(all(r['relation'] == 'exact_original_envelope_nonmatch' for r in judges), 'Unresolved original judge')
    frozen = {r['source'] for r in producers['known_frozen_domains']}
    banks = {r['source'] for r in producers['exact_captured_bank_requests']}
    simulations = {r['source'] for r in handoff['saved_simulation_markers']}
    claims = {
        'work/finer-stage-v3-coordinator/claims.sqlite': 'work/finer-stage-v3-coordinator/finer-execution.sqlite',
        'work/saved-extension-v1-994c6dc0-1543-4f50-9371-29569368c0bf/claims.sqlite':
            'work/saved-extension-v1-994c6dc0-1543-4f50-9371-29569368c0bf/judge-execution.sqlite',
        'work/saved-judge-v3-bccc8246-66ab-4898-8016-d198a37294b0/claims.sqlite':
            'work/saved-judge-v3-bccc8246-66ab-4898-8016-d198a37294b0/judge-execution.sqlite'}
    accounting = {'work/partner-beta-gemini-v2/spending.sqlite', 'work/partner-beta-spending-v3/aggregate.sqlite',
                  'work/partner-beta-v2/breadth-001/exposure.sqlite', 'work/partner-beta-v1/budget.sqlite',
                  'work/partner-beta-v1/reference-002-forward-mock-v1/simulation-budget.sqlite'}
    captured_hashes = {r.get('canonical_payload_sha256') for r in inputs['register']['records']
                       if r.get('canonical_payload_sha256')}
    alias_ids = {r['record_id'] for r in aliases}
    closure = []
    for src in inputs['sources']['sources']:
        name = src['path']; rows = [r for r in inputs['register']['records'] if r['source'] == name]
        if name in frozen:
            reason = 'authenticated_frozen_constructor_domain_and_role_specific_wrapper_relation'
        elif name in banks:
            reason = 'exact_captured_original_request_envelopes'
        elif name in JUDGES:
            p.require(len([r for r in judges if r['source'] == name]) == len(rows), 'Original judge coverage gap')
            reason = 'exact_original_ledger_manifest_ID_position_payload_join'
        elif name in simulations:
            reason = 'explicit_original_simulation_marker_retaining_all_blocks'
        elif name in claims:
            p.require(len(rows) == 1 and rows[0]['original_identity']['unit_id'] in {
                '9ad5c5cd-6b4b-445d-9805-30f35d316582', '994c6dc0-1543-4f50-9371-29569368c0bf',
                'bccc8246-66ab-4898-8016-d198a37294b0'}, 'Unbound closed unit claim')
            reason = 'closed_unit_accounting_reference_to_exact_joined_execution_ledger'
        elif name in accounting:
            p.require(all(r['representation'] == 'opaque_exclusion' or r.get('original_payload_hash') in captured_hashes
                          or r['record_id'] in alias_ids for r in rows), 'Unbound accounting reference: '+name)
            reason = 'retained_accounting_hash_references_and_exact_declarations_not_new_execution_producers'
        elif name == 'work/benchmark.sqlite3':
            p.require(len(producers['legacy_relevant_context_join']['rows']) == 24 and all(
                (r['identity'].get('provider'), r['identity'].get('model')) in {
                    ('google-gemini','gemini-3.8-flash'), ('xai-grok','grok-4.7'),
                    ('local','mock-judge'), ('local','mock-candidate')} for r in rows), 'Unresolved legacy model scope')
            reason = 'exact_24_Google_context_joins_other_models_outside_requested_roles'
        elif name == 'work/partner-beta-v1/reference-002-forward-live-v1':
            p.require(len(rows) == 5, 'Forward declaration membership changed')
            reason = 'authenticated_closed_MEDSAFE013_declarations_retained_not_reexecuted'
        elif src['kind'] == 'inherited_opaque_exclusions' and not rows:
            reason = 'inherited_block_sets_preserved_not_global_semantics'
        else:
            raise ValueError('No finite producer relation for '+name)
        closure.append({'source': name, 'representations': len(rows), 'relation': reason,
                        'membership_sha256': p.sha([r['record_id'] for r in rows])})
    p.require(len(closure) == 50 and sum(r['representations'] for r in closure) == 8177, 'Finite source universe drift')
    return {'version': VERSION, 'scope': deepcopy(handoff['scope']), 'source_closure': closure,
            'exact_original_judge_joins': judges, 'forward_declaration_joins': aliases,
            'source_sha256': {**handoff['sources_sha256'], **producers['source_sha256'], **extra_pins},
            'handoff_sha256': p.sha(handoff), 'recomputed_mapping_sha256': p.sha(producers),
            'exclusion_sets_sha256': {k: p.sha(v) for k, v in handoff['retained_exclusions'].items()},
            'scope_complete': True, 'global_complete': False, 'real_admission': False,
            'meaning': 'Only the named authenticated producer universe and this exact substantive protocol. '
                'No historical exclusion is cleared; no unknown delivery is declared unsent. '
                'Current claim/send checks remain required for each new answer-derived request.'}


def build():
    inputs = h.public_inputs(); snap, parent, _ = h.prep.parent_snapshot()
    handoff = h.assemble(inputs, snap, parent, h.simulation_markers(inputs))
    producers = mapping.build(); judges, pins = original_judges(inputs)
    proof = assemble(inputs, handoff, producers, judges, forward_aliases(inputs), pins)
    return proof, handoff


def history(proof, handoff, proof_ref):
    p.require(proof['scope_complete'] is True and proof['handoff_sha256'] == p.sha(handoff), 'Unbound closure')
    return {'version': s.VERSION,
            'scope': {k: handoff['scope'][k] for k in ('task_sha256','protocol','model_identities','parent_sha256')},
            'global_complete': False, 'scope_complete': True,
            'sources_sha256': {proof_ref['path']: proof_ref['sha256']},
            **deepcopy(handoff['retained_exclusions'])}


if __name__ == '__main__':
    value, _ = build()
    print(json.dumps({'version': VERSION, 'sources': len(value['source_closure']),
                      'exact_original_judge_joins': len(value['exact_original_judge_joins']),
                      'relations': dict(Counter(r['relation'] for r in value['source_closure'])),
                      'scope_complete': value['scope_complete'], 'real_admission': False}, indent=2))
