"""Additive read-only history inspection, including original chunked transcripts.

Never edits a sealed scanner/result. Reassembles only an explicitly identified
assistant message's ordered (id,text) chunks, not unrelated evidence quotations.
"""
import json
from .unified_scoring_design_v1 import require
from .unified_target_screen_v1 import normalized


def passages(value, pointer='', depth=0):
    require(depth <= 24, 'Historical payload nesting exceeds reviewed limit')
    if isinstance(value, dict):
        if value.get('role') == 'assistant' and 'chunks' in value:
            chunks = value['chunks']
            require(type(chunks) is list and chunks and all(type(c) is list and len(c) == 2
                    and all(type(t) is str for t in c) and c[0] for c in chunks),
                    'Unrecognized assistant chunk representation; cannot clear targets')
            require(len({c[0] for c in chunks}) == len(chunks), 'Ambiguous duplicate chunk identity')
            yield ''.join(c[1] for c in chunks), pointer + '/chunks', 'ordered_assistant_chunks'
        for k, child in value.items():
            yield from passages(child, pointer + '/' + str(k).replace('~','~0').replace('/','~1'), depth+1)
    elif isinstance(value, list):
        for i, child in enumerate(value): yield from passages(child, pointer + '/' + str(i), depth+1)
    elif isinstance(value, str):
        yield value, pointer, 'literal_string'
        raw = value.strip()
        if raw.startswith(('{','[')):
            try: decoded = json.loads(raw)
            except (ValueError, RecursionError): return
            yield from passages(decoded, pointer + '/$decoded_json', depth+1)


def matches(value, targets):
    result = {}
    needles = {t['answer_sha256']: normalized(t['text']) for t in targets}
    require(all(len(t) >= 40 for t in needles.values()), 'Whole-answer target too short')
    for text, pointer, representation in passages(value):
        haystack = normalized(text)
        for digest, needle in needles.items():
            if digest not in result and needle in haystack:
                result[digest] = {'pointer':pointer, 'representation':representation}
    return result
