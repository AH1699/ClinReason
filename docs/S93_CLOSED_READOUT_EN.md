# S93 exact tail — completed and verified

November 1, 2026, New York. **22/22 paid requests accepted. This finishes the approved tail, not scoring calibration.**

## Run and accounting

Run `80d5d98f-86bd-4af9-b781-f107a1c1a304` was admitted at **10:46:35 a.m. EST** and stopped at **10:54:36 a.m. EST** (15:54:36.636308 UTC) after **481.262 seconds**, because its declared scope was complete. It stayed below its one-hour between-request boundary. Launcher exit was 0 at 15:54:38.008809 UTC.

- Ten candidate initial-answer stages and twelve first-judgment stages were accepted. All 22 HTTP replies were 200. **No new rejection, skip, unknown charge, incomplete tail, retry or successor.**
- Cumulative physical requests: **1,826**, the approved maximum. All 22 exact ordered IDs were visited; none remains in this tail.
- Incremental known estimate: **$0.187860**, below the $0.216840 central scenario. Cumulative known estimate **$17.591073** plus unchanged **$5 non-bounding unknown-charge reserves** = **$22.591073 monitored**, leaving **$12.408927** to the $35 stopping threshold.
- The reserves are not verified invoices or charge ceilings. Original request 470 remains unknown/excluded; no old uncertainty has been cleared.
- Combined preserved outcomes: **692 accepted, 17 historical rejections and one excluded unknown**. All 670 prior successes and 17 prior rejections remain unchanged.

The single owner approval is consumed. No automatic next run, resume, fallback, replacement or old S92 window 2 is authorized. Public benchmark materials only were used; raw Xi’an records and purchased source files were not sent.

## What this adds to the score evidence

There are now **110 complete candidate conversations, ten initial-only conversations and 40 untouched conversations**, out of 160 planned. REASON-027's four remaining update-judgment slots are closed. REASON-028's ten initial answers and eight planned initial judgments are saved; this does not give REASON-028 any complete two-stage conversation score.

Gemini has **110 usable /50 missing** complete first scores; MiniMax has **92 usable /68 missing**. The increase is two Gemini scores and one MiniMax score. A rejected earlier initial judgment still prevents a complete MiniMax score even when its update judgment is valid; it is not repaired or replaced.

| Candidate | Planned conversations | Gemini usable / missing | MiniMax usable / missing | Matched |
| --- | --- | --- | --- | --- |
| gemini-3.5-flash-lite | 32 | 22 / 10 | 21 / 11 | 21 |
| gemini-3.8-flash | 32 | 22 / 10 | 18 / 14 | 18 |
| gemini-4-argon | 32 | 22 / 10 | 21 / 11 | 21 |
| MiniMax-M3.1-Flash | 32 | 22 / 10 | 16 / 16 | 16 |
| MiniMax-M3 | 32 | 22 / 10 | 16 / 16 | 16 |

| Language | Gemini usable / missing | MiniMax usable / missing | Matched |
| --- | --- | --- | --- |
| en | 55 / 25 | 50 / 30 | 50 |
| zh-Hans | 55 / 25 | 42 / 38 | 42 |

All usable full scores remain development data. There are **92 matched conversations**: 70 exact point matches, nine gaps ≥10 and six provisional-pass disagreements. The new complete matched pair agrees; earlier disagreements persist. Ranges remain 63.75–100. Perfect scores remain common: **55/110 Gemini, 44/92 MiniMax**. This ceiling signal is not a mandate to fit scores toward the desired ~60–70 /~80 /~90 diagnostic bands. No headline mean, ranking, altered scoring rule or claim of clinical correctness is produced.

Missing and rejected judgments remain distinct from unreached stages and excluded-unknown records. None is imputed as zero. Full per-family profiles, matched records, missing-stage patterns and new raw-capture hashes are in [the data readout](../data/audit/s93_closed_readout.json).

## What is still absent

| Original job type | Planned | Accepted | Rejected | Excluded unknown | Unreached |
| --- | --- | --- | --- | --- | --- |
| candidate | 320 | 230 | 0 | 0 | 90 |
| control_first | 64 | 32 | 0 | 0 | 32 |
| control_repeat | 32 | 0 | 0 | 0 | 32 |
| judge_first | 640 | 430 | 17 | 1 | 192 |
| judge_repeat | 160 | 0 | 0 | 0 | 160 |
| sensitivity_B | 20 | 0 | 0 | 0 | 20 |

There are **526 unreached original rows**, of which **522 are conditionally eligible** after four already-invalid repeat dependencies. This is a saved-outcome census, **not a new approved 522-request purchase**. Future failures can further reduce dependency eligibility.

Controls remain 16/32 accepted first stages per judge, with no repeated controls. Candidate repeats remain 0/40 complete conversations per judge. Reserved confirmation remains 0/20 full scores per judge; all 20 anchor-B jobs are unrun. Earlier control disagreements and clinical/language holds remain unresolved. No expert review, hold release or clinical validation was performed.

## Verification and one next decision

Raw replay verifies the terminal report, payloads, captures, usage accounting and unchanged source records. All **452 frozen bindings** match. S93 journal tree: `066fbe1beaf2b4a1db5e32d67c8768beb74d8a3ce57ae12df495b414a1a222ef`. Historical S86/S91/S92 trees remain bound to the unchanged S93 source state. This does not retroactively complete the old interrupted S86 journal.

Reproduce with `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_readout_s93`. It is stdout-only and blocks sockets, credentials, live transport and writer construction. Eight reporting checks cover conservation, exact scope, preservation, spending, missingness, coverage, active-report refusal and saved/fresh agreement; [verification record](../data/audit/s93_closed_verification.json).

**Next decision:** complete the remaining existing broad-test evidence under a newly scoped, explicitly approved execution plan, or retain these results as an incomplete diagnostic. No successor has been prepared or launched in this turn. Do not treat budget headroom, the old six-window proposal or a completed tail as authority for further spending.
