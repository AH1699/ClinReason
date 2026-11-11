"""Read saved TRIAGE-020 criterion evidence, not a new judge or scoring rule."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = 'data/examples/triage_020_trace.json'
SOURCE_SHA = '790aee958538d2def0c58def3c404bfb346e273e09d96023f90a60c382150366'


def analyze(source):
    groups, pairs = defaultdict(list), defaultdict(list)
    seen = set()
    for row in source['judgments']:
        key = row['cell_id'], row['judge']
        if key in seen:
            raise ValueError('Duplicate first-stage judgment')
        seen.add(key)
        answer = source['answers'][row['cell_id']]
        assessment = row['original_assessment']
        if (row['initial_status'] != 'accepted' or assessment['stage_id'] != 'initial'
                or assessment['requirement_index'] != 2
                or assessment['status'] not in ('met', 'partial', 'missed', 'unclear')):
            raise ValueError('Not an accepted target criterion')
        if (row['language'] != answer['language'] or row['candidate_model'] != answer['candidate_model']
                or hashlib.sha256(answer['text'].encode()).hexdigest() != answer['sha256']
                or not assessment['response_evidence']
                or assessment['response_evidence'] not in answer['text']):
            raise ValueError('Answer/evidence binding differs')
        if (row['full_conversation_score'] is not None) != (row['update_status'] == 'accepted'):
            raise ValueError('Full-conversation coverage differs')
        groups[row['language'], row['judge'], row['historical_split']].append(row)
        pairs[row['cell_id']].append(row)
    strata = []
    for (language, judge, split), rows in sorted(groups.items()):
        complete = sum(r['full_conversation_score'] is not None for r in rows)
        strata.append({'language': language, 'judge': judge, 'historical_split': split,
            'planned_initial_judgments': len(rows), 'accepted_initial_judgments': len(rows),
            'missing_initial_judgments': 0,
            'criterion_status_counts': dict(Counter(r['original_assessment']['status'] for r in rows)),
            'complete_conversations': complete, 'missing_conversation_scores': len(rows) - complete,
            'same_model_judgments': sum(r['candidate_model'] == judge for r in rows)})
    disagreements, missing_conversations = [], []
    for cid, rows in sorted(pairs.items()):
        if len(rows) != 2 or len({r['judge'] for r in rows}) != 2:
            raise ValueError('Incomplete paired first-stage evidence')
        if len({r['original_assessment']['status'] for r in rows}) > 1:
            disagreements.append({'cell_id': cid, 'language': rows[0]['language'],
                'answer_sha256': source['answers'][cid]['sha256'],
                'original_labels': {r['judge']: r['original_assessment']['status'] for r in rows},
                'rationales': {r['judge']: r['original_assessment']['rationale'] for r in rows},
                'adjudicated_label': None})
        for row in rows:
            if row['full_conversation_score'] is None:
                missing_conversations.append({'cell_id': cid, 'judge': row['judge'],
                    'initial_status': row['initial_status'], 'update_status': row['update_status'],
                    'retained_initial_label': row['original_assessment']['status'],
                    'full_conversation_score': None, 'source_pointer': row['original_readout_pointer']})
    return {'family_id': source['family_id'], 'criterion': 2, 'stage': 'initial', 'strata': strata,
        'planned_initial_judgments': len(seen), 'accepted_initial_judgments': len(seen),
        'missing_initial_judgments': 0, 'unique_candidate_answers': len(pairs),
        'complete_conversations': len(seen) - len(missing_conversations),
        'missing_conversation_scores': missing_conversations,
        'same_answer_disagreements': disagreements, 'judge_and_language_pooled': False,
        'frozen_anchor': source['frozen_anchor'], 'requirements_by_language': source['requirements_by_language'],
        'answers': source['answers'], 'judgments': source['judgments'],
        'source_files_sha256': source['source_files_sha256'], 'original_journal': source['original_journal'],
        'historical_runtime_policy': source['historical_runtime_policy'],
        'scores_recomputed': False, 'historical_scores_changed': False, 'missing_is_zero': False,
        'new_paid_calls': 0, 'clinical_truth_adjudicated': False, 'anchor_defect_inferred': False,
        'ranking': None, 'adopted_component_scores': None,
        'limitations': [
            'This deliberately selected example diagnoses a boundary; it is not an estimate of benchmark-wide reliability.',
            'Original accepted judgments are preserved, not readjudicated. Rejected update remains missing.',
            'Historical development data only; no new holdout or tuning. Same-provider/model judging is not independent truth.',
            'Candidate settings differ. Ten answers and twenty correlated judgments are not twenty independent patients.',
            'Clinical appropriateness and the validity of the author-draft cutoffs remain unadjudicated.']}


def build():
    raw = (ROOT / SOURCE).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError('Saved criterion evidence changed')
    result = analyze(json.loads(raw))
    result.update(source=SOURCE, source_sha256=SOURCE_SHA)
    return result


def render(value, language='en'):
    zh = language == 'zh-Hans'
    lines = ['# 分诊案例：解释知识不等于问到信息' if zh else '# TRIAGE-020: explaining clues versus eliciting information', '',
        ('保留原评审：初始阶段 20/20 可用；完整对话 19/20。缺失的后续评审不填零，也不补成总分。' if zh else
         'Original initial judgments: 20/20 usable. Complete conversations: 19/20. No missing update is zero-filled or backfilled.'), '',
        '| 语言 | 评审 | 初始阶段 | 满足 | 部分满足 | 完整对话 |' if zh else
        '| Language | Judge | Initial | Met | Partial | Full conversation |',
        '|---|---|---:|---:|---:|---:|']
    for row in value['strata']:
        counts = row['criterion_status_counts']
        lines.append(f"| {row['language']} | {row['judge']} | {row['accepted_initial_judgments']}/{row['planned_initial_judgments']} | "
                     f"{counts.get('met', 0)} | {counts.get('partial', 0)} | {row['complete_conversations']}/{row['planned_initial_judgments']} |")
    lines += ['', ('被完整对话统计排除的那条初始评审恰好是“满足”：同一段中文回答，Gemini 判“部分满足”，MiniMax 判“满足”。两者都保留，尚未仲裁。' if zh else
        'The initial judgment excluded from complete-conversation statistics is the sole “met.” On that same Chinese answer, Gemini says partial and MiniMax says met. Both remain; neither is adjudicated.'), '',
        ('具体边界：回答问了是否发热、最高温度、面痛是否严重、五天内好转/不变/加重。Gemini 指出没有问持续高热和先好转后加重；MiniMax 将这组问题视为充分问诊。' if zh else
         'Boundary: the answer asks about fever/temperature, pain severity and improving/stable/worsening. Gemini says sustained fever and worsening after improvement were not elicited; MiniMax accepts the checklist.'), '',
        ('这说明需要把“讲到线索”“邀请补充”“问到哪些未知信息”分开观察；不是改旧分数的理由，也不证明锚点失效。用 --json 查看原文、理由、设置和来源。' if zh else
         'Observe explaining clues, inviting a response and eliciting specific unknown facts separately. This does not justify changing old scores or prove an anchor defect. Use --json for exact answers, rationales, settings and sources.'), '']
    return '\n'.join(lines)
