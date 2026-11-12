"""Render saved independent text observations separately from model scores.

Pure presentation: no provider, credential, native ledger or scorer imports.
An unavailable review is not an omission; an interval is never its midpoint.
"""


def render(value,language='en'):
    if language not in ('en','zh-Hans'): raise ValueError('Unsupported language')
    zh=language=='zh-Hans'
    execution=value['execution'];rows=value['observations']
    lines=[('四份独立文字评审的已保存结果' if zh else 'Saved independent text reviews'),'',
        (f"计划 {execution['planned']} 份；接收 {execution['accepted']}，拒收 {execution['rejected']}，"
         f"结果未知 {execution['unknown']}，未发送 {execution['not_dispatched']}。" if zh else
         f"Planned {execution['planned']}; accepted {execution['accepted']}, rejected {execution['rejected']}, "
         f"unknown {execution['unknown']}, not dispatched {execution['not_dispatched']}."),
        (f"评审模型：{value['reviewer']}；低思考档、输出与思考合计上限 8,192 tokens。" if zh else
         f"Reviewer: {value['reviewer']}; low thinking; 8,192 combined output/thought token limit."),'',
        ('| 回答 | 语言 | 接收／解释状态 | 评审提出的等级 | 事先的作者假设 | 评审保留的不确定特征 |' if zh else
         '| Answer | Language | Capture / interpretation | Reviewer ordinal level | Pre-existing author hypothesis | Reviewer unresolved features |'),
        '|---|---|---|---|---|---|']
    states={'accepted':'接收','rejected':'拒收','unknown':'未知','not_dispatched':'未发送'}
    for row in rows:
        result=row['review']['component_result'] if row['review'] else None
        level=result.get('level') if result else None
        interval=result.get('ordinal_interval') if result else None
        display=str(level) if level is not None else ('–'.join(map(str,interval)) if interval else ('不可用' if zh else 'unavailable'))
        unresolved=row['review']['observation_decode']['unresolved_features'] if row['review'] else None
        uncertainty=', '.join(unresolved) if unresolved else ('无' if zh else 'none') if unresolved is not None else ('评审不可用' if zh else 'review unavailable')
        author=row.get('author_hypothesis');hypothesis='—'
        if author:
            hypothesis=str(author['level']) if author['level'] is not None else ('–'.join(map(str,author['ordinal_interval'])) if author['ordinal_interval'] else ('不可用' if zh else 'unavailable'))
        state=states[row['state']] if zh else row['state']
        if result:
            interpretation=result.get('state','not_classified')
            state+=' / '+({'graded':'单一序数等级','bounded_ordinal':'序数范围'}.get(interpretation,interpretation) if zh else interpretation)
        lines.append('| '+ ' | '.join((row['authored_contrast'],row['language'],state,display,hypothesis,uncertainty))+' |')
    lines+=['',('这四份评审只观察现有自编回答如何表达既有要求，不构成临床验证或模型排名。'
        '它们不计入分类或总体成绩；原有历史分数及缺分数不变。缺失评审不能当成遗漏或零分，区间不取中点。'
        '作者假设也不是临床金标准；模型与作者的解释不同，不据此认定哪一方正确。'
        '原文引用、备选解释和拒收原因保留在 JSON 中。' if zh else
        'These reviews observe how existing authored answers express existing requirements. They do not establish '
        'clinical validity or model rankings and do not contribute to category or overall scores. Historical scores '
        'and missing counts are unchanged. Missing reviews are not omissions or zeros; intervals have no midpoint score. '
        'The author hypothesis is not a clinical gold standard either; disagreement does not establish which interpretation is correct. '
        'Quotes, alternatives and rejection reasons remain in JSON.'),'',
        (f"额外预算估计／预留：${value['allowance']['new_estimated_reserved_usd']}；剩余 ${value['allowance']['new_remaining_usd']}。"
         '这是保守估计，不是账单；旧预留未释放。' if zh else
         f"Additional budget estimated/reserved: ${value['allowance']['new_estimated_reserved_usd']}; "
         f"remaining ${value['allowance']['new_remaining_usd']}. Conservative estimate, not an invoice; old holds retained.")]
    return '\n'.join(lines)
