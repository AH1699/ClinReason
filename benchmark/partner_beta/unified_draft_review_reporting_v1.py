"""Read-only observations of independent draft reviews, never operational scores."""
from collections import Counter
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import hashlib,json
from .unified_scoring_v1 import sha
from .unified_scoring_design_v1 import require

ROOT=Path(__file__).resolve().parents[2]
SOURCE='data/projections/unified_draft_review_v1.json'
SOURCE_SHA='5de9692c57a4692624d14ecb0db30d5da507c22814c7eafb33d7e62021475479'
CRITERIA=('HC-GC-KNOW-003/initial/2','HC-GC-KNOW-004/initial/4')
LANGUAGES=('en','zh-Hans');JUDGES=('google','minimax')
NAMES=('level0','level1','level2','level3','level4','mention_only','grounded_statement','verbose_same_coverage','ambiguous_domain','contradictory')
TOPICS=('0_1_boundary','2_3_boundary','3_4_boundary','domain_equal_weight','language_clarity','source_fidelity','ambiguity_handling')


def analyze(closeout,settings):
    c=closeout
    require(c['planned_requests']==8 and sum(c['request_outcomes'].values())==8 and
            c['planned_example_observations']==80 and c['planned_critique_observations']==56,'Fixed denominators')
    require(c['prior_rows_and_audit_prefix_equal'] and not c['historical_scores_changed'] and not c['rubric_changed'] and not c['drafts_adopted'],'Preserved history and draft status')
    require(set(settings)==set(JUDGES),'Explicit judge settings')
    bank={};requests=set()
    for g in c['groups']:
        for r in g['records']:
            key=(r['criterion_id'],r['language'],r['judge'])
            require(key not in bank and key[0] in CRITERIA and key[1] in LANGUAGES and key[2] in JUDGES and r['request_id'] not in requests,'Unexpected/duplicate review')
            require(r['model']==settings[r['judge']]['model'],'Judge model changed');bank[key]=r;requests.add(r['request_id'])
    require(len(bank)==c['request_outcomes'].get('accepted',0),'Accepted review reconciliation')
    rows=[];critiques=[];verdicts=[]
    for criterion in CRITERIA:
        for language in LANGUAGES:
            for judge in JUDGES:
                r=bank.get((criterion,language,judge));examples={}
                if r:
                    require(set(r['review']['examples'])==set(r['host_map']) and len(r['host_map'])==10,'Bound example identities')
                    require(r['review']['whole_packet_reviewed'] is True and set(r['review']['critique'])==set(TOPICS),'Complete review')
                    for k,f in r['host_map'].items():
                        name=f['id'].rsplit('/',1)[-1];require(name not in examples and name in NAMES and f['criterion_id']==criterion and f['language']==language,'Host map drift')
                        x=r['review']['examples'][k];level=x['level'];require(level is None or type(level) is int and 0<=level<=4,'Ordinal/null only')
                        require(x['status']==('unresolved' if level is None else 'resolved'),'Missing distinction')
                        require(all(type(q) is str and q and q in f['text'] for q in x['quotes']),'Literal evidence changed')
                        examples[name]=(f,x)
                for name in NAMES:
                    f,x=examples.get(name,(None,None));level=x['level'] if x else None
                    rows.append({'criterion_id':criterion,'language':language,'judge':judge,'judge_model':settings[judge]['model'],
                        'settings_sha256':sha(settings[judge]),'example_name':name,'request_id':r['request_id'] if r else None,
                        'state':'missing_review' if not r else 'reviewed_unresolved' if level is None else 'numeric',
                        'level':level,'author_expected_level':f['expected_draft_level'] if f else None,
                        'matches_author':(level==f['expected_draft_level']) if f else None,
                        'rationale':x['rationale'] if x else None,'quotes':x['quotes'] if x else [],'text':f['text'] if f else None})
                for topic in TOPICS:
                    x=r['review']['critique'][topic] if r else None
                    critiques.append({'criterion_id':criterion,'language':language,'judge':judge,'topic':topic,
                                      'status':x['status'] if x else 'missing_review','rationale':x['rationale'] if x else None})
                verdicts.append({'criterion_id':criterion,'language':language,'judge':judge,'verdict':r['review']['verdict'] if r else 'missing_review'})
    def row(c,l,j,n):return next(r for r in rows if (r['criterion_id'],r['language'],r['judge'],r['example_name'])==(c,l,j,n))
    def compare(a,b):
        if 'missing_review' in (a['state'],b['state']):return 'missing_review'
        if a['level'] is None or b['level'] is None:return 'both_unresolved' if a['level'] is None and b['level'] is None else 'numeric_vs_unresolved'
        gap=abs(a['level']-b['level']);return 'matching' if gap==0 else 'gap_at_least_two' if gap>=2 else 'one_level_difference'
    pairs=[{'criterion_id':c,'language':l,'example_name':n,'levels':{j:row(c,l,j,n)['level'] for j in JUDGES},
            'state':compare(row(c,l,JUDGES[0],n),row(c,l,JUDGES[1],n))} for c in CRITERIA for l in LANGUAGES for n in NAMES]
    languages=[{'criterion_id':c,'judge':j,'example_name':n,'levels':{l:row(c,l,j,n)['level'] for l in LANGUAGES},
                'state':compare(row(c,LANGUAGES[0],j,n),row(c,LANGUAGES[1],j,n))} for c in CRITERIA for j in JUDGES for n in NAMES]
    boundaries=[]
    for c in CRITERIA:
        for l in LANGUAGES:
            for j in JUDGES:
                for lower,upper in ((2,3),(3,4)):
                    a,b=row(c,l,j,'level'+str(lower)),row(c,l,j,'level'+str(upper))
                    state='missing_review' if 'missing_review' in (a['state'],b['state']) else 'unresolved' if a['level'] is None or b['level'] is None else 'ordered' if a['level']<b['level'] else 'tied' if a['level']==b['level'] else 'reversed'
                    boundaries.append({'criterion_id':c,'language':l,'judge':j,'boundary':f'{lower}_{upper}','levels':[a['level'],b['level']],'state':state})
    slices=[]
    for c in CRITERIA:
        for l in LANGUAGES:
            for j in JUDGES:
                rs=[r for r in rows if (r['criterion_id'],r['language'],r['judge'])==(c,l,j)]
                slices.append({'criterion_id':c,'language':l,'judge':j,'planned':10,'state_counts':dict(Counter(r['state'] for r in rs)),
                               'level_counts':dict(Counter(str(r['level']) for r in rs if r['state']=='numeric'))})
    return {'planned_requests':8,'request_outcomes':deepcopy(closeout['request_outcomes']),
        'planned_example_observations':80,'example_state_counts':dict(Counter(r['state'] for r in rows)),
        'observations':rows,'slices':slices,'judge_pairs':pairs,'judge_pair_counts':dict(Counter(r['state'] for r in pairs)),
        'language_pairs':languages,'language_pair_counts':dict(Counter(r['state'] for r in languages)),
        'boundary_observations':boundaries,'boundary_counts':dict(Counter(r['state'] for r in boundaries)),
        'author_match_counts':{'match':sum(r['matches_author'] is True for r in rows),'different':sum(r['matches_author'] is False for r in rows),'missing_review':sum(r['matches_author'] is None for r in rows)},
        'author_disagreement_queue':[r for r in rows if r['matches_author'] is False],
        'judge_disagreement_queue':[r for r in pairs if r['state'] in ('one_level_difference','gap_at_least_two','numeric_vs_unresolved')],
        'missing_queue':[r for r in rows if r['state']!='numeric'],
        'planned_critiques':56,'critiques':critiques,'critique_counts':dict(Counter(r['status'] for r in critiques)),
        'verdicts':verdicts,'category_scores':None,'overall_scores':None,'drafts_adopted':False,
        'mixed_level_adopted':False,'historical_scores_changed':False,'clinical_validation':False,
        'candidate_model_performance':False,'author_labels_are_not_ground_truth':True,'source_prompt_clarification_adopted':False,
        'current_development_slots':10,'current_unresolved_slots':74,'newly_operational_slots':0,
        'stop_reason':closeout['stop_reason'],'budget':{k:closeout[k] for k in ('known_conservative_estimate_micro','token_price_estimate_usd','unit_retained_micro','fresh_retained_micro','fresh_available_micro','actual_charges_unknown')}}


