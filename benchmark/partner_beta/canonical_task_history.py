"""Read-only substantive source inspection for the proposed M3 comparison.

This is NOT a grant, installer or declaration of global/unsent history. It joins
original requests, not merely current wrapper hashes. Unknown/opaque rows stay
excluded. The result identifies the remaining runtime integration explicitly.
No credential access, writable ledger, prior sealing script or provider call.
"""
from collections import Counter
import json
import sqlite3

from . import semantic_handoff_v1 as h
from . import semantic_scope_closure_v1 as closure
from . import submission_preview as preview
from scripts import beta

p = h.p
TASK = {'family_id': 'HC-MT-MEDSAFE-025', 'language': 'en', 'candidate': 'MiniMax-M3',
        'judge': 'gemini-3.8-flash'}
LEDGER = 'work/partner-beta-project-ledger-v3/aggregate.sqlite'


def evidence(record, suffix, *, transport=False):
    names = [n for n in record['evidence_sha256'] if n.endswith(suffix) and
             ('transport/' in n) == transport]
    p.require(len(names) == 1, 'Ambiguous original evidence: ' + record['record_id'])
    name = names[0]
    return h.read(p.ROOT, record['source'] + '/' + name, record['evidence_sha256'][name])


def journal_join(record, reservation, payload):
    """Pure original reservation/ID/model/payload join; no new-wire comparison."""
    i = record['identity']; row = reservation['row']
    p.require(row['id'] == i['job_id'] and i['family'] and i['family'] in row['id'].split('__') and
              row['kind'] == i['kind'] and payload['model'] == i['model'] and
              p.sha(payload) == record['canonical_payload_sha256'], 'Original journal join differs')
    # These journals are bound to other frozen families. A matching family
    # requires further inspection, regardless of model, state or payload shape.
    p.require(i['family'] != TASK['family_id'], 'Potential target-family journal; not cleared')
    return {'record_id': record['record_id'], 'family': i['family'], 'model': payload['model'],
            'kind': row['kind'], 'relation': 'other_original_family', 'still_excluded': True}


def bank_join(record, request, wire):
    i = record['identity']; row = request['row']; ctx = request['context']; payload = wire['payload']
    p.require(row['id'] == i['job_id'] and row['kind'] == i['kind'] and row['stage'] == i['stage'] and
              row['model'] == i['model'] == payload['model'] == ctx['model'] and ctx['payload'] == payload and
              p.sha(payload) == record['canonical_payload_sha256'] and
              i['family'] in row['cell_id'].split('__') and i['language'] in row['cell_id'].split('__'),
              'Original bank context/wire join differs')
    # Candidate model is part of the original cell, NOT the judge model.
    cell = row['cell_id'].split('__')
    p.require(len(cell) == 3 and cell[:2] == [i['family'], i['language']], 'Unknown original cell identity')
    same_case = cell[:2] == [TASK['family_id'], TASK['language']]
    p.require(not (same_case and cell[2] == TASK['candidate']), 'Consumed candidate/answer judgment; no resend')
    return {'record_id': record['record_id'], 'family': cell[0], 'language': cell[1],
            'candidate_model': cell[2], 'model': payload['model'], 'kind': row['kind'], 'stage': row['stage'],
            'state': record['original_state'], 'relation': 'different_candidate_on_same_case' if same_case else 'other_original_case',
            'still_excluded': True}


def judge_cases(inputs):
    # Reuse only exact original joins, not the old wrapper-nonmatch conclusion.
    joined, pins = closure.original_judges(inputs)
    receipt = h.read(p.ROOT, closure.RECEIPT, closure.RECEIPT_SHA)
    result = []
    for path, external in closure.JUDGES.items():
        meta, rows = closure.ledger(path, receipt['actual_ledger_inventory_sha256'][path])
        manifest = h.read(p.ROOT, external, pins[external]) if external else meta['registration']['plan']
        if external and 'registration' in meta:
            manifest = manifest['plan']
        for pos, rid, saved in rows:
            job = manifest['requests'][pos]; inner = json.loads(job['payload']['input'])
            packet = inner.get('case_packet', inner); case_id = packet['case_id']
            p.require(type(case_id) is str and case_id.startswith('HC-MT-') and
                      not case_id.startswith(TASK['family_id'] + '-'), 'Potential matching original judge case')
            original = next(r for r in joined if r['source'] == path and r['request_id'] == rid)
            result.append({'source': path, 'request_id': rid, 'case_id': case_id, 'state': saved['state'],
                           'payload_sha256': original['payload_sha256'], 'relation': 'other_original_case',
                           'still_excluded': True})
    return result, pins


