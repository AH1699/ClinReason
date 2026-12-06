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


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False).encode('utf-8')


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
