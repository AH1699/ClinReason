"""Deterministic, offline evidence handoff. Not a grant or an installer.

The declared universe is explicit: the prior source register and its supplements,
the targeted producer relations, and the actual closed parent. Opaque records
remain exclusions; they are not silently reclassified as absent requests.
Nothing in this module reads credentials, creates a store or sends a request.
"""
from copy import deepcopy
import hashlib
import json
import sqlite3

from . import semantic_development_preflight_v1 as prep

p, op, semantic = prep.p, prep.op, prep.semantic
VERSION = 'semantic-offline-handoff-v1'
PRIOR = 'data/audit/semantic_scope_rehearsal_v1_verified.json'
PRIOR_SHA = '0184c5a3132fcd6b8c76038daa0cce740f99047c12a8ef75fe0edea90e16bdc0'
MAPPING = 'data/audit/semantic_producer_mapping_v1_readout.json'
SOURCES = 'data/audit/real_history_protocol_lookup_v1_sources.json'
SOURCES_SHA = '824d62710e903fdcb8717c5b470e98d3a8ba3d5708b8aae886709fbc979d5f55'
BLOCK_KEYS = ('blocked_logical', 'blocked_payload', 'blocked_semantic')


def read(root, path, digest):
    raw = op.owned._read_file(root, path)
    p.require(hashlib.sha256(raw).hexdigest() == digest, 'Handoff source changed: '+path)
    return op.owned.strict_json(raw, 64*1024*1024)


def public_inputs():
    prior = read(p.ROOT, PRIOR, PRIOR_SHA)
    pins = {**prior['protected_sha256'], **prior['artifact_sha256']}
    paths = (prep.FREEZE, MAPPING, 'data/audit/semantic_development_supplier_sources_v1.json', prep.PRICES)
    values = {name: read(p.ROOT, name, pins[name]) for name in paths}
    sources = read(p.ROOT, SOURCES, SOURCES_SHA)
    register = read(p.ROOT, prep.REGISTER, prep.REGISTER_SHA)
    proof = read(p.ROOT, op.owned.FINITE_HISTORY_PROOF, op.owned.FINITE_HISTORY_SHA)
    evidence = {name: read(p.ROOT, name, sha) for name, sha in proof['evidence_sha256'].items()}
    return {'prior_sha256': PRIOR_SHA, 'pins': {PRIOR: PRIOR_SHA, SOURCES: SOURCES_SHA,
            prep.REGISTER: prep.REGISTER_SHA, op.owned.FINITE_HISTORY_PROOF: op.owned.FINITE_HISTORY_SHA,
            **{n: pins[n] for n in paths}, **proof['evidence_sha256']},
            'values': values, 'sources': sources, 'register': register, 'proof': proof, 'evidence': evidence}


def simulation_markers(inputs):
    """Selected original ledger metadata only; filenames are NOT proof of mockness."""
    result = []
    for source in inputs['sources']['sources']:
        name = source['path']
        if source['kind'] != 'ledger' or not any(s in name for s in ('rehearsal-', 'repro-')):
            continue
        raw = op.owned._read_file(p.ROOT, name)
        p.require(hashlib.sha256(raw).hexdigest() == source['sha256'], 'Simulation ledger binding changed')
        path = p.ROOT/name
        with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1', uri=True) as db:
            db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
            marks = dict(db.execute("SELECT key,value FROM meta WHERE key IN ('runtime_mode','simulation_only','simulation','paid_admission')"))
        marks = {k: v if k == 'runtime_mode' and v == 'mock_http' else json.loads(v) for k, v in marks.items()}
        p.require(marks.get('runtime_mode') == 'mock_http' or marks.get('simulation_only') is True or
                  marks.get('simulation') is True and marks.get('paid_admission') is False,
                  'Exact rehearsal source lacks an explicit saved simulation marker: '+name)
        p.require(hashlib.sha256(op.owned._read_file(p.ROOT, name)).hexdigest() == source['sha256'],
                  'Simulation source changed during read')
        result.append({'source': name, 'source_sha256': source['sha256'], 'saved_markers': marks,
                       'meaning': 'saved simulation declaration; all inherited rows still excluded'})
    return result


