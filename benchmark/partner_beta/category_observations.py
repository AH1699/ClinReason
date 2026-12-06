"""Isolated observation-only draft adapter. No providers, grading or runtime imports."""
import hashlib

STATES = {'supported_text', 'opposing_text', 'conflicting_text', 'not_observed', 'unclear'}
UNAVAILABLE = {'missing_answer', 'incomplete_answer', 'missing_review', 'not_reviewed'}

def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

def require(value, message):
    if not value:
        raise ValueError(message)

def validate(template, answer, reviewer, review):
    """Validate binding and annotation coherence, not semantic truth."""
    require(isinstance(reviewer, str) and reviewer.strip(), 'Reviewer identity required')
    ids = [r['requirement_id'] for r in template['requirement_units']]
    require(len(ids) == len(set(ids)), 'Duplicate requirement definitions')
    state = None
    if answer is None:
        require(review is None, 'Missing answer cannot carry review')
        state = 'missing_answer'
    else:
        require(set(answer) == {'text', 'sha256', 'complete'}, 'Answer fields differ')
        require(type(answer['text']) is str and type(answer['complete']) is bool
                and answer['sha256'] == digest(answer['text']), 'Invalid answer capture')
        if not answer['complete']:
            require(review is None, 'Incomplete capture cannot carry review')
            state = 'incomplete_answer'
        elif review is None:
            state = 'missing_review'
    bank = {}
    if review is not None:
        require(set(review) == {'reviewer_id', 'family_id', 'language', 'answer_sha256',
                                'whole_answer_reviewed', 'annotations'}, 'Review fields differ')
        require(review['reviewer_id'] == reviewer and review['family_id'] == template['family_id']
                and review['language'] == template['language']
                and review['answer_sha256'] == answer['sha256'], 'Review binding differs')
        require(type(review['whole_answer_reviewed']) is bool and type(review['annotations']) is list,
                'Review scope invalid')
        for row in review['annotations']:
            require(set(row) == {'requirement_id', 'state', 'evidence', 'rationale'}, 'Annotation fields differ')
            rid = row['requirement_id']
            require(rid in ids and rid not in bank and row['state'] in STATES, 'Invalid annotation identity/state')
            require(type(row['rationale']) is str and row['rationale'].strip(), 'Rationale required')
            require(type(row['evidence']) is list, 'Evidence list required')
            stances, spans = set(), set()
            for span in row['evidence']:
                require(set(span) == {'quote', 'start', 'end', 'stance'}, 'Span fields differ')
                start, end = span['start'], span['end']
                require(type(start) is int and type(end) is int and 0 <= start < end <= len(answer['text'])
                        and answer['text'][start:end] == span['quote'], 'Quote mismatch')
                require((start, end) not in spans and span['stance'] in {'support', 'oppose', 'unclear'},
                        'Duplicate span or invalid stance')
                spans.add((start, end)); stances.add(span['stance'])
            expected = {'supported_text': {'support'}, 'opposing_text': {'oppose'},
                        'conflicting_text': {'support', 'oppose'}, 'not_observed': set()}
            if row['state'] in expected:
                require(review['whole_answer_reviewed'] and stances == expected[row['state']],
                        'State needs whole review and matching evidence')
            else:
                require(stances <= {'unclear'}, 'Unclear cannot discard support/opposition')
            bank[rid] = row
    rows = []
    for definition in template['requirement_units']:
        row = bank.get(definition['requirement_id'])
        rows.append({'requirement_id': definition['requirement_id'],
                     'requirement': definition['exact_requirement_text'],
                     'state': row['state'] if row else state or 'not_reviewed',
                     'evidence': row['evidence'] if row else [],
                     'rationale': row['rationale'] if row else 'Unavailable review is not an omission.'})
    return {'family_id': template['family_id'], 'language': template['language'],
            'reviewer_id': reviewer, 'answer_sha256': answer['sha256'] if answer else None,
            'observations': rows, 'quality_score': None, 'category_score': None,
            'semantic_validation': False, 'clinical_validation': False}

def compare(template, answer, planned_reviewers, reviews):
    require(type(planned_reviewers) is list and len(planned_reviewers) == len(set(planned_reviewers))
            and len(planned_reviewers) > 0, 'Distinct planned reviewers required')
    require(set(reviews) <= set(planned_reviewers), 'Unexpected reviewer')
    return [validate(template, answer, who, reviews.get(who)) for who in planned_reviewers]

def render(results):
    """Plain text avoids interpreting adversarial source text as report markup."""
    lines = ['UNVALIDATED DEVELOPMENT OBSERVATIONS',
             'No numeric scores, model ranking, clinical validity or consensus inferred.',
             'Counts are observations, not independent cases or quality measures.', '']
    for result in results:
        lines.append(f"Family: {result['family_id']} | language: {result['language']} | reviewer: {result['reviewer_id']}")
        for row in result['observations']:
            lines += [f"  {row['requirement_id']}: {row['state']}",
                      '  Requirement: ' + row['requirement'], '  Rationale: ' + row['rationale']]
            for span in row['evidence']:
                lines.append(f"  Quote [{span['start']}:{span['end']}] {span['stance']}: {span['quote']!r}")
        lines.append('')
    return '\n'.join(lines)
