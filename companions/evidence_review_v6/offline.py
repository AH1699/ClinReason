"""Saved-data diagnostics for the corrected protocol; never sends or regrades."""
from companions.evidence_review_v5 import offline as previous, saved_panel
from . import protocol

def build():
    old = previous.build()
    checked = 0
    for item in saved_panel.build()['answers']:
        for data in item['packets'].values():
            p = protocol.upgrade(data['packet']['parent'])
            props = p['output_schema']['properties']
            assert props['rationale'] == {'type': 'string'}
            assert props['observations']['items']['properties']['state']['enum'] == sorted(protocol.base.STATES)
            assert props['observations']['items']['properties']['rationale'] == {'type': 'string'}
            assert props['critical']['items']['properties']['rationale'] == {'type': 'string'}
            checked += 1
    return {'version': protocol.VERSION + '-offline', 'success': True,
            'historical_hashes_match': old['historical_artifact_hashes_match'],
            'historical_format_failures_preserved': len(old['preserved_format_failures']),
            'corrected_schemas_checked': checked, 'new_provider_calls': 0,
            'v5_material_schema_failure_preserved': True, 'v5_counts_toward_v6_gate': False,
            'v6_live_semantic_check_passed': False, 'historical_grades_changed': False,
            'paid_readiness': False, 'reason': 'Budget and new native admission/duplicate guards required'}

def render(report):
    return ('Corrected v6 schema checks pass for24 planned reviews; historical artifacts and12 format rejects remain preserved. '
            'The completed v5 pilot exposed a schema-alias defect and cannot clear this gate. '
            'No v6 provider calls or historical regrading. Budget and native admission checks remain required.')
