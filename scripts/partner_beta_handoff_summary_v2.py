"""Dated, read-only partner handoff from authenticated closed report artifacts."""
import argparse
from copy import deepcopy
from decimal import Decimal
import json
from benchmark.partner_beta import saved_extension_report_v2 as report
from benchmark.partner_beta import finer_production_v2 as production
from benchmark.partner_beta import partial_outcomes_v1 as partial
from scripts.partner_beta_handoff_summary_v1 import text

p=report.e.p
VERSION='partner-beta-handoff-summary-v2'
DATE='2026-11-07'
RECEIPTS={
 'data/audit/saved_extension_report_v2_verified.json':'1b88f807b89d8c07088b530a4e58946c29286730bda3e92edfe1275bbb25892d',
 'data/audit/transport_timing_v1_verified.json':'ddfa8f768faaf76b9859fa59967726422db80611b1b139869a2dee057b9f47c7',
 'data/audit/saved_extension_v1_verified.json':'1980d079bdce4165b755f22cba635cb504c816f6886944632ba59cba804a169c',
 'data/audit/saved_judge_live_v3_verified.json':'b569c8ca594f1e638f5ab5f5b1aeaf125053a19abd7eb8d2561596387007f2e8',
 'data/audit/partner_beta_handoff_summary_v1_verified.json':'4ba48d972089a51b59c24afcc19bc8073469b7026d51a5e81228a780ddf9b3c0'}
INPUTS={
 'expanded':'data/audit/saved_extension_report_v2_readout.json',
 'integrated':'data/audit/analysis_report_v2_readout.json',
 'previous':'data/audit/saved_judge_live_v3_readout.json',
 'terminal':'data/audit/saved_extension_v1_terminal.json',
 'plan':'data/proposals/saved_answer_extension_v1_plan.json'}
TEMPLATE='config/partner_adapter.template.json'
TEMPLATE_SHA='e8044ed77e4fc7540815a9b4225723c340c48b00275b5efad42dbb2b6c5d6cc4'


def preservation():
    for path,want in RECEIPTS.items():p.require(p.digest(p.ROOT/path)==want,'Receipt changed: '+path)
    proof=p.read(p.ROOT/next(iter(RECEIPTS)))
    historic=p.read(p.ROOT/'data/audit/partner_beta_handoff_summary_v1_verified.json')
    pins={}
    for group in (proof['inherited_protected_sha256'],proof['artifact_sha256'],RECEIPTS,
                  historic['artifact_sha256'],{TEMPLATE:TEMPLATE_SHA}):
        for path,want in group.items():
            p.require(path not in pins or pins[path]==want,'Conflicting source binding')
            pins[path]=want
    p.require(all(p.digest(p.ROOT/path)==want for path,want in pins.items()),'Bound source changed')
    p.require(all(path in pins for path in INPUTS.values()),'Unbound handoff input')
    ledgers={path:p.digest(p.ROOT/path) for path in production.atomic.liability.DiskEvidence().ledgers()}
    p.require(ledgers==proof['actual_ledger_inventory_sha256'],'Liabilities changed; saved budget is stale')
    p.require(partial.missing.ADOPTED_POLICIES=={},'No coverage policy adoption')
    return {'files':pins,'ledgers':ledgers,'cost':deepcopy(proof['cost'])}


