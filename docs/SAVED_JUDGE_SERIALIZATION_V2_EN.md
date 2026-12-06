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
temporary files, then reads them through the actual public production entry:
`run_authorized` → `ProductionResolver` → `load_registration` → `Runtime`.
There is no separate fixture resolver or in-memory registration callback. The
positive 12-request test uses the production-shaped `test_only=False` field, but
all file bindings and storage are fictional and private. That field or a simulated
dispatch marker is not evidence of a real provider call.

The real source-authenticated constructor and credential-route code execute. The
test replaces only trusted file metadata, the lower history/clock fixtures, the
lowest credential-file reader and HTTPS connection. The credential code verifies
the pinned file identity and fixed Google account before reading the fixed key
name with environment fallback disabled. No real credential file is read. Judge
responses are mechanical fixtures, not Gemini or MiniMax performance observations.

Ready, plan, storage, lock and credential paths must be canonical and absolute,
with the existing no-symlink and inode checks. Alternate `..` spellings are rejected
before storage creation. After registration and credential metadata reads, the
existing time guard runs again immediately before the lowest credential reader;
a delayed read cannot carry an expired request window into key access.

The focused checks cover all 12 original payloads, unchanged decoding and billing,
tampered input/packet/source/settings/order, persisted-file changes, consumed and
uncertain identities, and retained unknown-charge allocations. The final test
record is [saved_judge_v2_tests.json](../data/audit/saved_judge_v2_tests.json).
Preservation and wire hashes are in the
[readout](../data/audit/saved_judge_v2_readout.json) and
[verification receipt](../data/audit/saved_judge_v2_verified.json). All 869 protected
paths and the exact inventory of 20 historical ledgers were verified unchanged.
The production-path suite passed 12 methods in 295.762 seconds. After the final
path/time safeguards, five affected methods—including the full 12-payload route—
passed again on final source in 191.910 seconds. This covers 14 distinct methods;
repeated methods are not counted twice. These are test-suite timings, not a new
runtime-performance benchmark.

## Live execution remains disabled

The production loader, runtime and credential route are implemented together.
The single trusted binding is deliberately `None`, so the default public entry
denies before file, storage or credential I/O. No real enrollment has been added.
The code accepts only the fixed provider/model, original 12 payloads, $2 unit
envelope and $50 project cap. All source, price, time, budget and no-replay checks
still apply to any separately admitted unit. The old failed attempt cannot be
reused, and this offline work does not start a paid successor.

An earlier eight-test fixture-route result passed in 228.995 seconds but did not
meet the clarified production-path acceptance condition. Its nine exact artifacts
are retained in the [intermediate archive](../data/audit/saved_judge_v2_intermediate/index.json).
It is intermediate evidence, not the final result. The failed v1 ready file,
binding, unit and audit history are untouched.

No second long history-timing exercise was run. The previous 256.885-second
measurement remains a historical, overlapping rehearsal—not a timing claim for
this correction or a provider-latency guarantee.

## Budget and beta status

This increment makes **zero paid calls and zero real reservations**. Estimated
and reserved exposure remains **$35.923258**, leaving **$14.076742** of the same
additional $50. All $23 historical holds, including the original $5, and the
previous full $7.10 envelope remain counted. The proposed $2 saved-judge envelope
was never claimed. Estimates are not invoices; no billing export is required.

The useful next execution step is an independently admitted, bounded saved-answer
judge unit after current budget/evidence checks, not another scoring adjustment
or a restart of the failed unit. This offline increment does not enroll or run it.
Overall/category reporting and matched-comparison mechanics already exist, but
this correction supplies no new paired measurements. Missing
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
