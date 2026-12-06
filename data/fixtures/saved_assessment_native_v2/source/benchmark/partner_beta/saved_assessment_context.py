"""Restore only source insertion order after native JSON storage.

JSON object order is not identity. The frozen decoder nevertheless derives
ordered schema arrays from the source definition. The caller authenticates the
expected context against the frozen proposal, then this helper checks exact
canonical JSON equality and returns its original ordering. Neither persisted
contexts nor request bytes nor the strict decoder are changed.
"""
from copy import deepcopy
import json

VERSION = 'saved-assessment-context-binding-1'
SELF = 'benchmark/partner_beta/saved_assessment_context.py'


def restore(saved, expected):
    def encoded(value):
        return json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(',', ':'), allow_nan=False)
    if type(saved) is not dict or type(expected) is not dict or encoded(saved) != encoded(expected):
        raise ValueError('Saved context differs from the exact authenticated source')
    return deepcopy(expected)
