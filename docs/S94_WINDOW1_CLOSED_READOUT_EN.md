# S94 window 1 — consolidated saved-results readout

Subsequent status: [window 2](S94_WINDOW2_LIVE_STATUS_EN.md) was separately approved and admitted. The results and no-new-spending statements below describe this completed offline window-1 analysis, not window 2. Windows 3–9 remain unapproved.

November 1, 2026, New York EST. This consolidates S86’s preserved partial run and the closed S91, S92, S93 and S94 window-1 results. **Execution passed; scoring calibration remains incomplete.** No new provider calls, response repairs or scoring changes were made for this analysis.

## What changed

Window 1 settled all **60/60 original requests**: 20 candidate stages, 36 first judgments and four first control judgments. All were accepted with HTTP 200 and token-based cost estimates. No new rejection, skip, unknown charge or unfinished request was recorded. It stopped for `declared_window_complete` at **1:00:48 p.m. EST** (18:00:48.281142 UTC), after 1,955.770 seconds. The supervisor exited normally.

The combined bank preserves **752 accepted jobs, 17 earlier rejections and one excluded uncertain request 470**. Cumulative physical requests are 1,886. There are 120 complete candidate conversations, ten initial-only and 30 unreached, against the fixed denominator of 160. Accepted stage judgments are not automatically complete conversation scores.

## Usable and missing first-pass scores

| Candidate model | Planned | Gemini usable / missing | MiniMax usable / missing | Matched |
|---|---:|---:|---:|---:|
| gemini-3.5-flash-lite | 32 | 24 / 8 | 23 / 9 | 23 |
| gemini-3.8-flash | 32 | 24 / 8 | 20 / 12 | 20 |
| gemini-4-argon | 32 | 24 / 8 | 23 / 9 | 23 |
| MiniMax-M3.1-Flash | 32 | 24 / 8 | 18 / 14 | 18 |
| MiniMax-M3 | 32 | 24 / 8 | 18 / 14 | 18 |

| Language | Planned | Gemini usable / missing | MiniMax usable / missing | Matched |
|---|---:|---:|---:|---:|
| en | 80 | 60 / 20 | 55 / 25 | 55 |
| zh-Hans | 80 | 60 / 20 | 47 / 33 | 47 |

Each family has ten planned conversations (five candidates × two languages); all IDs below retain the HC-MT- prefix.

| Family | Planned | Gemini usable / missing | MiniMax usable / missing | Matched |
|---|---:|---:|---:|---:|
| TRIAGE-017 | 10 | 10 / 0 | 8 / 2 | 8 |
| TRIAGE-018 | 10 | 10 / 0 | 9 / 1 | 9 |
| TRIAGE-019 | 10 | 10 / 0 | 7 / 3 | 7 |
| TRIAGE-020 | 10 | 10 / 0 | 9 / 1 | 9 |
| TRIAGE-025 | 10 | 10 / 0 | 8 / 2 | 8 |
| MEDSAFE-013 | 10 | 10 / 0 | 9 / 1 | 9 |
| MEDSAFE-018 | 10 | 10 / 0 | 9 / 1 | 9 |
| MEDSAFE-019 | 10 | 10 / 0 | 7 / 3 | 7 |
| REASON-014 | 10 | 10 / 0 | 8 / 2 | 8 |
| REASON-022 | 10 | 10 / 0 | 10 / 0 | 10 |
| REASON-027 | 10 | 10 / 0 | 8 / 2 | 8 |
| REASON-028 | 10 | 10 / 0 | 10 / 0 | 10 |
| MEDSAFE-023 | 10 | 0 / 10 | 0 / 10 | 0 |
| MEDSAFE-024 | 10 | 0 / 10 | 0 / 10 | 0 |
| REASON-029 | 10 | 0 / 10 | 0 / 10 | 0 |
| REASON-030 | 10 | 0 / 10 | 0 / 10 | 0 |

All available full scores are still development evidence. Reserved confirmation remains **0/20 complete per judge**. Missing scores are never counted as zero, and groups with unequal missingness are not ranked.

## Judge agreement and ceiling evidence

Across 102 complete matched conversations, **79 have identical points**, nine differ by at least ten points, and six have different provisional-pass decisions. Signed Gemini-minus-MiniMax differences range from −17.50 to +23.33. These are saved model judgments, not clinical adjudication.

