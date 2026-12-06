"""Repeatable saved-response regression, not a live judge acceptance record."""
import base64
import json
from . import protocol, saved_panel
from benchmark.partner_beta import unified_provider_bridge_v1 as wire


def build():
    root = saved_panel.ROOT
    preserved = json.loads((root / 'work/broader-benchmark-v1/MILESTONE_VERIFICATION.json').read_bytes())
    pins = {**preserved['source_verifications'], **preserved['artifacts']}
    if not all(saved_panel.sha(root / p) == h for p, h in pins.items()):
        raise ValueError('Historical milestone artifact changed')
    failures = []
    for b in range(1, 7):
        folder = root / f'work/broader-batch-{b}/run'
        for path in sorted(folder.glob('capture-*.json')):
            c = json.loads(path.read_bytes())['capture']
            if c['evaluation']['outcome'] != 'rejected':
                continue
            request_path = folder / path.name.replace('capture-', 'request-')
            request = json.loads(request_path.read_bytes())
            if request['kind'] != 'judge':
                raise ValueError('Unexpected rejected candidate')
            raw = json.loads(base64.b64decode(c['raw_base64']))
            text = wire.usage.original_wire._text(request['provider'], raw)
            p = protocol.upgrade(request['compiled_review']['compact_packet'])
            try:
                protocol.inspect(p, text.encode(), expected_binding=p['binding_sha256'])
            except ValueError as exc:
                failures.append({'source': str(path.relative_to(root)), 'source_sha256': saved_panel.sha(path),
                                 'original_reason': c['evaluation']['validation_error'],
                                 'still_rejected': True, 'prospective_validation_reason': str(exc),
                                 'historical_score_changed': False})
            else:
                raise ValueError('A historical invalid response was silently salvaged')
    if len(failures) != 12:
        raise ValueError('Expected twelve preserved format failures')
    selection = saved_panel.build()
    from companions.category_boundary_v1.bridge import native_shape
    from companions.broader_batch_6 import plan
    sizes = []
    for item in selection['answers']:
        for judge, data in item['packets'].items():
            p = data['packet']
            request = wire._body({k: p[k] for k in ('instruction', 'payload', 'output_schema')}, plan.judges.settings()[judge])
            if judge == 'google':
                request['response_format']['schema'] = native_shape(p['output_schema'])
            size = len(wire.encoded(request)) + 4096
            if size > 65536:
                raise ValueError('Diagnostic body exceeds reserved input scenario')
            sizes.append(size)
    return {'version': 'evidence-v5-offline-regression', 'success': True,
            'preserved_format_failures': failures, 'historical_artifact_hashes_match': True,
            'diagnostic_answers': 12, 'planned_diagnostic_reviews': 24,
            'maximum_body_bytes_plus_token_margin': max(sizes),
            'google_native_enum_constraints_removed': True,
            'prospective_provider_schema_acceptance_proven': False,
            'semantic_judge_checks_passed': False, 'new_provider_calls': 0,
            'historical_grades_changed': False, 'ready_for_paid_admission': False}


def render(report):
    return ('Offline evidence-review checks passed: twelve historical format failures remain rejected; '
            'all original milestone hashes match. Twelve saved answers/24 prospective reviews are prepared. '
            'No provider calls, historical regrading, or live semantic acceptance claim. '
            'Paid execution remains blocked by budget and uncompleted native admission checks.')
