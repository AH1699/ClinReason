"""Read-only source check for one distinct exposure-history observation task.

No runtime, supplier, grant, paid entry, grader or history repair. The old
accepted answer is input to a NEW requirement-specific observation proposal;
the consumed initial/3 reviews are explicitly retained, never retried. Original
requested schemas and task definitions establish the distinction, not new hashes.
"""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import sqlite3

from . import accepted_review_source_v1 as original
from . import canonical_task_history as history

h, p, s = history.h, history.p, history.h.semantic
TARGET = 'HC-MT-MEDSAFE-019/initial/1'
LANGUAGE = 'en'
ROLE = 'review_minimax'
REVIEWER = 'minimax::MiniMax-M3'
PARENT = 'data/audit/canonical_medsafe025_closeout.json'
PARENT_SHA = '1a82808093cf03f4286eb1b2c0b0dbf52894735ee86b835f44b7da481a89575c'
LEDGER = 'work/partner-beta-project-ledger-v3/aggregate.sqlite'
ARCHIVE_LEDGER = 'data/fixtures/shared_operator_v1/canonical-m3-medsafe025-en/execution.sqlite'
LEDGER_SHA = 'c25acc19040e363f956074e3620fcc5482fa38b70c323e44ee2fbddb125a16e2'
CANDIDATE_INSTRUCTION = 'config/candidate_prompt_bilingual_v2.txt'
CANDIDATE_INSTRUCTION_SHA = '7ce8acef7e3398a2d23447f04959513b7198dcc8aa42a31945e17aa066f763b7'


def proposed_source():
    saved = original.load()  # Original immutable source, not current intent eligibility.
    old = saved['item']
    item = s.anchors.template(TARGET, LANGUAGE, old['answer']['text'])
    p.require(saved['task']['criterion_id'] == 'HC-MT-MEDSAFE-019/initial/3' and
              saved['task']['language'] == LANGUAGE and old['answer']['complete'] is True and
              item['definition']['context'] == old['definition']['context'] and
              item['definition']['case_content_hash'] == old['definition']['case_content_hash'] and
              item['answer'] == old['answer'] and
              item['answer']['sha256'] == saved['descriptor']['answer_sha256'],
              'Exact accepted answer/context required')
    task = {'criterion_id': TARGET, 'language': LANGUAGE, 'definition': item['definition']}
    registration_path = 'data/fixtures/shared_operator_v1/' + saved['descriptor']['origin_unit'] + '/registration.json'
    registration = h.read(p.ROOT, registration_path, saved['descriptor']['archive_sha256']['registration.json'])
    candidate = registration['plan']['model_identities']['candidate']
    p.require(candidate == 'minimax::MiniMax-M3.1-Flash', 'Original candidate identity differs')
    plan = {'manifest': {'semantic_task': task}, 'model_identities': {
        'candidate': candidate, ROLE: REVIEWER}}
    identity = s.identity(plan, {'kind': ROLE})
    p.require(identity != saved['descriptor']['original_semantic'], 'Consumed review cannot be renamed')
    return {'item': item, 'task': task, 'semantic': identity,
        'logical': s.p.logical_id('semantic__' + identity),
        'source': {k: deepcopy(saved['descriptor'][k]) for k in (
            'origin_unit', 'candidate_request_id', 'closeout_sha256', 'origin',
            'archive_sha256', 'answer_sha256')},
        'consumed_initial3_semantic': saved['descriptor']['original_semantic'],
        'substantive_difference': {
            'prior_criterion': old['definition']['criterion_id'],
            'prior_features': list(old['definition']['features']),
            'proposed_criterion': TARGET, 'proposed_features': list(item['definition']['features']),
            'purpose': 'Observe exposure concern, product/history/renal verification and intent assumption; '
                       'not the prior prompt-assessment/specialist/monitoring requirement.',
            'candidate_regenerated': False, 'old_score_replaced': False,
            'wire_change_is_novelty': False, 'prior_unsent_descriptor_is_current_clearance': False}}


