# Batch 2 continuation, revision 6 (transient-error recovery) — offline review (Claude), 30 November 2026

Reviewed:
- `companions/bank_v2_batch2_r6/`, diffed module by module against revision 5;
- `work/broader-bank-v2/m5-batch2-continuation-r6/`: the owner instruction, amendment, policy, design, plan, scope, seed, permanent-missing list, release proposal, budget, go requirements and test receipts;
- my own byte copy of revision 5's closed run (book `a63404ad…0624` with objects and attempts).

All checks were read-only or ran in scratch. The registry is unchanged (`ec304696…fad`).

**Verdict: revision 6 passes, subject to one required fix.**
- The scope, seed, named recoveries, budget and release proposal are correct.
- The fix stops OpenRouter 5xx errors from still stopping the batch. As built, a 5xx shaped like OpenRouter's errors would not qualify, so the amendment would not cover the provider that carries most of the remaining answers. The fix is small and can be made with the release and seal, before Claude's seal check.

## Required fix

The new 5xx check rejects any `model` key, at any depth, whose value differs from the request model. OpenRouter's error bodies carry `openrouter_metadata.endpoints.available[].model` with the routed endpoint's dated slug. For example, revision 5's Ling 429 shows `inclusionai/ling-3.1-flash-20261002` against the requested `inclusionai/ling-3.1-flash`.

I took that real capture and changed only the status:
- as a 429 it qualifies;
- as a 502 or 503 it returns `None`, a generic UNKNOWN and therefore an immediate stop;
- with `openrouter_metadata` removed, the 502 qualifies.

This fails safe, because nothing is resent wrongly. But OpenRouter carries 33 of the 59 remaining answers and every rate limit so far, and the owner chose option 2 to stop exactly this kind of halt.

**Fix.**
- For 5xx, apply the same model rule as for 429: a top-level `model`, if present, must equal the request model.
- Keep the any-depth usage/token exclusion and the any-depth content-key exclusion.
- Add targeted tests:
  - revision 5's real OpenRouter 429 capture with its status changed to 502 and to 503 qualifies as `provider_unavailable`;
  - a conflicting top-level model, or a nested content key, still disqualifies.

## Scope and seed (independently derived)

- **Ordinary scope.** I took every slot in revision 5's closed book that was closed as `undispatched_at_close:pending` and whose answer is accepted or itself never sent. That gives exactly **59 answers and 141 reviews**, all in unit 6, and it equals `ordinary_sendable_slot_ids`.
  - 23 of those reviews are of answers already saved.
  - The only other sendable slots are the four named exceptions and the six reviews waiting on the named answers.
- **Named recoveries.** Each saved request and capture is byte-identical to its source attempt in revision 4 or 5, and each request matches its pinned hash. Under the extended predicate:
  - the three 429s classify as `rate_limited`;
  - the Google 503 classifies as `provider_unavailable`;
  - their closed classifications are unchanged (`unknown`, `rate_limited`, `rate_limited`, `unknown`).
- **Plan specifications.** All 1,512 equal revision 5's.
- **History.**
  - 1,326 records with completion orders 1–1326: part 3 has 799, part 4 has 119 and part 5 has 408.
  - Parts 3–4 equal revision 5's seed exactly. All 408 part-5 records match the closed book field by field.
  - Every non-sendable slot is unchanged.
- **Unchanged modules.** These are byte-identical to revision 5: launcher, transport, journal, storage, scoring, prices, retry, monitor, closeout and freeze checks. So are `RULES`, `UNIT_MEMBERSHIP`, `INPUTS` and `EXECUTION_BINDINGS`.

## Real-data scratch book

I built a book from the real plan, seed and bindings.

- **At start.** Nothing blocks dispatch and there are no stop reasons.
  - Coverage losses are Ling ZH 2, MiniMax ZH 1 and Gemini 3.6 Flash ZH 1, with no pause.
  - Judge windows: Google 432 and MiniMax 419 completed, both clean.
  - Shared transient counters: Google 1, MiniMax 0, OpenRouter 3. Transport UNKNOWNs: MiniMax 1.
  - $106.523997 is held, giving an aggregate of $363.487752.
