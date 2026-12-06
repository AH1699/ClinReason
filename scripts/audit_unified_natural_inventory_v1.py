"""Saved-data-only eligibility and six-group material audit. Never sends requests."""
from collections import Counter
from pathlib import Path
import hashlib
import json

from benchmark.partner_beta.unified_history_screen_v2 import matches

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/unified-natural-inventory-v1'
REGISTRY = 'data/audit/real_history_protocol_lookup_v1_requests.json'
GROUPS = {'HC-MT-MEDSAFE-019': 'medication_safety',
          'HC-MT-REASON-029': 'clinical_reasoning', 'HC-MT-TRIAGE-019': 'triage'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path, expected=None):
    raw = (ROOT / path).read_bytes()
    if expected is not None and digest(raw) != expected:
        raise ValueError('Source drift: ' + str(path))
    return json.loads(raw), digest(raw)


def real_record(r):
    if r['representation'] == 'original_journal_attempt':
        return bool(r['attempt_records']) and all(a['fixture_only'] is False for a in r['attempt_records'])
    return r['representation'] == 'original_bank_attempt' and r.get('transport_simulation_only') is False


def source_files(r):
    return {str(Path(r['source']) / p): h for p, h in r['evidence_sha256'].items()}


def audit():
    registry, registry_hash = load(REGISTRY)
    initial, initial_hash = load('work/unified-natural-inventory-v1/INITIAL_SCAN.json')
    records = {r['record_id']: r for r in registry['records']}
    targets = initial['answers']
    if len({t['source'] for t in targets}) != len(targets):
        raise ValueError('Duplicate source candidate')
    proofs = {}
    for t in targets:
        r = records[t['source']]
        if not real_record(r) or r['identity']['role'] != 'candidate' or r['original_state'] != 'accepted':
            raise ValueError('Candidate is not an accepted original provider record')
        files = source_files(r)
        for p, h in files.items():
            if digest((ROOT / p).read_bytes()) != h:
                raise ValueError('Candidate evidence changed: ' + p)
        outcomes = [p for p in files if p.endswith(('.accepted.json', '/outcome.json'))]
        if len(outcomes) != 1:
            raise ValueError('Ambiguous candidate outcome')
        outcome, _ = load(outcomes[0], files[outcomes[0]])
        if outcome['result']['text'] != t['text'] or digest(t['text'].encode()) != t['answer_sha256']:
            raise ValueError('Candidate answer mismatch')
        raw = [p for p in files if p.endswith('.raw.bin') or p.endswith('/raw.bin')]
        captures = [p for p in files if p.endswith('.capture.json') or p.endswith('/capture.json')]
        if len(raw) != 1 or len(captures) != 1 or outcome['raw_sha256'] != files[raw[0]]:
            raise ValueError('Ambiguous candidate raw capture')
        capture, _ = load(captures[0], files[captures[0]])
        if r['representation'] == 'original_journal_attempt':
            complete = (capture.get('body_sha256') == files[raw[0]] and capture.get('body_eof') is True
                        and capture.get('status') == 200 and capture.get('fixture_only') is False)
        else:
            complete = (capture.get('raw_sha256') == files[raw[0]] and capture.get('complete_body') is True
                        and capture.get('http_status') == 200 and capture.get('simulation_only') is False)
        if not complete:
            raise ValueError('Candidate capture incomplete')
        proofs[t['source']] = {'identity': r['identity'], 'settings': r['settings'], 'files': files}

    witnesses = {t['answer_sha256']: [] for t in targets}
    read_payloads = {}
    for r in registry['records']:
        if not real_record(r) or r['identity'].get('family') not in GROUPS:
            continue
        files = source_files(r)
        if r['representation'] == 'original_journal_attempt':
            paths = [p for p in files if p.endswith('/payload.json') and '/transport/' not in p]
        else:
            paths = [p for p in files if p.endswith('/transport/request.json')]
        if len(paths) != 1:
            raise ValueError('Ambiguous original request payload: ' + r['record_id'])
        p = paths[0]
        payload, h = load(p, files[p]); read_payloads[p] = h
        found = matches(payload, targets)
        for answer_hash, witness in found.items():
            witnesses[answer_hash].append({'record_id':r['record_id'], 'payload_path':p,
                'payload_sha256':h, 'identity':r['identity'], 'original_state':r['original_state'],
                'recorded_real_attempt_not_wire_delivery_proof':True, **witness})
    rows = []
    for t in targets:
        ws = witnesses[t['answer_sha256']]
        direct = [w for w in ws if w['identity']['role'] == 'judge' and
                  w['identity']['stage'] == t['stage'] and
                  ('__' + t['model'] + '__' + t['stage']) in w['identity']['job_id']]
        rows.append({k:v for k,v in t.items() if k not in ('text','prior_input_match','eligible')} |
                    {'candidate_proof':proofs[t['source']], 'prior_request_witnesses':ws,
                     'direct_judge_target_witnesses':len(direct),
                     'eligibility':'excluded_prior_request_exposure' if ws else 'unresolved_not_cleared',
                     'dispatch_authorized':False})
    return {'format':'unified-natural-inventory-v1', 'registry_sha256':registry_hash,
        'initial_scan_sha256':initial_hash, 'project_history_complete':registry['project_history_complete'],
        'candidate_answers':len(rows), 'eligible_saved_answers':0,
        'excluded_prior_request_exposure':sum(bool(r['prior_request_witnesses']) for r in rows),
        'direct_judge_target_answers':sum(r['direct_judge_target_witnesses'] > 0 for r in rows),
        'unresolved_not_cleared':sum(not r['prior_request_witnesses'] for r in rows),
        'excluded_ledger_only_records':initial['excluded_ledger_records'],
        'source_payload_sha256':read_payloads, 'rows':rows,
        'historical_regrading':False, 'provider_requests':0,
        'interpretation':'Ordered assistant chunks and nested provider JSON are reconstructed. '
          'A prior input exposure excludes reuse here; it does not prove a successful grade. '
          'No-match would remain unresolved because the history index is incomplete.'}


