"""Carry the combined closed books once; never reclassify historical outcomes."""
from .common import ROOT,read,digest,require


def load(binding):
    if not binding:return {'answers':{},'accepted':{},'records':[],'control_records':[],'slots':[],'block_incidents':[],'transport_incidents':[]}
    for name,h in binding['source_hashes'].items():require(digest(ROOT/name)==h,'Closed predecessor changed: '+name)
    audit=read(ROOT/binding['verification_path']);combined=audit['combined']
    slots=read(ROOT/binding['original_plan_path'])['slots']
    records=combined['records'];require(len(records)==137 and len(combined['accepted'])==132,'Exact closed combined inventory')
    transport_slots={r['slot'] for r in binding['historical_transport_incidents']}
    control=[]
    for r in records:
        if r['outcome']!='unknown':control.append(r)
        elif r['slot'] in transport_slots:
            # Control-only marker preserves the three-consecutive-error tail.
            # The result inventory and historical book remain UNKNOWN.
            control.append({**r,'outcome':'historical_transport_incident','historical_outcome':'unknown'})
    return {'answers':{sid:r['answer'] for sid,r in combined['accepted'].items() if r['answer'] is not None},
        'accepted':combined['accepted'],'records':records,'control_records':control,'slots':slots,
        'block_incidents':audit['provider_content_block_incidents'],'transport_incidents':binding['historical_transport_incidents']}
