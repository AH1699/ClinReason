"""Read-only finite source check; no enrollment, reservation or provider calls."""
import json

from benchmark.partner_beta import source_fidelity_binding as b


def inspect():
    h = b.n.previous.history
    records = h.h.public_inputs()['register']['records']; design = b.codec.design()
    targets = [h.normalized(text) for item in design['records'].values()
               for text in (item['record'], item['question'], *item['answers'].values())]
    def strings(value):
        if isinstance(value, dict):
            for item in value.values(): yield from strings(item)
        elif isinstance(value, list):
            for item in value: yield from strings(item)
        elif isinstance(value, str):
            yield h.normalized(value)
            if value.startswith(('{', '[')):
                try: yield from strings(json.loads(value))
                except (ValueError, RecursionError): pass
    exact, related, inspected = [], [], 0
    for record in records:
        kind = record['representation']
        if kind == 'original_journal_attempt': payload = h.prior.evidence(record, '/payload.json')
        elif kind in ('original_bank_attempt', 'initial_operational_attempt_partial_identity'):
            payload = h.prior.evidence(record, 'request.json', transport=True)['payload']
        else: continue
        b.p.require(b.p.sha(payload) == record['canonical_payload_sha256'] and
                    payload['model'] == record['identity']['model'], 'Original source/model binding changed')
        values = list(strings(payload)); inspected += 1
        if any(t in v for t in targets for v in values): exact.append(record['canonical_payload_sha256'])
        if any(('sodium' in v or '血清钠' in v) and '137' in v and '139' in v for v in values):
            related.append(record['canonical_payload_sha256'])
    latest = b.facts()['parent']['tables']['requests']
    for rid, request in latest.items():
        values = list(strings(request['context']['payload']))
        if any(t in v for t in targets for v in values): exact.append(rid)
        if any(('sodium' in v or '血清钠' in v) and '137' in v and '139' in v for v in values): related.append(rid)
    b.p.require(len(records) == 8177 and inspected == 2939 and len(latest) == 15, 'Finite inventory changed')
    return {'proposal_sha256': b.codec.SOURCE_SHA, 'parent_sha256': b.PARENT_SHA,
            'registered_representations': len(records), 'original_payloads_inspected': inspected,
            'latest_closed_requests': len(latest), 'exact_normalized_matches': exact,
            'possible_related_sodium137_139_payloads': related, 'opaque_exclusions_retained': True,
            'global_novelty_claim': False, 'admission': False, 'paid_calls': 0}


if __name__ == '__main__': print(json.dumps(inspect(), ensure_ascii=False, indent=2))
