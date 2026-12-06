# Approved broad continuation — fresh pricing, unchanged scope

**Closed October 30, 2026 at 12:52:54 a.m. New York time:** Google reported depleted prepaid credits. The [S75 verified partial readout](S75_BROAD_PARTIAL_READOUT_EN.md) preserves 715 accepted records, 163/216 complete conversation scores and all 156 earlier successes. No restart; the requested stop reminder was delivered and deleted. The launch and approval record below is historical, not an active-run status.

The owner replied **“Approve”** to the [S73 continuation terms](S73_BROAD_CONTINUATION_READINESS_EN.md). This authorizes one continuation of the broad Google/MiniMax test, not an independent diagnostic or another budget. S74 binds that approval to fresh, unchanged pricing; S69/S71/S73 freezes and earlier results remain intact.

## Historical launch status

The live continuation started **October 29, 2026 at 9:45:44 p.m. New York time** (October 30, 01:45:44 UTC). Run ID: `afd4c033-2f58-4a2e-a7ce-5bf3b33899c8`. Its first two new judgments were accepted; the old failed judgment was not retried. The run is active at this launch checkpoint, not a completed broad-test result. The single-use authorization was consumed before credential access. The S73/S74 launch paths share the same source claim so they cannot independently launch two continuations against the same balance.

At the second settlement, cumulative monitoring was **$3.311351**, including the unchanged $2 unknown-charge reserve. This is a launch snapshot, not the final cost or an invoice. New raw results are saved incrementally under `work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/`.

## What was rechecked

The old pricing check expired before approval arrived. The official [Google pricing](https://ai.google.dev/gemini-api/docs/pricing) and [MiniMax pricing](https://platform.minimax.io/docs/pricing/overview) were checked again at **2026-10-30 01:38:56 UTC**. All rates used by the existing accounting are unchanged, including MiniMax M3's conservative default-response monitoring rate. The [separate price record](../config/broad_pricing_s74_2026-10-30.json) preserves the evidence without rewriting old timestamps.

The continuation state machine, candidate/judge requests, labels, score calculations and error policy are unchanged. A test verifies that the new runner differs only in version/run paths and retains the shared source claim. All **61 scoped regression tests passed**, including 13 new price-refresh/admission/durable tests. The prior full suite passed 1,365 tests; that is the prior checkpoint's full-suite result, not a newly run full-suite claim.

The new protocol is `874ead0f3b20ef119d3c1ebc36ea198a4eca9e609d6ff657d8e06455c1d82216`, binding 366 files. Its complete **958-request offline rehearsal and independent raw replay passed** with credentials/API connections blocked; see [the verification record](../data/audit/s74_price_refresh_rehearsal.json). Pricing must remain fresh at each dispatch; the current pricing window ends **2026-10-31 01:38:56 UTC**. The approval expires at that same time and does not allow an interrupted writer to restart.

## Approved limits

- Preserve **156 accepted records**, comprising 80 candidate answers and 76 judgments, including 36 complete first-pass conversations. The old 400 judgment remains missing and is not retried.
- At most **958 new paid requests**, including eligible retries; **1,116 cumulative** physical attempts remains the ceiling.
- Keep the **$35 cumulative stopping threshold**. Initial monitoring is **$3.288808**: $1.288808 known usage estimate plus $2 in unknown-charge reserves. This is not $3.288808 verified spending or a fresh $35 allowance.
- Completely received 400s remain missing without retry. Complete 503s retain three attempts per job and 15/45-second retry waits. Every qualifying unknown-charge error adds a $1 reserve that is not erased by later success.
- Stop at **five cumulative qualifying unknown-charge 400/503 errors**, including the two already recorded. Other unknown cost/delivery, incomplete responses, access/rate errors and interruptions still stop execution. One request at a time.

The owner accepts possible final-request and unknown-charge overrun. Reserves are neither verified charges nor guaranteed upper bounds. No provider account limit was changed.

## Saved results and next work

Raw requests/replies, usage and authorization stay under the ignored local `work/` tree; API keys remain in the ignored local environment file. Only the approved public synthetic material is sent. Xi'an records and purchased originals stay local. The owner subsequently requested a reminder here when done, superseding the earlier check-back preference. The read-only follow-up `clinreason-broad-test-completion` delivered the stop notification and was deleted. It did not restart the writer, make new paid calls or change the budget.

The closed journal has now been independently reconstructed and analyzed in S75. The broad test remains incomplete: review the saved evidence offline and require a new approval before any paid continuation. Missing scores remain missing, not zero. The original allowance was a maximum, not a completion guarantee or permission to restart a closed writer.

Case inventory stays at 135 draft families / 270 variants toward at least 500 families. All 348 review positions remain. Clinical/bilingual review and hidden Gold are later required gates; calibration is incomplete, no ranking is released, and the 60–70 / around 80 / around 90 aspirations do not justify fitting scores.
