"""Finite original-history binding for the four authored-answer text reviews.

Read-only saved evidence. Opaque references remain excluded; no global-history,
never-sent, clinical-validation or live-admission claim follows from this check.
"""
from collections import Counter
import hashlib
import json
import re
import sqlite3
import unicodedata

from scripts import prepare_text_review_plan as proposal
from . import held_unknown_policy as held
from . import canonical_task_history as prior

h, p, closure = prior.h, prior.p, prior.closure
PACKET = 'data/proposals/independent_text_reviews_v1.json'
PACKET_SHA = '8c3cef5df71265d110723f05f820ae0f7ced848e9f048aa5a0cd8f7cf2cd132c'
LEDGER_SHA = '4c35323ebab52598f09590fa5876c10938f260efb09879b6b75749f6d8c1c63b'
FAMILY = 'HC-MT-TRIAGE-019'


def packet():
    value = h.read(p.ROOT, PACKET, PACKET_SHA)
    proposal.verify(value)
    return value


def normalized(text):
    return ' '.join(unicodedata.normalize('NFC', text).split())


def case_family(case_id):
    match = re.match(r'^(HC-MT-[A-Z]+-[0-9]{3})(?:-|$)', case_id)
    p.require(match is not None, 'Unrecognized original case identity')
    return match[1]


def relation(payload, family, role, targets):
    """Use original family/role and answer content, not an envelope nonmatch."""
    p.require(type(payload) is dict and type(payload.get('model')) is str, 'Unknown original model')
    if payload['model'] != proposal.MODEL:
        return 'other_requested_reviewer_all_blocks_retained'
    if role == 'candidate':
        return 'candidate_generation_not_annotation_all_blocks_retained'
    p.require(type(family) is str and family.startswith('HC-MT-'), 'Original case not joined')
    inner = json.loads(payload['input'])
    case = inner.get('case_packet', inner)
    p.require(case_family(case['case_id']) == family, 'Original payload/context family differs from its identity')
    if family != FAMILY:
        return 'other_original_case_all_blocks_retained'
    p.require(case.get('case_id', '').startswith(FAMILY + '-') and
              case.get('language') in ('en', 'zh-Hans') and
              type(case.get('transcript')) is list, 'Original target context unavailable')
    answers = []
    for turn in case['transcript']:
        if turn.get('role') != 'assistant': continue
        if type(turn.get('content')) is str:
            answers.append(turn['content'])
        else:
            chunks = turn.get('chunks')
            p.require(type(chunks) is list and chunks and all(type(c) is list and len(c) == 2
                and all(type(x) is str for x in c) for c in chunks), 'Unknown original answer representation')
            answers.append(''.join(c[1] for c in chunks))
    p.require(answers and all(type(a) is str and a.strip() for a in answers), 'Original target answer unavailable')
    # Conservative across prompt/schema/version changes, including superficial
    # Unicode/whitespace changes. An old same-answer review is never cleared by
    # a different output contract or a newly chosen wrapper/UID.
    p.require(not any(normalized(a) in targets for a in answers),
              'Consumed or uncertain same-answer review; no new-wrapper novelty')
    return 'different_original_answer_on_same_case_all_blocks_retained'


