"""Read archived atomic-operator fixture journals without runtime enrollment.

This adapter authenticates evidence, not execution authority. Only fixture
archives are admitted. Existing controller codecs, journal audits, canonical
arithmetic, missingness and diagnostic mapping remain unchanged.
"""
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import base64
import hashlib
import json
import sqlite3

from . import atomic_operator_v1 as operator
from .intent_ledger_v1 import Registry
from . import partial_outcomes_v1 as p, matched_comparison_v1 as comparison

VERSION = 'archived-atomic-operator-report-v1'
OLD_RECEIPT = 'data/audit/partner_beta_operator_reporting_v1_verified.json'
OLD_SHA = '92d7e797a4ead51cb82aa0ba03be97c6d491fd51a012ce3df99b783b3aad801f'
REQUIRED = {'admission.sqlite', 'execution.sqlite', 'manifest.json', 'evidence-binding.json'}
SOURCES = ('benchmark/partner_beta/atomic_operator_v1.py', 'benchmark/partner_beta/atomic_admission_v1.py',
    'benchmark/partner_beta/intent_ledger_v1.py', 'benchmark/partner_beta/gated_controller_v3.py',
    'benchmark/partner_beta/gated_policy_v1.py', 'benchmark/partner_beta/gated_http_v1.py',
    'benchmark/partner_beta/controller_gemini_v2.py', 'benchmark/partner_beta/adapter.py',
    'benchmark/partner_beta/gemini_primary_refs_v2.py', 'benchmark/scoring_s36.py')
SOURCE_DIGESTS = (
    'a9059a096e11f74ea54f2cb700e8cd193bbbaebff16114a45f948f81fd7cb74d',
    '4523b368b182b346e84637f51cc3301d0ce6628637c19f699d672f07cd0ef1ba',
    'aca1dab322d5b0de40b95b50f70d4acad65156b22d93e3d7ead080211e894a9c',
    '01c7503aead134c1570bf58e4ddb0b436882a429d5925617fb8a3b861153094c',
    '3be48d50e695de1c0d8e6e1570f992f8e766f8c932bc26cb812014c8a72e9edb',
    '68c26fdad4db9e3d701cd3ab3514e02334aaa35842e3c0f4bf6523079ce52788',
    '010f171d8c71be7fbc630e9c83a4c1c96f931f88259c0ea55079e43f4e66f654',
    'a1715f73415b04e63a2e7e19b85c5eafdd78019864de3895b42420b75177d116',
    'd68ddedc790e4f1ce295fe15ad6b872a64d22a1f8a69d96d613cba60e79fb2fa',
    'c6bf345cadd1afd9aea25ecb89069159cd084fdb6b540f9dd25f4299495dbe03')
require = p.require
_PRESERVED_SOURCE_ROOT = 'data/audit/https_observation_integration_v1_prior/'
_PRESERVED_SOURCE = {
    'benchmark/partner_beta/gated_http_v1.py': '68c26fdad4db9e3d701cd3ab3514e02334aaa35842e3c0f4bf6523079ce52788',
    'benchmark/partner_beta/archived_operator_report_v1.py': '1dbb683f3cedf769757ade1ee79dc2e72f5b732008ee4ad179b177881c06f00a',
}


def _source_intact(path, expected):
    if p.r.digest(p.r.ROOT/path) == expected:
        return True
    # Read-only historical identity, not a claim that today's execution bytes
    # are unchanged. Only these two pre-edit source copies are recognized; no
    # data, journal, ledger, arbitrary path or caller digest receives an exception.
    return _PRESERVED_SOURCE.get(path) == expected and p.r.digest(
        p.r.ROOT/(_PRESERVED_SOURCE_ROOT+path)) == expected


def source_hashes():
    hashes = dict(zip(SOURCES, SOURCE_DIGESTS))
    require(all(_source_intact(path,h) for path,h in hashes.items()), 'Frozen operator/codec implementation changed')
    return hashes