def build():
    raw=(ROOT/SOURCE).read_bytes();require(hashlib.sha256(raw).hexdigest()==SOURCE_SHA,'Source projection changed');v=json.loads(raw)
    require(v['state']=='closed_and_replayed' and v['independent_replay_equals_closeout'] and not v['closeout']['test_only'] and
            v['result_sha256']==sha(v['closeout']) and v['analysis']==analyze(v['closeout'],v['settings']),'Closed source equality required')
    return v


def integrate(workflow,v):
    old=deepcopy(workflow['current_budget']);c=v['closeout'];b=v['analysis']['budget']
    workflow['previous_draft_review_budget']=old;workflow['previous_draft_review_closed_unit_id']=workflow['latest_closed_unit_id'];workflow['unified_draft_review']=v
    current=deepcopy(old);current.update(unit='unified-draft-review-v1',effective_at=v['observed_at'],source=SOURCE,
        new_reservations_usd=f"{b['fresh_retained_micro']/1e6:.2f}",available_usd=f"{b['fresh_available_micro']/1e6:.2f}",unit_reservation_usd=f"{b['unit_retained_micro']/1e6:.2f}",
        unit_known_conservative_estimate_usd=f"{b['known_conservative_estimate_micro']/1e6:.6f}",
        known_conservative_estimate_usd=str(Decimal(old['known_conservative_estimate_usd'])+Decimal(b['known_conservative_estimate_micro'])/1000000),
        combined_retained_exposure_usd=str(Decimal('148.673258')+Decimal(b['fresh_retained_micro'])/1000000),
        execution_book_sha256=c['book_sha256'],execution_manifest_sha256=c['manifest_sha256'])
    workflow['current_budget']=current;workflow['latest_closed_run_budget']=deepcopy(current)
    workflow['latest_closed_unit_id']='unified-draft-review-v1';workflow['latest_integration_milestone']='unified-draft-review-v1-closed'
    workflow['next_step']=['Resolve the wire-schema/local-validator quote-limit mismatch in a new offline-tested protocol; keep the rejected first request consumed.',
        'Only seven proven never-dispatched reviews could enter a distinct future bounded continuation; no closed-unit restart or automatic successor.',
        'Review author/judge disagreements and unresolved examples before any expansion once accepted observations exist.',
        'Do not activate or tune the draft from agreement counts alone; authored labels are hypotheses, not clinical ground truth.',
        'Preserve all 74 unresolved slots, four observation-only communication variants and pending mixed-level decision.',
        'Any revision is a separate prospective version with new non-consumed tests; no retry, regrade or automatic successor.']
    return workflow


