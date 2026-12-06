"""Separate an adjacent boundary target from uncertainty about an example's grade.

Draft contract only. It neither parses old receipts nor changes the frozen V1 gate.
"""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[2]
ANALYSIS=ROOT/'work/common-category-review-v1/ANALYSIS.json'
ANALYSIS_SHA='3e650ffba9f3962cb87559e83ff1f50a67b8e59667395804955125bc21d06b07'
INSTRUCTION='''Review the requested adjacent boundary using a short bilingual challenge answer. The pair naming the boundary is metadata, not a demand for two plausible grades. Apply the proposed anchors to your example. If its grade is resolved, return one assigned level and no alternatives, even when the example tests an adjacent boundary. If genuine ambiguity remains, return no assigned level, at least two plausible alternatives and the unresolved distinction. If you cannot assess the boundary, return no invented example or levels and explain why. A negative or unassessable finding is valid. These are reviewer-authored development examples, not gold, natural answers or evidence of clinical validity. Do not alter prior receipts, scores or gates.'''
ORIGINS=('primary_source_rule','authored_scenario_fact','arithmetic_derivation','author_inference','author_scoring_design')
def require(ok,message):
 if not ok:raise ValueError(message)
def exact(obj,keys):require(type(obj) is dict and set(obj)==set(keys),'Exact fields required')
def text(value):require(type(value) is str and value.strip() and len(value)<=1200,'Bounded nonempty text')
def validate_boundary(value):
 exact(value,('boundary','examples','assessment'))
 require(value['boundary'] in ('2_3','3_4'),'Declared adjacent target')
 exact(value['examples'],('en','zh-Hans'));a=value['assessment'];exact(a,('state','assigned_level','alternatives','rationale'));text(a['rationale'])
 require(type(a['alternatives']) is list and len(set(a['alternatives']))==len(a['alternatives']) and all(type(x) is int and 0<=x<=4 for x in a['alternatives']),'Distinct five-level alternatives')
 if a['state']=='unassessable':
  require(all(x is None for x in value['examples'].values()) and a['assigned_level'] is None and not a['alternatives'],'No invented evidence for unassessable boundary')
 else:
  for x in value['examples'].values():text(x)
  if a['state']=='resolved':require(type(a['assigned_level']) is int and 0<=a['assigned_level']<=4 and not a['alternatives'],'One resolved grade, not a competing pair')
  elif a['state']=='ambiguous':require(a['assigned_level'] is None and len(a['alternatives'])>=2,'Genuine unresolved alternatives without a forced grade')
  else:raise ValueError('Unknown assessment state')
 return {'schema_valid':True,'resolved_within_requested_pair':a['state']=='resolved' and a['assigned_level'] in map(int,value['boundary'].split('_')),'semantic_validity_verified':False,'old_gate_changed':False,'automatic_adoption':False}

def validate_claim(value):
 exact(value,('claim_id','text','origin','source_url','locator','inputs','inference_limit'))
 text(value['claim_id']);text(value['text']);require(value['origin'] in ORIGINS,'Explicit provenance type')
 require(type(value['inputs']) is list and all(type(x) is str and x for x in value['inputs']),'Declared dependencies')
 if value['origin']=='primary_source_rule':
  require(type(value['source_url']) is str and value['source_url'].startswith('https://'),'Primary source URL');text(value['locator'])
 else:require(value['source_url'] is None and value['locator'] is None,'Do not attribute authored facts or scores to a guideline')
 if value['origin'] in ('arithmetic_derivation','author_inference'):
  require(bool(value['inputs']),'Derivation inputs');text(value['inference_limit'])
 else:require(value['inference_limit'] is None,'No decorative inference field')
 return {'structurally_typed':True,'source_truth_verified':False,'numeric_adoption':False}

def audit_closed():
 require(hashlib.sha256(ANALYSIS.read_bytes()).hexdigest()==ANALYSIS_SHA,'Frozen analysis changed')
 a=json.loads(ANALYSIS.read_bytes());rows=a['boundary_challenges']
 return {'source_analysis_sha256':ANALYSIS_SHA,'planned_boundary_challenges':len(rows),'two_alternative_examples':sum(len(x['challenge']['possible_levels'])==2 for x in rows),'case_eligible_under_frozen_gate':sum(x['case_eligible_for_separate_exploration'] for x in a['prospective_decisions']),'diagnosis':'V1 asks for plausible competing levels but numeric gate requires exactly one. Pair labels and adjudicated uncertainty were not separated. Independent source/inventory failures still leave all12 cases ineligible.','historical_gate_changed':False,'regraded_examples':0,'new_provider_calls':0}