def saved_reference():
    require(p.r.digest(p.r.ROOT/OLD_RECEIPT) == OLD_SHA, 'Original archive receipt changed')
    seal = p.r.read(p.r.ROOT/OLD_RECEIPT)
    for path, h in seal['artifact_sha256'].items():
        require(_source_intact(path,h), 'Original operator artifact changed: '+path)
    archive = seal['final_rehearsal']
    # The legacy receipt pins the producer; its bound source chain is checked as
    # well. This descriptor is read-only, never a runtime/storage registration.
    for path, h in archive['source_sha256'].items():
        require(_source_intact(path,h), 'Archived producer changed')
    return {'version': VERSION, 'fixture_only': True, 'directory': archive['directory'],
        'artifact_sha256': archive['artifact_sha256'], 'source_sha256': source_hashes(),
        'origin': {'receipt': OLD_RECEIPT, 'sha256': OLD_SHA, 'kind': 'sealed_complete_operator_fixture'}}


def _check(ref):
    require(ref['version'] == VERSION and ref['fixture_only'] is True, 'Fixture archives only; no production enrollment')
    directory = Path(ref['directory']).absolute()
    require(directory == directory.resolve() and directory.is_dir() and not directory.is_symlink(), 'Exact archive directory missing or replaced')
    files = ref['artifact_sha256']
    require(REQUIRED <= set(files) <= REQUIRED | {'report.json'}, 'Exact required archive evidence missing')
    marks = {}
    for name, wanted in files.items():
        path = directory/name
        require(path.is_file() and not path.is_symlink(), 'Missing or symlinked archived artifact: '+name)
        st = path.stat(); require(st.st_nlink == 1, 'Hard-linked archive is not isolated')
        require(p.r.digest(path) == wanted, 'Archive bytes changed: '+name)
        marks[name] = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, wanted)
        if name.endswith('.sqlite'):
            require(not any(Path(str(path)+suffix).exists() for suffix in ('-wal', '-shm', '-journal')), 'Archive has unresolved SQLite sidecar')
    require(ref['source_sha256'] == source_hashes(), 'Archived controller/codec source drift')
    binding = p.r.read(directory/'evidence-binding.json')
    reader = operator.atomic.liability.DiskEvidence()
    for path, wanted in binding['inspection']['evidence_sha256'].items():
        raw, identity = reader.read(path)
        require(hashlib.sha256(raw).hexdigest() == wanted, 'Historical source evidence changed: '+path)
        marks['historical:'+path] = tuple(identity)+(wanted,)
    return directory, marks