def inspect():
    prepared = packet(); inputs = h.public_inputs(); records = inputs['register']['records']
    p.require(len(records) == 8177 and len(inputs['sources']['sources']) == 50, 'Finite inventory membership changed')
    targets = {normalized(json.loads(r['request']['body']['input'])['item']['answer']['text'])
               for r in prepared['rows']}
    relations = []; pins = dict(inputs['pins'])
    for r in records:
        kind = r['representation']
        if kind not in ('original_journal_attempt', 'original_bank_attempt',
                        'initial_operational_attempt_partial_identity'):
            continue
        if kind == 'original_journal_attempt':
            reservation = prior.evidence(r, '/reservation.json'); payload = prior.evidence(r, '/payload.json')
            row = reservation['row']
        else:
            captured = prior.evidence(r, 'request.json', transport=True)
            payload = captured['payload']
            row = prior.evidence(r, '/request.json')['row'] if kind == 'original_bank_attempt' else None
        i = r['identity']
        p.require(payload['model'] == i['model'] and p.sha(payload) == r['canonical_payload_sha256'],
                  'Original ID/model/payload join changed')
        if row is not None:
            p.require(row['id'] == i['job_id'] and row['kind'] == i['kind'] and
                      i['family'] in row['id'], 'Original request membership changed')
        else:
            p.require(payload['model'] == 'MiniMax-M3.1-Flash', 'Unresolved original partial identity')
        why = relation(payload, i.get('family'), i.get('kind'), targets)
        relations.append({'record_id': r['record_id'], 'relation': why})
    p.require(len(relations) == 2939, 'Original producer coverage changed')
    judges, extra = closure.original_judges(inputs); pins.update(extra)
    receipt = h.read(p.ROOT, closure.RECEIPT, closure.RECEIPT_SHA)
    for path, external in closure.JUDGES.items():
        meta, rows = closure.ledger(path, receipt['actual_ledger_inventory_sha256'][path])
        manifest = h.read(p.ROOT, external, extra[external]) if external else meta['registration']['plan']
        if external and 'registration' in meta: manifest = manifest['plan']
        for pos, rid, row in rows:
            body = manifest['requests'][pos]['payload']; inner = json.loads(body['input'])
            case = inner.get('case_packet', inner)
            why = relation(body, case_family(case['case_id']), 'judge', targets)
            relations.append({'record_id': path + ':' + rid, 'relation': why})
    legacy = closure.mapping.legacy_join(records)
    target_hashes = {json.loads(r['request']['body']['input'])['item']['definition']['case_content_hash']
                     for r in prepared['rows']}
    p.require(all(not r['case_id'].startswith(FAMILY + '-') and r['content_hash'] not in target_hashes
                  for r in legacy['rows']),
              'Legacy matching case requires original answer inspection')
    pins[legacy['source']] = legacy['source_sha256']
    markers = h.simulation_markers(inputs); aliases = closure.forward_aliases(inputs)
    checked = {r['source'] for r in records if r['representation'] in
               ('original_journal_attempt', 'original_bank_attempt', 'initial_operational_attempt_partial_identity')}
    checked |= set(closure.JUDGES) | {r['source'] for r in markers} | {legacy['source']}
    remaining = [{'source': src['path'], 'kind': src['kind'],
                  'representations': sum(r['source'] == src['path'] for r in records),
                  'source_record_sha256': p.sha(src)}
                 for src in inputs['sources']['sources'] if src['path'] not in checked]
    references = prior.references(inputs, aliases, remaining)
    p.require(len(checked) + len(references) == 50, 'Uncovered finite source')
    fixed = held.evidence(); parent = fixed['parent']; pins.update(fixed['pins'])
    path = p.ROOT / held.c.OWNED
    p.require(not any(path.with_name(path.name + s).exists() for s in ('-wal', '-shm', '-journal')),
              'Native source has an active/uncertain sidecar')
    p.require(p.digest(path) == LEDGER_SHA, 'Current parent changed; no stale binding')
    with sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        metadata = json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])
        actual = {n: {k: json.loads(raw) for k, raw in db.execute('SELECT id,data FROM '+n)}
                  for n in parent['tables']}
    p.require(actual == parent['tables'] and p.digest(path) == LEDGER_SHA, 'Exact current closed parent required')
    blocked = {k: set(metadata['history'][k]) for k in h.BLOCK_KEYS}
    original = held.c._finite_history_blocks(inputs['proof'], inputs['evidence'])
    p.require(all(original[k] <= blocked[k] for k in h.BLOCK_KEYS), 'Inherited exclusion omitted')
    for r in actual['requests'].values():
        ctx = r['context']; item = ctx.get('item'); case = ctx.get('packet')
        if item:
            family = item['definition']['criterion_id'].split('/')[0]
            p.require(family != FAMILY or normalized(item['answer']['text']) not in targets,
                      'Consumed parent same-answer annotation')
        elif case:
            family = case_family(case['case_id'])
            relation(ctx['payload'], family, r['job_id'].split('__')[0], targets)
        else:
            manifest = actual['units'][r['unit']]['plan']['manifest']
            original = manifest['rows'][r['slot']]
            p.require(original['kind'] == 'candidate' and original['model'] == ctx['model'] and
                      ctx['model'] in ('MiniMax-M3', 'MiniMax-M3.1-Flash'),
                      'Unclassified native parent request')
        for key, field in zip(h.BLOCK_KEYS, ('logical', 'payload_sha256', 'semantic')):
            blocked[key].add(r[field])
    pins.update({PACKET: PACKET_SHA, held.c.OWNED: LEDGER_SHA})
    return {'proposal_sha256': PACKET_SHA, 'parent': parent, 'metadata': metadata,
        'held_binding': fixed['binding'], 'pins': pins,
        'blocked': {k: sorted(v) for k, v in blocked.items()},
        'relation_counts': dict(Counter(r['relation'] for r in relations)),
        'relations_sha256': p.sha(relations), 'finite_sources': 50,
        'registered_representations': 8177, 'original_producer_joins': len(relations),
        'original_legacy_joins': len(legacy['rows']), 'reference_sources': len(references),
        'parent_requests': len(actual['requests']), 'opaque_records_retained':
            sum(r['representation'] == 'opaque_exclusion' for r in records),
        'global_history_complete': False, 'native_admission': False, 'provider_calls': 0}
