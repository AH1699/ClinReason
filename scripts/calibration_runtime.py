"""Native calibration entry: default read-only check; activation is explicit.

The portable beta never invokes activate. No automatic recovery or second cycle.
"""
import argparse
import json
from pathlib import Path


def render(value, language='en'):
    zh=language=='zh-Hans'
    if value.get('status')=='ready_offline_not_activated':
        if zh:
            return (f"固定校准单元：离线准入检查通过，尚未启动。最多96次请求，运行窗口一小时。\n"
                f"目前估算／预留 ${value['existing_estimated_reserved_usd']}，可用 ${value['current_remaining_usd']}。\n"
                f"若启动，预留 ${value['cost']['outer_reservation_usd']}，合计 ${value['estimated_reserved_if_admitted_usd']}，"
                f"剩余 ${value['remaining_if_admitted_usd']}。这不是账单或保证收费上限。\n"
                f"价格证据到期：{value['price_valid_until']}；启动时重查，不释放旧预留。\n"
                "本次新增调用0，新增预留0。没有进行账户或供应商请求；真实输出仍缺失。\n")
        return (f"Fixed calibration cycle: offline admission checks pass; NOT activated. At most 96 requests / one hour.\n"
            f"Current estimated/reserved ${value['existing_estimated_reserved_usd']}; available ${value['current_remaining_usd']}.\n"
            f"If activated: reserve ${value['cost']['outer_reservation_usd']}; total ${value['estimated_reserved_if_admitted_usd']}; "
            f"remaining ${value['remaining_if_admitted_usd']}. Estimates, not invoices or a billing guarantee.\n"
            f"Price evidence expires {value['price_valid_until']}; admission rechecks it and retains old holds.\n"
            "This check adds 0 calls / $0 reserve. No account/provider request; actual outputs are still missing.\n")
    if value.get('closed_verified') is not True:
        raise ValueError('Only readiness or verified closed readout can be rendered')
    result=value['calibration'];budget=value['budget']['allowance_epoch']
    if zh:
        lines=["固定校准单元：已验证的关闭记录。",f"停止原因：{value['terminal_reason']}。",
            f"计划96次；接收 {value['accepted']}，拒收 {value['rejected']}，未知 {value['unknown']}，未发送 {value['not_dispatched']}。",
            f"完整回答 {result['complete_answers']}/32；可确定评审 {result['determinate_reviews']}/64。",
            f"固定判读结果：{result['local_evidence_exit']}。",
            f"预算估算／预留 ${budget['new_estimated_reserved_usd']}；剩余 ${budget['new_remaining_usd']}。",
            "缺失不补零，分歧不平均；提议等级不计入历史、分类或总体成绩。",
            "已验证原生归档来源，但不等于临床验证。保留全部预留；不续跑、不重发。"]
    else:
        lines=["Fixed calibration cycle: verified closed archive.",f"Stop reason: {value['terminal_reason']}.",
            f"Planned 96; accepted {value['accepted']}, rejected {value['rejected']}, unknown {value['unknown']}, not dispatched {value['not_dispatched']}.",
            f"Complete answers {result['complete_answers']}/32; determinate reviews {result['determinate_reviews']}/64.",
            f"Fixed evidence exit: {result['local_evidence_exit']}.",
            f"Estimated/reserved ${budget['new_estimated_reserved_usd']}; remaining ${budget['new_remaining_usd']}.",
            "Missing is not zero; disagreement is not averaged. Proposed levels do not enter historical, category or overall scores.",
            "Authenticated native archive origin is not clinical validation. All holds retained; no resume or resend."]
    return '\n'.join(lines)+'\n'


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',nargs='?',default='check',choices=('check','replay','activate'))
    parser.add_argument('--json',action='store_true')
    parser.add_argument('--language',choices=('en','zh-Hans'),default='en')
    parser.add_argument('--output',help='check/replay only: save JSON to a NEW file after successful verification')
    args=parser.parse_args(argv)
    if args.command=='activate' and args.output:parser.error('--output is only for read-only check/replay')
    dest=Path(args.output).resolve() if args.output else None
    if dest and (dest.exists() or not dest.parent.is_dir()):parser.error('Output requires a new file in an existing directory')
    from benchmark.partner_beta import calibration_native
    value=getattr(calibration_native,args.command)()
    encoded=json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+'\n'
    if dest:
        with dest.open('x',encoding='utf-8') as stream:stream.write(encoded)
    print(encoded if args.json else render(value,args.language),end='')


if __name__=='__main__':main()
