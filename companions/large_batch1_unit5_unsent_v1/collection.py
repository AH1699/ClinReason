"""Use the sealed original Unit5 compiler verbatim, with exact subset guards."""
import hashlib
from . import plan as design
from companions.large_batch1_v4 import collection as original
wire, judges = original.wire, original.judges
quote, capture, software_envelope = original.quote, original.capture, original.software_envelope


def request(plan, template, accepted, prices, now):
    design.require(plan == design.build(), 'Exact continuation plan')
    position = template['position']
    design.require(0 <= position < 69, 'Exact continuation position')
    origin_position = design.POSITIONS[position]
    origin = design.read(design.ORIGIN / 'run/MANIFEST.json')
    old = origin['templates'][origin_position]
    design.require(all(template[k] == old[k] for k in ('kind', 'slot_id', 'provider', 'quote_micro')), 'Original slot/route/quote')
    inherited = plan['inherited_answers']
    design.require(all(accepted.get(k) == v for k, v in inherited.items()), 'Inherited answer changed')
    design.require(all(hashlib.sha256(v['text'].encode()).hexdigest() == v['answer_sha256'] for v in accepted.values()), 'Accepted answer hash changed')
    allowed = set(inherited) | {s['id'] for s in plan['candidate_slots']}
    design.require(set(accepted) <= allowed, 'No protected or unrelated answer may be adopted')
    result = original.request(design.original_plan(), old, accepted, prices, now)
    source = next((x['request'] for x in design.read(design.WORK / 'SOURCE_REQUESTS.json')['requests']
                   if x['origin_position'] == origin_position), None)
    if source is not None:
        design.require(result == source, 'Frozen known request changed')
    else:
        design.require(origin_position in design.POSITIONS and origin_position >= 28, 'Only new-answer-bound reviews may defer identity')
    return result
