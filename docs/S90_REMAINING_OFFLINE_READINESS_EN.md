# S90 — remaining broad-test recovery: offline preparation

October 31, 2026. **No new model requests, credentials read or spending authority.** This is the next bounded milestone after [S89](S89_INTERRUPTED_BROAD_READOUT_EN.md), not a new panel or another diagnostic experiment.

## The decision in plain language

We can reuse the good results and continue the same frozen broad test. We cannot promise that one multi-hour command will survive the desktop executor ending. The previous exit 137 remains unexplained.

**Recommendation: choose a first window of at most 120 of the 762 remaining jobs, with a one-hour between-request stopping boundary.** It is the next exact prefix of the broad test, not a newly selected sample. It may finish fewer than 120 jobs. There is no automatic next window. Alternatively, choose the full 762-job scope with an eight-hour between-request boundary and accept the greater interruption exposure, or close this batch as inconclusive.

This checkpoint is **offline/design readiness only, not live-launch readiness**. The new runner intentionally supports only synthetic rehearsals and read-only replay. After the owner chooses the execution window, a separate live admission/consent adapter, launch envelope and exact expiry must be implemented and frozen offline before paid approval is requested. Merely choosing an option here does not authorize a charge. No consumed S86 approval will be reopened.

## What remains fixed

| Item | Fixed treatment |
|---|---|
| Original result bank | Reuse 457 accepted jobs; preserve all 12 validation rejections without repair or rejudge |
| Uncertain request 470 | Quarantined and excluded; never inferred free or safe to resend |
| Four dependent repeats | Skipped because their first judgments were rejected; exact IDs in the frozen plan |
| Original evidence | Interrupted 4,696-file journal, approval/claim records and all 421 S86-frozen files unchanged |
| Cases and scores | Same 16 bilingual families, five candidates, two judges, development/confirmation split, exact prompts, anchors and S36 arithmetic; no retrospective scoring or 80-point fitting |
| Holds | 348 historical hold instances and 56 new unreviewed language requirements remain; clinical review deferred, not waived |
| Excluded work | No new cases, Batch T, private Xi’an/purchased records, Grok recovery, new models, provider preflight or follow-on panel |

The [430-file offline freeze](../config/broad_recovery_s90_frozen_v1.json) binds the source bank, exact remaining IDs/order, public evidence and implementation. Protocol fingerprint: `547a89e6c188d2e816e7e1a1f082548b673a674b4e52d6f2488cdc83df075ef0`. Original journal tree: `58a2d8d8535a55f0068449678816170123f57eb42270c9ba713514a24fdf02a2`.

## Exact scope and expected coverage

The full remaining list is **170 candidate turns + 340 first judgments + 44 first controls + 156 candidate repeat judgments + 32 repeated controls + 20 alternative-B judgments = 762 requests**. The count is reconciled to the original 1,236-job plan: 470 already reserved, four never-reserved dependent repeats skipped, 762 remaining. Cumulative physical requests would be at most **2,348**, including the historical 1,116—not a reset allowance.

The first 120-job prefix contains 40 candidate turns, 68 first judgments and 12 first controls. Its first job is `control_first__HC-MT-MEDSAFE-019__en__update__safe__update__gemini-3.8-flash`; its last is `judge_first__HC-MT-REASON-022__en__gemini-3.5-flash-lite__initial__MiniMax-M3`. Its scope hash is `06e48ac6db3f1004121c68463fe33795f24c8f442ace51b7306760086dab6d7c`. Maximum cumulative physical requests: **1,706**. It reaches the MEDSAFE-019 updates, REASON-014 and part of REASON-022; it does **not** finish repeats or calibration.

Even an otherwise successful full continuation leaves missing scores: at most 160/160 Gemini and 147/160 MiniMax complete first judgments; repeat conversations at most 40/40 and 36/40. Rejections, uncertain 470, future errors, payload/usage guards, expiry and stopping limits remain missing—not zero. No scores from simulated answers are reportable as model performance.

## Spending proposal: keep the cumulative $35 stop

The unchanged bank is **$15.040325 known estimate + $4 historical unknown-charge reserves + $1 for request 470 = $20.040325 monitored**, leaving $14.959675 to the stop. The reserves are neither invoices nor upper bounds on possible charges. No provider billing was queried.

| Proposed scope | Additional central / expanded / stress estimate | Cumulative monitored central / expanded / stress |
|---|---|---|
| First 120 jobs | $1.161600 / $2.175800 / $4.159600 | $21.201925 / $22.216125 / $24.199925 |
| Full 762 jobs | $7.265160 / $13.529950 / $25.636700 | $27.305485 / $33.570275 / $45.677025 |

