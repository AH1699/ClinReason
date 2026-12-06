"""Read the sealed closed run without reclassifying any historical outcome."""
from .common import ROOT, read, digest, require


def load(binding):
    if not binding:return {'answers':{},'accepted':{},'records':[],'known_records':[],'slots':[],'block_incidents':[]}
    for name,h in binding['source_hashes'].items():
        require(digest(ROOT/name)==h,'Closed predecessor changed: '+name)
    audit=read(ROOT/binding['verification_path'])
    plan=read(ROOT/binding['plan_path']);slots={s['id']:s for s in plan['slots']}
    records=[{**r,'model':slots[r['slot']]['model'],'inherited':True} for r in audit['records']]
    require(len(records)==12 and sum(r['outcome']=='unknown' for r in records)==1,'Exact closed outcomes required')
    return {'answers':{sid:r['answer'] for sid,r in audit['accepted'].items() if r['answer'] is not None},
        'accepted':audit['accepted'],'records':records,'known_records':[r for r in records if r['outcome']!='unknown'],
        'slots':plan['slots'],'block_incidents':binding['historical_block_incidents']}