def closed_overlay(inputs, *, current=True):
    closeout = beta.checked(beta.CLOSEOUT, beta.CLOSEOUT_SHA)
    digest = closeout['actual_ledger_sha256_before_and_after']
    ledger_path = LEDGER if current else 'data/fixtures/shared_operator_v1/accepted-source-minimax-review-v1-001/execution.sqlite'
    p.require(closeout['archive']['artifact_sha256']['execution.sqlite'] == digest, 'Closed parent archive differs')
    closure.mapping.pinned(ledger_path, digest)
    with sqlite3.connect((p.ROOT / ledger_path).as_uri() + '?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        units = {uid: json.loads(raw) for uid, raw in db.execute('SELECT id,data FROM units')}
        requests = [json.loads(raw) for raw, in db.execute('SELECT data FROM requests')]
        metadata = json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])
    closure.mapping.pinned(ledger_path, digest)
    p.require(len(units) == 3 and len(requests) == 4 and
              all(u['state'] in ('closed', 'closed_uncertain') and u['closure'] and
                  p.sha(u['plan']) == u['plan_sha256'] for u in units.values()), 'Closed parent changed')
    result = []
    for r in requests:
        unit = units[r['unit']]; m = unit['plan']['manifest']; ctx = r['context']
        family = (m['semantic_task']['criterion_id'].split('/')[0] if 'semantic_task' in m
                  else ctx['packet']['case_id'].rsplit('-', 1)[0])
        p.require(family.startswith('HC-MT-') and family != TASK['family_id'] and
                  r['state'] in ('accepted', 'rejected', 'unknown') and
                  p.sha(ctx['payload']) == r['payload_sha256'], 'Potentially matching/changed parent request')
        result.append({'request_id': r['id'], 'state': r['state'], 'family': family,
                       'semantic': r['semantic'], 'logical': r['logical'], 'payload_sha256': r['payload_sha256'],
                       'still_excluded': True})
    p.require(Counter(r['state'] for r in result) == {'accepted': 1, 'rejected': 2, 'unknown': 1},
              'Closed exclusions changed')
    original = h.op.owned._finite_history_blocks(inputs['proof'], inputs['evidence'])
    blocked = {k: set(metadata['history'][k]) for k in h.BLOCK_KEYS}
    p.require(all(original[k] <= blocked[k] for k in h.BLOCK_KEYS), 'Inherited exclusion omitted by parent')
    for r in requests:
        for k, field in zip(h.BLOCK_KEYS, ('logical', 'payload_sha256', 'semantic')):
            blocked[k].add(r[field])
    exclusions = {k: {'count': len(v), 'sha256': p.sha(sorted(v))} for k, v in blocked.items()}
    return result, {ledger_path: digest, beta.CLOSEOUT: beta.CLOSEOUT_SHA}, exclusions


