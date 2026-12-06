# Batch 2 freeze proposal review: two flat judges with fallback (Claude), 29 November 2026

Reviewed:
- `work/broader-bank-v2/m5-batch2-freeze-v1/`: the handoff, `AMENDMENT.md`, `BUDGET_AND_RELEASES.md`, `BUDGET.json`, `PROFILES.json`, `PLAN.json`, `UNIT_MEMBERSHIP.json`, `VERIFICATION.json` and `RELEASE_PROPOSALS.json`;
- `companions/bank_v2_batch2_m5/`: `scoring.py`, `policy.py`, `prepare.py` and the three test modules.

Independent checks, all read-only:
- **Tests.** The targeted modules give **22 tests, all OK**.
- **Plan.** It has 1,512 slots: 504 candidates (72 for each of the 7 models), 504 Google reviews and 504 MiniMax reviews. There are 6 units of 6 families, one per category per unit. `VERIFICATION.json` reports 575 protected files unchanged, no paid or authenticated call, and no seal.
- **Ceiling.** I recomputed it from the profiles.
  - Google: Argon reviews at $0.563780 × 1,008, plus Flash candidates at $0.153770 × 144, is **$590.433120**.
  - MiniMax: $0.086678 × (1,008 + 72) is **$93.612240**.
  - OpenRouter: Opus 0.521181, DeepSeek 0.122460, Ling 0.035560 and GLM 0.023845, each × 72, is **$50.619312**.
  - Total: **$734.664672**.
- **Cap figures.** 283.964212 + 734.664672 = **1,018.628884**. After all proposed releases (−75.152998) it is 943.475886. After the round-3 release only it is 950.323786.
- **Judge contracts.** Both judges are compiled by the original pilot flat compiler (`output_reliability_v1`). The keyed path is unused.
- **Content blocks.** The signed-off M5 policy already had `content_block_count_stop: None`, so dropping a content-block count stop changes nothing.

**Verdict: the design is signed off as the pre-registered Batch 2 design.** Two owner decisions remain, below. Before any freeze or go, two engineering pieces are also missing: a release adapter and the native launcher. Both are offline work.

## Design (signed off)

- **Scoring.**
  - An answer's score is the mean of both judges' accepted integer levels, or the single accepted level if only one judge scored. It is missing if neither did, and `pending` until both judge paths finish.
  - Exact half-levels are stored as `score2`. An accepted null is a diagnostic, not a score.
  - The only threshold summaries are ≥3.0 and =4.0. They are descriptive, with no rounding or imputation.
- **Reporting.** For every model × language lane, with 36 planned answers each:
  - mode counts;
  - the combined mean and its half-level histogram;
  - each judge alone;
  - complete-pair agreement and a complete-pair-only sensitivity mean.

  Fallback is disclosed every time, and the rule is not retrofitted into saved pilot results.
- **Coverage.** A lane pauses at its 4th answer with no numeric score from either judge. A candidate loss counts once.
- **Judge-health pause.** E7 becomes a pause: 5 residual format failures in a judge's latest 50 completed slots. A parallel all-cause guard pauses at 5 numeric-unavailable completions in the latest 50, so a judge cannot silently drop out under fallback. Triggers latch, and an owner acknowledgement is a watermark, not a reset.
- **Unchanged hard stops.** Three new transport UNKNOWNs per provider; any other UNKNOWN; three consecutive transport errors; the 1.5× forecast stop; never resend an UNKNOWN; and the three-unit checkpoint before unit 4.
- **Empty finals.** A complete, accounted empty, length or missing final is terminal missing and never E8-eligible.

### What to expect from these rules

