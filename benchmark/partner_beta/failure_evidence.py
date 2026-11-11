"""Pure, future-only exception metadata; no sender, persistence or authority.

The consumed exposure review lost its original exception. This helper cannot
reconstruct it, change its unknown state or release a hold. A future handler
would mark the boundary before an operation and call this in its existing
exception branch, BEFORE the single existing failure write. It is not installed
in any runtime. Do not log the exception itself, its attributes or traceback.
"""

PHASES = frozenset((
    'send_consumption', 'connection_constructor', 'observation_attachment',
    'payload_serialization', 'request_capture', 'wire_event_record',
    'https_request', 'response_headers', 'response_body',
    'capture_validation', 'outcome_record',
))

# Exact built-in types only. Custom class names can themselves contain secrets.
_KINDS = (
    (ValueError, 'value_error'), (TypeError, 'type_error'),
    (KeyError, 'key_error'), (AttributeError, 'attribute_error'),
    (TimeoutError, 'timeout'), (ConnectionError, 'connection_error'),
    (ConnectionResetError, 'connection_reset'),
    (ConnectionRefusedError, 'connection_refused'),
    (BrokenPipeError, 'broken_pipe'), (OSError, 'os_error'),
    (KeyboardInterrupt, 'interrupt'), (SystemExit, 'system_exit'),
    (MemoryError, 'memory_error'), (RecursionError, 'recursion_error'),
)


def describe_exception(phase, exception):
    """Return fixed labels only, without formatting/retaining exception data.

Even a precise phase/type does not prove delivery, charge or the root cause.
Unknown inputs degrade to fixed unknown labels; there is no repair or retry.
The caller owns any future source-bound persistence, not this pure formatter.
"""
    kind = 'unavailable'
    if issubclass(type(exception), BaseException):
        kind = next((label for cls, label in _KINDS if type(exception) is cls),
                    'other_exception')
    return {
        'version': 'fixed-exception-evidence-1',
        'phase': phase if type(phase) is str and phase in PHASES else 'unknown',
        'phase_basis': 'caller_marker_not_retrospective_inference',
        'exception_kind': kind,
        'delivery': 'not_determined',
        'retry_permitted': False,
        'release_permitted': False,
    }