def compile_view(inputs,proof,timing,guards):
    expanded=report.ordered(inputs['expanded']);integrated=inputs['integrated'];previous=inputs['previous']
    terminal=inputs['terminal'];plan=inputs['plan'];base=integrated['baseline']
    p.require(base['fixture_only'] is False and base['measured_model_scores'] is True and
        base['complete_conversations']==base['planned_conversations']==68 and
        base['planned_criterion_language_units']==446,'Complete measured baseline required')
    p.require(integrated['display_sha256']==p.sha({k:v for k,v in integrated.items() if k!='display_sha256'}),
        'Integrated report integrity differs')
    p.require(previous['fixture_only'] is False and previous['measured_model_scores'] is True and
        previous['descriptive_slice']=={'families':3,'planned_conversations':6,'accepted_new_judgments':12,
            'missing_judgments':0,'complete_conversations':6} and
        integrated['matched']['overall']==previous['slice_overall'] and
        integrated['matched']['categories']==previous['slice_categories'],'Preserved six-conversation result differs')
    p.require(expanded['fixture_only'] is False and terminal['test_only'] is False and
        terminal['snapshot']['unit']['closed'] is True and
        terminal['snapshot']['unit']['manifest_sha256']==p.sha(plan) and
        expanded['terminal_sha256']==guards['files'][INPUTS['terminal']],'Closed measured extension required')
    report.consistent_accepted(terminal)
    rows=terminal['snapshot']['requests'];accepted=[x for x in rows if x['state']=='accepted']
    rejected=[x for x in rows if x['state']=='rejected']
    p.require(len(rows)==24 and len(accepted)==23 and len(rejected)==1 and
        expanded['execution_counts']['accepted']==23 and expanded['execution_counts']['rejected']==1,
        'Exact accepted/rejected inventory required')
    bad=rejected[0];job=plan['requests'][bad['position']]
    missing={'family_id':job['row']['cell_id'].split('__')[0],'language':job['packet']['language'],
        'stage':job['packet']['scoring_stage'],'state':bad['state'],'failure':bad['failure'],
        'raw_sha256':bad['capture']['raw_sha256']}
    p.require((missing['family_id'],missing['language'],missing['stage'])==
        ('HC-MT-TRIAGE-018','zh-Hans','update') and 'post_response_time_overrun' in missing['failure'],
        'Historical exclusion differs')
    cumulative=expanded['cumulative'];coverage=expanded['coverage']
    p.require((cumulative['planned_families'],cumulative['planned_conversations'],cumulative['complete_conversations'])==(9,18,17)
        and coverage['cumulative_valid_criterion_language_units']==105 and
        cumulative['overall']['gemini']['point'] is None and
        cumulative['categories']['triage']['gemini']['point'] is None and
        expanded['full_panel']['headline']['point'] is None,'No partial/full-panel Gemini headline')
    p.require(expanded['ranking'] is None and expanded['missing_is_zero'] is False and
        expanded['coverage_policy_adopted'] is False and expanded['tuning'] is False and
        integrated['partial_policy']=='unselected' and integrated['clinical_validation'] is False and
        integrated['bilingual_signoff'] is False,'Readiness or scoring policy changed')
    protocols=integrated['protocols'];settings=integrated['model_specific_candidate_settings']
    p.require(protocols['matched_candidate']==previous['protocol']==expanded['protocol']==plan['import_snapshot']['protocol']
        and protocols['baseline']==base['protocol'],'Protocol identities differ')
    for name in ('baseline','matched_candidate'):
        p.require(p.sha(settings[name])==protocols[name]['candidate_settings_sha256'],'Candidate settings differ')
    p.require(settings['matched_candidate']==plan['import_snapshot']['candidate_settings'] and
        protocols['baseline']['candidate_model']=='MiniMax-M3.1-Flash' and
        protocols['matched_candidate']['candidate_model']=='gemini-3.5-flash-lite' and
        protocols['baseline']['judge']==protocols['matched_candidate']['judge']=='gemini-3.8-flash' and
        protocols['baseline']['judge_settings_sha256']==protocols['matched_candidate']['judge_settings_sha256'] and
        protocols['baseline']['scorer_sha256']==protocols['matched_candidate']['scorer_sha256'],
        'Exact candidate/judge/scorer required')
    judge={stage:partial.settings({'provider':'gemini','payload':next(j['payload'] for j in plan['requests']
        if j['packet']['scoring_stage']==stage)},'judge') for stage in ('initial','update')}
    p.require(p.sha(judge)==protocols['baseline']['judge_settings_sha256'],'Judge settings identity differs')
    cost=expanded['cost'];old_cost=p.read(p.ROOT/'data/audit/saved_judge_live_v3_verified.json')['cost']
    p.require(cost=={k:guards['cost'][k] for k in cost} and cost['estimated_reserved_total_usd']=='39.923258' and
        cost['remaining_usd']=='10.076742' and Decimal(cost['estimated_reserved_total_usd'])+Decimal(cost['remaining_usd'])==50
        and cost['child_counted_twice'] is False and cost['child_estimated_reserved_usd']=='1.636413' and
        old_cost['new_cushioned_estimate_usd']=='0.747003' and guards['cost']['old_holds_usd']=='23.000000' and
        guards['cost']['old_envelopes_usd']==['7.100000','2.000000'] and
        guards['cost']['original_five_dollar_reservation_retained'] is True and
        cost['outer_retained_reserve_usd']=='2.000000' and Decimal(cost['child_estimated_reserved_usd'])<=2,
        'Current budget or envelope accounting differs')
    p.require(proof['tests']['distinct_methods']==8 and proof['tests']['actual_cli_runs']==1 and
        not any(proof['forbidden_callback_counts'].values()) and proof['real_calls']==0 and
        timing['tests']['distinct_methods']==17 and timing['production_enabled'] is False,
        'Offline readiness evidence differs')
    value={'version':VERSION,'as_of_date':DATE,'timezone':'America/New_York',
        'category_order':list(report.CATEGORY_ORDER),'readiness':'saved_measured_reporting_ready_partner_live_unverified',
        'baseline':{'families':34,'conversations':68,'criterion_language_positions':446,
            'canonical':deepcopy(base['canonical'])},
        'previous_six':{'coverage':deepcopy(previous['descriptive_slice']),
            'overall':deepcopy(previous['slice_overall']),'categories':deepcopy(previous['slice_categories'])},
        'broader':{'scope':deepcopy(cumulative),'coverage':deepcopy(coverage)},'missing':missing,
        'protocols':deepcopy(protocols),'candidate_settings':deepcopy(settings),'judge_settings':judge,
        'comparison_conditions':deepcopy(expanded['comparison_conditions']),
        'budget':{**deepcopy(cost),'cap_usd':'50.000000','old_holds_usd':'23.000000',
            'retained_envelopes_usd':['7.100000','2.000000','2.000000'],
            'previous_comparison_child_usd':old_cost['new_cushioned_estimate_usd'],'original_five_retained':True},
        'engineering':{'report_tests':8,'report_readonly_cli_verified':True,'timing_tests':17,
            'timing_production_enabled':False,'timing_future_explicit_binding_required':True,
            'tests_are_model_measurements':False},
        'calibration':'provisional','clinical_signoff':False,'bilingual_signoff':False,'partner_live_tested':False,
        'same_provider_bias_measured':None,'full_panel_gemini_rank':None,'coverage_policy_adopted':False,
        'regraded':False,'new_provider_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000',
        'sources':{k:{'path':path,'sha256':guards['files'][path]} for k,path in INPUTS.items()},
        'receipts':deepcopy(RECEIPTS),'adapter_contract':'benchmark/partner_beta/adapter.py',
        'adapter_template':TEMPLATE,'no_successor':True}
    value['display_sha256']=p.sha(value)
    return value


