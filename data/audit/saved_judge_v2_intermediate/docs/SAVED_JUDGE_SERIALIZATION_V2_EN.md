# Saved answer judge serialization correction

The local admission failure has been isolated to JSON object ordering. This
offline correction restores the original packet representation without changing
the request sent to a model. It does not produce new model scores or launch a
replacement for the failed attempt.

## What failed

The earlier executor stopped in local admission after 0.384 seconds, before a
claim, credential lookup or network request. Its own store remains empty and no
terminal report exists. The recorded execution path, unchanged sources and
historical ledgers establish that no request was dispatched; missing files alone
would not establish that conclusion.

The saved plan sorts JSON object keys. Reading it back preserves the packet's
data, but rebuilding the embedded prompt from that sorted representation changes
the prompt's exact bytes. The original constructor and the sealed outgoing prompt
agree. The persisted reconstruction does not. Rejecting that difference was
correct; treating the earlier in-memory test as proof of persisted execution was
not sufficient.

## What the correction preserves

The new initializer authenticates the original saved-answer source and reconstructs
its original packet mapping order once. It then keeps the existing exact payload
comparison. Every original outgoing prompt string, serialized payload, payload
hash, candidate initial/update identity, model setting and reference label stays
unchanged. Lists and rubric order are never reordered. There is no normalization
of the outgoing prompt and no replacement of byte equality with semantic equality.

The existing decoder, scorer, journal, budget accounting and fresh boundary
checks are reused unchanged. Restoring representation does not repeat the full
source derivation inside every nested guard. It also does not relax current
history, consumed-identity, unknown-charge, deadline or own-ledger checks.

## What the offline test can establish

The regression writes both a plan and a ready registration as actual private
temporary files, then reads them through the new public entry. It uses the real
authenticated source constructor, temporary fictional storage and inert
credential/HTTP substitutes. Generated judge responses are mechanical fixtures,
not observations of Gemini or MiniMax performance.

All eight focused tests passed in 228.995 seconds. They cover all 12 original payloads, unchanged decoding and billing,
tampered input/packet/source/settings/order, persisted-file changes, consumed and
uncertain identities, and retained unknown-charge allocations. The final test
record is [saved_judge_v2_tests.json](../data/audit/saved_judge_v2_tests.json).
Preservation and wire hashes are in the
[readout](../data/audit/saved_judge_v2_readout.json) and
[verification receipt](../data/audit/saved_judge_v2_verified.json). All 869 protected
paths and the exact inventory of 20 historical ledgers were verified unchanged.

## Remaining integration boundary

This is not yet a runnable production registration. `FixtureResolver` requires a
private temporary directory and `test_only=True`; `ProductionResolver` always
denies before I/O, and the new credential provider is deliberately absent.
Production resolver/credential integration and a regression for that persisted
registration path are still needed. Enrollment alone cannot enable this code.
The old ready file, binding, failed unit and all audit receipts remain untouched.

No second long history-timing exercise was run. The previous 256.885-second
measurement remains a historical, overlapping rehearsal—not a timing claim for
this correction or a provider-latency guarantee.

## Budget and beta status

This increment makes **zero paid calls and zero real reservations**. Estimated
and reserved exposure remains **$35.923258**, leaving **$14.076742** of the same
additional $50. All $23 historical holds, including the original $5, and the
previous full $7.10 envelope remain counted. The proposed $2 saved-judge envelope
was never claimed. Estimates are not invoices; no billing export is required.

The useful next step is the small production-path integration above, not another
scoring adjustment. Overall/category reporting and matched-comparison mechanics
already exist, but this correction supplies no new paired measurements. Missing
scores remain missing; it changes no category, cutoff, ranking or clinical-review
status. The full denominator remains 34 families, 68 conversations and 446
criterion-language units; the planned descriptive comparison is only six
conversations across three families.

Read-only inspection from the project directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.saved_judge_v2 inspect
```

The `run` command is disabled. This increment ends at offline evaluation, without
a retry, resume, paid successor or release of any historical hold.