@contextmanager
def _readonly(path):
    # Immutable, already hash-bound archives only. No writer/lock factory or
    # live runtime is initialized, and no expired authority is re-enrolled.
    db = sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1', uri=True)
    db.row_factory = sqlite3.Row
    try:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        require(db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok', 'Corrupt archive SQLite')
        require(not list(db.execute("SELECT name FROM sqlite_master WHERE type IN ('view','trigger')")), 'Unexpected executable SQLite schema')
        yield db
    finally:
        db.close()


class _ArchivedRegistry(Registry):
    """Read-only narrow reuse of the existing audit and closed replay interfaces."""
    def __init__(self, path, outer):
        self.path = path; self.runtime = None; self.bundle = p.r.panel(); self.outer = outer
        with self.connection() as db:
            self.anchor = json.loads(db.execute("SELECT value FROM meta WHERE key='anchor'").fetchone()[0])
            self.guard(db)

    @contextmanager
    def connection(self, write=False):
        require(write is False, 'Archive reporting cannot open a writer')
        with _readonly(self.path) as db:
            yield db

    def snapshot(self):
        s = super().snapshot()
        base = operator.ticks(self.anchor['baseline_usd'])
        reserve = sum(x['reserve'] for x in self.outer.values())
        total = base+reserve
        excess = max(0, operator.ticks(s['simulated_additional_exposure_usd'])-reserve)
        total += excess
        s.update(baseline_usd=operator.dollars(base), real_remaining_usd=operator.dollars(operator.CAP-base),
            simulated_combined_exposure_usd=operator.dollars(total), simulated_remaining_usd=operator.dollars(operator.CAP-total),
            available_for_new_dispatch_usd=operator.dollars(0 if s['halted'] else max(0,reserve-operator.ticks(s['simulated_additional_exposure_usd']))),
            cap_exceeded=total>operator.CAP, outer_retained_reserve_usd=operator.dollars(reserve),
            child_excess_over_envelope_usd=operator.dollars(excess), child_allocations_counted_again=False,
            accounting='base_plus_all_outer_envelopes_once')
        return s


def _load(ref):
    directory, before = _check(ref)
    m = p.r.read(directory/'manifest.json'); binding = p.r.read(directory/'evidence-binding.json')
    require(binding['integrity_sha256'] == p.r.sha({k:v for k,v in binding.items() if k != 'integrity_sha256'}), 'Inspection binding corrupt')
    with _readonly(directory/'admission.sqlite') as db:
        meta = dict(db.execute('SELECT key,value FROM meta'))
        # audit() is pure over db; only the saved fixture key is needed, not an
        # AdmissionWriter constructor, store registration, clock or callbacks.
        audit_context = SimpleNamespace(store=SimpleNamespace(key=meta['fixture_key']))
        anchor, outer = operator.atomic.AdmissionWriter.audit(audit_context, db)
    require(anchor is not None and anchor['inspection'] == binding['inspection'], 'Outer inspection mismatch')
    require(outer and all(x['inspection_sha256'] == p.r.sha(binding) for x in outer.values()), 'Outer binding missing')
    reg = _ArchivedRegistry(directory/'execution.sqlite', outer); snap = reg.snapshot()
    require(snap['fixture_only'] and reg.anchor['version'] == operator.VERSION, 'Only archived atomic operator fixtures supported')
    require(reg.anchor['evidence_sha256'] == p.r.sha(anchor) and reg.anchor['blocked'] == anchor['blocked'], 'Outer/child evidence mismatch')
    bundle = reg.bundle
    expected = operator.p.manifest(m['operator_config'], reg.anchor, operator.p.timestamp(m['created_at']))
    require(m == expected and m['fixture_only'] is True, 'Manifest/settings/source/schedule changed')
    iid = p.r.sha({'measurement': m['measurement_sha256']})
    require(snap['intents'] == {iid: p.r.sha(m)}, 'One exact archived intent required')
    with reg.connection() as db:
        require(reg.get_manifest(iid, db) == m, 'External/SQL manifest mismatch')
        events = [dict(x) for x in db.execute('SELECT * FROM events ORDER BY seq')]
    require(snap['units'] and set(snap['units']) <= set(outer), 'Child unit absent or unbound')
    for uid, unit in snap['units'].items():
        claim = outer[uid]
        require(unit['intent'] == iid and claim['fixture_only'] is True
            and claim['request_id'] == p.r.sha({'intent':p.r.sha(m),'unit':uid})
            and claim['logical_id'] == p.r.sha({'operator':operator.VERSION,'measurement':m['measurement_sha256']})
            and claim['payload_sha256'] == p.r.sha({'operator':operator.VERSION,'rows':m['rows'],'config':m['config']})
            and claim['reserve'] == operator.ticks(unit['cap_usd']), 'Outer claim/child unit mismatch')
    request_events = {}
    for e in events:
        detail = json.loads(e['details'])
        if 'request_id' in detail:
            request_events.setdefault(detail['request_id'], []).append(e['action'])
    allowed = {
        'reserved': ['reserved'], 'dispatched': ['reserved','dispatch_intent'],
        'not_sent': ['reserved','known_not_sent_claim_retained'],
        'accepted': ['reserved','dispatch_intent','usage_accounted_not_invoice'],
        'malformed': ['reserved','dispatch_intent','usage_accounted_not_invoice'],
        'rejected': ['reserved','dispatch_intent','usage_accounted_not_invoice']}
    outcomes = {}; answers = {}; attempts = []; by_job = {}
    for record in snap['requests']:
        row = m['rows'][record['slot']]
        require(record['intent'] == iid and record['unit'] in snap['units'], 'Foreign intent/unit')
        sequence = request_events[record['id']]
        if record['state'] == 'unknown':
            require(sequence in (['reserved','uncertainty_retained'], ['reserved','dispatch_intent','uncertainty_retained']), 'Invalid uncertain transition')
        else:
            require(sequence == allowed.get(record['state']), 'Invalid request state transition')
        require(all(any(x['slot']==i and x['state']=='accepted' for x in attempts) for i in range(record['slot'])), 'Durable sequential order violated')
        a = {stage:answers[row['cell_id'],stage] for stage in p.r.STAGES if (row['cell_id'],stage) in answers}
        ctx = operator.p.shared.context(m, bundle, row, a)
        require(ctx == record['context'] and operator.p.quote(m,row,ctx) == record['quote'], 'Exact configurable context/quote changed')
        require(record['job_id'] == row['id'] and record['logical'] == operator.p.logical_id(row['id'])
            and record['id'] == p.r.sha({'logical':record['logical'],'attempt':record['attempt']}), 'Logical/physical identity changed')
        same = by_job.setdefault(row['id'], [])
        if record['attempt']:
            require(record['attempt'] == 1 and len(same)==1 and same[0]['state']=='malformed'
                and same[0]['recoverable'] and record['linked']==same[0]['id']
                and record['context']==same[0]['context'] and row['kind']=='judge_first'
                and sum(x['attempt'] for x in attempts)<6, 'Invalid recovery linkage')
        else:
            require(not same and record['linked'] is None, 'Duplicate primary request')
        cap = record['capture']
        if cap is not None:
            raw = base64.b64decode(cap['body_base64'], validate=True)
            require(hashlib.sha256(raw).hexdigest() == cap['body_sha256'] and len(raw)==cap['bytes'], 'Capture bytes changed')
            require(cap['profile'] == operator.shared.profile(m,row) and cap['limits']==operator.p.request_limits(m,row), 'Capture destination/settings mismatch')
        if record['state'] in ('reserved','dispatched','unknown','not_sent'):
            require(record['value'] is None and record['exposure']==operator.ticks(record['quote']['maximum_usd']), 'Uncertain/missing result promoted or reserve released')
            require(record['state']!='not_sent' or (cap is None and record['id'] not in snap['dispatch_ids']), 'Known not-sent has dispatch evidence')
        else:
            require(cap is not None and cap['complete'], 'Completed outcome missing capture')
            value,bill,failure,recoverable = operator.p.evaluate(m,row,ctx,{'raw':raw,'http_status':cap['http_status']})
            state = 'accepted' if value is not None else 'malformed' if recoverable else 'rejected'
            amount = operator.ticks(record['quote']['maximum_usd']) if bill is None else operator.ticks(bill['estimated_reserved_usd'])
            if bill is None or bill['unexpected']: amount=max(operator.ticks(record['quote']['maximum_usd']),amount)
            require((value,bill,failure,recoverable,state,amount) == (record['value'],record['billing'],record['failure'],record['recoverable'],record['state'],record['exposure']), 'Saved codec/accounting replay mismatch')
            if state == 'accepted':
                require(row['id'] not in outcomes, 'Duplicate accepted result')
                outcomes[row['id']] = {'status':'accepted','result':value}
                if row['kind']=='candidate': answers[row['cell_id'],row['stage']]=value['text']
        same.append(record); attempts.append(record)
    card = next(x for x in p.r.scorecards(m['cells'],outcomes,bundle,m['config']['adapter']['model']) if x['judge']==p.refs.MODEL)
    closed = all(x['state']=='closed' for x in snap['units'].values()) and all(x['state'] in ('fixture_completed','uncertain') for x in outer.values())
    if closed:
        replay = operator.shared.report_registry(reg)
        require(replay['scorecards'][0]['fixture_scorecard']==card, 'Existing closed replay scorecard differs')
        if 'report.json' in ref['artifact_sha256']:
            saved = p.r.read(directory/'report.json')
            require(all(saved[k]==v for k,v in replay.items()), 'Archived terminal report changed')
    else:
        require('report.json' not in ref['artifact_sha256'], 'Active/interrupted journal cannot claim a terminal report')
    require(_check(ref)[1]==before, 'Archive changed during read')
    return directory,m,reg,snap,card,by_job,closed,before


def report_archive(reference):
    ref = deepcopy(reference)
    directory,m,reg,snap,card,by_job,closed,before = _load(ref)
    bundle = reg.bundle; mapping = p.dimensions.build_mapping(bundle)
    # Reuse the report shape, not fixed-MiniMax request regeneration. Candidate
    # settings come from the actual configured adapter and full controller context.
    _,_,_,base_protocol,planned = p.identities(bundle,m['config']['adapter']['model'])
    protocol = dict(base_protocol, candidate_settings_sha256=p.r.sha({
        k:v for k,v in m['config']['adapter'].items() if k!='model'}))
    rows = {}; criteria=[]; safety=[]; request_rows=[]
    for row in m['rows']:
        cell=m['cells'][row['cell_id']]; found=by_job.get(row['id'],[])
        selected=next((x for x in found if x['state']=='accepted'),found[-1] if found else None)
        if selected is not None:
            original=selected['state']; state={'malformed':'rejected','reserved':'unknown','dispatched':'unknown','not_sent':'not_dispatched'}.get(original,original)
            reason=selected['failure']; proof='durable_request_and_event_chain'
        else:
            blocked=any(rows[d]['state']!='accepted' for d in row['dependencies'])
            original='dependency_blocked' if blocked else 'not_yet_attempted'
            state='dependency_blocked' if blocked else 'not_dispatched'
            reason='accepted_dependency_missing' if blocked else 'no_claim_in_authenticated_sequential_checkpoint'
            proof='complete_manifest_plus_verified_sequential_claim_before_dispatch_journal'
        provenance={'archive_directory':str(directory),'execution_sha256':ref['artifact_sha256']['execution.sqlite'],
            'manifest_sha256':ref['artifact_sha256']['manifest.json'],'job_id':row['id'],
            'request_ids':[x['id'] for x in found],
            'request_sha256':[p.r.sha(x) for x in found],
            'capture_sha256':[None if x['capture'] is None else p.r.sha(x['capture']) for x in found]}
        request_rows.append({'row':row,'state':state,'journal_state':original,'reason':reason,'state_evidence':proof,
            'attempts':[{'id':x['id'],'state':x['state'],'failure':x['failure'],'recoverable':x['recoverable'],
                'capture_present':x['capture'] is not None,'capture_complete':None if x['capture'] is None else x['capture']['complete'],
                'capture_body_sha256':None if x['capture'] is None else x['capture']['body_sha256'],
                'source_pointer':f"execution.sqlite#requests/{x['id']}"} for x in found], 'provenance':provenance})
        rows[row['id']]=request_rows[-1]
        if row['kind']!='judge_first': continue
        value=selected['value'] if state=='accepted' else None
        if value is not None:
            for i,a in enumerate(value['criterion_assessments']):
                criteria.append({'criterion_id':f"{cell['family_id']}/{row['stage']}/{a['requirement_index']}",
                    'language':cell['language'],'state':'valid','status':a['status'],
                    'provenance':dict(provenance,pointer=f'/value/criterion_assessments/{i}',assessment_sha256=p.r.sha(a))})
        else:
            criteria.extend({'criterion_id':x['criterion_id'],'language':cell['language'],'state':state,'status':None,'provenance':provenance}
                for x in mapping['criteria'] if x['family_id']==cell['family_id'] and x['stage']==row['stage'])
        safety.append({'family_id':cell['family_id'],'language':cell['language'],'stage':row['stage'],
            'state':'observed_not_clinical_safety_certification' if value else 'unassessed_'+state,
            'critical_errors':value['critical_errors'] if value else None,
            'independent_observations':value.get('dimension_observations',[]) if value else None,'provenance':provenance})
    scores={(x['family_id'],x['language']):x['score'] for x in card['case_cells']}; records=[]
    for cid,cell in m['cells'].items():
        plan=next(x for x in planned if x['family_id']==cell['family_id'] and x['language']==cell['language'])
        records.append({**plan,'protocol':protocol,'score':scores[cell['family_id'],cell['language']],
            'stages':{st:{'candidate':rows[f'candidate__{cid}__{st}']['state'],
                'judge':rows[f'judge_first__{cid}__{st}__{p.refs.MODEL}']['state']} for st in p.r.STAGES}})
    inventory=p.missing.inventory(planned,records,protocol)
    preview=p.missing.preview(planned,records,protocol,p.unselected_policy(),fixture_only=True)
    diagnostic=p.dimensions.diagnostic(mapping,criteria,fixture_only=True)
    coverage={}
    for cat in ('all',)+p.missing.CATEGORIES:
        for lang in ('all',)+p.missing.LANGUAGES:
            for st in p.r.STAGES:
                group=[x for x in request_rows if x['row']['stage']==st
                    and (lang=='all' or m['cells'][x['row']['cell_id']]['language']==lang)
                    and (cat=='all' or bundle['catalog'][m['cells'][x['row']['cell_id']]['family_id']]['category']==cat)]
                coverage[f'{cat}/{lang}/{st}']={role:{'planned':sum(x['row']['kind']==kind for x in group),
                    'states':dict(Counter(x['state'] for x in group if x['row']['kind']==kind)),
                    'journal_states':dict(Counter(x['journal_state'] for x in group if x['row']['kind']==kind))}
                    for role,kind in (('candidate','candidate'),('judge','judge_first'))}
    require(_check(ref)[1]==before,'Archive changed during report construction')
    return {'version':p.VERSION,'adapter_version':VERSION,'fixture_only':True,'measured_model_scores':False,
        'snapshot_sha256':p.r.sha(ref),'protocol':protocol,'planned':planned,
        'measurement_sources_sha256':p.r.sha(bundle['source_sha256']),'mapping_sha256':p.r.sha(mapping),
        'canonical_scorecard':card,'missing_inventory':inventory,'partial_policy_preview':preview,
        'mapping_diagnostic':diagnostic,'stage_safety':safety,'request_coverage':coverage,'request_outcomes':request_rows,
        'comparison_records':records,'criterion_records':criteria,'rejected_attempts_preserved':[
            x for row in request_rows for x in row['attempts'] if x['state'] in ('rejected','malformed')],
        'planned_conversations':68,'planned_criterion_language_units':446,'complete_conversations':sum(x['complete'] for x in inventory),
        'scoring_policy_changed':False,'partial_policy_selected':False,'missing_is_not_zero':True,'ranking':None,'new_provider_calls':0,
        'archive':{'reference':ref,'verified_checkpoint':True,'closed_unit_replay':closed,
            'process_liveness':'not_inferred','runtime_reenrolled':False,'read_only_sqlite':True,
            'journal_tail':snap['journal_tail'],'dispatches':snap['dispatches'],
            'original_request_states':dict(Counter(x['state'] for x in snap['requests'])),
            'remaining_tail_is_as_of_archived_checkpoint_only':True},
        'limitations':['Actual shared-controller fixture journals, not measured model performance.',
            'No production archive admission; no new execution or budget authority.',
            'Unknown/reserved/dispatched are distinct journal states, never safe-to-resend.',
            'Unclaimed tail is proven only within this authenticated sequential checkpoint, not from absent output files.',
            'No partial-policy or mapping adoption; missing safety evidence remains unassessed.']}


def compare_archives(left_reference,right_reference):
    return comparison._compare_reports(report_archive(left_reference),report_archive(right_reference))
