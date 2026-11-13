"""One offline schema simplification; not a request composer or paid adapter.

Preserve the full local contract. Remove only array/numeric bounds from the
provider grammar, following documented complexity guidance. The closed batch is
used as an exposed software fixture, never made eligible for another call.
"""
from copy import deepcopy

from . import action_observation_batch as frozen

VERSION = 'action-schema-projection-offline-1'
BOUNDS = frozenset(('minItems', 'maxItems', 'minimum', 'maximum'))
KEYS = BOUNDS | {'type', 'properties', 'required', 'additionalProperties', 'items', 'enum'}
CODEC_SHA = '5ca117cc90940801262d17529befdabebbb629cdeb211836b012a28c6ae63917'


def project(schema):
    """Return a separate schema and exact removal log; never mutate the input.

    This deliberately accepts only the observed schema dialect. New keywords
    need an explicit design change, not silent omission or generic passthrough.
    Paths are JSON pointers so a property name cannot be mistaken for a keyword.
    """
    removed = []

    def visit(node, path):
        frozen.q.require(type(node) is dict and not set(node) - KEYS,
                         'Unsupported schema node or keyword')
        frozen.q.require(node.get('type') in ('object', 'array', 'string', 'integer', 'number', 'boolean'),
                         'Unsupported schema type')
        result = {}
        for key, value in node.items():
            if key in BOUNDS:
                frozen.q.require(type(value) is int and value >= 0 and
                    node['type'] in (('array',) if key in ('minItems', 'maxItems') else ('integer', 'number')),
                    'Unexpected bound shape; no implicit conversion')
                removed.append({'path': path + '/' + key, 'keyword': key, 'value': value})
            elif key == 'properties':
                frozen.q.require(type(value) is dict and all(type(k) is str for k in value),
                                 'Object properties required')
                result[key] = {name: visit(child, path + '/properties/' +
                    name.replace('~', '~0').replace('/', '~1')) for name, child in value.items()}
            elif key == 'items':
                result[key] = visit(value, path + '/items')
            else:
                if key == 'additionalProperties':
                    frozen.q.require(type(value) is bool, 'Schema-valued additional properties unsupported')
                elif key in ('required', 'enum'):
                    frozen.q.require(type(value) is list and all(type(v) is str for v in value),
                                     'Only string required/enum lists supported')
                result[key] = deepcopy(value)
        return result

    return {'schema': visit(schema, ''), 'removed_bounds': removed}


def inspect():
    """Pure fixture analysis; emits no endpoint, request body or runnable plan."""
    path = frozen.ROOT / 'benchmark/partner_beta/action_observation_batch.py'
    frozen.q.require(frozen._sha(path.read_bytes()) == CODEC_SHA, 'Frozen local codec changed')
    request = frozen.compose()
    original = request['body']['response_format']['schema']
    projection = project(original)
    return {'version': VERSION, **projection,
        'original_schema_sha256': frozen._sha(frozen.wire.encoded(original)),
        'projected_schema_sha256': frozen._sha(frozen.wire.encoded(projection['schema'])),
        'original_schema_bytes': len(frozen.wire.encoded(original)),
        'projected_schema_bytes': len(frozen.wire.encoded(projection['schema'])),
        'removed_bound_count': len(projection['removed_bounds']),
        'local_contract_sha256': frozen.SPEC_SHA256, 'local_codec_sha256': CODEC_SHA,
        'fixture_reviewer_view_sha256': request['reviewer_visible_sha256'],
        'full_contract_kept_local_and_in_fixture_instruction': True,
        'provider_state_count': None, 'provider_acceptance_verified': False,
        'model_or_clinical_evidence': False, 'semantic_equivalence_claimed': False,
        'closed_batch_eligible': False, 'runtime_installed': False,
        'provider_calls': 0, 'new_reservation_usd': '0.000000',
        'meaning': 'Smaller schema only. It admits structurally shaped values that strict local validation '
                   'must reject. It does not establish serving acceptance, response quality or new eligibility.'}
