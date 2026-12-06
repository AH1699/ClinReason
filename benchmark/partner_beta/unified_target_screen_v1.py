"""Finite read-only target/identity screening against explicitly registered history.

No global-completeness claim or proof that paraphrases are semantically novel.
Never scans credentials, unregistered assets or the whole workspace.
"""
from pathlib import Path
import json
import sqlite3
import unicodedata

from . import unified_epoch_binding_v1 as inherited
from . import unified_provider_bridge_v1 as bridge
from .unified_scoring_v1 import sha
from .unified_scoring_design_v1 import require


def normalized(text):
    return ' '.join(unicodedata.normalize('NFC', text).casefold().split())


def strings(value, depth=0):
    require(depth <= 24, 'Historical payload nesting exceeds reviewed limit')
    if isinstance(value, dict):
        for child in value.values(): yield from strings(child, depth + 1)
    elif isinstance(value, list):
        for child in value: yield from strings(child, depth + 1)
    elif isinstance(value, str):
        yield value
        raw = value.strip()
        if raw.startswith(('{', '[')):
            try: decoded = json.loads(raw)
            except (ValueError, RecursionError): return
            yield from strings(decoded, depth + 1)


def matching_targets(value, targets):
    found = set()
    needles = [(t['answer_sha256'], normalized(t['text'])) for t in targets]
    require(all(len(text) >= 40 for _, text in needles), 'Target too short for whole-answer history screen')
    for text in strings(value):
        text = normalized(text)
        for digest, needle in needles:
            if needle in text: found.add(digest)
    return sorted(found)


def screen(panel, root):
    root = Path(root).resolve(); bound = inherited.build(root)
    recheck = json.loads((root / inherited.RECHECK).read_text())
    matches = []; checked = 0
    for name, expected in recheck['source_payload_sha256'].items():
        path = inherited.local(root, name)
        require(inherited.digest(path) == expected, 'Historical payload changed during screen')
        # Payloads are saved JSON requests, not provider output repair candidates.
        data = json.loads(path.read_bytes())
        for target in matching_targets(data, panel['targets']):
            matches.append({'source': name, 'target_sha256': target})
        checked += 1
    canonical_rows = 0
    with sqlite3.connect((root / inherited.CANONICAL).as_uri() + '?mode=ro', uri=True) as db:
        tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
                  if r[0] == 'requests' or r[0].startswith('cr_') and r[0].endswith('_requests')]
        for table in sorted(tables):
            require(table.replace('_', '').isalnum(), 'Unexpected table name')
            for ident, raw in db.execute('SELECT id,request FROM "' + table + '" WHERE request IS NOT NULL'):
                data = json.loads(raw)
                for target in matching_targets(data.get('payload', data), panel['targets']):
                    matches.append({'source': inherited.CANONICAL + ':' + table + ':' + ident, 'target_sha256': target})
                canonical_rows += 1
    rows = []
    for item in panel['plans']:
        for packet in item['packets']:
            settings = panel['settings'][packet['judge']]
            bridge.validate_settings(settings)
            require(packet['settings_sha256'] == sha(settings), 'Settings identity changed')
            body = bridge.encoded(bridge._body(packet, settings))
            rows.append({'id': packet['id'], 'logical': packet['logical'], 'semantic': packet['semantic'],
                         'payload_sha256': bridge.digest(body), 'payload_bytes': len(body)})
    require(len(rows) == panel['planned_requests'] == 24, 'Finite request scope changed')
    identities = inherited.screen_requests(bound, rows)
    inherited.verify_files(root, bound['protected_files'])
    return {'format': 'unified-five-level-target-screen-v1', 'material_sha256': panel['material_sha256'],
            'target_manifest_sha256': sha(panel['targets']), 'inherited_binding_sha256': bound['binding_sha256'],
            'registered_payload_files_checked': checked, 'canonical_serialized_requests_checked': canonical_rows,
            'targets_checked': len(panel['targets']), 'request_identities_checked': len(rows),
            'target_text_matches': matches, 'request_identity_screen': identities,
            'request_body_manifest': rows, 'history_index_complete': False,
            'semantic_novelty_proven': False, 'case_context_previously_exposed': True,
            'screen_clear_within_registered_scope': not matches and identities['known_identity_clear'],
            'native_dispatch_authorized': False, 'actual_calls': 0, 'new_holds_micro': 0}
