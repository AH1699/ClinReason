"""Offline prospective evidence selection; no receipt conversion or provider path.

Offsets are Unicode codepoint, half-open [start, end), never UTF-8 byte or
UTF-16 offsets. Keep the expected catalogue digest outside model output.
Provenance does not establish semantic support, completeness or a score.
"""
import hashlib
import json


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode('utf-8')).hexdigest()


def build(sources, spans):
    """Create an exact, host-authored catalogue; all sources retain full context."""
    if not isinstance(sources, dict) or not sources or set(sources) != set(spans):
        raise ValueError('Exact nonempty source/span inventory required')
    entries = []
    for example_id, source in sorted(sources.items()):
        if not isinstance(example_id, str) or not example_id or not isinstance(source, str) or not source:
            raise ValueError('Nonempty example identity and source required')
        seen = set()
        for span in spans[example_id]:
            if not isinstance(span, (tuple, list)) or len(span) != 2:
                raise ValueError('A half-open codepoint span is required')
            start, end = span
            if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(source):
                raise ValueError('Invalid codepoint span')
            if (start, end) in seen:
                raise ValueError('Duplicate span')
            seen.add((start, end))
            binding = {'example_id': example_id, 'source_sha256': digest(source),
                       'start': start, 'end': end, 'text': source[start:end]}
            entries.append({'id': 'ev-' + digest(binding), **binding})
        if not seen:
            raise ValueError('Each source needs at least one span')
    return {'version': 'prospective-evidence-catalog-v1',
            'offsets': 'unicode-codepoint-half-open', 'sources': dict(sources),
            'entries': entries}


def resolve(catalog, expected_digest, sources, example_id, selected_ids):
    """Resolve IDs only against a separately pinned catalogue and exact sources."""
    if digest(catalog) != expected_digest or catalog.get('sources') != sources:
        raise ValueError('Stale or altered catalogue/source binding')
    if example_id not in sources:
        raise ValueError('Unknown example')
    if not isinstance(selected_ids, list) or len(selected_ids) > 4 or any(
            not isinstance(i, str) for i in selected_ids):
        raise ValueError('At most four evidence IDs required')
    if len(set(selected_ids)) != len(selected_ids):
        raise ValueError('Duplicate evidence ID')
    spans = {key: [] for key in sources}
    for entry in catalog['entries']:
        if entry['example_id'] not in spans:
            raise ValueError('Unknown catalogue example')
        spans[entry['example_id']].append((entry['start'], entry['end']))
    if build(sources, spans) != catalog:
        raise ValueError('Catalogue spans or exact text differ')
    by_id = {entry['id']: entry for entry in catalog['entries']}
    selected = []
    for evidence_id in selected_ids:
        entry = by_id.get(evidence_id)
        if entry is None or entry['example_id'] != example_id:
            raise ValueError('Unknown or cross-example evidence ID')
        selected.append(dict(entry))
    return selected
