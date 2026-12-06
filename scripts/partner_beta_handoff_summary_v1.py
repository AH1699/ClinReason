"""Read-only bilingual partner summary over sealed, versioned saved evidence."""
import argparse
from copy import deepcopy
import hashlib
from html import escape
import json
from pathlib import Path

from scripts.partner_beta_gated_v3_analysis import build as fixture_view

ROOT=Path(__file__).resolve().parents[1]
RECEIPT='data/audit/partner_beta_operator_reporting_v1_verified.json'
RECEIPT_SHA='92d7e797a4ead51cb82aa0ba03be97c6d491fd51a012ce3df99b783b3aad801f'
VERSION='partner-beta-handoff-summary-v1'


def require(ok,message):
    if not ok:raise ValueError(message)


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def checked(path,want):
    path=Path(path)
    require(not path.is_symlink() and path.resolve()==path.absolute(),'No symlink or ambiguous artifact path')
    require(digest(path)==want,'Saved evidence changed: '+path.name)
    return read(path)


def load():
    """No scoring, replay writer, model requests or runtime credential lookup."""
    receipt=checked(ROOT/RECEIPT,RECEIPT_SHA)
    for rel,want in receipt['artifact_sha256'].items():
        path=ROOT/rel
        require(path.resolve().is_relative_to(ROOT) and not path.is_symlink(),'Invalid sealed artifact path')
        require(digest(path)==want,'Sealed implementation artifact changed: '+rel)
    readout=read(ROOT/receipt['readout'])
    final=receipt['final_rehearsal'];folder=Path(final['directory'])
    require(set(final['artifact_sha256'])=={'admission.sqlite','execution.sqlite','manifest.json','report.json','evidence-binding.json'},
            'Exact saved rehearsal artifact set required')
    for name,want in final['artifact_sha256'].items():
        require(not (folder/name).is_symlink() and digest(folder/name)==want,'Saved rehearsal changed: '+name)
    op=read(folder/'report.json');fixture=fixture_view(op)  # Existing analysis component.
    saved=receipt['reporting_artifact'];prospective=checked(saved['path'],saved['sha256'])
    for rel,want in saved['source_sha256'].items():
        require(digest(ROOT/rel)==want,'Saved reporting source changed: '+rel)
    require(prospective['operator']['reporting']['policy_status']=='unselected','This handoff does not adopt a policy')
    require(prospective['operator']['reporting']['quality_dimensions']['mapping_adopted'] is False,'No dimension adoption')
    require(prospective['cost']['current']==receipt['budget'] and prospective['provider_calls']==0,'Cost/provenance mismatch')
    return {'version':VERSION,'sealed_receipt_sha256':RECEIPT_SHA,'sources':{
                'readout':receipt['readout'],'operator_report':str(folder/'report.json'),
                'prospective_report':saved['path']},
            'canonical':deepcopy(prospective['historical']['canonical']),
            'fixture':fixture,'operator_reporting':deepcopy(prospective['operator']['reporting']),
            'closed_diagnostics':deepcopy(prospective['historical']['closed_diagnostics_by_original_protocol']),
            'aligned_v3':deepcopy(prospective['historical']['aligned_v3_readiness']),
            'budget':deepcopy(receipt['budget']),'tests_passed':receipt['tests']['passed'],
            'new_provider_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000',
            'numeric_distribution_target':None,'clinical_validation':False,'production_enabled':False,
            'readout_matches_report':readout['prospective_report_artifact']['sha256']==saved['sha256']}


def text(value):
    """Display data as text, never active HTML or extra Markdown table cells."""
    return escape(str(value),quote=True).replace('|','\\|').replace('\n',' ').replace('`','&#96;')


def display(score,zh):
    if score['point_display'] is not None:return text(score['point_display'])
    interval=score.get('scoring_interval')
    if score.get('status')=='complete_interval' and interval is not None:
        return text(interval['lower_display'])+'–'+text(interval['upper_display'])
    return '暂不出分' if zh else 'Withheld'


