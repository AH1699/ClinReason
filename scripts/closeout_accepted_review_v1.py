"""Read-only audit of the one closed review; writes only NEW closeout files."""
from datetime import datetime,timezone
import json
import sqlite3
from unittest.mock import patch

from benchmark.partner_beta import accepted_review_live_v1 as live

p,c,s,op=live.p,live.c,live.s,live.op
OUTPUT='data/audit/accepted_review_v1_closeout.json'
FOLDER='reports/accepted_review_v1'


def main():
    from benchmark.partner_beta.accepted_review_v1_binding import VERIFIED_SHA,READY_SHA
    p.require(p.digest(p.ROOT/live.VERIFIED)==VERIFIED_SHA and p.digest(p.ROOT/live.READY)==READY_SHA,'Offline acceptance changed')
    p.require(not(p.ROOT/OUTPUT).exists() and not(p.ROOT/FOLDER).exists(),'Do not overwrite closeout')
    before=p.digest(p.ROOT/c.OWNED);proof=p.read(p.ROOT/live.VERIFIED)
    pins={**proof['preserved_sha256'],**proof['artifact_sha256']}
    evolving=[]
    for name,want in pins.items():
        if name==c.OWNED:
            p.require(want==live.PARENT_SHA,'Unrecognized evolving parent binding');evolving.append(name)
        else:p.require(p.digest(p.ROOT/name)==want,'Preserved evidence changed: '+name)
    p.require(evolving==[c.OWNED],'Exactly one existing ledger may evolve')
    with patch('socket.socket',side_effect=AssertionError('Saved closeout only')), \
         patch('socket.create_connection',side_effect=AssertionError('Saved closeout only')), \
         patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credential reads')):
        ready=p.read(p.ROOT/live.READY)
        with live.r.active(),live.installed(ready,consumed=True):
            report=live.r.archive.report(live.UID);reference=live.r.archive.reference(live.UID)
        folder=op.BASE/live.UID;original=op.BASE/live.old.UID/'execution.sqlite'
        p.require(report['closed_verified'] and report['planned_requests']==1 and report['dispatches']<=1 and
                  report['review_coverage']['planned']==1 and not report['old_unit_backfilled'] and not report['protocols_pooled'] and
                  report['overall_score'] is None and report['category_scores'] is None and report['ranking'] is None,
                  'Invalid one-review closeout scope')
        p.require(p.digest(folder/'execution.sqlite')==before==reference['artifact_sha256']['execution.sqlite'] and
                  p.digest(original)==live.PARENT_SHA,'Current/closed/source ledger mismatch')
        with sqlite3.connect(original.as_uri()+'?mode=ro&immutable=1',uri=True) as old_db, \
             sqlite3.connect((folder/'execution.sqlite').as_uri()+'?mode=ro&immutable=1',uri=True) as new_db:
            counts={}
            for table in ('meta','units','requests','operations','events'):
                old_rows=old_db.execute('SELECT * FROM '+table+' ORDER BY 1').fetchall()
                new_rows=new_db.execute('SELECT * FROM '+table+' ORDER BY 1').fetchall()
                p.require(set(old_rows)<=set(new_rows),'Old row changed: '+table)
                if table=='events':p.require(new_rows[:len(old_rows)]==old_rows,'Old journal prefix changed')
                counts[table]=len(old_rows)
            rows=[json.loads(v) for v, in new_db.execute('SELECT data FROM requests')]
        own=[r for r in rows if r['unit']==live.UID];p.require(len(own)==1 and own[0]['slot']==0,'Wrong request set')
        request=own[0];bill=None;decoded=None
        if request['outcome']:
            response={'http_status':request['outcome']['http_status'],'raw':bytes.fromhex(request['outcome']['raw_hex'])}
            _,bill,_,_=live.r.q.evaluate(ready['plan']['manifest'],ready['plan']['manifest']['rows'][0],request['context'],response)
            decoded=live.r.q.codec.decode(request['context']['quote_request'],request['context']['item'],
                request['context']['reviewer_id'],response['http_status'],response['raw'])
        p.require(request['logical']==ready['plan']['accepted_source']['original_logical'] and
                  request['semantic']==ready['plan']['accepted_source']['original_semantic'],'Original intended identity changed')
    p.require(p.digest(p.ROOT/c.OWNED)==before,'Closeout wrote the actual ledger')
    epoch=report['budget']['allowance_epoch']
    value={'version':'accepted-single-review-closeout-v1','verified_at':datetime.now(timezone.utc).isoformat(),
        'run_id':live.UID,'closed_verified':True,'execution':report,'archive':reference,
        'provider_bill_estimate':bill,'decode':decoded,'allowance':epoch,
        'source_preservation':{'old_exact_rows':counts,'old_journal_prefix_preserved':True,'old_unit_planned_reviews':2,
            'old_unit_usable_reviews':0,'new_unit_planned_reviews':1,'backfilled':False},
        'preserved_binding_count':len(pins)-1,'actual_ledger_sha256_before_and_after':before,
        'prior_actual_ledger_sha256':live.PARENT_SHA,'closeout_provider_calls':0,'closeout_credential_reads':0,
        'historical_scores_changed':False,'old_holds_released':False,'automatic_successor':False,
        'artifact_sha256':{live.VERIFIED:VERIFIED_SHA,live.READY:READY_SHA,
                          'scripts/closeout_accepted_review_v1.py':p.digest(p.ROOT/'scripts/closeout_accepted_review_v1.py')}}
    folder=p.ROOT/FOLDER;folder.mkdir(mode=0o700);op._new(folder/'report.json',value)
    cost=bill['token_estimate_usd'] if bill else 'unknown'
    state=request['state'];coverage=report['review_coverage'];level=coverage['observations'][0]['level']
    english=(f'# Saved-answer MiniMax review: closed development unit\n\n'
        f'One review planned; {report["dispatches"]} dispatched. Request state: {state}. '
        f'Determinate component observations: {coverage["determinate"]}/1; observed component level: {level}.\n\n'
        f'Token-price estimate: ${cost}, not an invoice. This unit retains its $0.23 envelope. '
        f'Additional allowance used/reserved: ${epoch["new_estimated_reserved_usd"]}; available: ${epoch["new_remaining_usd"]}. '
        'Prior liabilities, the old $5 hold and the prior $2 envelope remain intact; child estimates are not added twice.\n\n'
        'The old unit remains 0/2 usable reviews. This separate unit has a denominator of 1; nothing is backfilled. '
        'Overall/category scores and ranking are null. This is exposed-answer development evidence, not clinical validation, '
        'an independent two-review result or a new model benchmark. No retry or successor was started.\n')
    chinese=(f'# 已有答案的一次 MiniMax 评审：结项记录\n\n'
        f'本单元计划一次评审，实际发送 {report["dispatches"]} 次；请求状态为 {state}。'
        f'能够确定等级的组件观察为 {coverage["determinate"]}/1，记录等级为 {level}。\n\n'
        f'按返回 token 和公开价格计算的估算为 {cost} 美元，不是账单。'
        f'本单元仍保留 0.23 美元预算占用；额外预算共占用 {epoch["new_estimated_reserved_usd"]} 美元，'
        f'剩余 {epoch["new_remaining_usd"]} 美元。旧的五美元预留、两美元占用和其他历史负担均未释放，'
        '也没有把子请求估算再加算一次。\n\n'
        '旧实验仍是两次计划评审中零次可用；本次单独按一次计划展示，不回填、不混算。'
        '总分、分类分数和排名仍为空。这只是针对已暴露答案的开发观察，不是临床验证、双评审验证或新的模型测评。'
        '没有重试，也没有启动后续单元。\n')
    for name,text in (('REPORT_EN.md',english),('REPORT_ZH.md',chinese)):
        with (folder/name).open('x',encoding='utf-8') as stream:stream.write(text)
    value['report_artifact_sha256']={str(path.relative_to(p.ROOT)):p.digest(path) for path in folder.iterdir()}
    op._new(p.ROOT/OUTPUT,value)
    print(json.dumps({'receipt':OUTPUT,'sha256':p.digest(p.ROOT/OUTPUT),'request_state':state,
        'dispatches':report['dispatches'],'review_coverage':coverage,'provider_bill_estimate':bill,
        'additional_held_usd':epoch['new_estimated_reserved_usd'],'available_usd':epoch['new_remaining_usd'],
        'old_rows_preserved':counts,'closeout_paid_calls':0},indent=2))


if __name__=='__main__':main()