def references(inputs, aliases, remaining):
    """Close reference relations without claiming opaque hashes were decoded."""
    records = inputs['register']['records']; sources = {s['path']: s for s in inputs['sources']['sources']}
    claims = {
        'work/finer-stage-v3-coordinator/claims.sqlite':
            ('9ad5c5cd-6b4b-445d-9805-30f35d316582', 'work/finer-stage-v3-coordinator/finer-execution.sqlite'),
        'work/saved-extension-v1-994c6dc0-1543-4f50-9371-29569368c0bf/claims.sqlite':
            ('994c6dc0-1543-4f50-9371-29569368c0bf', 'work/saved-extension-v1-994c6dc0-1543-4f50-9371-29569368c0bf/judge-execution.sqlite'),
        'work/saved-judge-v3-bccc8246-66ab-4898-8016-d198a37294b0/claims.sqlite':
            ('bccc8246-66ab-4898-8016-d198a37294b0', 'work/saved-judge-v3-bccc8246-66ab-4898-8016-d198a37294b0/judge-execution.sqlite')}
    accounting = {'work/partner-beta-gemini-v2/spending.sqlite', 'work/partner-beta-spending-v3/aggregate.sqlite',
                  'work/partner-beta-v2/breadth-001/exposure.sqlite', 'work/partner-beta-v1/budget.sqlite',
                  'work/partner-beta-v1/reference-002-forward-mock-v1/simulation-budget.sqlite'}
    # Only exact original producer hashes qualify, not a ledger's self-reference.
    captured = {r['canonical_payload_sha256'] for r in records if r['representation'] in
                ('original_journal_attempt', 'original_bank_attempt', 'initial_operational_attempt_partial_identity')}
    alias_ids = {a['record_id'] for a in aliases}; result = []
    for source in remaining:
        name = source['source']; src = sources[name]; rows = [r for r in records if r['source'] == name]
        if name in claims:
            uid, execution = claims[name]; closure.mapping.pinned(name, src['sha256'])
            with sqlite3.connect((p.ROOT / name).as_uri() + '?mode=ro&immutable=1', uri=True) as db:
                db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
                saved = list(db.execute('SELECT unit_id,request_id,logical_id,payload_sha256,state FROM claims'))
            closure.mapping.pinned(name, src['sha256'])
            p.require(len(rows) == len(saved) == 1 and saved[0][0] == uid == rows[0]['original_identity']['unit_id'] and
                      saved[0][1] == rows[0]['evidence']['row_id'] and
                      saved[0][2] == rows[0]['original_identity']['logical_id'] and
                      saved[0][3] == rows[0]['original_payload_hash'], 'Original unit claim changed')
            meta, _ = closure.ledger(execution, sources[execution]['sha256'])
            p.require(meta['closed'] is True, 'Referenced original execution not closed')
            relation = 'original_unit_claim_to_checked_closed_judge_execution_not_a_candidate_call'
        elif name in accounting:
            closure.mapping.pinned(name, src['sha256'])
            p.require(all(r['representation'] == 'opaque_exclusion' or r.get('original_payload_hash') in captured or
                          r['record_id'] in alias_ids for r in rows), 'Unbound accounting reference: ' + name)
            relation = 'captured_request_hashes_exact_declaration_aliases_and_retained_opaque_blocks'
        elif name == 'work/partner-beta-v1/reference-002-forward-live-v1':
            declarations = inputs['evidence']['data/audit/forward_bank_binding_v1_readout.json']['original_declarations']
            p.require(len(rows) == len(declarations) == 5 and
                      {r['record_id'] for r in rows} == {r['record_id'] for r in declarations}, 'Declaration membership changed')
            manifest = h.read(p.ROOT, name + '/manifest.json', declarations[0]['evidence_sha256']['manifest.json'])
            for r in declarations:
                p.require(r['identity']['family'] == 'HC-MT-MEDSAFE-013' and
                          any(row['id'] == r['identity']['job_id'] for row in manifest['rows']), 'Unbound original declaration')
            relation = 'original_other_family_declarations_still_blocked_not_newly_unsent'
        elif src['kind'] == 'inherited_opaque_exclusions' and not rows:
            closure.mapping.pinned(name, src['sha256'])
            relation = 'original_opaque_block_source_retained_by_current_parent'
        else:
            raise ValueError('Unresolved source relation: ' + name)
        result.append({**source, 'relation': relation, 'still_excluded': True})
    p.require(len(result) == 10, 'Reference source universe changed')
    return result


