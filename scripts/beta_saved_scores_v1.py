"""Always read the frozen score snapshot, independent of live run/budget state.

No provider, credential, ledger or partner-API dependency. This is explicitly a
historical snapshot, never a claim that a current test finished or money remains.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SOURCE='reports/beta_observations_v2/report.json'
SOURCE_SHA='650f58d1bc3c66f6888e033ddf6f24fb463a9c9abd2d7ff0144ed4e342515155'


def build():
    raw=(ROOT/SOURCE).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA: raise ValueError('Frozen historical score source changed')
    base=json.loads(raw)
    return {'version':'beta-saved-score-snapshot-v1','historical':base['historical'],
            'missing_scores':base['missing_scores'],'source':SOURCE,'source_sha256':SOURCE_SHA,
            'historical_snapshot_only':True,'current_run_status':None,'current_budget':None,
            'scores_recomputed':False,'missing_is_zero':False,'ranking':None,'provider_calls':0,
            'interpretation':'Saved test conditions differ. These are not current-run results, a matched ranking or clinical validation.'}


def render(value,language='en'):
    if language not in ('en','zh-Hans'):raise ValueError('Unsupported language')
    zh=language=='zh-Hans'
    names={'overall':'总分','triage':'分诊','medication_safety':'用药安全','clinical_reasoning':'临床推理'}
    lines=['# 已保存的 Beta 分数' if zh else '# Saved beta scores','',
           '历史快照，不依赖当前运行或合作方 API。测试条件不同，不能据此排名。' if zh else
           'Historical snapshot, independent of current runs and the partner API. Different test conditions preclude ranking.','',
           '| 类别 | MiniMax M3.1 Flash | 完整/计划 | Gemini 3.5 Flash Lite | 完整/计划 |' if zh else
           '| Scope | MiniMax M3.1 Flash | Complete/planned | Gemini 3.5 Flash Lite | Complete/planned |',
           '|---|---:|---:|---:|---:|']
    for card in value['historical']['score_cards']:
        row=[names[card['category']] if zh else card['category']]
        for model in ('baseline','gemini'):
            v=card[model];point=v['point_display']
            row.extend([str(point) if point is not None else ('暂不显示' if zh else 'Withheld'),
                        str(v['point_cells'])+'/'+str(v['planned_cells'])])
        lines.append('| '+' | '.join(row)+' |')
    m=value['missing_scores']
    lines += ['',(f"Gemini 可用评审位置：{m['gemini_accepted_criteria']}/{m['criterion_denominator']}；缺失 {m['missing_criteria']}。缺失不是零分，不缩小分母。" if zh else
                   f"Gemini accepted criterion positions: {m['gemini_accepted_criteria']}/{m['criterion_denominator']}; missing {m['missing_criteria']}. Missing is not zero; denominators are unchanged."),'',
              '本命令不报告当前运行是否结束，也不报告当前预算余额；没有重算或修改旧分数。' if zh else
              'This command does not report current run completion or current budget. No historical scores were recalculated or changed.','']
    return '\n'.join(lines)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--language',choices=('en','zh-Hans'),default='en');parser.add_argument('--json',action='store_true')
    args=parser.parse_args();value=build()
    print(json.dumps(value,ensure_ascii=False,indent=2) if args.json else render(value,args.language))


if __name__=='__main__':main()