def material():
    fine, fh = load('config/finer_anchor_criteria_v1.json')
    pilot, ph = load('data/audit/finer_anchor_pilot_v1_manifest.json')
    category, ch = load('data/projections/category_panel_view_v1.json')
    rows = []
    for p in pilot['packets']:
        units = []
        labels = next(x for x in p['packet']['turn_labels'] if x['stage_id'] == p['stage'])
        for i, text in enumerate(labels['critical_requirements'], 1):
            cid = p['family_id'] + '/' + p['stage'] + '/' + str(i)
            definition = fine['criteria'][cid]
            resolved = definition['anchorability'] == 'proposed_five_levels'
            units.append({'criterion_id':cid, 'exact_requirement':text,
                'source_definition':definition, 'development_five_levels_available':resolved,
                'unified_score':None, 'planned_judges':2,
                'unresolved_reason':None if resolved else 'Five-level descriptions unresolved'})
        rows.append({'family_id':p['family_id'], 'language':p['language'], 'stage':p['stage'],
            'group':GROUPS[p['family_id']], 'source_packet':p['packet'],
            'source_packet_sha256':digest(json.dumps(p['packet'],ensure_ascii=False,sort_keys=True).encode()),
            'requirements':units, 'new_answer':None,
            'live_eligible':False, 'material_state':'exposed_development_sources_only',
            'lineage_requirement':'Any new update must use its own same-model initial answer; saved transcript is provenance, not a dispatch payload.'})
    for v in category['variants']:
        b = v['binding']; units = []
        for i, text in enumerate(v['packet']['requirements'], 1):
            units.append({'criterion_id':b['family_id']+'/initial/'+str(i), 'exact_requirement':text,
                'source_definition':(v['packet']['existing_draft_anchors'][i-1]
                                     if v['packet']['existing_draft_anchors'] is not None else None),
                'development_five_levels_available':False, 'unified_score':None, 'planned_judges':2,
                'unresolved_reason':'No adopted compatible five-level definition; no promotion of coarse anchors'})
        rows.append({'family_id':b['family_id'],'language':b['language'],'stage':'initial',
            'group':v['category'], 'binding':b, 'source_packet':v['packet'],
            'requirements':units, 'new_answer':None,'live_eligible':False,
            'material_state':'observation_only' if v['category']=='patient_communication' else 'five_level_anchors_unresolved'})
    keys = [(r['family_id'],r['language'],r['stage']) for r in rows]
    if len(set(keys)) != len(keys): raise ValueError('Duplicate material slot')
    groups = Counter(r['group'] for r in rows)
    if len(groups)!=6: raise ValueError('Six-group inventory incomplete')
    variants = {(r['family_id'],r['language']) for r in rows}
    for family in {r['family_id'] for r in rows}:
        if {lang for f,lang in variants if f==family} != {'en','zh-Hans'}:
            raise ValueError('Bilingual material incomplete')
    units = [u for r in rows for u in r['requirements']]
    return {'format':'unified-six-group-source-material-v1', 'source_sha256':{
        'config/finer_anchor_criteria_v1.json':fh,
        'data/audit/finer_anchor_pilot_v1_manifest.json':ph,
        'data/projections/category_panel_view_v1.json':ch},
        'families':len({r['family_id'] for r in rows}), 'bilingual_variants':len(variants),
        'stage_slots':len(rows),'group_stage_counts':dict(groups), 'criterion_language_slots':len(units),
        'five_level_development_slots':sum(u['development_five_levels_available'] for u in units),
        'planned_judge_observations':2*len(units),
        'unreviewable_observations':2*sum(not u['development_five_levels_available'] for u in units),
        'measured_observations':0,'category_scores':{g:None for g in groups},'overall_score':None,
        'mixed_level_adopted':False,'historical_scores_changed':False,'live_dispatch_ready':False,
        'rows':rows}


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    for name, result in [('ELIGIBILITY.json',audit()),('SIX_GROUP_MATERIAL.json',material())]:
        (OUT/name).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        print(name, {k:v for k,v in result.items() if isinstance(v,(int,bool))})


if __name__ == '__main__': main()