def inspect(*, current=True):
    inputs = h.public_inputs(); records = inputs['register']['records']; entry = preview.catalog()[TASK['family_id']]
    p.require(len(inputs['sources']['sources']) == 50 and len(records) == 8177 and
              len({r['record_id'] for r in records}) == len(records), 'Finite source membership changed')
    for src in inputs['sources']['sources']:
        if 'request_records' in src:
            p.require(src['request_records'] == sum(r['source'] == src['path'] for r in records), 'Source membership changed')
    journals, banks, partial = [], [], []
    for r in records:
        if r['representation'] == 'original_journal_attempt':
            journals.append(journal_join(r, evidence(r, '/reservation.json'), evidence(r, '/payload.json')))
        elif r['representation'] == 'original_bank_attempt':
            banks.append(bank_join(r, evidence(r, '/request.json'), evidence(r, '/request.json', transport=True)))
        elif r['representation'] == 'initial_operational_attempt_partial_identity':
            payload = evidence(r, 'request.json', transport=True)['payload']
            p.require(payload['model'] == r['identity']['model'] == 'MiniMax-M3.1-Flash' and
                      p.sha(payload) == r['canonical_payload_sha256'], 'Original partial-identity model differs')
            partial.append({'record_id': r['record_id'], 'model': payload['model'],
                            'relation': 'different_original_model_not_unsent', 'still_excluded': True})
    p.require((len(journals), len(banks), len(partial)) == (2619, 319, 1), 'Original producer membership changed')
    judges, judge_pins = judge_cases(inputs)
    markers = h.simulation_markers(inputs); aliases = closure.forward_aliases(inputs)
    legacy = closure.mapping.legacy_join(records)
    legacy_records = [r for r in records if r['source'] == legacy['source']]
    p.require(len(legacy_records) == 246 and all(
        (r['identity'].get('provider'), r['identity'].get('model')) in {
            ('google-gemini', 'gemini-3.8-flash'), ('xai-grok', 'grok-4.7'),
            ('local', 'mock-judge'), ('local', 'mock-candidate')} for r in legacy_records),
        'Unresolved legacy model scope')
    p.require(all(not r['case_id'].startswith(TASK['family_id']) for r in legacy['rows']), 'Potential matching legacy judge')
    overlay, overlay_pins, exclusions = closed_overlay(inputs, current=current)
    # Non-producer accounting/opaque sources are reported, not erased or
    # promoted into proof of absent requests. Runtime still must carry them all.
    checked_sources = {r['source'] for r in records if r['representation'] in
        ('original_journal_attempt', 'original_bank_attempt', 'initial_operational_attempt_partial_identity')}
    checked_sources |= set(closure.JUDGES) | {m['source'] for m in markers} | {legacy['source']}
    remaining = [{'source': src['path'], 'kind': src['kind'],
                  'representations': sum(r['source'] == src['path'] for r in records),
                  'source_record_sha256': p.sha(src)} for src in inputs['sources']['sources']
                 if src['path'] not in checked_sources]
    reference_relations = references(inputs, aliases, remaining)
    p.require(len(checked_sources) + len(reference_relations) == 50, 'Uncovered source')
    same_case = [r for r in banks if r['relation'] == 'different_candidate_on_same_case']
    return {'task': {**TASK, 'case_hash': entry['binding']['case_hashes']['en']},
            'status': 'original_producers_checked_not_runtime_clearance',
            'pins': {**inputs['pins'], **judge_pins, **overlay_pins},
            'original_journals': journals, 'original_banks': banks, 'partial_identity': partial,
            'original_judges': judges, 'legacy_contexts': legacy['rows'], 'closed_overlay': overlay,
            'saved_simulation_markers': markers, 'forward_aliases': aliases,
            'same_case_prior_comparison': same_case, 'reference_relations': reference_relations,
            'unclosed_source_relations': [], 'retained_exclusions': exclusions,
            'declared_sources': len(inputs['sources']['sources']), 'registered_representations': len(records),
            'checked_producer_sources': len(checked_sources), 'retained_opaque_representations':
                sum(r['representation'] == 'opaque_exclusion' for r in records),
            'finite_source_relations_checked': True,
            'global_history_complete': False, 'scope_complete': False, 'live_admission': False,
            'no_match_means_unsent': False, 'provider_calls': 0, 'new_reservations_usd': '0.000000',
            'historical_scores_changed': False,
            'remaining_work': ['Bind this exact finite source result and all retained exclusions into runtime admission.',
                'Integrate the current closed-parent plans with their original codecs and atomic allowance checks.',
                'Bind a real installation, current published prices and exact account routes; no paid admission here.']}


def summary(value):
    return {k: value[k] for k in ('task', 'status', 'declared_sources', 'registered_representations',
        'checked_producer_sources', 'retained_opaque_representations', 'finite_source_relations_checked',
        'retained_exclusions', 'scope_complete', 'live_admission',
        'remaining_work')} | {'original_journal_joins': len(value['original_journals']),
        'bank_joins': len(value['original_banks']), 'judge_joins': len(value['original_judges']),
        'closed_overlay_requests': len(value['closed_overlay']),
        'same_case_prior_comparison': value['same_case_prior_comparison'],
        'reference_relation_sources': len(value['reference_relations']),
        'unclosed_source_relations': value['unclosed_source_relations']}


if __name__ == '__main__':
    print(json.dumps(summary(inspect()), ensure_ascii=False, indent=2))
