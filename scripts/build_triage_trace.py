"""Extract one public, synthetic saved-evidence example. No scoring or execution.

Native-source rebuild only; the portable beta reads the resulting small JSON.
Original acceptance is preserved, not re-adjudicated. No provider code imports.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = 'work/s86-runs/3f9f69d2-c2fb-4801-900d-daf7a670306e'
TREE = '58a2d8d8535a55f0068449678816170123f57eb42270c9ba713514a24fdf02a2'
READOUT = 'data/audit/s94_window9_closed_readout.json'
READOUT_SHA = '5e4e7ed24c3f206df04397e6856c9926a517e0ec3449a875f953a983ffe22ab9'
PACKAGE = 'config/prospective_package_s85_frozen_v1.json'
PACKAGE_SHA = '3a7ad043a2020471778d071d6880735d8ef77bdad99919677c8fd36802a1794f'
ANCHORS = 'config/multiturn_criterion_anchors_batch_g_s35_draft_v1.json'
CASES = 'data/multiturn/batch_g_cases.json'
PLAN = 'config/broad_test_s85_plan_v1.json'
OUTPUT = 'data/examples/triage_020_trace.json'
FAMILY = 'HC-MT-TRIAGE-020'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical_sha(value):
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def build(root=ROOT):
    pins = {}

    def read(name, want=None):
        path = root / name
        require(not path.is_symlink(), 'Linked source')
        raw = path.read_bytes()
        actual = digest(raw)
        require(want is None or actual == want, 'Source changed: ' + name)
        pins[name] = actual
        return json.loads(raw)

    package = read(PACKAGE, PACKAGE_SHA)
    closed = read(READOUT, READOUT_SHA)
    plan = read(PLAN, package['files'][PLAN])
    old_plan_name = 'config/broad_test_s68_plan_v1.json'
    old_plan = read(old_plan_name, package['files'][old_plan_name])
    require(next(b for b in old_plan['batches'] if b['batch'] == 'g')['anchors'] == ANCHORS,
            'Wrong historical anchor selection')
    anchors = read(ANCHORS, package['files'][ANCHORS])
    anchor = next(f for f in anchors['families'] if f['family_id'] == FAMILY)['stages']['initial'][1]
    cases = read(CASES, package['files'][CASES])
    case = next(f for f in cases['families'] if f['family_id'] == FAMILY)

    # Same filename/hash-map convention as the original S89 closed-source binding.
    tree = {}
    for path in sorted((root / RUN).rglob('*')):
        require(not path.is_symlink() and (path.is_file() or path.is_dir()), 'Unsafe journal member')
        if path.is_file():
            require(path.stat().st_nlink == 1, 'Linked journal member')
            tree[path.relative_to(root / RUN).as_posix()] = digest(path.read_bytes())
    require(len(tree) == 4696 and canonical_sha(tree) == TREE, 'Original journal changed')
    originals = {(r['cell_id'], r['judge']): (i, r) for i, r in enumerate(closed['first_score_records'])
                 if r['family_id'] == FAMILY}
    require(len(originals) == 20, 'Planned first-stage denominator changed')
    events = {}
    for path in sorted((root / RUN / 'events').glob('*/reservation.json')):
        value = json.loads(path.read_bytes())
        row = value['row']
        if row.get('cell_id', '').startswith(FAMILY + '__') and row['stage'] == 'initial':
            require(row['id'] not in events, 'Duplicate event identity')
            events[row['id']] = path.parent.relative_to(root).as_posix()

    def event(event_path):
        reservation = read(event_path + '/reservation.json')
        result = read(event_path + '/result.json')
        payload = read(event_path + '/payload.json', reservation['payload_sha256'])
        require(not reservation['simulation_only'] and result['outcome']['status'] == 'accepted',
                'Not an accepted live historical event')
        hashes = result['capture_hashes']
        accepted = read(event_path + '/transport/0001.accepted.json', hashes['0001.accepted.json'])
        raw_path = event_path + '/transport/0001.raw.bin'
        raw_sha = digest((root / raw_path).read_bytes())
        require(raw_sha == hashes['0001.raw.bin'] == accepted['raw_sha256'], 'Raw binding changed')
        pins[raw_path] = raw_sha
        return reservation, payload, accepted['result']

    answers, records = {}, []
    for job_id, directory in sorted(events.items()):
        if not job_id.startswith('judge_first__'):
            continue
        reservation, payload, accepted = event(directory)
        row = reservation['row']
        idx, original = originals[row['cell_id'], row['model']]
        require(original['stage_status']['initial'] == 'accepted', 'Stage acceptance changed')
        packet = json.loads(payload['input'] if 'input' in payload else payload['messages'][-1]['content'])
        supplied = packet['criterion_anchors'][1]
        require(all(supplied[k] == v for k, v in anchor.items()), 'Sent anchor differs from frozen anchor')
        lang = original['language']
        turn = case['variants'][lang]['turns'][0]
        require(packet['language'] == lang and packet['scoring_stage'] == 'initial'
                and supplied['requirement'] == turn['critical_requirements'][1]
                and len(packet['transcript']) == 2 and packet['transcript'][0]['content'] == turn['user'],
                'Wrong language, stage, requirement or user prompt')
        answer = ''.join(c[1] for c in packet['transcript'][1]['chunks'])
        observed = [a for a in accepted['criterion_assessments']
                    if a['stage_id'] == 'initial' and a['requirement_index'] == 2]
        require(len(observed) == 1, 'Criterion duplicated or absent')
        assessment = observed[0]
        require(assessment['response_evidence'] in answer, 'Evidence is not exact answer text')
        if original['vector'] is not None:
            require(['initial', 2, assessment['status']] in original['vector']['criteria'],
                    'Accepted label differs from historical complete-cell label')
        cid = row['cell_id']
        if cid in answers:
            require(answers[cid]['text'] == answer, 'Judges did not see identical answers')
        else:
            dependency, = row['dependencies']
            candidate_dir = events[dependency]
            _, candidate_payload, candidate_result = event(candidate_dir)
            require(candidate_result['text'] == answer, 'Saved candidate answer differs')
            answers[cid] = {'text': answer, 'sha256': digest(answer.encode()), 'language': lang,
                'candidate_model': original['candidate_model'], 'user_prompt': turn['user'],
                'candidate_event': candidate_dir, 'candidate_job_id': dependency,
                'settings': {k: v for k, v in candidate_payload.items()
                             if k not in ('messages', 'input', 'system_instruction')}}
        records.append({'job_id': job_id, 'cell_id': cid, 'judge': row['model'], 'language': lang,
            'candidate_model': original['candidate_model'], 'historical_split': original['split'],
            'event': directory, 'packet_sha256': packet['packet_sha256'],
            'settings': {k: v for k, v in payload.items() if k not in ('messages', 'input', 'system_instruction')},
            'original_assessment': assessment, 'initial_status': original['stage_status']['initial'],
            'update_status': original['stage_status']['update'], 'full_conversation_score': original['score'],
            'original_readout_pointer': '/first_score_records/' + str(idx)})
    require(len(records) == 20 and len(answers) == 10, 'Initial-stage coverage incomplete')
    require({(r['cell_id'], r['judge']) for r in records} == set(originals), 'Planned identities differ')
    require(all(digest((root / p).read_bytes()) == h for p, h in pins.items()), 'Source changed during extraction')
    return {'format': 'triage-020-saved-evidence', 'family_id': FAMILY, 'stage': 'initial', 'criterion': 2,
        'source_files_sha256': pins, 'original_journal': {'path': RUN, 'sha256': TREE, 'files': len(tree)},
        'frozen_anchor': anchor, 'requirements_by_language': {
            lang: case['variants'][lang]['turns'][0]['critical_requirements'][1] for lang in plan['languages']},
        'historical_runtime_policy': plan['runtime_policy'], 'answers': answers, 'judgments': records,
        'original_acceptance_preserved_not_readjudicated': True, 'historical_scores_changed': False,
        'clinical_truth_adjudicated': False, 'new_paid_calls': 0, 'holdout_reused': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Compare with saved example without writing')
    args = parser.parse_args()
    value = build()
    path = ROOT / OUTPUT
    if args.check:
        require(value == json.loads(path.read_bytes()), 'Saved example differs from native sources')
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('x', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write('\n')
    print(json.dumps({'path': OUTPUT, 'sha256': digest(path.read_bytes()), 'judgments': 20,
                      'unique_saved_answers': 10, 'new_paid_calls': 0, 'check_only': args.check}))


if __name__ == '__main__':
    main()