- **Eligible slots.** 82 are eligible: the 59 unit-6 answers plus the 23 saved-answer reviews.
  - Every one of them compiles to its exact request with the full quote, and each review binds its saved answer.
  - None of the four named recoveries is eligible before the recovery phase.
  - Each named recovery request carries the deterministic recovery ID and identical wire bytes. The named Google review binds its saved GLM answer.
- **Checks.** `verify` passes. Peak memory was 162 MB.
- **Combiner.**
  - With nothing collected, the combiner returns revision 5's `COMBINED_READOUT` exactly.
  - I also forced the full merge path, without the no-collection shortcut, and it too reproduces every answer row and every lane exactly.
  - Codex's named-judge test exercises the merge path with one real collected review.

## The amendment (as built)

- **Statuses and body.** 429 and complete 500/502/503/504 replies qualify. A 429 keeps its object-only body. A 5xx may also be a one-element array wrapping the error object, which is Google's form.
- **Outcome.** `provider_unavailable` is handled exactly like `rate_limited`: UNPROVEN, full reserve, `transport_error` false, a 300-second provider cooldown, and the slot and its reviews wait.
- **Recovery.**
  - One identical recovery per slot, at least 900 seconds after the reply, after a fresh free boundary and with one in flight per provider.
  - No E8 follows a rejected recovery, and a recovery can never be recovered again.
- **Counter.**
  - One counter per provider covers 429 and qualifying 5xx replies, recovery replies included. It starts at Google 1, MiniMax 0 and OpenRouter 3, and the 10th reply stops the run.
  - At most 9 recoveries per provider, the named ones included.
- **Unchanged.**
  - Incomplete responses stay transport UNKNOWNs.
  - Non-JSON or usage-bearing 5xx replies and errors inside HTTP 200 still stop at once.
  - Only part-6 generic UNKNOWNs are stop inputs.
- **Identity reuse.** Only the four named historical identities may be reused, each once.

## Budget and release (recomputed)

- **Hold.** I recomputed it from the plan specifications.

  | Component | Amount |
  |---|---:|
  | Ordinary first and E8 | $93.545076 |
  | Four named recoveries plus their six reviews' first and E8 | $4.561493 |
  | Dynamic recovery pool (Google 8, MiniMax 9, OpenRouter 6, each × that provider's highest quote) | $8.417428 |
  | **Total** | **$106.523997** |

  | Provider | Hold |
  |---|---:|
  | Google | $81.953300 |
  | MiniMax | $15.688718 |
  | OpenRouter | $8.881979 |

- **Release.** `proof()` ran on my own scratch copies of the closed revision-5 run. It re-derives **638 never-sent units totalling $189.018811**: 612 slot positions and 26 unused recovery-pool positions, out of 1,046 allocated, with 408 sent.
  - Known cost ($12.791417) and the unproven reserves ($0.634900) stay protected.
  - No settlement margin is released.
- **Position.** $256.963755 retained after the release plus the $106.523997 hold makes $363.487752, under the unchanged $947.203378 cap.

## Tests and pins

- **My rerun.** 62 cases pass across `test_runtime`, `test_rate_limits`, `test_unavailable`, `test_envelopes`, `test_guards`, `test_preflight`, `test_releases`, `test_package` and `test_monitor`.
  - Sockets were blocked for the run.
  - Nothing in the package or work directory changed, and the registry is unchanged.
- **Pins.** All 1,523 preparation pins and 1,375 history pins verify. The preparation hash is `20b62067…97f1`.
- **Owner instruction.** It is preserved verbatim and contains no personal contact details.

## Notes (non-blocking)

1. **Duration.** About 225 calls in total, including roughly 10% E8s, at revision 5's pace of about 2 calls a minute. That is about 1¾ hours, plus the recovery phase (at least 15 minutes after the last transient reply) and its boundary check. The planning forecast is $13.30; at revision 5's observed rate the cost should be about $7.
2. **Internal names.** The internal `rate_limited_*` state names now cover both outcomes. The outcome evidence and the reports distinguish them, and this is disclosed in `DESIGN.md`.

## Next

1. Make the required fix and regenerate the preparation.
2. Apply the release once, then reconcile.
3. Run the free re-quote, seal, and run `freeze_checks`.
4. Claude's seal check, which covers the fix.
5. The owner's paid go, with yes/no minima of Google $81.96, MiniMax $15.69 and OpenRouter $8.89.
