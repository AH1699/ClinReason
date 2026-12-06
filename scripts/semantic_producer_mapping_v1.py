"""Targeted saved-source mapping; no historical code execution or admission.

Reuses authenticated constructor evidence, checks the one overlapping envelope,
and joins only the 24 potentially relevant legacy Google judge references.
Does not scan private case bodies, reconstruct all history or clear exclusions.
"""
import ast
import hashlib
import json
from pathlib import Path
import sqlite3

from benchmark.partner_beta import semantic_development_preflight_v1 as prep

p = prep.p
GOOGLE_KEYS = {'model', 'system_instruction', 'input', 'store', 'generation_config'}
MINIMAX_KEYS = {'model', 'messages', 'max_tokens'}
PROOF = 'data/audit/triage_probe_finite_history_scope_v1.json'


def pinned(path, digest):
    raw = prep.op.owned._read_file(p.ROOT, path)
    p.require(hashlib.sha256(raw).hexdigest() == digest, 'Bound source changed: '+path)
    return raw


def envelopes(raw):
    """Literal dictionary evidence only, not a general data-flow proof."""
    rows = []
    for node in ast.walk(ast.parse(raw)):
        if not isinstance(node, ast.Dict) or not all(isinstance(k, ast.Constant) and isinstance(k.value, str) for k in node.keys):
            continue
        keys = {k.value for k in node.keys}
        if 'model' in keys and ('input' in keys or 'messages' in keys):
            rows.append({'line': node.lineno, 'keys': sorted(keys)})
    return sorted(rows, key=lambda r: r['line'])


def relation(old_keys, new_keys):
    old, new = set(old_keys), set(new_keys)
    return {'state': 'outer_shape_nonmatch' if old != new else 'requires_inner_or_instruction_proof',
            'old_only': sorted(old-new), 'new_only': sorted(new-old)}


def captured_bank_requests(records):
    """Use exact saved envelopes where an adapter pin is not a call-path proof."""
    sources = {
        'work/partner-beta-v1/reference-002-initial-operational-001',
        'work/partner-beta-v1/reference-002-recovery-live-v1',
        'work/partner-beta-v2/breadth-001', 'work/partner-beta-v3/coverage-001',
        'work/partner-beta-gemini-v2/run-001',
    }
    models = {'gemini-3.8-flash', 'MiniMax-M3.1-Flash', 'MiniMax-M3'}
    rows = []
    for record in records:
        source, model = record['source'], record['identity'].get('model')
        if source not in sources or model not in models:
            continue
        evidence = record['evidence_sha256']
        matches = [name for name in evidence if name.endswith('transport/request.json')]
        p.require(len(matches) == 1, 'Exact bank request envelope missing or ambiguous')
        path = source+'/'+matches[0]; digest = evidence[matches[0]]
        saved = json.loads(pinned(path, digest)); payload = saved['payload']
        p.require(p.sha(payload) == record['canonical_payload_sha256'] and payload['model'] == model,
                  'Bank record and original canonical request differ')
        check = relation(payload, GOOGLE_KEYS if model.startswith('gemini') else MINIMAX_KEYS)
        p.require(check['state'] == 'outer_shape_nonmatch', 'A saved bank request needs inner semantic examination')
        rows.append({'record_id': record['record_id'], 'source': source, 'model': model,
                     'request_file': path, 'request_file_sha256': digest,
                     'canonical_payload_sha256': record['canonical_payload_sha256'],
                     'keys': sorted(payload), 'comparison': check})
    p.require({r['source'] for r in rows} == sources, 'Expected closed-bank membership absent')
    return rows