def render(v,language='en'):
    a=v['analysis'];b=a['budget'];states=a['example_state_counts']
    if language=='zh-Hans':
        return (f"## 两项评分草案：独立模型审阅\n\n8次计划评审的结果：{a['request_outcomes']}。80项示例观察中，数值{states.get('numeric',0)}项、已审但无法定档{states.get('reviewed_unresolved',0)}项、缺评{states.get('missing_review',0)}项。边界对照：{a['boundary_counts']}；双评比较：{a['judge_pair_counts']}。作者预期与评审不一致的结果完整保留，不把作者标注当标准答案。\n\n"
            "本批次首条Google响应因格式契约不一致被拒收：发送的schema未限制证据条数，本地却最多接受4条，实际返回5条。这是本轮新适配器的缺陷，不是模型能力失败。旧响应保持拒收，里面的等级不计入结果；另外7条未发送。离线v2已明确证据上限，但未启用或重发。\n\n"
            f"这是对未采用草案及手写示例的初步模型审阅，不是候选模型成绩，也不等于临床或语言专家认可。分类与总分仍为空；可用描述仍10项、未解决74项。病例提示澄清、三档／二元方案及旧成绩均未改变。\n\n"
            f"本轮保守费用估计${b['known_conservative_estimate_micro']/1e6:.6f}，纳入完整${b['unit_retained_micro']/1e6:.2f}预留。新额度累计保留${b['fresh_retained_micro']/1e6:.2f}、可用${b['fresh_available_micro']/1e6:.2f}，实际账单未知。没有自动后继批次。\n\n")
    return (f"## Independent review of two unadopted category drafts\n\nOutcomes versus 8 planned reviews: {a['request_outcomes']}. Of 80 example observations, {states.get('numeric',0)} are numeric, {states.get('reviewed_unresolved',0)} reviewed but unresolved and {states.get('missing_review',0)} missing reviews. Boundary comparisons: {a['boundary_counts']}; judge pairs: {a['judge_pair_counts']}. Author disagreements are preserved; author labels are not ground truth.\n\n"
        "The first Google response was rejected because the wire schema omitted a four-quote limit enforced locally; it returned five quotes. This is a new-adapter contract defect, not a model capability failure. The rejected raw grades remain excluded and seven requests were never sent. An offline v2 schema makes the bound explicit but has not been activated.\n\n"
        "These are preliminary model reviews of authored examples and drafts, not candidate-model performance, clinical validation or expert language certification. Category/overall remain missing; operational coverage stays 10 slots with 74 unresolved. No draft activation, pending prompt clarification, mixed-level adoption or historical regrade.\n\n"
        f"New conservative estimate ${b['known_conservative_estimate_micro']/1e6:.6f}, inside the retained ${b['unit_retained_micro']/1e6:.2f} hold. Fresh retained ${b['fresh_retained_micro']/1e6:.2f}; available ${b['fresh_available_micro']/1e6:.2f}. Actual charges unknown; no automatic successor.\n\n")
