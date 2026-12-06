"""Authenticated new observations beside immutable historical beta scores.

No network, regrading, adoption, ranking, billing settlement or ledger writes.
The only entry reads the exact closed native producer through its deny binding.
"""
from copy import deepcopy
import json

from . import semantic_live_v1 as live
from . import semantic_pair_view_v1 as pair
from . import beta_report_v2 as previous

p, s, op = live.p, live.s, live.op
BASE = 'reports/beta_observations_v2/report.json'
BASE_SHA = '650f58d1bc3c66f6888e033ddf6f24fb463a9c9abd2d7ff0144ed4e342515155'
VERSION = 'authenticated-semantic-beta-observation-report-v1'


def observation(plan, report):
    """Pure validated extraction; authentication is the build() entry's duty."""
    p.require(report['closed_verified'] is True and report['fixture_only'] is False and
              report['run_id']==plan['run_id'] and report['plan_sha256']==p.sha(plan) and
              report['experiment_version']==s.VERSION, 'Not this closed actual producer')
    slots={r['slot']:r for r in report['slots']}
    p.require(len(slots)==len(report['slots']) and set(slots)<=set(range(3)), 'Duplicate/foreign slot')
    candidate=slots.get(0)
    if candidate is None or candidate['state']!='accepted':
        return {'available':False,'reason':'missing_accepted_candidate','comparison':None,
                'planned_review_positions':2,'missing_is_zero':False}
    task=plan['manifest']['semantic_task']
    item=s.anchors.template(task['criterion_id'],task['language'],candidate['judgment']['text'])
    reviewers={r:{'reviewer_id':plan['model_identities'][r],'reviewer_kind':'model'} for r in pair.ROLES}
    positions={}
    for index,role in enumerate(pair.ROLES,1):
        row=slots.get(index);state=row['state'] if row else 'not_dispatched'
        reviewed=None
        if state=='accepted':
            reviewed=deepcopy(item);reviewed['review']=row['judgment']['review']
            p.require(s.anchors.evaluate(reviewed)==row['judgment']['component_result'], 'Saved observation/evaluator differs')
        positions[role]={'state':state,'item':reviewed,'protocol':pair.PROTOCOL if state=='accepted' else None}
    return {'available':True,'comparison':pair.compare(item,reviewers,positions),
            'planned_review_positions':2,'missing_is_zero':False,
            'provider_execution_authenticated_by_entry':True,'can_feed_historical_score':False}


def combine(base, plan, report, requests, reference):
    p.require(base['version']==previous.VERSION and base['historical']['scores_changed'] is False, 'Wrong historical baseline')
    out=deepcopy(base); out['version']=VERSION
    out['allowance']=deepcopy(report['budget']['allowance_epoch'])
    out['experimental']={'adopted':False,'native_run_id':report['run_id'],'observation':observation(plan,report),
        'category_scores':None,'overall_score':None,'ranking':None,'clinical_validation':False,
        'source':deepcopy(reference),'historical_panel_comparison_eligible':False,
        'limits':['One exposed English development criterion, not an untouched confirmation panel.',
                  'Two separate reviews are not independent clinical validation.',
                  'The candidate and one reviewer share the MiniMax provider family.',
                  'Core components, qualifiers and uncertainty remain separate; no ordinal averaging or 0–100 conversion.']}
    bills=[r['billing'] for r in requests if r.get('billing')]
    token=sum(op.policy.ticks(b['token_estimate_usd']) for b in bills)
    retained=sum(r['exposure'] for r in requests)
    out['execution']={'closed_verified':True,'terminal_reason':report['terminal_reason'],
        'planned_requests':report['planned_requests'],'dispatches':report['dispatches'],
        'request_states':report['request_states'],'missing_slots':report['missing_slots'],
        'known_token_estimate_usd':op.policy.dollars(token),'child_estimated_reserved_usd':op.policy.dollars(retained),
        'known_usage_records':len(bills),'unknown_charge_requests':sum(not r.get('billing') for r in requests),
        'outer_hold_retained_usd':out['allowance']['units'][0]['outer_usd'],
        'child_cost_inside_outer_not_added_twice':True,'invoice_claim':False,'new_requests_by_report':0}
    out['interpretation']=[*base['interpretation'][:-1],
        'Historical score values/coverage and withholding remain exactly unchanged.',
        'Only the exact new native archive is imported as separate unadopted observations.']
    return out