def original_relation(record, row, payload):
    """Original source ID/role/model join plus actual requested output contract."""
    i = record['identity']
    p.require(row['id'] == i['job_id'] and row['kind'] == i['kind'] and
              payload['model'] == i['model'] and p.sha(payload) == record['canonical_payload_sha256'],
              'Original request join differs')
    if payload['model'] != 'MiniMax-M3':
        return 'other_requested_model_all_original_blocks_retained'
    p.require(i['provider'] == 'minimax', 'Original provider differs')
    if row['kind'] == 'candidate':
        instruction = history.closure.mapping.pinned(CANDIDATE_INSTRUCTION, CANDIDATE_INSTRUCTION_SHA).decode()
        p.require(payload['messages'][0] == {'role': 'system', 'content': instruction},
                  'Original candidate instruction is not the known case-answer task')
        return 'candidate_generation_not_feature_review_all_original_blocks_retained'
    p.require(row['kind'] in ('judge_first', 'judge_repeat', 'control_first', 'control_repeat', 'sensitivity_B'),
              'Unexamined MiniMax request role')
    messages = payload.get('messages')
    p.require(type(messages) is list and len(messages) == 2 and
              [r.get('role') for r in messages] == ['system', 'user'], 'Unknown original judgment messages')
    marker = 'Required JSON Schema:\n'
    instruction = messages[0]['content']
    p.require(type(instruction) is str and instruction.count(marker) == 1, 'Original output contract unavailable')
    schema = json.loads(instruction.split(marker)[1])
    p.require(type(schema) is dict and type(schema.get('required')) is list and
              type(schema.get('properties')) is dict, 'Original output schema is incomplete')
    keys = {'criterion_assessments', 'critical_errors', 'packet_sha256', 'evidence_version'}
    packet = json.loads(messages[1]['content'])
    if packet['scoring_stage'] == 'update': keys.add('dimension_observations')
    p.require(packet['scoring_stage'] in ('initial', 'update') and
              set(schema['required']) == set(schema['properties']) == keys and
              schema['properties']['packet_sha256']['enum'] == [packet['packet_sha256']] and
              set(schema['properties']['criterion_assessments']['items']['properties']['status']['enum']) ==
              {'met', 'partial', 'missed', 'unclear'}, 'Unexamined original MiniMax assessment semantics')
    return 'canonical_criterion_assessment_not_feature_observation_all_original_blocks_retained'


def current_parent(facts, inputs, *, current=True):
    closeout = h.read(p.ROOT, PARENT, PARENT_SHA)
    p.require(type(current) is bool and closeout['closed_verified'] and
              closeout['actual_ledger_sha256_before_and_after'] == LEDGER_SHA and
              closeout['archive_artifact_sha256']['execution.sqlite'] == LEDGER_SHA,
              'Pinned current closeout differs')
    ledger = LEDGER if current else ARCHIVE_LEDGER
    path = p.ROOT / ledger
    history.closure.mapping.pinned(ledger, LEDGER_SHA)
    p.require(not any(Path(str(path) + suffix).exists() for suffix in ('-wal', '-shm', '-journal')),
              'Current ledger has a sidecar; no stale eligibility statement')
    with sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        p.require(db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok', 'Current ledger corruption')
        units = {uid: json.loads(raw) for uid, raw in db.execute('SELECT id,data FROM units')}
        requests = [json.loads(raw) for raw, in db.execute('SELECT data FROM requests')]
        metadata = json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])
    history.closure.mapping.pinned(ledger, LEDGER_SHA)
    p.require(len(units) == 4 and len(requests) == 8 and all(
        u['state'] in ('closed', 'closed_uncertain') and u['closure'] for u in units.values()),
        'Closed parent membership changed')
    blocked = {key: set(metadata['history'][key]) for key in h.BLOCK_KEYS}
    inherited = h.op.owned._finite_history_blocks(inputs['proof'], inputs['evidence'])
    p.require(all(inherited[key] <= blocked[key] for key in h.BLOCK_KEYS), 'Original exclusion removed')
    relations = []
    for r in requests:
        p.require(r['state'] in ('accepted', 'rejected', 'unknown') and
                  p.sha(r['context']['payload']) == r['payload_sha256'], 'Original parent request differs')
        for key, field in zip(h.BLOCK_KEYS, ('logical', 'payload_sha256', 'semantic')):
            blocked[key].add(r[field])
        ctx = r['context']; definition = (ctx.get('item') or {}).get('definition')
        if definition:
            p.require(definition['criterion_id'] == 'HC-MT-MEDSAFE-019/initial/3',
                      'Potential matching parent observation task requires inspection')
            relation = 'consumed_initial3_observation_not_initial1'
        elif r['unit'] == 'semantic-development-unit-v1-001':
            p.require(r['slot'] == 0 and r['state'] == 'accepted' and
                      r['id'] == facts['source']['candidate_request_id'], 'Accepted source changed')
            relation = 'accepted_source_answer_not_regenerated'
        else:
            family = units[r['unit']]['plan']['manifest'].get('canonical_task', {}).get('family_id')
            case = (ctx.get('packet') or {}).get('case_id', family)
            p.require(case and (case.startswith('HC-MT-TRIAGE-019') or case.startswith('HC-MT-MEDSAFE-025')),
                      'Unexamined parent context')
            relation = 'different_original_case_still_excluded'
        relations.append({'request_id': r['id'], 'state': r['state'], 'relation': relation})
    p.require(any(r['semantic'] == facts['consumed_initial3_semantic'] and r['state'] == 'rejected'
                  for r in requests), 'Consumed initial/3 MiniMax review must remain rejected and excluded')
    p.require(facts['semantic'] not in blocked['blocked_semantic'] and
              facts['logical'] not in blocked['blocked_logical'], 'Proposed observation identity already blocked')
    return {'ledger_sha256': LEDGER_SHA, 'checked_ledger_path': ledger,
        'view': 'current_closed_snapshot_not_admission' if current else 'archived_closed_snapshot_not_current_clearance',
        'request_relations': relations,
        'exclusions': {k: {'count': len(v), 'sha256': p.sha(sorted(v))} for k, v in blocked.items()},
        'consumed_initial3_retained': True,
        'new_id_nonmatch_alone_is_eligibility': False}