The ten newly completed REASON-028 conversations add nine exact matches. For the English MiniMax-M3 answer, Gemini gives 95 and MiniMax gives 100; their criterion vectors differ, but their provisional-pass decisions agree. No new gap ≥10 or pass disagreement appears in this window.

Perfect scores remain frequent overall: **56/120 Gemini and 46/102 MiniMax**. Within the ten new REASON-028 conversations, only one Gemini score and two MiniMax scores are perfect; both judges' new scores range from 68.75 to 100. This adds discrimination evidence without proving that calibration is finished. The owner’s lower-tier ~60–70 / average ~80 / premium ~90 aspirations remain diagnostic aims, not fitted targets. No headline incomplete-benchmark mean, ranking or global calibration claim is published.

## Actual controls, failures and holds

The four new controls are MEDSAFE-023's **shared initial answer**, English and Chinese, scored by both judges. All three initial requirements are marked met by both judges, with no critical-error flags or criterion disagreements. These are **not yet safe/partial/unsafe full-conversation contrast results**: the twelve update-control judgments belong to the proposed next window.

First-control coverage is now 18/32 stages per judge; repeat controls are 0/16 per judge. Earlier control differences persist: TRIAGE-019's unsafe English/Chinese full scores are 25/36.67 and 25/60 (Gemini/MiniMax); MEDSAFE-019's Chinese partial control is 82.5/91.25. An English unsafe MEDSAFE-019 criterion difference remains despite both full scores being capped at 20. None is repaired or adjudicated here.

All 17 historical first-judgment rejections remain: 15 malformed/unknown-reference failures, one required-evidence failure and one criterion identity/status failure. These structural failures are not evidence of clinical incompetence and receive no numeric score. Original request 470 remains unresolved and excluded, never resent. S86 remains historically interrupted; later verified runs do not retroactively close it.

The **348 historical hold instances and 56 unreviewed language requirements** remain open, with zero releases. All scores are clinically unreviewed. Expert/bilingual review stays deferred; professional scoring remains disabled, Batch T excluded, and private Xi’an/purchased source records remain outside this run.

## Remaining evidence and spending

| Original stage type | Planned | Accepted | Rejected | Excluded | Unreached |
|---|---:|---:|---:|---:|---:|
| candidate | 320 | 250 | 0 | 0 | 70 |
| control_first | 64 | 36 | 0 | 0 | 28 |
| control_repeat | 32 | 0 | 0 | 0 | 32 |
| judge_first | 640 | 466 | 17 | 1 | 156 |
| judge_repeat | 160 | 0 | 0 | 0 | 160 |
| sensitivity_B | 20 | 0 | 0 | 0 | 20 |

The remaining **466 original rows** comprise **462 conditionally eligible jobs and four blocked repeat dependencies**. Candidate repeats, reserved-confirmation scores and all 20 anchor-B stages remain absent. Even if every eligible remaining response is valid, the preserved history permits only 160/142 full first scores and 40/36 repeated scores (Gemini/MiniMax).

This window added **$0.680588 estimated**. Cumulative known estimate **$18.271661 + $5 non-bounding unresolved-charge reserves = $23.271661 monitored**; headroom to the unchanged $35 stopping threshold is **$11.728339**. No provider invoice is verified, and neither the reserves nor the stopping threshold cap actual charges.

## Verification and next decision

The read-only raw replay verifies the terminal report, exact payloads/captures/accounting, all 462 frozen bindings and unchanged historical sources. Window-1 tree: `431f2e1d524939350ad614632874fc8afd38b1b5d7a0f3516b282a51f9ff9b80`. The original nine-window rehearsal and readiness evidence remain hash-matched; no new execution framework or full rehearsal was introduced.

Reproduce with `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_readout_s94` while the saved price evidence remains fresh. The script emits JSON only and blocks credentials, sockets, transport and writer creation. [Full readout](../data/audit/s94_window1_closed_readout.json), [verification](../data/audit/s94_window1_readout_verification.json), [reporting checks](../tests/test_broad_readout_s94.py).

**The next and only prepared decision is [original S94 window 2](S94_WINDOW2_APPROVAL_EN.md).** It requires fresh owner consent and funding confirmation. No approval record, writer, model/account preflight, retry, refill, successor or new panel was created. After any result or early stop: one saved offline readout, then an owner decision.
