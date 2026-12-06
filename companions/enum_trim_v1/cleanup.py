"""Preserve raw bytes; only trim enum string VALUES, then invoke strict validation."""
import hashlib
import json
from copy import deepcopy
from benchmark.partner_beta.unified_provider_bridge_v1 import strict_json
from companions.evidence_review_v6 import protocol

VERSION = 'fixed-enum-edge-whitespace-v1'

def clean(raw, schema):
    if type(raw) is not bytes:
        raise ValueError('Raw response must be preserved bytes')
    original = strict_json(raw, protocol.base.LIMIT)
    changes = []
    def walk(value, spec, path):
        allowed = spec.get('enum', [])
        if type(value) is str and value not in allowed and value.strip() in allowed:
            changed = value.strip()
            changes.append({'path': path, 'before': value, 'after': changed})
            return changed
        if type(value) is dict:
            return {k: walk(v, spec.get('properties', {}).get(k, {}), path + [k]) for k, v in value.items()}
        if type(value) is list:
            return [walk(v, spec.get('items', {}), path + [i]) for i, v in enumerate(value)]
        return deepcopy(value)
    cleaned = walk(original, schema, [])
    output = json.dumps(cleaned, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode() if changes else raw
    return output, {'version': VERSION, 'raw_sha256': hashlib.sha256(raw).hexdigest(),
                    'cleaned_sha256': hashlib.sha256(output).hexdigest(), 'changes': changes}

def inspect(packet, raw, *, expected_binding):
    # Verify the saved packet even before obtaining its enum allowlists.
    protocol.base.require(packet == protocol.upgrade(packet['parent']), 'Protocol drift')
    cleaned, audit = clean(raw, packet['output_schema'])
    receipt = protocol.inspect(packet, cleaned, expected_binding=expected_binding)
    return {'receipt': receipt, 'cleanup': audit, 'raw': raw, 'cleaned': cleaned}