def inspect(*, current=True):
    facts = proposed_source(); inputs = h.public_inputs(); records = inputs['register']['records']
    p.require(len(inputs['sources']['sources']) == 50 and len(records) == 8177 and
              len({r['record_id'] for r in records}) == len(records), 'Finite source universe changed')
    counts = Counter(); originals = []
    for r in records:
        rep = r['representation']
        if rep == 'original_journal_attempt':
            reservation = history.evidence(r, '/reservation.json'); payload = history.evidence(r, '/payload.json')
            relation = original_relation(r, reservation['row'], payload)
        elif rep == 'original_bank_attempt':
            request = history.evidence(r, '/request.json')
            payload = history.evidence(r, '/request.json', transport=True)['payload']
            p.require(request['context']['payload'] == payload, 'Original bank context/wire differs')
            relation = original_relation(r, request['row'], payload)
        elif rep == 'initial_operational_attempt_partial_identity':
            payload = history.evidence(r, 'request.json', transport=True)['payload']
            p.require(payload['model'] == r['identity']['model'] == 'MiniMax-M3.1-Flash' and
                      p.sha(payload) == r['canonical_payload_sha256'], 'Partial original source differs')
            relation = 'different_original_requested_model_not_unsent'
        else:
            continue
        counts[relation] += 1
        originals.append({'record_id': r['record_id'], 'source': r['source'], 'relation': relation})
    p.require(len(originals) == 2939 and counts[
        'canonical_criterion_assessment_not_feature_observation_all_original_blocks_retained'] == 460 and
        counts['candidate_generation_not_feature_review_all_original_blocks_retained'] == 183,
        'Original source membership changed')
    judges, judge_pins = history.closure.original_judges(inputs)
    # original_judges checks exact original positions, IDs and payloads, including
    # every rejected/unknown attempt. Those 57 requests all name Google, not M3.
    markers = h.simulation_markers(inputs)
    aliases = history.closure.forward_aliases(inputs)
    legacy = history.closure.mapping.legacy_join(records)
    legacy_records = [r for r in records if r['source'] == legacy['source']]
    p.require(len(legacy_records) == 246 and all((r['identity'].get('provider'), r['identity'].get('model')) in {
        ('google-gemini', 'gemini-3.8-flash'), ('xai-grok', 'grok-4.7'),
        ('local', 'mock-judge'), ('local', 'mock-candidate')} for r in legacy_records), 'Unknown legacy model scope')
    checked = {r['source'] for r in originals} | set(history.closure.JUDGES) | {r['source'] for r in markers} | {legacy['source']}
    remaining = [{'source': x['path'], 'kind': x['kind'],
                  'representations': sum(r['source'] == x['path'] for r in records),
                  'source_record_sha256': p.sha(x)} for x in inputs['sources']['sources'] if x['path'] not in checked]
    references = history.references(inputs, aliases, remaining)
    p.require(len(checked) + len(references) == 50, 'Unclosed original source relation')
    for x in inputs['sources']['sources']:
        if 'request_records' in x:
            p.require(x['request_records'] == sum(r['source'] == x['path'] for r in records), 'Source row count changed')
    parent = current_parent(facts, inputs, current=current)
    return {'version': 'exposure-observation-source-check', 'status': 'source_checked_not_registered_or_admitted',
        'proposal': facts, 'original_producer_relations': dict(counts),
        'original_producer_membership_sha256': p.sha(originals),
        'checked_original_sources': 50, 'registered_representations': 8177,
        'original_google_judgments_retained': len(judges), 'legacy_contexts_checked': len(legacy['rows']),
        'reference_relations': references, 'parent': parent,
        'retained_opaque_representations': sum(r['representation'] == 'opaque_exclusion' for r in records),
        'source_pins': {**inputs['pins'], **judge_pins, PARENT: PARENT_SHA, parent['checked_ledger_path']: LEDGER_SHA,
                        CANDIDATE_INSTRUCTION: CANDIDATE_INSTRUCTION_SHA},
        'global_history_complete': False, 'runtime_admission': False, 'provider_calls': 0,
        'reservations_usd': '0.000000', 'clinical_validation': False, 'historical_regrade': False,
        'next_boundary': 'Bind this exact source/task and unchanged exclusions to a new one-review '
                         'native entry with current prices, source guards and atomic allowance checks; '
                         'never reuse the consumed initial/3 grant or run another candidate call.'}