def render(view,language='en'):
    require(language in ('en','zh'),'Supported languages: en, zh')
    require(view['numeric_distribution_target'] is None and view['production_enabled'] is False,'No target or activation')
    require(view['readout_matches_report'],'Readout/report binding mismatch')
    zh=language=='zh';c=view['canonical'];o=view['operator_reporting'];b=view['budget']
    head=c['saved_headline'];fixture=view['fixture'];quality=o['quality_dimensions']
    require(o['policy_status']=='unselected' and o['prospective']['overall'] is None,'This renderer cannot adopt partial scoring')
    require(quality['status']=='unmeasured_no_adopted_mapping' and quality['mapping_adopted'] is False
            and all(quality[k] is None for k in ('mapping_version','declared_dimensions','dimension_values','numeric_dimension_total'))
            and quality['finer_pilot_mapping_applied'] is False,'Do not conceal changed or unsupported dimension policy')
    names={'triage':'分诊','medication_safety':'用药安全','clinical_reasoning':'临床推理'}
    english_names={'triage':'Triage','medication_safety':'Medication safety','clinical_reasoning':'Clinical reasoning'}
    lines=['# 合作方测试版：结果与验收摘要' if zh else '# Partner beta: results and acceptance summary','',
        '这是内部工程交接材料，不是临床验证、真实合作方接入证明或模型排行榜。以下分别展示保存的实测参考、机械模拟和实验性证据。' if zh else
        'Internal engineering handoff—not clinical validation, live partner compatibility or a leaderboard. Saved measured reference, mechanical fixtures and experimental evidence are separated below.','',
        '## 1. 保存的实测参考结果' if zh else '## 1. Saved measured reference','',
        (f"候选模型：{text(c['candidate'])}；评审：{text(c['judge'])}；协议：{text(c['protocol'])}。" if zh else
         f"Candidate: {text(c['candidate'])}; judge: {text(c['judge'])}; protocol: {text(c['protocol'])}."),'',
        (f"原有总分：{display(head,zh)}。点分数 {head['point_cells']}/{head['planned_cells']}，缺失 {head['missing_cells']}，仅区间 {head['interval_only_cells']}。没有重新评分。" if zh else
         f"Stored overall: {display(head,zh)}. Point scores {head['point_cells']}/{head['planned_cells']}; missing {head['missing_cells']}; interval-only {head['interval_only_cells']}. No rescoring."),'',
        '| 主题 | 语言范围 | 保存分数 | 点分数/计划 | 缺失 |' if zh else '| Topic | Language scope | Stored score | Point/planned | Missing |',
        '|---|---|---:|---:|---:|']
    for topic in ('triage','medication_safety','clinical_reasoning'):
        for lang in ('bilingual','en','zh-Hans'):
            a=c['saved_categories'][topic][lang]
            label=({'bilingual':'双语','en':'英文','zh-Hans':'中文'} if zh else
                   {'bilingual':'Bilingual','en':'English','zh-Hans':'Chinese'})[lang]
            lines.append(f"| {names[topic] if zh else english_names[topic]} | {label} | {display(a,zh)} | {a['point_cells']}/{a['planned_cells']} | {a['missing_cells']} |")
    lines+=['',('主题各占三分之一，语言与病例分母保持原样。缺失不补零，区间不取中点，不混算不同评审或协议。尚无第二个同协议模型可作正式比较。' if zh else
        'Topics retain one-third weights and original language/case denominators. Missing is not zero; intervals are not midpoints. Judges/protocols are not pooled. A second same-protocol measured model is not yet available for comparison.'),'',
        '## 2. 软件链路验收，不是模型成绩' if zh else '## 2. Software acceptance, not model performance','',
        (f"修正后的入口完成 {fixture['mock_http_dispatches']}/272 个模拟请求；68/68个双语病例单元完整。已有 {view['tests_passed']} 项核心验收测试通过。此处不展示模拟总分，以免误当成模型成绩。" if zh else
         f"The corrected operator completed {fixture['mock_http_dispatches']}/272 mocked requests; 68/68 bilingual case units are complete. {view['tests_passed']} core acceptance tests passed. Mechanical score totals are deliberately omitted here to avoid presenting them as model performance."),'',
        '真实生产入口仍关闭；未新增模型请求、费用或真实预算占用。合作方接口可稍后接入，当前报告工作不依赖它。' if zh else
        'Production remains disabled. No new provider requests, charges or real reservations. Partner access can be connected later; it does not block this saved-report workflow.','',
        '## 3. 缺失值和质量维度' if zh else '## 3. Missingness and quality dimensions','',
        ('缺失数据策略：尚未选择；不生成暂定缺失数据总分，也未采用90%门槛。' if zh else
         'Partial-data policy: unselected. No provisional partial-data overall and no adopted 90% threshold.'),'',
        (f"模拟报告的缺失单元：{o['prospective']['missing']}/{o['prospective']['planned']}。" if zh else
         f"Missing units in the mock reporting input: {o['prospective']['missing']}/{o['prospective']['planned']}."),'',
        '| 缺失原因 | 次数（可重叠） |' if zh else '| Missing reason | Occurrences (may overlap) |','|---|---:|']
    reasons=o['missing_reasons']
    if reasons:
        for reason,n in sorted(reasons.items()):lines.append(f'| {text(reason)} | {n} |')
    else:lines.append('| '+('本份完整模拟没有缺失' if zh else 'None in this complete mock input')+' | 0 |')
    lines+=['',('拒收、未发送、依赖未完成、结果不明和未保存评分是不同原因；不通过缩小分母来隐藏缺失。' if zh else
        'Rejected, not dispatched, dependency blocked, unknown delivery and absent stored scores are distinct reasons; denominators are not shrunk to conceal missingness.'),'',
        (f"质量维度：未测量。{quality['mapping_scope']['families']}个病例族没有采用相应映射；映射版本、维度清单及维度总分均为空。主题全部完成也不代表能力维度已测量。" if zh else
         f"Quality dimensions: unmeasured. No mapping is adopted for the {quality['mapping_scope']['families']}-family scope; mapping version, dimension list and totals are null. Complete topic coverage does not establish dimension measurement."),'',
        '三族实验样本的映射不外推到34族；辅助标签不重复记分；混合、未映射和无依据的维度不造分。' if zh else
        'The three-family experimental map is not extrapolated to all 34 families. Secondary tags add no duplicate credit; mixed, unmapped and unsupported dimensions get no invented score.','',
        '## 4. 校准证据及其边界' if zh else '## 4. Calibration evidence and limitations','']
    distribution=next(x for x in c['conversation_breakdown'] if x['category']=='all' and x['language']=='all')
    lines += [(f"完整参考中有{distribution['histogram']['100']}/{distribution['planned']}个满分单元。没有采用预定均分或分布，不能调分去拟合目标。" if zh else
               f"The saved reference contains {distribution['histogram']['100']}/{distribution['planned']} perfect-score cells. No numerical mean/distribution target is adopted; results must not be fitted."),'']
    for entry in view['closed_diagnostics']:
        d=entry['diagnostic'];counts=d['request_state_counts'];grades=d['accepted_primary_ordinal_points']
        lines += [f"### {text(d['diagnostic_protocol'])}",'',
            (f"合格输出{counts.get('accepted',0)}，拒收{counts.get('rejected',0)}，确认未发送{counts.get('not_dispatched',0)}；可用条目等级{grades}个。四个重复请求均未发送，不是结果不明，也不能据此报告一致性。" if zh else
             f"Accepted outputs {counts.get('accepted',0)}; rejected {counts.get('rejected',0)}; proven never dispatched {counts.get('not_dispatched',0)}. Accepted primary ordinal points: {grades}. All four repeats were unrun—not unknown delivery and not evidence of agreement."),'',
            ('等级分布（不是模型总分）：' if zh else 'Ordinal distribution (not a model score): ')+
                ('；' if zh else '; ').join((f"{level}级{count}项" if zh else f"Level {level}: {count}")
                    for level,count in sorted(d['ordinal_distribution'].items())), '']
    counts=view['aligned_v3']['criterion_coverage']['criterion_counts']
    lines += [(f"对齐后的v3协议尚无真实观察值。固定实验样本共{counts['planned']}个条目实例，其中{counts['unmeasured_anchor']}个尚无可用的五级锚点。结论仍是证据不足；未采用新评分器或维度映射。" if zh else
               f"The aligned v3 contract has no live observations. Of {counts['planned']} fixed diagnostic criterion instances, {counts['unmeasured_anchor']} lack usable five-level anchors. Evidence remains insufficient; no experimental scorer or dimension mapping is adopted."),'',
        '## 5. 费用与交接条件' if zh else '## 5. Budget and handoff conditions','',
        (f"本次新增费用和预留均为0。原50美元额度内，当前估计及保留{b['estimated_reserved_usd']}美元，可用{b['available_usd']}美元；包括全部{b['historical_holds_usd']}美元保留金额及原5美元。估计不是账单，不要求账单导出才能推进。" if zh else
         f"New cost and reservations: USD0. Within the original USD50 cap, estimated/reserved exposure is USD{b['estimated_reserved_usd']}, available USD{b['available_usd']}; all USD{b['historical_holds_usd']} holds, including the original USD5, remain. Estimates are not invoices; billing exports are not a prerequisite."),'',
        '后续真实接入需要接口、模型、权限和经审查的费用/存储/凭证绑定。临床及语言审查尚未完成；当前材料不用于患者决策。已完成或不确定的请求不重发，确认题曝光状态不重置。' if zh else
        'Live integration later needs endpoint/model/access and reviewed pricing/storage/credential bindings. Clinical/language review remains incomplete; this material is not for patient decisions. Completed or uncertain requests are not resent, and confirmation exposure is not reset.','',
        '## 可追溯来源' if zh else '## Traceable sources','',
        ('封存收据SHA256：' if zh else 'Sealed receipt SHA256: ')+text(view['sealed_receipt_sha256']),'',
        ('证据摘要：' if zh else 'Readout: ')+text(view['sources']['readout']),'',
        '本摘要只读取保存的结果，不调用模型、不改写结果，也不生成新的分数。' if zh else
        'This summary reads saved results only. It neither calls models, changes results nor generates new scores.','',
        '复现本摘要（只读输出）：' if zh else 'Reproduce this summary (read-only output):','',
        '```sh',f'PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_handoff_summary_v1 --language {language}','```']
    return '\n'.join(lines)+'\n'


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--language',choices=('en','zh','json'),default='en')
    args=parser.parse_args(argv);view=load()
    print(json.dumps(view,ensure_ascii=False,sort_keys=True) if args.language=='json' else render(view,args.language))


if __name__=='__main__':main()