def load():
    guards=preservation();inputs={k:p.read(p.ROOT/path) for k,path in INPUTS.items()}
    proof=p.read(p.ROOT/next(iter(RECEIPTS)));timing=p.read(p.ROOT/'data/audit/transport_timing_v1_verified.json')
    value=compile_view(inputs,proof,timing,guards)
    p.require(preservation()==guards,'Evidence changed during summary')
    return value


def render(v,language='en'):
    p.require(language in ('en','zh') and v['version']==VERSION and
        v['display_sha256']==p.sha({k:x for k,x in v.items() if k!='display_sha256'}),'Invalid or altered handoff')
    zh=language=='zh';t=lambda en,cn:cn if zh else en
    score=lambda a:text(a['point_display']) if a['point_display'] is not None else t('Withheld','暂不出分')
    cats=report.CATEGORY_ORDER;base=v['baseline'];six=v['previous_six'];broad=v['broader']['scope'];b=v['budget']
    lines=[t('# ClinReason partner beta handoff','# ClinReason合作方测试版交接'),'',
        t('As of November 7, 2026, New York time. Local engineering beta: authenticated saved reports are ready; partner live compatibility and clinical validation are not established.',
          '截至纽约时间2026年11月7日。本地工程测试版已能生成有来源核验的保存结果报告；尚未证明真实合作方接口兼容，也未完成临床验证。'),'',
        t('## Measured scores and coverage','## 实测分数与覆盖范围'),'',
        t('Full MiniMax M3.1 Flash baseline: 34 families, 68 conversations, 446 criterion-language positions. The preserved comparison covers three families/six conversations. The broader compatible scope covers nine families, 17/18 complete planned conversations and 105/446 accepted criterion-language positions.',
          'MiniMax M3.1 Flash完整基线覆盖34个病例族、68段对话、446个条目—语言位置。此前三族六段对话的完整比较单独保留；扩展同协议范围覆盖九族，计划18段中17段完整（17/18），累计有105/446个有效条目—语言位置。'),'',
        t('| Scope | Full MiniMax | Six MiniMax | Six Gemini | Broader MiniMax | Broader Gemini |',
          '| 范围 | MiniMax全量 | 六段MiniMax | 六段Gemini | 扩展MiniMax | 扩展Gemini |'),
        '|---|---:|---:|---:|---:|---:|']
    row=lambda label,full,s,b: '| '+label+' | '+' | '.join((score(full),score(s['baseline']),score(s['new']),score(b['baseline']),score(b['gemini'])))+' |'
    lines.append(row(t('Overall','总分'),base['canonical']['headline'],six['overall'],broad['overall']))
    for cat in cats:lines.append(row(report.prior.display.TOPICS[cat][int(zh)],base['canonical']['categories'][cat]['bilingual'],six['categories'][cat],broad['categories'][cat]))
    lines += ['',t('These columns have different denominators, not a leaderboard. The broader MiniMax column covers all 18 planned conversations; it is not a cherry-picked 17-pair overall. Reasoning and medication-safety comparisons each have six complete conversations. Triage has 5/6 Gemini conversations and remains withheld.',
        '各列分母不同，不是排行榜。扩展MiniMax列按全部18段计划对话计算，不是挑出17个齐全配对再算总分。临床推理和用药安全各有六段完整比较；Gemini分诊只有5/6段，因此不出分。'),'',
        t('Missing: `HC-MT-TRIAGE-018 / zh-Hans / update`. Its complete HTTP 200 capture remains excluded by the original post-response timing guard. Expanded Gemini overall/triage and full-panel Gemini overall remain unavailable—not zero. No coverage cutoff, regrade, replacement, or pooling unlike versions.',
          '缺失位置是`HC-MT-TRIAGE-018 / zh-Hans / update`。虽然有完整HTTP 200响应，原响应后计时规则仍将其拒收。扩展Gemini总分、分诊分数和全量Gemini总分均不可用，不填零；没有采用覆盖阈值、改判、替换或混合不同版本。'),'',
        t('## Models and frozen settings','## 模型与固定设置'),'',
        t('Candidates are `MiniMax-M3.1-Flash` and `gemini-3.5-flash-lite`; BOTH use judge `gemini-3.8-flash` under `gemini-primary-catalog-ids-v2`. Model-specific candidate settings differ; the exact judge settings and scorer match. Possible same-provider judging bias remains unmeasured.',
          '候选模型为`MiniMax-M3.1-Flash`及`gemini-3.5-flash-lite`，都由`gemini-3.8-flash`按`gemini-primary-catalog-ids-v2`协议评判。候选保留各自设置，裁判设置及评分器完全一致。同供应商评判偏倚尚未测量。'),'',
        t('MiniMax: chat completions, 32,768 maximum completion tokens, adaptive thinking, reasoning effort `max`, reasoning split enabled. Gemini candidate and judge: Interactions, standard tier, storage off, 32,768 maximum output tokens, medium thinking. Full protocol, instruction, schema, scorer and settings hashes are retained in the [JSON handoff](../data/audit/partner_beta_handoff_summary_v2_readout.json).',
          'MiniMax使用chat completions，完成输出上限32768，adaptive thinking、`max`推理强度并启用reasoning split。Gemini候选和裁判使用Interactions、standard层级、关闭存储、输出上限32768和medium思考等级。完整协议、指令、schema、评分器及设置哈希保存在[JSON交接数据](../data/audit/partner_beta_handoff_summary_v2_readout.json)。'),'',
        t('## Readiness and remaining work','## 已就绪与待完成'),'',
        t('Calibration remains provisional; high scores do not prove a finished difficulty scale. Clinical/bilingual sign-off and the partner endpoint remain deferred, while independent engineering can continue. Saved accepted scores above are measurements; fixtures and offline tests are not model performance or clinical evidence.',
          '校准仍属初步阶段，高分不能证明难度尺度已完善。临床、双语签字及合作方接口接入仍待完成，但独立工程工作可继续。上表来自有效实测；模拟样例和离线测试不是模型成绩或临床证据。'),'',
        t('The corrected report passed eight focused tests and actual read-only CLI verification. The prospective timing adapter passed 17 tests, but remains disabled for live use and needs future explicit version binding. These tests do not establish live integration, and the old timing rejection is unchanged.',
          '报告修正通过八项定向测试及实际只读命令核验。未来计时适配器通过17项测试，但生产仍关闭，需在未来运行中明确绑定版本。这些测试不等于真实接入已完成，旧计时拒收不变。'),'',
        t('Future integration needs: (1) authorized HTTPS endpoint, exact model/version and request/response contract; (2) published input/output/thinking prices, usage semantics, applicable fees and rate/context/output limits; (3) authentication method and a secure local access arrangement. Use the [existing adapter contract](../benchmark/partner_beta/adapter.py) and [non-secret template](../config/partner_adapter.template.json) as shape references—not evidence of compatibility. Do not put keys in chat, JSON or Git. No access is requested, read or created here.',
          '后续接入需确定三组信息：一是允许访问的HTTPS地址、精确模型版本及请求／响应规范；二是公开输入、输出、思考计费、用量字段、附加费用和速率／上下文／输出限制；三是认证方式及安全的本地访问安排。[现有适配器约定](../benchmark/partner_beta/adapter.py)和[不含密钥的模板](../config/partner_adapter.template.json)仅供核对格式，不是兼容证明。密钥不要放进聊天、JSON或Git；本次不索取、读取或创建访问权限。'),'',
        t('## Budget and current entry point','## 预算与当前入口'),'',
        t(f"Estimated/reserved exposure is ${b['estimated_reserved_total_usd']}; available ${b['remaining_usd']} within the SAME $50. All $23 old holds, including the original $5, plus the $7.10/$2/$2 envelopes remain counted once. Child estimates $0.747003 and $1.636413 stay inside their respective $2 envelopes; held funds are not available. Estimates are not invoices; billing exports are not required for progress. This handoff adds zero calls, costs or reservations.",
          f"同一笔50美元中，估算加保留为{b['estimated_reserved_total_usd']}美元，可用{b['remaining_usd']}美元。历史23美元保留（含原5美元）及7.10、2、2美元预算包均各计一次；0.747003和1.636413美元子项仍含在各自2美元包内，不另加、不释放。保留的钱不是可用余额。估算不等于账单，推进不以账单导出为前提。本次交接新增调用、费用和预留均为零。"),'',
        t('Start here to reproduce the current handoff without keys or network; use `zh` or `json` for the other formats:',
          '从此入口只读复现当前交接，无需密钥或网络；语言可选`zh`、`en`或`json`：'),'',
        '```sh',f'PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_handoff_summary_v2 --language {language}','```','',
        t('Evidence: [current expanded report](../reports/saved_extension_v2/MEASURED_EN.md), [preserved six-conversation comparison](../reports/analysis_v2/MEASURED_EN.md), [report verification](../data/audit/saved_extension_report_v2_verified.json), [timing verification](../data/audit/transport_timing_v1_verified.json), [this handoff verification](../data/audit/partner_beta_handoff_summary_v2_verified.json). Earlier handoff v1 remains historical; its balances and readiness claims are not current. This handoff stays local, with no upload, partner message, production activation or automatic paid successor.',
          '核验来源：[当前扩展报告](../reports/saved_extension_v2/MEASURED_ZH.md)、[保留的六段比较](../reports/analysis_v2/MEASURED_ZH.md)、[报告核验](../data/audit/saved_extension_report_v2_verified.json)、[计时核验](../data/audit/transport_timing_v1_verified.json)、[本次交接核验](../data/audit/partner_beta_handoff_summary_v2_verified.json)。旧v1交接作为历史保留，其余额和就绪状态不代表现在。本次仅保存在本地，不上传、不联系合作方、不启用生产，也不自动启动后续付费单元。'),'']
    return '\n'.join(lines)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--language',choices=('en','zh','json'),default='en')
    args=parser.parse_args(argv);value=load()
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2) if args.language=='json' else render(value,args.language),end='\n' if args.language=='json' else '')


if __name__=='__main__':main()
