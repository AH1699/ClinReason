# Comparison unit stopped before enrollment

The new saved-answer comparison unit did not reach paid admission. Its single
seal attempt stopped at the exact credential-file metadata check. No ready file,
claim, request journal or terminal was created; no credential value was read and
no provider request was sent. All 12 planned judgments remain undispatched and
unconsumed. This is a preparation closeout, not an executed benchmark result.

## Cause

The credential file did not change between the original preparation check and
the later read-only check. Both native outputs contain the exact modification
timestamp `1792205069195102812` ns. The new leaf instead records
`1792205069195102700` ns, a difference of 112 ns. Converting the original integer
through JavaScript Number reproduces that incorrect recorded value.

The equality guard correctly rejected the mismatch. The error is in recording
large integer metadata, not in the provider, account balance or scoring rubric.
The old v1 ready record also contains the rounded value; it remains untouched.
Neither its preservation nor this diagnosis authorizes a retry or a weaker check.

## What remains preserved

The unit identifier is `dfabae86-5b76-4bd6-bc41-98386a36d3dc`. The new private plan
copy is byte-identical to the sealed original, whose content and permissions were
not changed. The new leaf, price record and bootstrap remain exactly as they were
at the failed seal. Both the new own directory and the earlier failed v1 directory
remain empty. Historical results, all 20 historical ledgers and the corrected
offline runtime/tests/receipts are preserved.

The actual new persisted-registration initialization was not reached. Earlier
history reconciliation was a preparation check, not readiness of this new unit.
The fixed deadline remains November 7, 2026, **6:46:46 p.m. New York EST**
(`2026-11-07T23:46:46.596217Z`); it has not been reset or extended.

Public documentation was refreshed before sealing. The frozen Standard rates
still match: $0.75 per million input tokens and $3.75 per million output tokens,
including thinking, through December 31, 2026.
[Google pricing](https://aistudio.google.com/docs/pricing#gemini-3.8-flash)
and the [Interactions reference](https://aistudio.google.com/api-reference/interactions-api)
were fetched without credentials or account/model preflight requests.

## Results and budget

There are zero accepted, rejected or unknown new model requests and 12
undispatched planned judgments. One local seal attempt was rejected. No new
overall score, category score or paired comparison is available; missing scores
are not zero and old S99 grades are not substituted.

New API cost and real reservations are **$0**. The proposed $2 envelope was never
claimed. Estimated/reserved project exposure remains **$35.923258**, leaving
**$14.076742** in the same additional $50 budget. All $23 historical holds,
including the original $5, and the previous full $7.10 envelope remain counted
once. These are estimates and retained reservations, not invoices.

## Next decision

CC and the parent are reviewing the integer-preserving metadata recording fix.
This closeout does not change the leaf or bootstrap, retry sealing, launch an
executor, replace the unit or extend its deadline. Any follow-up must preserve
the failed preparation and use exact integer serialization; the equality guard
must remain in place. No billing export or new credential is needed to diagnose
this issue.

See the [failure record](../data/audit/saved_judge_live_v2_seal_failure.json) and
[verification receipt](../data/audit/saved_judge_live_v2_preparation_verified.json).