def legacy_join(records):
    selected = [r for r in records if r['source'] == 'work/benchmark.sqlite3'
                and r['identity'].get('provider') == 'google-gemini'
                and r['identity'].get('model') == 'gemini-3.8-flash']
    p.require(len(selected) == 24, 'Legacy relevant reference membership changed')
    hashes = {r['evidence']['ledger_sha256'] for r in selected}
    p.require(len(hashes) == 1, 'Legacy references do not bind one ledger')
    path = p.ROOT/'work/benchmark.sqlite3'; digest = next(iter(hashes))
    pinned('work/benchmark.sqlite3', digest)
    with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1', uri=True) as db:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        rows = [dict(r) for r in db.execute('''
          SELECT j.id AS judge_id,j.judge_prompt_version,j.response_id,
                 r.case_id,r.case_version,r.prompt_template_version,rc.content_hash
          FROM judge_outputs j
          LEFT JOIN model_responses r ON j.response_id=r.id AND j.run_id=r.run_id
          LEFT JOIN run_cases rc ON rc.run_id=r.run_id AND rc.case_id=r.case_id AND rc.case_version=r.case_version
          WHERE j.judge_provider=? AND j.judge_model_id=?''', ('google-gemini', 'gemini-3.8-flash'))]
    p.require(len(rows) == 24 and {r['judge_id'] for r in rows} == {r['original_identity']['id'] for r in selected}
              and all(r['case_id'] and r['content_hash'] for r in rows), 'Exact legacy context join incomplete')
    target = p.read(p.ROOT/prep.FREEZE)['task']['definition']
    p.require(all('HC-MT-MEDSAFE-019' not in r['case_id'] and r['content_hash'] != target['case_content_hash'] for r in rows),
              'Potentially matching legacy context requires further source proof')
    pinned('work/benchmark.sqlite3', digest)
    return {'source': 'work/benchmark.sqlite3', 'source_sha256': digest, 'rows': rows,
            'case_bodies_or_answer_text_read': False, 'wire_payload_reconstructed': False,
            'result': '24 exact legacy references join different GC cases and original absolute-judge protocol; retained as exclusions'}


def build():
    c = prep.op.owned
    proof = json.loads(pinned(PROOF, c.FINITE_HISTORY_SHA))
    names = ('triage_probe_fixed_google_producers_v1', 'triage_probe_original_constructor_closure_v1')
    bound = {n: json.loads(pinned('data/audit/'+n+'.json', proof['evidence_sha256']['data/audit/'+n+'.json'])) for n in names}
    fixed, original = (bound[n] for n in names)
    freeze = json.loads(pinned(original['original_freeze'], original['original_freeze_sha256']))
    source_pins, mapping = {}, []
    for item in original['constructors']:
        raw = pinned(item['path'], item['sha256'])
        found = [row for row in envelopes(raw) if 'system_instruction' in row['keys']]
        p.require(found == item['envelopes'], 'Original literal constructor evidence drift')
        source_pins[item['path']] = item['sha256']
        for shape in found:
            check = relation(shape['keys'], GOOGLE_KEYS)
            p.require(check['state'] == 'outer_shape_nonmatch', 'Unexpected Google outer overlap')
            mapping.append({'provider': 'google', 'source': item['path'], **shape, **check,
                            'binding': original['original_freeze']})
    pilot = 'benchmark/partner_beta/finer_pilot_v1.py'
    digest = fixed['pinned_closed_sender_and_constructor_sha256'][pilot]
    shapes = envelopes(pinned(pilot, digest)); source_pins[pilot] = digest
    p.require(len(shapes) == 1 and 'response_format' in shapes[0]['keys'], 'Finer constructor changed')
    mapping.append({'provider': 'google', 'source': pilot, **shapes[0], **relation(shapes[0]['keys'], GOOGLE_KEYS),
                    'binding': fixed['closed_receipt_anchor']['path']})
    # MiniMax literal constructors are in the existing S86 freeze, not inferred
    # merely from today's repository text. No model or request was invoked.
    for name in ('benchmark/run_guard_s37.py', 'benchmark/providers/minimax_conversation.py'):
        digest = freeze['files'][name]; raw = pinned(name, digest); source_pins[name] = digest
        shapes = [r for r in envelopes(raw) if 'messages' in r['keys']]
        p.require(len(shapes) == 1 and 'max_completion_tokens' in shapes[0]['keys'], 'MiniMax constructor changed')
        mapping.append({'provider': 'minimax', 'source': name, **shapes[0], **relation(shapes[0]['keys'], MINIMAX_KEYS),
                        'binding': original['original_freeze']})
    package = 'scripts/prospective_package_s85.py'
    raw = pinned(package, freeze['files'][package]); source_pins[package] = freeze['files'][package]
    tree = ast.parse(raw)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    wrapper = []
    for name in ('context', 'judge_payload'):
        node = functions[name]
        pops = [ast.literal_eval(n.args[0]) for n in ast.walk(node) if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                and n.func.value.id == 'payload' and n.func.attr == 'pop']
        deletions = [n for n in ast.walk(node) if isinstance(n, ast.Delete)]
        p.require(not deletions and all(k == 'service_tier' for k in pops), 'A wrapper may remove the distinguishing field')
        wrapper.append({'function': name, 'payload_pop_fields': pops,
                        'source_fragment_sha256': hashlib.sha256(ast.get_source_segment(raw.decode(), node).encode()).hexdigest()})
    register = json.loads(pinned(prep.REGISTER, prep.REGISTER_SHA))['records']
    banks = []
    for source in ('work/partner-beta-v2/breadth-001', 'work/partner-beta-v3/coverage-001', 'work/partner-beta-gemini-v2/run-001'):
        records = [r for r in register if r['source'] == source]
        hashes = {r['manifest_sha256'] for r in records}
        p.require(len(hashes) == 1 and None not in hashes, 'Bank manifest binding ambiguous')
        digest = next(iter(hashes)); manifest = json.loads(pinned(source+'/manifest.json', digest))
        adapter = 'benchmark/partner_beta/adapter.py'; sha = manifest['source_sha256'][adapter]
        shapes = [r for r in envelopes(pinned(adapter, sha)) if 'messages' in r['keys']]
        p.require(len(shapes) == 1 and 'max_completion_tokens' in shapes[0]['keys'], 'Bound bank adapter changed')
        source_pins[adapter] = sha
        banks.append({'source': source, 'manifest_sha256': digest, 'adapter_sha256': sha,
                      'shape': shapes[0], 'comparison': relation(shapes[0]['keys'], MINIMAX_KEYS),
                      'scope': 'bound adapter, not a claim that every request traversed it'})
    # The same-shape Google constructor is resolved using the exact frozen A/B
    # inputs. Their top-level case-packet keys cannot equal {item,review_template}
    # for ANY future answer string; answer text stays nested JSON data.
    proposal = json.loads(pinned(proof['preparation']['path'], proof['preparation']['sha256']))
    overlapping = []
    for arm, value in proposal['arms'].items():
        payload = value['payload']; inner = json.loads(payload['input'])
        p.require(set(payload) == GOOGLE_KEYS and p.sha(payload) == proof['wire_sha256'][arm]
                  and set(inner) != {'item', 'review_template'}, 'Old exact probe input relation changed')
        overlapping.append({'arm': arm, 'original_wire_sha256': proof['wire_sha256'][arm],
                            'inner_keys': sorted(inner), 'new_inner_keys': ['item', 'review_template'],
                            'relation': 'fixed_inner_shape_nonmatch_for_any_answer_text',
                            'old_request_eligibility': 'unchanged_consumed_or_uncertain_not_reopened'})
    domains = []
    for d in fixed['frozen_domains']:
        saved = json.loads(pinned(d['freeze'], d['freeze_sha256']))
        domains.append({'source': d['source'], 'freeze': d['freeze'], 'freeze_sha256': d['freeze_sha256'],
                        'constructor_binding': 'existing authenticated domain evidence retained'})
    return {'version': 'semantic-targeted-producer-mapping-v1',
            'status': 'targeted_source_relations_verified_not_a_history_grant',
            'target': p.read(p.ROOT/prep.FREEZE)['task']['criterion_id'],
            'inherited_proof_sha256': c.FINITE_HISTORY_SHA, 'source_sha256': source_pins,
            'literal_constructor_relations': mapping, 'minimax_wrapper_check': wrapper,
            'bank_adapter_bindings': banks, 'original_same_shape_probe': overlapping,
            'exact_captured_bank_requests': captured_bank_requests(register),
            'known_frozen_domains': domains, 'legacy_relevant_context_join': legacy_join(register),
            'boundaries': [
                'Literal constructor relations are not a proof that all historic requests used those call paths.',
                'Bank adapter binding alone does not cover alternative guard-based or imported request paths. The listed exact saved envelopes separately resolve those observed requests.',
                'Grant boundary: this evidence is not an application-owned finite history grant. A future grant must bind the exact targeted scope and unchanged inherited exclusions; opaque blocks are retained, not cleared or made a prerequisite for a global/private-history reconstruction.',
                'No global/private inventory, new logical aliases, old exclusion removal, unsent inference or clinical scoring is introduced.'
            ], 'scope_complete': False, 'source_history_clearance': False,
            'new_calls': 0, 'new_reservations_usd': '0.000000', 'old_scores_changed': False}


if __name__ == '__main__':
    print(json.dumps(build(), ensure_ascii=False, indent=2))
