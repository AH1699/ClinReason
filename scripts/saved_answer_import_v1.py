"""Print authenticated saved-answer coverage or prospective requests, offline only."""
import argparse
import json

from benchmark.partner_beta import saved_answer_import_v1 as s


def render(v, language='en'):
    s.require(language in ('en', 'zh'), 'Unsupported language')
    zh = language == 'zh'
    b = v['budget']; baseline = v['canonical_baseline']; scope = v['descriptive_slice']
    lines = ['# 导入已保存的Gemini回答' if zh else '# Importing saved Gemini answers', '',
        '三组双语病例的12份真实回答已经可以离线导入，保留原模型、请求设置和两轮上下文。它们不是12份新判分。新的v2判断仍为零，因此还不能给第二个模型总分或排名。' if zh else
        'Twelve real saved Gemini answers from three bilingual cases can now be imported with their original model, settings and two-stage history. They are not twelve new judgments. No new v2 judgment exists, so a second-model total or ranking is unavailable.', '',
        '## 同一判分协议下的比较准备' if zh else '## Preparation for a same judge contract comparison', '',
        (f"完整基准仍是34族、68个病例语言单元、446项标准语言实例。这里只取6个单元、{scope['criterion_language_units']}项标准语言实例作描述性展示；没有改变完整分母或采纳覆盖率门槛。" if zh else
         f"The full benchmark remains 34 families, 68 conversations and 446 criterion-language instances. This descriptive slice contains six conversations and {scope['criterion_language_units']} criterion-language instances; it does not replace the full denominator or adopt a coverage cutoff."), '',
        '| 病例 | 语言 | MiniMax M3.1 Flash现有v2分数 | Gemini新v2分数 |' if zh else
        '| Case | Language | Existing MiniMax M3.1 Flash v2 score | New Gemini v2 score |', '|---|---|---:|---|']
    for row in v['slice_records']:
        score = row['baseline_primary_v2_score']['point_score']
        lines.append(f"| {row['family_id']} | {row['language']} | {score if score is not None else 'interval'} | {'尚无判断' if zh else 'Awaiting judgments'} |")
    lines += ['', (f"完整MiniMax基线总分仍为{baseline['headline']['point_display']}；分诊98.21、用药安全96.96、临床推理94.79。没有重判任何原答案。" if zh else
        f"The full MiniMax baseline remains {baseline['headline']['point_display']}: triage 98.21, medication safety 96.96 and clinical reasoning 94.79. No historical answer was regraded."), '',
        '## 旧成绩单独保留' if zh else '## Historical scores stay separate', '',
        '下面是S99已采用的历史成绩，只能按原S65证据协议理解。不能填进上面的v2空格，也不能和新协议成绩直接作差。' if zh else
        'These are existing S99 historical scores under the earlier S65 evidence contract. They cannot fill the v2 gaps above or be subtracted from new-contract scores.', '',
        '| 病例 | 语言 | 原S99分数 | 原始记录 |' if zh else '| Case | Language | Original S99 score | Original record |', '|---|---|---:|---|']
    for row in v['slice_records']:
        old = row['historical_s99']; score = old['score']['point_score']
        path, pointer = old['original_score_pointer'].split('#')
        lines.append(f"| {row['family_id']} | {row['language']} | {score if score is not None else 'interval'} | `{path}#{pointer}` |")
    lines += ['', '## 导入时核对什么' if zh else '## What the importer verifies', '',
        '每份回答都核对S74事件、S83/S97a历史定位、原请求和原始响应。保留文件字节哈希与规范JSON哈希的区别；更新轮必须引用本模型本病例已经接受的初始回答。只提取原解码器可见的回答文字，推理内容不进入新判分请求。' if zh else
        'Each answer is checked against its S74 event, S83/S97a history, original request and raw response. File-byte and canonical JSON hashes stay distinct. Each update must use that model’s accepted initial answer for that case. Only decoder-visible answer text enters a new judge request; provider reasoning does not.', '',
        'Gemini保留Interactions、standard、store=false、medium思考和32768上限。MiniMax保留各自真实设置；M3与M3.1 Flash并不假装相同。新的兼容规则有独立版本，沿用S99允许模型专用设置的条件，旧匹配器不变。新判分请求严格使用gemini-primary-catalog-ids-v2，模型为gemini-3.8-flash。' if zh else
        'Gemini keeps Interactions, standard tier, store=false, medium thinking and a 32768 output limit. MiniMax retains its own model-specific settings; M3 and M3.1 Flash are not treated as identical. A separately versioned compatibility rule uses the adopted S99 model-specific conditions without changing the old matcher. New judge requests use exactly gemini-primary-catalog-ids-v2 with gemini-3.8-flash.', '',
        '## 真正执行前还缺什么' if zh else '## Remaining execution readiness gap', '',
        '还需要将这12个确切来源、请求和解码器版本绑定到独立核验的串行执行器；发送前检查最新价格、单次保守预留、余额，以及跨运行已消费或不确定的身份。本次没有生产登记、真实原子占位或新付费运行。以后最多12次、最多2美元只是计划，未预留，也不保证全部完成。' if zh else
        'The exact twelve sources, payloads and decoder version still need binding into a separately verified sequential controller. Admission must check fresh prices, conservative per-request exposure, remaining budget and cross-unit consumed or uncertain identities. No production enrollment, real atomic claim or paid unit exists here. A later maximum of twelve calls within a proposed $2 envelope is only a plan, unreserved and not guaranteed to finish.', '',
        (f"新增调用、费用、预留均为零。累计估算加预留${b['estimated_reserved_total_usd']}，原$50额度内剩余${b['remaining_usd']}。历史$23（含原$5）和最近整轮$7.10全部保留；这是估算，不是账单。" if zh else
         f"New calls, cost and reservations are zero. Estimated/reserved exposure is ${b['estimated_reserved_total_usd']}, with ${b['remaining_usd']} left within the original $50. All historical $23 holds, including the original $5, and the full latest $7.10 envelope remain. Estimates are not invoices."), '',
        '已暴露病例继续视作已暴露；这些来源绑定和离线通过，不等于临床认证、语言等价认证或全面校准完成。' if zh else
        'Exposed cases remain exposed. Source authentication and offline checks do not establish clinical validity, bilingual equivalence or broad calibration.']
    return '\n'.join(lines)+'\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('report', 'requests'), nargs='?', default='report')
    parser.add_argument('--language', choices=('en', 'zh', 'json'), default='json')
    args = parser.parse_args(argv)
    with s.offline_only():
        if args.command == 'requests':
            s.require(args.language == 'json', 'Prospective request export is JSON only')
            snapshot = s.load_saved()
            value = {'version': s.VERSION, 'fixture_only': False, 'new_calls': 0, 'admitted': False,
                     'source_binding_sha256': s.SOURCES_SHA, 'requests': snapshot['prospective_judges']}
        else:
            value = s.build()
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2)
          if args.language == 'json' else render(value, args.language))


if __name__ == '__main__':
    main()
