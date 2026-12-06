"""Short model-facing aliases; full exact source binding remains host-verified.

Only new catalogues. Never repair, remap or accept a historical receipt.
"""
from benchmark.partner_beta import prospective_evidence_catalog_v1 as prior
digest=prior.digest

def build(sources,spans):
 old=prior.build(sources,spans);counts={k:0 for k in sources};entries=[]
 for row in old['entries']:
  k=row['example_id'];alias=f'{k}.s{counts[k]}';counts[k]+=1
  entries.append({**row,'id':alias,'provenance_sha256':row['id'][3:]})
 return {**old,'version':'prospective-evidence-alias-v2','entries':entries}

def resolve(catalog,expected_digest,sources,example_id,selected_ids):
 if digest(catalog)!=expected_digest or catalog.get('sources')!=sources:raise ValueError('Stale or altered catalogue/source binding')
 if example_id not in sources:raise ValueError('Unknown example')
 if type(selected_ids) is not list or len(selected_ids)>4 or any(type(i) is not str for i in selected_ids):raise ValueError('At most four exact aliases')
 if len(set(selected_ids))!=len(selected_ids):raise ValueError('Duplicate alias')
 spans={k:[] for k in sources}
 for e in catalog['entries']:
  if e['example_id'] not in spans:raise ValueError('Unknown catalogue example')
  spans[e['example_id']].append((e['start'],e['end']))
 if build(sources,spans)!=catalog:raise ValueError('Altered alias mapping or source text')
 by_id={e['id']:e for e in catalog['entries']};out=[]
 for alias in selected_ids:
  e=by_id.get(alias)
  if e is None or e['example_id']!=example_id:raise ValueError('Unknown or cross-example alias')
  out.append(dict(e))
 return out
