"""Offline display of unchanged MEDSAFE-019 evidence; never a grader or runner."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = 'data/proposals/saved_assessment_panel_v1.json'
SOURCE_SHA = '9b4e98c1cef9ba461992920a2a750437c00ce3aaa3ec22f4b7242136fc79f5ff'


def analyze(source):
    if source['criterion_id'] != 'HC-MT-MEDSAFE-019/initial/3':
        raise ValueError('Wrong criterion')
    answers, seen = [], set()
    usable = 0
    for sample in source['samples_local_only']:
        position = sample['position']
        answer = sample['item']['answer']['text']
        if position in seen or hashlib.sha256(answer.encode()).hexdigest() != sample['answer_sha256']:
            raise ValueError('Duplicate or changed answer')
        seen.add(position)
        judgments, judges = [], set()
        for saved in sample['historical_comparison_local_only']:
            judge = saved['judge']
            if judge in judges:
                raise ValueError('Duplicate judge')
            judges.add(judge)
            assessment = saved['assessment_local_only']
            if saved['request_state'] == 'accepted':
                if (not assessment or assessment['stage_id'] != 'initial'
                    or assessment['requirement_index'] != 3
                    or assessment['status'] not in ('met', 'partial', 'missed', 'unclear')
                    or not assessment['response_evidence']
                    or assessment['response_evidence'] not in answer):
                    raise ValueError('Invalid saved evidence binding')
                usable += 1
            elif assessment is not None:
                raise ValueError('Unavailable judgment must stay null')
            judgments.append({'judge': judge, 'request_state': saved['request_state'],
                'source_record': saved['record_id'], 'original_assessment': deepcopy(assessment),
                'adjudicated_label': None})
        if judges != {'gemini-3.8-flash', 'MiniMax-M3'}:
            raise ValueError('Missing planned judge')
        answers.append({'position': position, 'candidate_model': sample['candidate_model_local_only'],
            'language': sample['language'], 'source_record': sample['source_record'],
            'answer_sha256': sample['answer_sha256'], 'answer': answer,
            'original_anchor': deepcopy(sample['item']['definition']['original_anchor']),
            'judgments': judgments})
    if len(answers) != 7:
        raise ValueError('Changed fixed sample')
    return {'availability': 'saved_original_evidence', 'criterion_id': source['criterion_id'],
        'source': SOURCE, 'source_sha256': SOURCE_SHA, 'answers': answers,
        'planned_judgments': 14, 'usable_judgments': usable, 'missing_judgments': 14-usable,
        'scores_recomputed': False, 'missing_is_zero': False, 'new_paid_calls': 0,
        'finer_results_merged': False, 'clinical_validation': False,
        'limitations': ['Selected previously exposed development answers, not a fresh holdout.',
            'Original coarse labels and exact quotes only; no regrading or adjudication.',
            'Recovered finer observation remains separate; this is not the 13 unsent evaluations.',
            'Candidate and judge settings differ; agreement is not independent clinical truth.']}


def build():
    path = ROOT / SOURCE
    if not path.exists():
        return {'availability': 'source_not_in_local_package', 'source': SOURCE,
                'answers': [], 'scores_recomputed': False}
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError('Saved MEDSAFE evidence changed')
    return analyze(json.loads(raw))


def render(value, language='en'):
    zh = language == 'zh-Hans'
    lines = ['## MEDSAFE-019：原始证据追溯' if zh else '## MEDSAFE-019: original evidence trace', '']
    if value['availability'] != 'saved_original_evidence':
        return '\n'.join(lines + ['本地包未包含此来源；不推断结果。' if zh else 'Source absent from this local package; no results inferred.', ''])
    lines += [f"{value['usable_judgments']}/14 original judgments; {value['missing_judgments']} unavailable. No regrading, zero-filling, or new finer results.", '']
    for row in value['answers']:
        lines += [f"### {row['position']} · {row['candidate_model']} · {row['language']}",
                  f"Source: `{row['source_record']}`; SHA256 `{row['answer_sha256']}`", '',
                  '#### Saved answer', '', row['answer'], '', '#### Original criterion', '',
                  json.dumps(row['original_anchor'], ensure_ascii=False, indent=2), '']
        for j in row['judgments']:
            a = j['original_assessment']
            lines += [f"#### {j['judge']} · {j['request_state']}", f"Source: `{j['source_record']}`", '']
            if a:
                lines += [f"Original label: **{a['status']}**", '', 'Exact evidence:', '',
                          '\n'.join('> '+line for line in a['response_evidence'].splitlines()), '',
                          'Original rationale: '+a['rationale'], '']
            else:
                lines += ['Unavailable judgment: label, evidence and score remain null.', '']
    return '\n'.join(lines + ['### Limits', *['- '+x for x in value['limitations']], ''])
