# Batch 2 native preparation revision 1 review (Claude), 29 November 2026

Reviewed:
- `work/broader-bank-v2/m5-batch2-native-r1/`: the handoff, README, `OWNER_DECISIONS.json`, `RULES.json`, `PLAN.json`, `RELEASE_ROUTE.json`, the three release proposals, `OWNER_GO_REQUIREMENTS.md`, `PROVIDER_RECONCILIATION.json` and `VERIFICATION.json`;
- every module in `companions/bank_v2_batch2_r1/`: `policy.py`, `scoring.py`, `releases.py`, `protection.py`, `journal.py`, `native.py`, `launcher.py`, `preflight.py`, `transport.py`, `prepare.py` and the five test modules.

Independent checks, all read-only:
- **Tests.** I ran the five targeted modules: **24 tests, all OK** in about 18 seconds.
- **Unchanged design.**
  - Compared with the reviewed freeze proposal, the plan's slots are unchanged. Only version and binding fields differ.
  - The inputs, unit membership, candidate requests, judge templates, profiles, judge settings, bounds and prices are byte-identical.
  - The rules differ only in the two thresholds (5 → 7), the threshold basis, the version and the any-judge-0 flag.
- **Never-sent E8 reserves.** I counted these from the two measurement books directly.
  - Revision 1 has 24 slots, 29 attempts and 5 sent E8s, so **19 were never sent**.
  - Revision 2 has 24 slots, 31 attempts and 7 sent E8s, so **17 were never sent**.
  - Neither book has an UNKNOWN.
  - Round 3 has 211 units with distinct keys, totalling $68.305098.
- **Release chain.** 283.964212 → 215.659114 (round 3) → 214.012232 (revision 1, 19 × 0.086678) → **212.538706** (revision 2, 17 × 0.086678). The total released is **$71.425506**. Adding the Batch 2 ceiling of 734.664672 gives **$947.203378**.
- **Nothing applied.** The registry head is still `c66e04b0…31a3`. There is no seal, cap record, go or execution directory.

**Verdict: not yet signed off.** The design, thresholds, release adapter and reporting are correct. But the launcher has two flaws that could end Batch 2 early, and the account minima count historical spending twice. Fixes 1–4 below are needed before the freeze. All of them are offline work.

## Correct as built

- **Judge pauses.**
  - 7 residual failures, or 7 numeric-unavailable completions, in a judge's latest 50 completed slots, for both judges.
  - Each further failure while over the limit latches a new trigger. An owner acknowledgement is a watermark, not a reset.
  - `policy.stop_reasons` removes only the old 5-in-50 E7 hard stop. Its prefix matches `companions/bank_v2_m5/policy.py:110` exactly. Every other hard stop is inherited unchanged.
- **Coverage.** A lane pauses at its 4th answer with no numeric score (`lost*10 > 36`). Each further loss needs another decision.
- **Any-judge-0 count.** Each lane counts an answer once, from accepted integer levels only. The count has no effect on the combined score or the thresholds.
- **Release adapter.**
  - It replays the hash chain independently and requires the tables to equal the journal.
  - It requires exactly one first attempt and at most one E8 per slot, and closed, drained donors.
  - Claim IDs are derived from content, each unit has its own key, and there is one write-once intent per donor that is never retried. Release order is enforced, and a partial route cannot satisfy admission.
  - It releases no sent-call margin.
- **Launch ordering.**
  - Every free check runs before `GO_CONSUMED.json`, and the go file is re-read.
  - Go age and price expiry are rechecked immediately before consumption. `PREFLIGHT_FAILED.json` blocks relaunch.
  - Price expiry is checked before claim and again before the intent commits.
  - The capture hash is committed with its settlement.
  - An unclassified settlement failure becomes UNKNOWN and stops the batch.
  - An empty or missing final is terminal, with no E8.
  - Each judge request is rebuilt from the accepted candidate answer and compared exactly before its claim.
- **Scheduling.** At most one call is in flight per provider, units run strictly in order, and the three-unit checkpoint needs a hash-bound Claude review.
- **Inherited rules.** The 32,000-byte answer limit comes from the original flat collection (`companions/output_reliability_v1/collection.py:39`) and the OpenRouter bridge, so it is not new. Content blocks use the inherited narrow classifier.

## Required fixes

### 1. A failed free check at a unit boundary or resume closes the whole batch

