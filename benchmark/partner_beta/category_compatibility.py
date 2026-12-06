"""Offline compilation against the existing Alpha contract, without adoption."""
from copy import deepcopy
import hashlib,json
from pathlib import Path
from benchmark.validation import validate_case
from . import category_workflow as workflow

ROOT=Path(__file__).resolve().parents[2]
SOURCE='data/projections/category_numeric_compatibility_v1.json'
SOURCE_SHA='d9db863963c3f32514354d3377fef238642b926f6b9272736e65891951902d6e'


def load():
    raw=(ROOT/SOURCE).read_bytes()
    workflow.require(hashlib.sha256(raw).hexdigest()==SOURCE_SHA,'Category compatibility source changed')
    value=json.loads(raw);workflow.require(value['adopted'] is False,'No contract adoption')
    return value


def build(source=None,package=None):
    source=load() if source is None else source
    package=workflow.load_package() if package is None else package
    variants={v['binding']['prepared_case_id']:v for v in package['variants']}
    rows=[]
    for proposal in source['proposal']['variants']:
        case=proposal['candidate_case'];binding=proposal['binding'];cid=binding['prepared_case_id']
        # The preserved package carries source-array indexes; its portable
        # projection intentionally retains the identities/hashes, not indexes.
        identity={k:v for k,v in binding.items() if k not in
            ('payload_packet_index','observation_template_index','prospective_case_artifact')}
        workflow.require(cid in variants and identity==variants[cid]['binding'],'Prepared case binding changed')
        selected=variants[cid]['packet']
        reference=selected['reference_content']
        workflow.require(type(reference) is str or (type(reference) is list and
            all(type(x) is str for x in reference)),'Reference source shape differs')
        reference='\n'.join(reference) if type(reference) is list else reference
        workflow.require(case['prompt']==selected['candidate_prompt_proposed']
            and case['critical_requirements']==selected['requirements']
            and case['reference_answer']==reference,'Selected content changed')
        workflow.require(proposal['approved_for_numeric_use'] is False,'Proposal is not adopted')
        issues=validate_case(case,source['rubric'],source['authoring'],release_ready=False)
        errors=[x for x in issues if x['level']=='error']
        # Missing clinical decisions are never filled just to make a packet compile.
        packet=None if errors else {'instruction':source['judge_instruction'],'case':deepcopy(case),
            'rubric':deepcopy(source['rubric']),'candidate_answer':None,
            'candidate_answer_state':'not_collected','judge_result':None,'numeric_use_adopted':False}
        rows.append({'binding':deepcopy(binding),'category':case['category'],
            'structurally_compatible':not errors,'structural_errors':errors,
            'applicable_dimensions':deepcopy(case['applicable_dimensions']),
            'critical_errors':deepcopy(case['critical_errors']),
            'candidate_prompt':case['prompt'],'review_packet_template':packet,
            'planned_answers':2,'planned_reviews':4,'collected_answers':0,'collected_reviews':0,
            'numeric_ready':False,'category_score':None,'overall_score':None,
            'remaining_conditions':['Actual candidate answers and their bound judge reviews are absent.',
                'This proposal does not adopt an Alpha baseline or category aggregation.']+
                (['Dimension applicability and severity decisions remain unresolved.'] if errors else [])})
    workflow.require(len(rows)==12 and len({r['binding']['prepared_case_id'] for r in rows})==12,'All selected variants remain')
    return {'format':'existing-alpha-category-compatibility-v1','source_projection_sha256':SOURCE_SHA,
        'source_sha256':source['source_sha256'],'rows':rows,'planned_variants':12,
        'compatible_template_count':sum(r['structurally_compatible'] for r in rows),
        'blocked_template_count':sum(not r['structurally_compatible'] for r in rows),
        'planned_answers':24,'planned_reviews':48,'missing_answers':24,'missing_reviews':48,
        'current_rubric_version':source['rubric']['version'],'existing_scoring_rules':source['scoring_rules'],
        'adopted':False,'provider_calls':0,'historical_scores_changed':False,
        'category_score':None,'overall_score':None,'clinical_validation':False,
        'instruction':'Templates are inert, never dispatch permits. References stay out of candidate inputs. Unresolved variants remain in the denominator; structural compatibility is not scoring readiness.'}


def render(value):
    lines=['Category compatibility with the existing Alpha contract / 既有 Alpha 合同兼容性','',
        'Eight inert review templates compile; four communication variants remain blocked.',
        '八份评审模板结构兼容；四份沟通病例保留未决项。结构通过不等于采用评分方案。',
        'Real answers/reviews remain missing: 24/48. No scores, penalties or severities are inferred.','',
        '| Case | Language | Template | Unresolved fields |','|---|---|---|---|']
    for r in value['rows']:
        paths=', '.join(x['path'] for x in r['structural_errors']) or 'none structurally; proposal still unadopted'
        lines.append(f"| {r['binding']['prepared_case_id']} | {r['binding']['language']} | {'inert template' if r['structurally_compatible'] else 'blocked'} | {paths} |")
    return '\n'.join(lines)+'\n'