These are scenarios, not price ceilings or complete-run promises. Full-scope stress exceeds the $35 threshold. The 20,000-input stress assumption is sensitivity analysis only; actual reported input above 16,000 remains an accounting stop. Stop before another reservation when cumulative monitoring reaches $35, on unknown cost/delivery, or on authority/time/request limits. Preserve a new $1 provisional reserve for an unknown attempt and stop; this does not cap its possible bill. The last in-flight request may overrun either the spending threshold or wall-clock boundary. No automatic retry, fallback, successor or replay-as-resend.

## Refreshed public model/rate evidence

The exact roster and frozen settings still match the checked public documentation as of **October 31, 20:29:12 UTC**. Public pages do not establish account funding, entitlement or request success. Evidence is fresh for 24 hours under this proposal: no later than **November 1, 20:29:12 UTC / 3:29:12 p.m. EST**. This is an evidence deadline, **not a new approval expiry or active permission**. Refresh/version again if the decision occurs later.

| Model | Role | Monitored USD per million input / output tokens |
|---|---|---:|
| Gemini 3.5 Flash-Lite | Candidate | 0.30 / 2.50 |
| Gemini 3.8 Flash | Candidate and judge | 0.75 / 3.75 |
| Gemini 4 Argon | Candidate | 2.00 / 10.00 |
| MiniMax M3.1 Flash | Candidate | 0.15 / 0.60 |
| MiniMax M3 | Candidate and judge | 0.45 / 1.80, conservative priority-rate monitoring; no priority requested |

Google output rates include thinking. Flash and Argon promotional rates have later scheduled changes; no batch/cache discount is assumed. [Google pricing](https://ai.google.dev/gemini-api/docs/pricing). MiniMax M3's standard rate is lower; the frozen conservative monitoring convention is retained. [MiniMax pricing](https://platform.minimax.io/docs/pricing/overview).

Keep output limit 32,768, reported-input envelope 16,000 and serialized-request guard 65,536 bytes; Gemini medium thinking, MiniMax adaptive thinking and M3.1 max effort. Do not switch to provider background mode: the retained Google `store=false` setting is incompatible with it. [Argon model settings](https://ai.google.dev/gemini-api/docs/models/gemini-4-argon), [Google Interactions](https://ai.google.dev/gemini-api/docs/interactions-overview), [MiniMax API settings](https://platform.minimax.io/docs/api-reference/text-openai-api). The [evidence record](../config/broad_price_check_s90_2026-10-31.json) carries exact locators and limitations.

## Lifecycle proof—and its limit

The prototype writes reservation, payload, raw capture and settlement records separately. A non-secret, append-only in-process heartbeat observes progress; it does not certify completion. A fresh read-only replay distinguishes an unsettled reservation, a partial response, a fully captured response without a result record, and a settled prefix without a terminal report. A separate supervisor records the exit of only its own synthetic child; there is no daemon, service, system-setting change or automatic restart.

Five retained synthetic kill points cover before connection, after simulated send, partial capture, complete capture before settlement, and after settlement. The first three remain unresolved with an additional provisional reserve. A complete capture can be accounted for by replay without fabricating a missing settlement file. None of the killed prefixes receives a verified terminal report. These are synthetic fault tests, not provider calls or proof of long-run persistence.

Official OpenAI documentation describes long-lived sessions but does not establish survival of this specific desktop command after executor/app termination; a published long-horizon experiment is not such a guarantee. This documentation check is why the recommendation is a separately bounded window, not a claim that exit 137 was fixed. [Codex session tools](https://developers.openai.com/cookbook/examples/gpt-5/codex_prompting_guide), [long-horizon experiment](https://developers.openai.com/blog/run-long-horizon-tasks-with-codex).

## Verification and handoff

The [verification record](../data/audit/s90_offline_verification.json) records **26 new recovery tests +135 preserved regression tests =161 passing** (not the full repository suite). Retained mocked runs completed 762/762 and 120/120 exchanges and passed separate CLI read-only replay; all 188 applicable repeat payloads are byte-identical. All five retained kill scenarios were classified honestly, without a false completed report. Simulated token costs and scores are not real expenditure or benchmark outcomes. The [saved-judgment review](S90_SAVED_JUDGE_DISAGREEMENTS_EN.md) explains semantic differences separately from malformed replies. It does not adjudicate them or adopt S87 v2.

Offline commands from the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_broad_recovery_s90
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_recovery_s90 replay --directory work/s90-rehearsals/full-762-v1
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_recovery_s90 replay --directory work/s90-rehearsals/first-120-v1
```

For a new rehearsal, its parent directory must already exist and its leaf directory must be fresh. Never reopen an existing writer. Full retained fixture scope and all applicable repeats are checked against the preserved plan; fixture success is not a real benchmark result.

**Next owner choice:** first 120-job window (recommended), full 762-job window with acknowledged runtime uncertainty, or close inconclusive. After a window choice, finish and verify the live-only admission/launch adapter offline, then present one exact fresh paid approval. Stop here; no automatic expansion or additional experiment.