def build():
    from . import shared_archive_v1 as archive
    base=live.h.read(p.ROOT,BASE,BASE_SHA);ready=live.accepted()
    report=live.replay()
    with live.installed(ready,consumed=True):
        reference=archive.reference(live.UID)
        _,_,_,snap,_,_,_,_=archive._load(reference)
        return combine(base,ready['plan'],report,snap['requests'],reference)


def render(value, language='en'):
    zh=language=='zh-Hans';p.require(language in ('en','zh-Hans'),'Unsupported language')
    # Reuse the unchanged historical table and exact missing-score explanation.
    history=deepcopy(value);history['experimental']={'observations':[]}
    text=previous.render(history,language)
    e=value['execution'];obs=value['experimental']['observation']
    lines=[text,'','## 本次独立观察（未纳入正式分数）' if zh else '## New separate observations (not adopted scores)','',
        (f"已核验关闭记录：{e['dispatches']}/{e['planned_requests']} 次请求；终止原因：{e['terminal_reason']}。" if zh else
         f"Verified closed producer: {e['dispatches']}/{e['planned_requests']} requests; stop reason: {e['terminal_reason']}."),'',
        (f"已知 token 费用估算 ${e['known_token_estimate_usd']}；本单元继续保留 ${e['outer_hold_retained_usd']}，不与子请求重复计费。" if zh else
         f"Known token estimate ${e['known_token_estimate_usd']}; retained unit envelope ${e['outer_hold_retained_usd']} counts once, not again with its children."),'']
    if not obs['available']:
        lines.append('没有已接受的候选回答；两位评审的位置均保持缺失，不记零分。' if zh else
                     'No accepted candidate answer; review positions remain missing, not zero.')
    else:
        comparison=obs['comparison'];coverage=comparison['review_coverage']
        lines += [(f"评审记录 {coverage['accepted_records']}/2；明确等级 {coverage['determinate_ordinal']}/2；未解决或缺失 {coverage['unresolved_or_missing']}/2。" if zh else
                   f"Review records {coverage['accepted_records']}/2; determinate levels {coverage['determinate_ordinal']}/2; unresolved or missing {coverage['unresolved_or_missing']}/2."),'',
                  '| 观察项 | 类型 | Google | MiniMax | 对照 |' if zh else '| Feature | Kind | Google | MiniMax | Relation |',
                  '|---|---|---|---|---|']
        for f in comparison['features']:
            lines.append('| '+' | '.join([f['feature'],f['kind'],*[f['observations'][r]['state'] for r in pair.ROLES],f['comparison']])+' |')
    lines += ['', '本例仅用于检查观察协议。病例已曝光；MiniMax 同时担任候选模型和一位评审。两次独立请求不等于临床验证，也不能用来调整旧分数或制作排行榜。' if zh else
              'This is an exposed development example. MiniMax supplies the candidate and one review. Separate requests do not establish clinical validity, justify historical score changes or support a ranking.','']
    return '\n'.join(lines)


def save():
    value=build();folder=p.ROOT/'reports/semantic_native_v1'
    p.require(not folder.exists(),'No report overwrite');folder.mkdir(mode=0o700)
    op._new(folder/'report.json',value)
    for lang,name in (('en','REPORT_EN.md'),('zh-Hans','REPORT_ZH.md')):
        with (folder/name).open('x',encoding='utf-8') as stream:stream.write(render(value,lang))
    return value


if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False,indent=2))