def assemble(inputs, snapshot, parent, markers):
    """Pure assembly. The verifier independently rebuilds from pinned inputs.

    Deliberately not the runtime's scope_complete history schema: a consumer
    cannot turn this preparation artifact into installation by flipping a flag.
    """
    freeze = inputs['values'][prep.FREEZE]; mapping = inputs['values'][MAPPING]
    p.require(freeze['implementation_sha256'] == p.digest(p.ROOT/semantic.SELF) and
              freeze['candidate_instruction'] == semantic.INSTRUCTION and
              freeze['review_instruction_sha256'] == semantic.REVIEW_SHA,
              'Frozen implementation/protocol changed')
    sources = inputs['sources']['sources']; records = inputs['register']['records']
    p.require(len({r['record_id'] for r in records}) == len(records), 'Duplicate registered representation')
    p.require(semantic.frozen_parent(snapshot) == parent, 'Closed parent changed')
    blocked = {key: set(snapshot['metadata']['history'][key]) for key in BLOCK_KEYS}
    original = op.owned._finite_history_blocks(inputs['proof'], inputs['evidence'])
    p.require(all(original[k] <= blocked[k] for k in BLOCK_KEYS), 'Original exclusion omitted by parent')
    for r in snapshot['tables']['requests'].values():
        for k, field in zip(BLOCK_KEYS, ('logical', 'payload_sha256', 'semantic')):
            blocked[k].add(r[field])
    frozen_domains = {r['source']: r for r in mapping['known_frozen_domains']}
    p.require(set(frozen_domains) == {r['path'] for r in sources if r['kind'] == 'original_event_journal'},
              'Named original producer domain omitted')
    # Preserve the source register's full membership and qualifications. A
    # ledger/opaque representation is never promoted into a proven call path.
    universe = []
    for source in sources:
        members = [r for r in records if r['source'] == source['path']]
        p.require(source.get('request_records', len(members)) == len(members), 'Source membership changed')
        universe.append({'source': source['path'], 'kind': source['kind'], 'original_domain': source['domain'],
                         'source_record_sha256': p.sha(source), 'representations': len(members),
                         'membership_sha256': p.sha([r['record_id'] for r in members]),
                         'original_semantics_complete': source['request_semantics_complete'],
                         'frozen_producer_relation': deepcopy(frozen_domains.get(source['path']))})
    p.require(len(universe) == 50 and len(frozen_domains) == 19, 'Declared finite universe changed')
    accounts_source = inputs['values']['data/audit/semantic_development_supplier_sources_v1.json']
    models = {r: a['provider']+'::'+a['model'] for r, a in accounts_source.items()}
    p.require({r: {'provider': a['provider'], 'model': a['model']} for r, a in accounts_source.items()} ==
              freeze['model_roles'], 'Frozen role mapping changed')
    # The preparation freeze predates installation metadata: it has the exact
    # scenarios but no bound_evidence_sha256. Add that metadata in this NEW
    # handoff, never edit the freeze or change generation/input/billed limits.
    runtime_settings, settings_evidence = deepcopy(freeze['settings']), {}
    for role, settings in runtime_settings.items():
        evidence = settings.get('billed_output_basis') or {
            'interpretation': 'conservative_planning_scenario_not_provider_or_invoice_cap',
            'freeze_sha256': inputs['pins'][prep.FREEZE], 'role': role,
            'model': freeze['model_roles'][role], 'scenario': deepcopy(settings)}
        settings_evidence[role] = deepcopy(evidence)
        settings['bound_evidence_sha256'] = p.sha(evidence)
    accounts = {r: {k: a[k] for k in ('provider', 'model')} for r, a in accounts_source.items()}
    for r, a in accounts.items(): a['endpoint'] = accounts_source[r]['profile']['endpoint']
    minimal = {'manifest': {'semantic_task': freeze['task'], 'semantic_settings': freeze['settings']},
               'accounts': accounts, 'model_identities': models}
    candidate_sha = p.sha(semantic.context(minimal, {'kind': 'candidate'}, {})['payload'])
    return {
        'version': VERSION, 'status': 'source_bound_offline_handoff_not_installation',
        'scope': {'task_sha256': p.sha(freeze['task']), 'task': deepcopy(freeze['task']),
                  'protocol': semantic.VERSION, 'model_identities': models, 'parent_sha256': p.sha(parent),
                  'meaning': 'exact named saved project sources and producer relations; not arbitrary or global history'},
        'sources_sha256': deepcopy(inputs['pins']), 'producer_and_record_universe': universe,
        'relations': deepcopy(mapping), 'saved_simulation_markers': deepcopy(markers),
        'runtime_settings': runtime_settings, 'settings_evidence': settings_evidence,
        'retained_exclusions': {k: sorted(v) for k, v in blocked.items()},
        'closed_parent': deepcopy(parent),
        'request_state': {'candidate': {'payload_sha256': candidate_sha},
                          'review_google': {'payload': None, 'payload_sha256': None},
                          'review_minimax': {'payload': None, 'payload_sha256': None}},
        'required_send_checks': ['fresh closed-parent/accounting validation', 'exact installed scope and supplier',
                                 'current exclusions and consumed identities', 'actual answer-derived review payload',
                                 'actual input scenario fit', 'unexpired price/time contract'],
        'authority': {'real_registration': False, 'real_admission': False, 'history_clearance': False,
                      'global_history_complete': False, 'paid_calls_authorized_by_artifact': False},
        'cost': {'estimated_reserved_usd': snapshot['accounting']['combined_usd'],
                 'remaining_usd': op.policy.dollars(50000000-op.policy.ticks(snapshot['accounting']['combined_usd'])),
                 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'holds_released': False},
        'scores': {'historical_changed': False, 'adoption': False, 'overall': None, 'categories': None},
    }


