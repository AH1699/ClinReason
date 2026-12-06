"""Offline draft-anchor workbench. No live scoring, provider or budget operations."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import hashlib,json
from . import unified_natural_reporting_v1 as inventory
from .unified_scoring_v1 import sha
from .unified_scoring_design_v1 import require

ROOT=Path(__file__).resolve().parents[2]
SOURCE='config/unified_anchor_lab_v1.json'
SOURCE_SHA='63e392e912692fa9ce9d06c70b56feb49297b6d68bc2cd486bf28a65ef09b4bf'


def draft_level(observations,features):
    """Only authored/declaratively reviewed observations, never text extraction."""
    require(set(observations)=={'gate','domains','contradiction'} and type(observations['contradiction']) is bool,'Exact observation fields')
    require(len(features)==3 and len(set(features))==3 and set(observations['domains'])==set(features),'Three source-bound domains')
    gate=observations['gate'];values=[observations['domains'][f] for f in features]
    require(all(v is None or type(v) is bool for v in [gate,*values]),'Explicit true/false/unknown only')
    if gate is None or any(v is None for v in values) or observations['contradiction']:return None
    count=sum(values)
    if not gate:return None if count else 0
    return count+1


def analyze(config,material):
    require(config['status']=='offline_prospective_drafts_not_adopted' and config['material_sha256']==sha(material),'Bound draft/material version')
    require(config['provider_calls']==0 and config['new_holds_micro']==0 and not any(config[k] for k in ('historical_scores_changed','mixed_level_adopted','live_dispatch_ready','measured_model_results')),'Offline only')
    source={};unresolved={}
    for row in material['rows']:
        for q in row['requirements']:
            k=(q['criterion_id'],row['language']);require(k not in source,'Duplicate source criterion/language')
            source[k]=(row,q)
            if not q['development_five_levels_available']:unresolved[k]=(row,q)
    require(len(source)==84 and len(unresolved)==74,'Preserved denominators')
    classification={};bound=set()
    for row in config['classification']:
        ident=row['criterion_id'];require(ident not in classification,'Duplicate classification');classification[ident]=row
        require(row['kind'] in ('few_states','compound_unordered','negative_boundary','draft_multidomain'),'Explicit classification')
        require({b['language'] for b in row['bindings']}=={'en','zh-Hans'} and len(row['bindings'])==2,'Both languages')
        for binding in row['bindings']:
            key=(ident,binding['language']);require(key in unresolved and key not in bound,'Unexpected/duplicate binding');bound.add(key)
            r,q=unresolved[key]
            require(row['group']==r['group'] and binding['source_packet_sha256']==sha(r['source_packet']) and
                    binding['exact_requirement']==q['exact_requirement'] and binding['requirement_sha256']==sha(q['exact_requirement']),'Source requirement changed')
    require(bound==set(unresolved) and len(classification)==37,'All unresolved requirements classified')
    drafts={}
    for d in config['drafts']:
        ident=d['criterion_id'];require(ident not in drafts and classification[ident]['kind']=='draft_multidomain','Only classified drafts');drafts[ident]=d
        require(d['source_bindings']==classification[ident]['bindings'] and d['status']=='prospective_draft_not_adopted' and not d['live_dispatch_ready'] and not d['clinical_validation'],'Draft cannot be promoted')
        require(set(d['levels'])=={'en','zh-Hans'} and all(len(v)==5 and len(set(v))==5 for v in d['levels'].values()),'Five distinct descriptions in both languages')
        for lang in ('en','zh-Hans'):
            packet=source[(ident,lang)][0]['source_packet']
            require(d['pending_prompt_clarification']==('unadopted clarification' in packet.get('source','')),'Pending source change must remain visible')
    require(set(drafts)=={k for k,v in classification.items() if v['kind']=='draft_multidomain'} and len(drafts)==2,'Fixed two drafts')
    outcomes=[];ids=set();bank={}
    for f in config['fixtures']:
        require(f['id'] not in ids and f['criterion_id'] in drafts and f['language'] in ('en','zh-Hans'),'Unique known authored example');ids.add(f['id'])
        require(f['origin']=='authored_offline_boundary_example_not_model_answer' and f['provider_calls']==0 and type(f['text']) is str and f['text'].strip(),'Authored origin')
        level=draft_level(f['declared_observations'],drafts[f['criterion_id']]['features']);require(level==f['expected_draft_level'],'Declared boundary example inconsistent')
        outcomes.append({'fixture_id':f['id'],'draft_level':level,'model_measurement':False});bank[f['id']]=f
    require(len(outcomes)==40,'Fixed forty offline examples')
    boundaries=[]
    for ident,d in drafts.items():
        for lang in ('en','zh-Hans'):
            prefix=ident+'/'+lang+'/'
            for lo,hi in ((2,3),(3,4)):
                a=bank[prefix+'level'+str(lo)];b=bank[prefix+'level'+str(hi)]
                changed=[k for k in d['features'] if a['declared_observations']['domains'][k]!=b['declared_observations']['domains'][k]]
                require(len(changed)==1 and a['text'] in b['text'],'Minimal boundary adds exactly one declared domain')
                boundaries.append({'criterion_id':ident,'language':lang,'lower':a['id'],'upper':b['id'],'changed_domain':changed[0],'levels':[lo,hi],'authored_not_empirical':True})
    by_group={g:dict(Counter(r['kind'] for r in classification.values() if r['group']==g)) for g in material['category_scores']}
    return {'classification_is_provisional':True,'unresolved_unique_requirements':37,'unresolved_language_slots':74,'classification_counts_unique':dict(Counter(r['kind'] for r in classification.values())),
        'by_group':by_group,'current_development_five_level_slots':10,'draft_unique_requirements':2,'draft_language_slots':4,'newly_operational_slots':0,
        'hypothetical_development_slots_if_validated_and_adopted':14,'still_unresolved_slots_even_then':70,
        'planned_judge_observations':168,'current_unreviewable_observations':148,'authored_examples':40,'boundary_pairs':boundaries,'fixture_results':outcomes,
        'fixture_checks_are_not_semantic_validation':True,'text_extraction_implemented':False,'model_measurements':0,'provider_calls':0,'new_holds_micro':0,
        'category_scores':deepcopy(material['category_scores']),'overall_score':None,'historical_scores_changed':False,'mixed_level_adopted':False,'drafts_adopted':False,
        'pending_prompt_clarification_drafts':[d['criterion_id'] for d in drafts.values() if d['pending_prompt_clarification']]}


def build():
    raw=(ROOT/SOURCE).read_bytes();require(hashlib.sha256(raw).hexdigest()==SOURCE_SHA,'Draft source changed')
    c=json.loads(raw);return {'config':c,'analysis':analyze(c,inventory.build()['material'])}


def render(v,language='en'):
    a=v['analysis']
    if language=='zh-Hans':
        return (f"## 类别评分描述：离线草案\n\n37项未解决要求（中英共74项）已经逐项登记。只有两项知识类要求进入五档草案：指南的时效、来源权威性与地区适用性；以及研究的不良影响、人群适用性与质量。40个手写例子和8组2–3／3–4边界对照完成软件核对。它们不是模型回答、临床验证或语言评审结果。\n\n"
                "当前可用描述仍为10项，未解决仍为74项；新增可执行描述为0。四个草案语言单元即使将来通过验证和采用，也只会将未解决项降到70，分类与总分仍不能补齐。其中一项病例提示还有未采用的澄清，不能据此直接发起调用。\n\n"
                "检查的是按作者声明的观察量计算档位的逻辑，不是自动理解文本。疑义、矛盾及不满足前提的组合留空；不能把提到几个词算作覆盖。旧MEDSAFE分歧没有重判，三档／二元方案仍待定。本次没有付费调用、预留或历史改分。\n\n")
    return ("## Offline category-anchor draft package\n\nAll 37 unresolved requirements (74 language slots) are classified. Two knowledge requirements have prospective five-level drafts: guideline currency/authority/jurisdiction and harms/population applicability/study quality. Forty authored examples and eight 2–3/3–4 boundary pairs pass declarative software checks; they are not model answers, clinical validation or language-review results.\n\n"
            "Current development slots remain 10 and unresolved slots remain 74; newly operational slots: zero. Even eventual validation and adoption of all four draft language slots would leave 70 unresolved. Category/overall remain missing. One draft inherits a pending prompt clarification and cannot be dispatched on that basis.\n\n"
            "The evaluator checks declared observations, not natural-language extraction. Ambiguity, contradiction and non-nested observations stay null; bare terminology earns no coverage. The old MEDSAFE disagreement is untouched and mixed-level scoring remains pending. No paid calls, new holds or historical regrading.\n\n")


def review_packet(v):
    text='# Prospective anchor review packet / 评分描述审阅包\n\nDraft only. No live activation or model evidence. / 仅供草案审阅，未启用，也不是模型实测。\n\n'
    text+=render(v)+render(v,'zh-Hans')
    for d in v['config']['drafts']:
        text+='\n## '+d['criterion_id']+'\n\n'
        text+='Pending source-prompt clarification / 病例提示澄清待采用: '+str(d['pending_prompt_clarification'])+'\n\n'
        for binding in d['source_bindings']:
            lang=binding['language'];text+='### '+lang+'\n\nOriginal requirement / 原要求: '+binding['exact_requirement']+'\n\n'
            for i,desc in enumerate(d['levels'][lang]):text+=f'- {i}: {desc}\n'
            text+='\nAuthored examples / 手写示例（非模型结果）:\n\n'
            for f in v['config']['fixtures']:
                if f['criterion_id']==d['criterion_id'] and f['language']==lang:
                    text+=f"- **{f['id'].rsplit('/',1)[-1]}** — declared draft level / 作者预期档位: {f['expected_draft_level']}\n\n  {f['text']}\n\n"
        text+='Review concerns: the 0/1 recognition distinction and equal domain-completeness increments need independent semantic review; cross-language equivalence is authored, not certified. Contradictions remain unresolved rather than being averaged.\n\n'
        text+='审阅重点：0档与1档的区别是否确实可观察；每增加一个决策方面是否足以形成相邻档；中文和英文是否表达同一要求。作者写出了对应例子，不代表已经通过语言或临床审阅。\n\n'
    return text