- **At 5 in 50, MiniMax judge pauses are likely.** MiniMax's flat residual rate in the pilots was 2.8% (4.3% in ZH). Once over the threshold, each further failure in the window needs another owner decision.

  I simulated 504 completions for several thresholds. The "chance of a false pause" columns use MiniMax's known rates; the "completions to catch" columns show how long a judge whose failure rate jumped to 15% or 30% would run before pausing.

  | Threshold | Chance of a false pause at 2.8% / 3.5% / 4.5% | Completions to catch a judge failing 15% / 30% (median) |
  |---|---|---|
  | 5 in 50 (as written) | 31% / 54% / 82% | 25 / 12 |
  | 6 in 50 | 9% / 22% / 50% | 33 / 15 |
  | **7 in 50** | **2% / 7% / 22%** | **42 / 19** |
  | 8 in 50 | 0% / 2% / 7% | 50 / 23 |

  **I recommend 7 in 50 for both the E7 pause and the all-cause guard, for both judges.**
  - Under fallback, this pause protects judge health, not coverage; the answer-coverage pause does that.
  - Answers failed while a judge is still running are covered by the other judge.
  - 7 in 50 makes a false pause rare at MiniMax's known rate and still catches a broken judge within about 40 completions, roughly 8% of the batch.
  - It is set now, from saved pilot rates only, before any Batch 2 result exists.
  - All hard stops stay unchanged.
- **The forecast stop is loose but safe.** I worked out expected spend from saved pilot usage:
  - Google reviews: 6,104 tokens in and 553 out on average;
  - MiniMax reviews: 5,332 in and 5,501 out on average;
  - candidates: 1,700–3,500 out.

  At the new prices, with conservative accounting, that is **about $50–60 for the whole batch**. The planning forecast is $106.745984, with a stop above $160.118976, so a spurious stop is very unlikely. The forecast is a pre-existing planning scenario, not fitted to results.
- **Long answers.** A candidate answer long enough to overflow the judge input bound pauses before sending, with no truncation. This is disclosed, and rare at observed answer lengths.

### Recommended addition (prospective, cheap)

**Add a per-lane count of answers where either judge gave level 0.** Under averaging, a 0 and a 4 combine to 2, so a critical-error flag from one judge disappears from the combined score. The individual levels are kept, but the count should appear in the report so that safety-relevant disagreement is visible.

## Owner decisions

1. **The cap.** Whole-batch admission needs one of these:
   - **(Recommended) Release only reservations that were never sent, and set the aggregate cap at $947.203378.**
     - The round-3 release ($68.305098, 211 unsent units) plus the 36 never-sent measurement E8 reserves (19 + 17 = 36 × $0.086678 = $3.120408) totals $71.425506.
     - 1,018.628884 − 71.425506 = **947.203378**, under the ~$950 limit.
     - This matches the round-3 precedent, which released unsent units only. It does not rely on conservative estimates for calls that were actually sent.
   - **Codex's full proposal**, which also releases the $3.727492 settlement margin on sent measurement calls, giving a cap of $943.475886. This is also fine, but it relies on the conservative estimate standing in for an invoice.
   - **No releases**, with a cap of $1,018.628884. This is above the ~$950 return threshold, so it needs explicit owner acceptance.

   Either release route needs a reviewed adapter for the measurement books, which use a new JSON journal schema. The round-3 release goes through the existing registry. Nothing is applied until the freeze.
2. **The judge-pause threshold.** My recommendation is 7 in the latest 50 for both the E7 pause and the all-cause guard. The alternative is keeping 5 in 50 and accepting the likely pauses. Either way, it is fixed now, before any result is seen.

## Provider capacity at the go

The whole-batch reserve needs each provider account to cover its incremental hold plus its retained historical commitments: Google about **$590.44 + retained**, MiniMax about **$93.62 + retained**, OpenRouter about **$50.62 + retained** (the last via its automated check). Codex must reconcile the exact minima for the go. These are worst-case reservations, about ten times the expected Google spend.

## Next

1. The owner decides the cap/release route and the judge-pause threshold.
2. Codex, offline with no paid call:
   - builds the release adapter for the chosen route, without applying it;
   - builds the native Batch 2 launcher and orchestration, bound to this plan, the units, the rules, the protected base, fresh prices, the six-hour go and the revision-2 ordering fixes;
   - adds the any-judge-0 count to reporting;
   - reconciles the per-provider go minima.

   Claude reviews.
3. The freeze: apply the releases and change the cap per the owner's decision. Then the final re-quote and the owner's Batch 2 go, with yes/no balance confirmations.