`launcher.execute` runs `preflight.boundary` inside its main `try`. The same happens for the claim-time price-expiry check. Any exception there becomes `execution_failure:*`, and then `close()` runs. `close()` marks every undispatched slot as lost, and the run can never be relaunched.

Several things can raise that exception:
- a transient `curl` failure on one of the seven public pages;
- an OpenRouter credit GET failure;
- a page edit (see fix 2).

A single network blip at the unit-2 boundary would lose about five-sixths of Batch 2. No test covers this path.

**Fix:**
- A failed boundary, resume or expiry check makes a **no-send owner pause**, with its own reason and the saved evidence. It is not a stop.
- A resume reruns the same free checks, and the owner can choose stop instead.
- A genuine price, route or bound change still cannot continue, because the rerun fails again and only a stop remains.
- Hard stops are unchanged.
- Tests:
  - a boundary failure pauses, with no new claim and no close;
  - a resume whose checks pass continues;
  - a resume whose checks fail pauses again.

### 2. The Google pricing page is due to change on 1 December

The saved Argon section reads "$2.00 through November 30, 2026. $4.00 starting December 1, 2026." (output: $10.00 / $20.00). `prices.bind` requires exactly two dollar values. When Google removes the expired line, every price check fails: at launch (safe, but blocked) or at a unit boundary (which today closes the batch).

Saved timings put the run at roughly 10–15 hours of sending. MiniMax is the slowest stream, at about 630 calls with a median of about 40 seconds and a p90 of about 140 seconds. A launch on 30 November would therefore cross the change.

**Fix:** accept exactly two shapes for the Argon standard tab:
- the current two-value schedule;
- a single value equal to the reviewed ceiling ($4.00 input, $20.00 output).

Refuse anything else, and test both shapes with synthetic page text. The quote is unchanged, because it already uses the 1 December ceiling.

### 3. The account minima count historical spending twice

Each minimum adds the provider's retained historical protection on top of the Batch 2 hold:
- Google $137.317828;
- MiniMax $52.054913;
- OpenRouter $23.149179;
- the $0.016786 rounding buffer, in each account.

That money paid for calls already made and already charged to those accounts, so current balances already reflect it. The precedent is to ask only for the new full hold: round 3 (`work/bank-v2-pilot-round3-m2/BALANCE_PREFLIGHT.json`) and revision 2 both did. The retained amounts stay protected where they belong, in the $947.203378 aggregate cap.

**This came from my own freeze review**, which said "incremental hold plus its retained historical commitments". That wording was wrong.

In practice, OpenRouter's automated check at every boundary would demand live credit of at least $73.79, though Batch 2 can spend at most $50.62 there. A balance between those two figures would block the launch, or with today's code close the batch at a boundary.

**Fix:**
- The minima become the incremental full hold only: **Google $590.433120 ($590.44), MiniMax $93.612240 ($93.62), OpenRouter $50.619312 ($50.62)**.
- The boundary credit guard uses the remaining Batch 2 reserve.
- Keep `PROVIDER_RECONCILIATION.json` as an audit of the aggregate only.

The stricter version is safe, so the owner may keep it, but it needs larger balances for no added protection.

### 4. If the launcher process dies, there is no closeout

Pauses wait inside the same process, and the run lasts most of a day, plus pauses and the three-unit checkpoint review. If the process is killed (a tool timeout, a closed terminal, a reboot or sleep), the book stays open with calls in flight. There is no command to close it, and `launch` refuses because the run directory exists. Sleep also risks in-flight timeouts that count toward the three-consecutive-transport-error stop.

**Fix:**
- **An offline closeout-only command.**
  - It makes no network call and no claim, and refuses while the run lease is held.
  - It turns in-flight intents into UNKNOWN, which are never resent.
  - It closes the book and writes `VERIFICATION.json` and `READOUT.json`.
  - It runs only on an explicit owner instruction.
- **Go requirements: a detached launch.** Launch detached from the Codex session (`nohup` or `tmux`), on power and under `caffeinate -i` so the Mac stays awake. Record the PID and log path.

Resuming a dead run would be a relaunch, so it is not part of this fix.

## Next

1. The owner accepts fixes 1–4, or keeps the stricter minima in fix 3.
2. Codex makes the fixes offline, with targeted tests only, and updates `OWNER_GO_REQUIREMENTS.md`. Claude reviews.
3. The freeze: apply the three releases in order and record the $947.203378 cap. Then the fresh re-quote, and the owner's Batch 2 go with yes/no balance confirmations.
