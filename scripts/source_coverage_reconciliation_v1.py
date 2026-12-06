"""Finite, metadata-only coverage supplement. Never dispatches or imports a runner.

Unknown formats are gaps, not execution permission. A source's declared live mode
is local evidence, not independent proof of wire delivery or account identity.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'data/audit/source_coverage_reconciliation_v1'
ACCEPTED = 'data/audit/real_history_protocol_lookup_v1'
CLASSES = ('covered', 'demonstrated_redundant_view',
           'positively_evidenced_synthetic_fixture',
           'unrepresented_real_request_source', 'unresolved')
SAFE_ID = re.compile(r'^[A-Za-z0-9_.:/+ -]{1,240}$')
HEX = re.compile(r'^[0-9a-f]{64}$')
PRIVATE = re.compile(r'xian|xi.?an|step.?2|ocr|purchased|clinical.?record|reviewer_packets|hidden_candidates', re.I)
IDENTITY_KEYS = ('id', 'job_id', 'request_id', 'provider', 'model', 'model_id',
                 'requested_model', 'model_requested', 'case_id', 'case_version',
                 'phase', 'stage', 'stage_id', 'packet_key', 'kind', 'language')
BASE = {'project_history_complete': False, 'runtime_adopted': False,
        'real_send_eligible': False, 'historical_scores_changed': False,
        'new_calls': 0, 'new_cost_usd': '0.000000', 'holds_released': False}

# Exact older banks, authenticated by already-frozen successor source bindings.
# These are history evidence only, never supplier/account or spending authority.
INDEPENDENT_SOURCES = {
    'work/s45-runs/79978a7f-6246-4d3b-a8f2-6e6f076b2bc4': {
        'version': 's45-independent-development-v1', 'number': 45,
        'freeze': 'config/independent_s45_frozen_v1.json',
        'writer': 'scripts/independent_eval_s45.py',
        'anchor_freeze': 'config/independent_s46_frozen_v1.json',
        'anchor_freeze_sha256': 'a59f6ba22604bee4bacbd5fb860f371f9654aa79594e0ee307e55c246cd7d533',
        'anchor_plan': 'config/independent_s46_amendment_v1.json',
        'anchor_writer': 'scripts/independent_eval_s46.py',
        'tree': '4a4151370cfcfb811f370ad5e8bf1a190873a2faa9a97f7302165aba0d81107b',
        'files': 67, 'first': 1, 'last': 7, 'attempts': 7, 'skips': 0},
    'work/s46-runs/8af8f43d-ab61-46ce-a486-7b69417c2172': {
        'version': 's46-m3-tier-compatibility-v1', 'number': 46,
        'freeze': 'config/independent_s46_frozen_v1.json',
        'writer': 'scripts/independent_eval_s46.py',
        'anchor_freeze': 'config/judge_observation_s47_frozen_v1.json',
        'anchor_freeze_sha256': '0840108fefb94dd04efb767c5e6ef913d32a5de122af3bfa12b2e4201c89b144',
        'anchor_plan': 'config/judge_observation_s47_v1.json',
        'anchor_writer': 'scripts/judge_observation_s47.py',
        'tree': '4e47ac60621d8cda9354e668e022ad9f57bdb9b39f4d576d7fb2b72b8d368413',
        'files': 193, 'first': 8, 'last': 68, 'attempts': 16, 'skips': 45},
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False).encode('utf-8')


def independent_records(source, files, authorities):
    """Pure exact-source mapping; never replay/decode a response or compute scores."""
    def require(ok, message):
        if not ok: raise ValueError(message)
    require(source in INDEPENDENT_SOURCES, 'Unsupported independent source')
    spec = INDEPENDENT_SOURCES[source]
    require(len(files) == spec['files'], 'Independent source file count changed')
    hashes = {n: digest(raw) for n, raw in files.items()}
    require(digest(canonical(hashes)) == spec['tree'], 'Independent source tree changed')
    require(digest(authorities[spec['anchor_freeze']]) == spec['anchor_freeze_sha256'],
            'Independent successor freeze changed')
    freeze = json.loads(authorities[spec['freeze']])
    anchor = json.loads(authorities[spec['anchor_freeze']])
    plan = json.loads(authorities[spec['anchor_plan']])
    for name in ('anchor_plan', 'anchor_writer'):
        require(digest(authorities[spec[name]]) == anchor['files'][spec[name]],
                'Successor frozen source pin changed')
    require(digest(authorities[spec['writer']]) == freeze['files'][spec['writer']],
            'Original writer source changed')
    protocol = digest(canonical(freeze))
    require(freeze['version'] == spec['version'] and
            anchor['s%d_protocol_sha256' % spec['number']] == protocol,
            'Original protocol and successor disagree')
    require(plan['source_directory'] == source and plan['source_sha256'] == spec['tree'],
            'Successor source binding differs')
    manifest, report = json.loads(files['manifest.json']), json.loads(files['report.json'])
    require(manifest['version'] == spec['version'] and manifest['mode'] == 'live' and
            manifest['resume_allowed'] is False and manifest['protocol_sha256'] == protocol,
            'Independent manifest identity differs')
    if spec['number'] == 45:
        require(manifest['frozen'] == freeze and report['attempts'] == 7 and
                report['terminal'] == 'unknown_charge', 'Original S45 stop must remain unknown')
    else:
        require(manifest['source_sha256'] == '4a4151370cfcfb811f370ad5e8bf1a190873a2faa9a97f7302165aba0d81107b'
                and manifest['source_attempts'] == report['source_attempts'] == 7 and
                report['new_attempts'] == 16 and report['attempts'] == 23,
                'Inherited attempts must not become new attempts')
    saved_jobs = report['jobs']
    require(len({j['row']['sequence'] for j in saved_jobs}) == len(saved_jobs), 'Duplicate report row')
    jobs = {j['row']['sequence']: j for j in saved_jobs}
    directories = {n.split('/')[1] for n in files if n.startswith('jobs/')}
    require(len(directories) == spec['last'] - spec['first'] + 1, 'Job traversal differs')
    records = []
    for sequence in range(spec['first'], spec['last'] + 1):
        saved = jobs[sequence]; row = saved['row']
        job = f'{sequence:04d}-' + digest(canonical(row))[:16]
        require(job in directories, 'Original row-to-job identity differs')
        base = 'jobs/' + job + '/'
        names = {n.removeprefix(base) for n in files if n.startswith(base)}
        rec = {'source': source, 'source_version': spec['version'], 'identity': dict(row),
               'source_qualified_job_id': job, 'global_request_id': None, 'account_id': None,
               'eligible': False, 'real_send_eligible': False, 'cross_account_block': True,
               'wire_delivery_proven': False, 'runtime_adopted': False,
               'project_history_complete': False, 'fingerprints': [],
               'evidence_level': 'independently_frozen_tree_saved_metadata_not_account_attestation',
               'gaps': ['account_identity_unresolved', 'no_global_unsent_or_dispatch_authority'],
               'original_state': saved['status'], 'score_reused_or_recomputed': False}
        if names == {'skip.json'}:
            skip = json.loads(files[base+'skip.json'])
            require(skip == {'row': row, 'status': 'skipped', 'reason': saved['reason']} and
                    saved['status'] == 'skipped', 'Source-local skip conflicts with report')
            rec.update(qualifies_as_request=False, source_local_skip_reason=skip['reason'],
                       source_local_unsent_only=True, global_unsent_proven=False,
                       metadata_file=source+'/'+base+'skip.json', metadata_sha256=hashes[base+'skip.json'])
        else:
            require('skip.json' not in names, 'Skip mixed with attempt evidence')
            request = json.loads(files[base+'request.json'])
            attempt = json.loads(files[base+'capture/0001.attempt.json'])
            run = json.loads(files[base+'capture/run.json'])
            meta = json.loads(files[base+'capture/0001.capture.json'])
            result = json.loads(files[base+'result.json'])
            raw = files[base+'capture/0001.payload.json']; payload = json.loads(raw)
            require(set(request) == {'row', 'context_sha256'} and request['row'] == row and
                    HEX.fullmatch(request['context_sha256']), 'Original request identity differs')
            # S45/S46 explicitly wrote guard._json_bytes; do not choose a matching hash scheme.
            serialized = (json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2,
                                     allow_nan=False)+'\n').encode('utf-8')
            require(raw == serialized and attempt['payload_sha256'] == digest(raw),
                    'Original payload serialization/hash differs')
            require(attempt['protocol_sha256'] == run['protocol_sha256'] == protocol and
                    attempt['provider'] == row['provider'] and attempt['model'] == row['model'] and
                    attempt['sequence'] == 1 and attempt['fixture_only'] is False and
                    attempt['delivery'] == 'reserved_before_connection' and
                    attempt['automatic_retries'] == run['automatic_retries'] == 0 and
                    run['mode'] == 'live' and run['max_attempts'] == 1 and
                    run['costs_are_simulated'] is False and run['resume_allowed'] is False,
                    'Transport declaration conflicts with original row')
            require(meta['mode'] == 'live' and meta['fixture_only'] is False and
                    result['category'] == meta['category'] == saved['category'] and
                    type(result['accepted']) is bool and
                    saved['status'] == ('accepted' if result['accepted'] else 'rejected'),
                    'Original acceptance metadata conflicts')
            require(meta['body_sha256'] == hashes[base+'capture/0001.raw.bin'],
                    'Captured body membership differs')
            if result['accepted']:
                require(meta['category'] == 'accepted' and type(meta['status']) is int and
                        200 <= meta['status'] < 300, 'Acceptance conflicts with capture')
            rec.update(qualifies_as_request=True, original_category=result['category'],
                       original_delivery_declaration=meta['delivery'],
                       original_http_status=meta['status'],
                       original_unit_unknown_charge=spec['number'] == 45 and sequence == 7,
                       later_recovery_does_not_rewrite_original=True,
                       metadata_file=source+'/'+base+'request.json', metadata_sha256=hashes[base+'request.json'],
                       fingerprints=[
                           {'kind':'guard_json_bytes_sorted_indent2_newline_sha256','sha256':digest(raw)},
                           {'kind':'canonical_request_payload_utf8_sorted_compact_ensure_ascii_false','sha256':digest(canonical(payload))},
                           {'kind':'declared_context_sha256_not_reconstructed','sha256':request['context_sha256']}])
        records.append(rec)
    require(sum(r['qualifies_as_request'] for r in records) == spec['attempts'] and
            sum(not r['qualifies_as_request'] for r in records) == spec['skips'], 'Attempt/skip conservation differs')
    return records, {'source': source, 'files': len(files), 'tree_sha256': spec['tree'],
                     'protocol_sha256': protocol, 'anchor_freeze': spec['anchor_freeze'],
                     'anchor_freeze_sha256': spec['anchor_freeze_sha256'],
                     'original_attempt_records': spec['attempts'], 'source_local_skips': spec['skips'],
                     'inherited_attempts_not_counted_again': 0 if spec['number']==45 else 7,
                     **BASE}


def save(name, value):
    with (ROOT / name).open('x', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, sort_keys=True, indent=2)
        f.write('\n')


def identity(value):
    if not isinstance(value, dict):
        return {}
    return {k: v for k, v in value.items() if k in IDENTITY_KEYS
            and isinstance(v, str) and SAFE_ID.fullmatch(v)}


def fixture(manifest, report):
    return (isinstance(manifest, dict) and isinstance(report, dict)
            and manifest.get('mode') == report.get('mode') == 'offline_fixture'
            and report.get('simulation_only') is True
            and type(report.get('live_calls')) is int and report['live_calls'] == 0
            and report.get('measured_model_scores') is False)


class Reader:
    def __init__(self, plan):
        self.plan = plan
        self.cap = plan['budgets']
        # Conservative allowance for interactive schema inspection already done.
        # Repeated inspections are charged, not silently removed by caching.
        self.counts = Counter(new_metadata_files_read=48,
                              new_metadata_bytes_total=4 * 1024 * 1024,
                              enumerated_metadata_paths=1000,
                              metadata_objects=48,
                              accepted_artifact_bytes=28 * 1024 * 1024)
        self.cache, self.evidence, self.stats, self.gaps = {}, {}, {}, []
        self.records = []

    def gap(self, path, reason):
        self.gaps.append({'path': path, 'reason': reason})

    def charge(self, key, amount, path):
        if self.counts[key] + amount > self.cap[key]:
            self.gap(path, 'budget_exhausted:' + key)
            return False
        self.counts[key] += amount
        return True

    def read(self, name, *, accepted=False, payload=False):
        if name in self.cache:
            return self.cache[name][1]
        path = ROOT / name
        assert path.is_relative_to(ROOT) and '..' not in path.parts
        if any(p.is_symlink() for p in (path, *path.parents)):
            self.gap(name, 'symlink_not_followed'); return None
        if PRIVATE.search(name) or any(p.startswith('.env') for p in path.parts):
            self.gap(name, 'private_or_credential_scope_unread'); return None
        if not path.is_file():
            self.gap(name, 'metadata_absent_or_not_regular_file'); return None
        size = path.stat().st_size
        if not accepted and size > self.cap['new_metadata_bytes_per_file']:
            self.gap(name, 'per_file_byte_cap'); return None
        if accepted:
            if not self.charge('accepted_artifact_bytes', size, name): return None
        elif not (self.charge('new_metadata_files_read', 1, name)
                  and self.charge('new_metadata_bytes_total', size, name)):
            return None
        before = path.stat()
        raw = path.read_bytes()
        assert before == path.stat(), 'Source changed during bounded read'
        self.stats[name] = (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
        value = json.loads(raw)
        if not self.charge('metadata_objects', 1, name): return None
        if payload:
            # Only recognized public journal payloads reach this branch. Do not
            # export their body. Refuse credential-like fields at any depth.
            def safe(x):
                if isinstance(x, dict):
                    assert not any(str(k).lower() in ('authorization', 'api_key', 'x-goog-api-key',
                                   'auth_value', 'headers', 'api_token') for k in x), 'Credential-like payload field'
                    for v in x.values(): safe(v)
                elif isinstance(x, list):
                    for v in x: safe(v)
            safe(value)
        self.cache[name] = (raw, value)
        self.evidence[name] = {'sha256': digest(raw), 'bytes': len(raw),
                               'role': 'captured_public_payload' if payload else 'metadata'}
        return value

    def children(self, name, depth):
        if depth > self.cap['maximum_depth_below_inventory_root']:
            self.gap(name, 'depth_cap'); return []
        p = ROOT / name
        if p.is_symlink() or not p.is_dir():
            self.gap(name, 'directory_absent_or_symlink'); return []
        result = []
        for child in sorted(p.iterdir()):
            if not self.charge('enumerated_metadata_paths', 1, name): break
            result.append({'name': child.name, 'type': 'symlink' if child.is_symlink()
                           else 'directory' if child.is_dir() else 'file'})
        return result

    def add_record(self, entry, source, metadata, value, payload=None, context=None):
        if not self.charge('supplement_records', 1, metadata): return
        ids = identity(value)
        if isinstance(value.get('row'), dict):
            ids = {**ids, **identity(value['row'])}
        rec = {'inventory_entry': entry, 'source': source,
               'metadata_file': metadata, 'metadata_sha256': self.evidence[metadata]['sha256'],
               'identity': ids, 'account_id': None, 'cross_account_block': True,
               'eligible': False, 'wire_delivery_proven': False,
               'evidence_level': 'locally_saved_producer_metadata_not_independent_account_attestation',
               'fingerprints': [], 'gaps': ['account_identity_unresolved', 'not_a_unique_paid_call_count']}
        if context:
            rec['context_only'] = context
        # A packet is only the judged material, NOT the full provider payload.
        for k in ('packet_sha256', 'payload_sha256', 'context_sha256'):
            if isinstance(value.get(k), str) and HEX.fullmatch(value[k]):
                rec['fingerprints'].append({'kind': 'declared_' + k + '_serialization_unverified',
                                             'sha256': value[k], 'evidence': metadata})
        if payload and (obj := self.read(payload, payload=True)) is not None:
            raw = self.cache[payload][0]
            rec['fingerprints'] += [
                {'kind': 'raw_saved_request_payload_bytes', 'sha256': digest(raw), 'evidence': payload},
                {'kind': 'canonical_request_payload_utf8_sorted_compact_ensure_ascii_false',
                 'sha256': digest(canonical(obj)), 'evidence': payload}]
        else:
            rec['gaps'].append('full_request_payload_not_verified')
        if not any(k in ids for k in ('id', 'job_id', 'request_id')):
            rec['gaps'].append('exact_global_request_id_unavailable_context_only')
        self.records.append(rec)

    def collect(self, discovery, sources, exclusions):
        selected = {x['path']: x for x in sources['sources']}
        inventory = discovery['work_inventory']
        fixed = {r['path'] for r in inventory}
        now = self.children('work', 0)
        assert len(now) <= self.cap['current_top_level_entries_for_delta_only']
        delta = [{'path': 'work/' + x['name'], 'type': x['type']} for x in now
                 if 'work/' + x['name'] not in fixed]
        rows = []
        for old in inventory:
            name = old['path']
            row = {'path': name, 'inventory_type': old['type'], 'classification': 'unresolved',
                   'evidence': [], 'covered_sources': [], 'gaps': []}
            start = len(self.records)
            if PRIVATE.search(name):
                row['gaps'].append('private_clinical_or_source_media_unread')
            elif name in selected:
                row['classification'] = 'covered'; row['covered_sources'] = [name]
            elif old['type'] == 'directory':
                current = self.children(name, 1)
                recorded = old.get('children', [])
                oldset = {(x['name'], x['type']) for x in recorded}
                newset = {(x['name'], x['type']) for x in current}
                row['child_delta'] = [{'name': n, 'type': t} for n, t in sorted(newset - oldset)]
                row['missing_original_children'] = [{'name': n, 'type': t} for n, t in sorted(oldset - newset)]
                if newset != oldset: row['gaps'].append('recorded_child_membership_changed_no_implicit_expansion')
                component = []
                for child in recorded:
                    cn = name + '/' + child['name']
                    if cn in selected:
                        row['covered_sources'].append(cn); component.append('covered')
                    elif child['type'] == 'directory' and (child['name'], child['type']) in newset:
                        status, ev = self.run_directory(name, cn)
                        component.append(status); row['evidence'] += ev
                    elif child['type'] == 'file' and (child['name'], child['type']) in newset:
                        status, ev = self.metadata_file(name, cn)
                        component.append(status); row['evidence'] += ev
                    else:
                        component.append('unresolved')
                # A top-level run may have its own manifest/report, rather than UID child.
                if 'unrepresented_real_request_source' in component:
                    row['classification'] = 'unrepresented_real_request_source'
                elif component and all(x == 'covered' for x in component) and newset == oldset:
                    row['classification'] = 'covered'
                elif component and all(x == 'positively_evidenced_synthetic_fixture' for x in component) and newset == oldset:
                    row['classification'] = 'positively_evidenced_synthetic_fixture'
                if 'unresolved' in component or not component:
                    row['gaps'].append('unrecognized_or_partial_child_scope')
                row['component_counts'] = dict(Counter(component))
            elif old['type'] == 'file':
                row['classification'], row['evidence'] = self.metadata_file(name, name)
            else:
                row['gaps'].append('unsupported_inventory_type')
            row['supplement_record_indices'] = list(range(start, len(self.records)))
            if row['classification'] == 'unresolved' and not row['gaps']:
                row['gaps'].append('no_supported_producer_metadata_in_selected_formats')
            if row['classification'] == 'unrepresented_real_request_source':
                row['gaps'].append('local_metadata_not_full_authenticated_request_history')
            rows.append(row)
        blocked = []
        fingerprints = []
        for i, r in enumerate(self.records):
            for key in ('id', 'job_id', 'request_id'):
                if key in r['identity']:
                    blocked.append({'value': r['identity'][key], 'field': key,
                                    'source': r['source'], 'record_index': i,
                                    'cross_account_block': True, 'aliases_added': []})
            for f in r['fingerprints']:
                fingerprints.append({**f, 'record_index': i, 'cross_account_block': True})
        return ({**BASE, 'fixed_inventory_entries': len(rows), 'entries': rows,
                 'classification_counts': dict(Counter(x['classification'] for x in rows)),
                 'top_level_delta_uninspected': delta, 'reader_gaps': self.gaps,
                 'budgets': self.cap, 'usage': dict(self.counts),
                 'inspection_allowance': {'file_reads': 48, 'bytes': 4194304,
                   'metadata_paths': 1000, 'accepted_artifact_bytes': 29360128,
                   'basis': 'conservative charge for preliminary schema/key-only inspections; not additional extracted records'},
                 'evidence_files': self.evidence},
                {**BASE, 'status': 'offline_conservative_exclusion_supplement_not_runtime_adopted',
                 'preserved_parent_exclusions_sha256': self.evidence[ACCEPTED + '_exclusions.json']['sha256'],
                 'records': self.records, 'blocked_exact_ids_source_qualified': blocked,
                 'typed_fingerprints': fingerprints,
                 'partial_contexts_are_not_new_aliases': True,
                 'no_scope_certifies_unsent_or_send_eligibility': True})

    def metadata_file(self, entry, name):
        # Only producer manifests and S33-style attempt metadata; raw responses,
        # question packets, JSONL answer bodies and all arbitrary exports stay unread.
        filename = Path(name).name
        allowed = (filename.endswith('.manifest.json') or filename.endswith('.attempt.json'))
        if not allowed: return 'unresolved', []
        d = self.read(name)
        if not isinstance(d, dict): return 'unresolved', []
        if (filename.endswith('.manifest.json') and isinstance(d.get('model_calls'), int)
                and d['model_calls'] > 0 and d.get('provider') and d.get('requested_model')):
            cases = d.get('case_revisions')
            if not isinstance(cases, list): return 'unresolved', [name]
            for case in cases:
                if isinstance(case, dict):
                    self.add_record(entry, str(Path(name).parent), name,
                                    {**identity(d), **identity(case)},
                                    context={'format': 'candidate_manifest', 'reported_model_calls': d['model_calls'],
                                             'manifest_is_not_per_call_identity': True})
            return 'unrepresented_real_request_source', [name]
        if (filename.endswith('.attempt.json') and d.get('provider')
                and d.get('packet_key') and HEX.fullmatch(str(d.get('packet_sha256', '')))):
            self.add_record(entry, str(Path(name).parent), name, d,
                            context={'format': 'stage_attempt', 'pre_dispatch_marker_not_delivery_proof': True})
            return 'unrepresented_real_request_source', [name]
        return 'unresolved', [name]

    def run_directory(self, entry, name):
        if PRIVATE.search(name): return 'unresolved', []
        if name in INDEPENDENT_SOURCES:
            return self.independent_jobs(entry, name)
        children = self.children(name, 2)
        names = {x['name'] for x in children if x['type'] == 'file'}
        manifest = self.read(name + '/manifest.json') if 'manifest.json' in names else None
        report = self.read(name + '/report.json') if 'report.json' in names else None
        evidence = [name + '/' + x for x in ('manifest.json', 'report.json') if name + '/' + x in self.evidence]
        if fixture(manifest, report):
            return 'positively_evidenced_synthetic_fixture', evidence
        live = ((isinstance(manifest, dict) and manifest.get('mode') == 'live') or
                (isinstance(report, dict) and report.get('mode') == 'live'))
        if not live: return 'unresolved', evidence
        starts = len(self.records)
        for sub in ('events', 'capture'):
            if not any(x['name'] == sub and x['type'] == 'directory' for x in children): continue
            base = name + '/' + sub
            for child in self.children(base, 3):
                cn = base + '/' + child['name']
                if sub == 'events' and child['type'] == 'directory':
                    members = {x['name']: x['type'] for x in self.children(cn, 4)}
                    meta = cn + '/reservation.json'
                    if members.get('reservation.json') != 'file':
                        self.gap(cn, 'unknown_event_format'); continue
                    d = self.read(meta)
                    if isinstance(d, dict) and d.get('simulation_only') is False and isinstance(d.get('row'), dict):
                        self.add_record(entry, name, meta, d,
                                        cn + '/payload.json' if members.get('payload.json') == 'file' else None,
                                        {'format': 'event_reservation', 'reservation_not_delivery_proof': True})
                    else: self.gap(meta, 'unrecognized_or_inconsistent_event_reservation')
                elif sub == 'capture' and child['type'] == 'file' and child['name'].endswith('.attempt.json'):
                    d = self.read(cn)
                    payload = cn.removesuffix('.attempt.json') + '.payload.json'
                    if isinstance(d, dict) and d.get('fixture_only') is False and d.get('provider'):
                        self.add_record(entry, name, cn, d, payload,
                                        {'format': 'capture_attempt', 'attempt_marker_not_delivery_proof': True})
                    else: self.gap(cn, 'unrecognized_or_inconsistent_capture_attempt')
        if len(self.records) == starts:
            self.gap(name, 'live_manifest_or_report_but_no_supported_per_request_format')
        return 'unrepresented_real_request_source', evidence

    def independent_jobs(self, entry, name):
        """Bounded maintained path for the two archived job/capture formats only."""
        def read_bytes(relative):
            p = ROOT / relative
            if any(x.is_symlink() for x in (p, *p.parents)) or not p.is_file():
                raise ValueError('Independent source is missing, linked or not regular')
            before = p.stat()
            if before.st_size > self.cap['new_metadata_bytes_per_file']:
                raise ValueError('Independent source per-file cap')
            if not (self.charge('new_metadata_files_read', 1, relative) and
                    self.charge('new_metadata_bytes_total', before.st_size, relative)):
                raise ValueError('Independent source read budget exhausted')
            raw = p.read_bytes()
            if before != p.stat(): raise ValueError('Independent source changed during read')
            self.stats[relative] = (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)
            self.evidence[relative] = {'sha256':digest(raw),'bytes':len(raw),
                                       'role':'fixed_source_bytes_hashed_no_response_interpretation'}
            return raw
        start = len(self.records)
        try:
            spec = INDEPENDENT_SOURCES[name]; files = {}
            root = ROOT/name
            if root.is_symlink() or not root.is_dir(): raise ValueError('Independent source root unavailable')
            for p in sorted(root.rglob('*')):
                if not self.charge('enumerated_metadata_paths',1,name): raise ValueError('Independent path cap')
                if p.is_symlink(): raise ValueError('Linked independent source member')
                if p.is_file():
                    if len(files) >= spec['files']: raise ValueError('Extra independent source member')
                    files[p.relative_to(root).as_posix()] = read_bytes(p.relative_to(ROOT).as_posix())
            authorities = {spec[k]:read_bytes(spec[k]) for k in
                           ('freeze','writer','anchor_freeze','anchor_plan','anchor_writer')}
            records, binding = independent_records(name, files, authorities)
            if not self.charge('supplement_records',len(records),name): raise ValueError('Record cap')
            self.records.extend({**r,'inventory_entry':entry} for r in records)
            if not hasattr(self,'independent_source_bindings'): self.independent_source_bindings=[]
            self.independent_source_bindings.append(binding)
            return 'unrepresented_real_request_source', [name+'/manifest.json',spec['anchor_plan'],spec['anchor_freeze']]
        except (ValueError, KeyError, TypeError, OSError) as exc:
            del self.records[start:]
            self.gap(name, 'independent_source_binding_denied:'+str(exc))
            return 'unresolved', []