def build():
    inputs = public_inputs(); snapshot, parent, _ = prep.parent_snapshot()
    return assemble(inputs, snapshot, parent, simulation_markers(inputs))


def verify(value):
    """No caller-provided true flag or self-hash can satisfy this check."""
    p.require(value == build(), 'Offline handoff differs from independently bound sources/closed parent')
    return {'verified': True, 'real_admission': False, 'paid_calls': 0}


def summary(value):
    return {'version': value['version'], 'status': value['status'],
            'task': value['scope']['task']['criterion_id'], 'sources': len(value['producer_and_record_universe']),
            'representations': sum(x['representations'] for x in value['producer_and_record_universe']),
            'simulation_sources': len(value['saved_simulation_markers']),
            'exclusions': {k: len(v) for k, v in value['retained_exclusions'].items()},
            'review_payloads_null': all(value['request_state'][r]['payload'] is None for r in semantic.ROLES[1:]),
            'cost': value['cost'], 'authority': value['authority']}


def binding(value):
    """Compact persisted binding; rebuild still verifies every complete set.

    The full canonical object is reproducible with build(), without embedding
    forty-six thousand inherited hashes again in another historical report.
    A binding is not accepted by trusting its own digest.
    """
    return {'version': VERSION+'-binding', 'full_contract_sha256': p.sha(value),
            'sources_sha256': value['sources_sha256'],
            'universe_sha256': p.sha(value['producer_and_record_universe']),
            'exclusion_sets_sha256': {k: p.sha(v) for k, v in value['retained_exclusions'].items()},
            'closed_parent_sha256': value['scope']['parent_sha256'],
            'runtime_settings': value['runtime_settings'], 'settings_evidence': value['settings_evidence'],
            'summary': summary(value)}


def verify_binding(value):
    p.require(value == binding(build()), 'Handoff binding differs from independently rebuilt full contract')
    return {'verified': True, 'real_admission': False}


if __name__ == '__main__':
    print(json.dumps(summary(build()), ensure_ascii=False, indent=2))
