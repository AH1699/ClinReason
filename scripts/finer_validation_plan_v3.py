"""Offline v3 finite validation proposal. Prints output; never calls a model."""
import argparse
import json

from benchmark.partner_beta import finer_validation_plan_v3 as v
from scripts.atomic_operator_v1 import preservation


def build():
    before=preservation();plan=v.build(before['prior']['real_budget'])
    after=preservation();v.p.require(before==after,'Saved histories/budget changed')
    return {'plan':plan,'preservation_sha256':v.p.sha(after),'paid_calls':0,'new_cost_usd':'0.000000',
            'new_reservations_usd':'0.000000','offline_ready':True,'dispatch_ready':False,
            'source_sha256':{f:v.p.digest(v.p.ROOT/f) for f in
                ('benchmark/partner_beta/finer_validation_plan_v3.py','scripts/finer_validation_plan_v3.py')}}


def render(view,language='en'):
    v.p.require(language in ('en','zh'),'Unsupported language')
    zh=language=='zh';p=view['plan'];b=p['budget'];current=b['current']
    lines=['# 细分评审v3：一次有限验证的离线准备' if zh else '# Finer judge v3: one finite offline validation plan','',
        '本次只准备方案和测试，没有调用模型，也没有占用新预算。v3修正的是输出结构约束，不是临床标签或期望分数；前两版失败记录、拒收内容和费用全部保留，不把它们转成v3成绩。' if zh else
        'Preparation and tests only: no model call or new reservation. V3 corrects output-contract structure, not clinical labels or desired grades. Both closed pilots, rejections and costs remain intact; none becomes a v3 result.','',
        '## 这一轮到底测什么' if zh else '## Fixed experiment','',
        '使用Google Gemini 3.8 Flash评审已保存的合成答案；不生成新候选答案，不调用MiniMax。固定3族、双语、初始和更新阶段，共12份基础请求；最后按原定位置重复4份。REASON-029初始及TRIAGE-019更新的双语4份是负对照：没有细分锚点就必须保留未分级，不能编造0—4等级。' if zh else
        'Google Gemini 3.8 Flash judges saved synthetic answers; no new candidate generation or MiniMax calls. Three fixed families × two languages × two stages yield 12 primaries, followed by four repeats of positions 0,3,5,10. REASON-029 initial and TRIAGE-019 update in both languages are four negative controls: unsupported anchors must stay ungraded.','',
        '精确地址为`https://generativelanguage.googleapis.com/v1beta/interactions`。请求设store=false、stream=false，不使用工具；thinking_level=low，max_output_tokens=8192。未指定温度等采样参数，不承诺确定性。所有请求体、序列、来源哈希及新身份保存在JSON提案中；重复请求与对应基础请求逐字节相同，但有单独预先登记的身份。' if zh else
        'Endpoint: `https://generativelanguage.googleapis.com/v1beta/interactions`. Store/stream false, no tools, thinking_level=low, max_output_tokens=8192; sampling omitted, with no determinism claim. The JSON freezes every payload, source hash, position and new linked identity. Predeclared repeats have identical body bytes and distinct prospective identities.','',
        '## 费用怎么留余量' if zh else '## Conservative planning envelope','',
        (f"原$50额度目前已估算及预留${current['estimated_reserved_usd']}，可用${current['available_usd']}。其中历史$23（包括原$5）没有释放。" if zh else
         f"The same $50 allowance currently has ${current['estimated_reserved_usd']} estimated/reserved and ${current['available_usd']} available. All $23 historical holds, including the original $5, remain."),'',
        (f"按保存的公开标准价格，每百万输入token $0.75、输出（含思考）$3.75。每个请求以实际序列化UTF-8字节数×4+8192作为输入情景，输出情景32768token，高于请求的8192限制；再加30%和每请求$0.10。16份情景预留合计${b['request_scenarios_sum_usd']}，另留${b['additional_unit_contingency_usd']}，新单位提议上限${b['proposed_new_unit_envelope_usd']}。" if zh else
         f"Saved public Standard rates: $0.75/M input and $3.75/M output including thinking. Each exact serialized UTF-8 body gets an input scenario of 4×bytes+8192 and an output scenario of 32,768, above the requested 8,192 limit; then 30% plus $0.10 per request. The 16 reserves total ${b['request_scenarios_sum_usd']}; a further ${b['additional_unit_contingency_usd']} contingency makes the proposed unit envelope ${b['proposed_new_unit_envelope_usd']}."),'',
        (f"若将来正式占用这个新单位，总占用将为${b['hypothetical_total_exposure_usd']}，剩余${b['hypothetical_remaining_usd']}。这只是情景，不是本次已经预留；旧v2的$6单位已关闭，不挪用。" if zh else
         f"Hypothetical exposure after future admission: ${b['hypothetical_total_exposure_usd']}; remaining ${b['hypothetical_remaining_usd']}. Nothing is reserved now, and the closed v2 $6 envelope is not reused."),'',
        '这些是实用、保守的预算情景，不是分词定理、账单或供应商硬封顶。日后按实际输入及含思考的输出用量计价，再保留30%和$0.01费用余量；不重复累加预留和用量。未知、不一致或超情景费用保留至少该请求整笔预留并停止。无需先拿到账单导出。' if zh else
        'These are practical conservative scenarios—not a tokenizer theorem, invoice or provider hard cap. Coherent actual usage would be priced with thinking included, plus 30% and $0.01; reservation and usage must not be added twice. Unknown/inconsistent/out-of-scenario charges retain at least the full request reserve and stop further dispatch. No billing export is required.','',
        '| 位置（0起） | 用途 | 字节 | 请求情景美元 |' if zh else '| Position (zero-based) | Role | Bytes | Request scenario USD |',
        '|---:|---|---:|---:|']
    roles={'primary_anchorable_packet':'含可分级条目的基础请求','unsupported_negative_control':'无锚点负对照','preselected_repeat':'预定重复'}
    for r in p['requests']:
        lines.append(f"| {r['position']} | {roles[r['role']] if zh else r['role']} | {r['proposed_cost']['payload_bytes']} | {r['proposed_cost']['proposed_request_reserve_usd']} |")
    lines += ['', '## 通过与停止条件' if zh else '## Acceptance and stops','',
        '16份都要满足v3身份、顺序、阶段字段及证据范围要求。所有可分级点必须有当前答案证据并符合冻结的相邻等级锚点；结构合法不等于语义正确，语义与安全复核仍须单独完成。4组重复至少3组等级向量完全相同，剩下一组每条最多差1级；关键错误和安全／修正判断必须一致。未测、拒收、未知、边界未定或语义复核不足均不能算通过。' if zh else
        'All 16 must meet the v3 identity/order/stage/evidence contract. Every point needs current-answer evidence and support under its frozen adjacent anchors; valid JSON is not semantic validation. At least 3/4 repeat vectors must match exactly, with every criterion in any fourth differing by at most 1; configured errors and safety/revision decisions must match. Missing, rejected, unknown, unresolved boundaries or absent semantic review are not a pass.','',
        '第一次传输、结构、身份、证据、用量异常就停止，不修补后重试。不回填、不替换、不续跑、不自动启动后继。每次发出前，完整240秒超时必须能落在1小时窗口和有效授权／价格证据期限内；任何$50总占用风险都阻止下一次。进程中断后的已发送或不明请求不重发。' if zh else
        'Stop at the first transport, structure, identity, evidence or usage failure: no patch-and-retry, refill, replacement, resume or automatic successor. Before each send, the full 240-second timeout must fit inside the one-hour window and admission/evidence expiry; any $50 exposure risk blocks the next request. Completed or uncertain dispatches are never resent after interruption.','',
        '## 现在可以交接，但不能执行' if zh else '## Prepared, not executable','',
        '保存的价格证据在2026-11-07 04:00 UTC失去执行有效性。这一版离线工作没有联网更新，也没有凭旧材料创建新授权。真正发出前，要核验新的公开价格资料和当前预算，绑定本版精确请求体，以项目锁进行一次性单位预留及持久化发送身份检查；本文件的检查函数即使通过也不会授予执行权。合作方接入资料不是这些准备工作的前置条件。' if zh else
        'Saved evidence expired for dispatch at 2026-11-07 04:00 UTC. This offline work neither refreshes it online nor creates admission from stale evidence. Before any future send, verify fresh public pricing/current budget, bind these exact payloads, and verify atomic unit reservation plus durable at-most-once identities under the project lock. Even a passing rehearsal check grants no dispatch authority. Partner access is not a prerequisite for this preparation.','',
        '即使通过，也只支持这3族已暴露样本中有锚点子集的工程可用性，不证明临床有效、不产生模型总分、不修改原评分。没有指定均分或压低分数目标。' if zh else
        'Even success supports engineering usability only for the anchorable subset of this exposed three-family sample—not clinical validity, aggregate model scores or canonical scorer adoption. No mean/distribution target or forced lower grades is used.']
    return '\n'.join(lines)+'\n'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--language',choices=('en','zh','json'),default='json')
    args=p.parse_args();value=build()
    print(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True) if args.language=='json' else render(value,args.language))


if __name__=='__main__':main()
