"""Use the sealed original Unit4 compiler verbatim, with exact subset guards."""
from . import plan as design
from companions.large_batch1_v3 import collection as original
wire, judges = original.wire, original.judges
quote, capture, software_envelope = original.quote, original.capture, original.software_envelope


def request(plan, template, accepted, prices, now):
    design.require(plan == design.build(), 'Exact continuation plan')
    position = template['position']
    design.require(0 <= position < 58, 'Exact continuation position')
    origin_position = design.POSITIONS[position]
    origin = design.read(design.ORIGIN / 'run/MANIFEST.json')
    old = origin['templates'][origin_position]
    design.require(all(template[k] == old[k] for k in ('kind', 'slot_id', 'provider', 'quote_micro')), 'Original slot/route/quote')
    inherited = plan['inherited_answers']
    design.require(all(accepted.get(k) == v for k, v in inherited.items()), 'Inherited answer changed')
    allowed = set(inherited) | {s['id'] for s in plan['candidate_slots']}
    design.require(set(accepted) <= allowed, 'No protected or unrelated answer may be adopted')
    result = original.request(design.original_plan(), old, accepted, prices, now)
    source = next((x['request'] for x in design.read(design.WORK / 'SOURCE_REQUESTS.json')['requests']
                   if x['origin_position'] == origin_position), None)
    if source is not None:
        design.require(result == source, 'Frozen known request changed')
    else:
        design.require(origin_position in range(49, 61), 'Only12 new-answer-bound reviews may defer identity')
    return result
