# Batch 2 continuation, revision 5 (rate-limit recovery) — offline review (Claude), 30 November 2026

Reviewed:
- `companions/bank_v2_batch2_r5/`, diffed module by module against revision 4;
- `work/broader-bank-v2/m5-batch2-continuation-r5/`: the owner instruction and amendment, rate-limit policy, design, plan, scope, seed, carried state, permanent-missing list, release proposal, budget, go requirements and test logs;
- a byte copy of revision 4's closed run (book `cf038708…6177` plus objects and attempts);
- a scratch copy of the registry.

All checks were read-only or ran in scratch.

**Verdict: revision 5 passes, subject to one required fix.**
- The scope, seed, amendment and release proposal are correct.
- The fix restores a per-claim safety check that revision 4 had and revision 5 dropped. It can be made with the release and seal, before Claude's seal check.

## Required fix

Revision 4's `claim()` required every candidate request to match its pinned digest: `digest(request) == bindings['candidate_request_digests'][slot_id]`.
- Revision 5 replaced that with `request == expected_request(...)`. For a candidate, `expected_request` reads the same pinned file that `build_request` reads, so the comparison can never fail and the bytes are no longer checked against the pinned digest at claim time.
- Between boundaries only the source-pin checks would catch a changed file. Those run at launch and at each unit boundary.

**Fix.** For every candidate claim, ordinary or recovery, require `digest(rate_limits.original_request_view(request)) == bindings['candidate_request_digests'][slot_id]`.
- Add the same check for every candidate attempt in `verify()`.
- Add a targeted test that a candidate request file altered after preparation is refused at claim, before any intent.

The named revision-4 request already equals its pinned request, because revision 4's claim enforced the digest. A recovery's original view restores it exactly.

## Scope and seed (independently derived)

- **Ordinary scope.** From revision 4's closed book: 602 slots with no attempt and closed as `undispatched_at_close:pending`, whose answer is accepted or itself never sent.
  - That is 189 answers (21 in unit 4, 84 in unit 5 and 84 in unit 6) and 413 reviews, including 35 MiniMax reviews of accepted unit-4 answers.
  - It equals `ordinary_sendable_slot_ids` exactly.
- **The extra three sendable slots.** They are exactly the named GLM EN slot `B2-B2V2-REASONING-2-04-m4-en` and its two reviews.
- **The named 429.** Its saved capture passes the new `rate_limits.evidence` predicate: a complete 429, a JSON error body and no usage.
  - The bound `named_recovery` request is the revision-4 attempt's request, hash-bound.
  - Its revision-4 classification stays `unknown`.
- **Plan specifications.** All 1,512 are identical to revision 4's. `RULES`, `UNIT_MEMBERSHIP`, `INPUTS` and `EXECUTION_BINDINGS` are byte-identical. So are the storage, scoring, journal, prices, retry, monitor and closeout modules.
- **History.**
  - 918 records with completion orders 1–918, tagged as collection part 3 (799) or part 4 (119).
  - The 119 revision-4 records match the closed book field by field.
  - Every non-sendable slot is unchanged from revision 4.
  - The named slot is `rate_limited_pending_recovery` and its two reviews are `waiting_for_candidate_recovery`. Its recovery is not eligible before the recovery phase.

## Real-data scratch book

I built a book from the real plan, seed and bindings. At start:
- Nothing blocks dispatch and there are no stop reasons.
- Coverage losses are Ling ZH 2, MiniMax ZH 1 and Gemini 3.6 Flash ZH 1. GLM EN is not a loss while its recovery is pending, and no lane is near a pause.
- Judge windows: Google 309 and MiniMax 275 completed, both clean.
- MiniMax is at 1 of 3 transport UNKNOWNs. OpenRouter is at 1 of 10 rate limits.
- $292.860094 is held, giving an aggregate of $536.397532.
- The 56 eligible slots are exactly unit 4's 21 answers plus the 35 saved-answer reviews.
- `verify` passes, and peak memory was 164 MB.

After a stop-and-close with nothing collected, the three-part combiner reproduces revision 4's combined readout exactly in every lane. The only changed row is the named slot: its reviews now read "waiting for recovery, closed undispatched" instead of "dependent on unknown", and its prior UNKNOWN evidence is preserved.

## The amendment (as built)

- **Classification.** Only a complete HTTP 429 qualifies, with a strict JSON body that has a non-empty `error`, no usage or token field at any depth, no content and no conflicting model.
  - A content block keeps its own classification.
  - 5xx, incomplete, non-JSON and duplicate-key responses stay unchanged.
- **The `rate_limited` outcome.** It is UNPROVEN, keeps its full reserve, and has `transport_error` false, so it adds to neither transport stop.
  - It sets a 300-second cooldown for that provider.
  - The slot waits, and the reviews of a rate-limited answer wait too. Both count as final for the unit barrier only.
- **Stops.** The 10th rate-limited reply per provider stops the run, counting recovery replies and the named one.
  - Every other generic UNKNOWN in this part still stops at once.
  - Prior-part UNKNOWNs are excluded by their collection-part tag.
- **The recovery phase.** It runs after units 1–6 are final and drained, and only after a fresh free boundary passes.
  - Each waiting slot gets one recovery: a deterministic new ID with identical wire bytes and identities, sent at least 900 seconds after its 429 and outside any cooldown.
  - There are at most 9 recoveries per provider, the named one included.
  - Only the named historical identities may be reused, and only by that one recovery.
  - Any recovery result other than accepted is permanent; a recovered judge that format-rejects gets no E8.
  - An accepted recovered answer releases its reviews to the normal first/E8 path.
  - The checks are independent: `verify()` re-proves the timing, boundary binding, one-shot identity and exact request.
- **Reserve.** I recomputed it from the plan:

  | Component | Amount |
  |---|---:|
  | Ordinary first and E8 | $281.511763 |
  | Named recovery plus its reviews | $1.324761 |
  | Recovery pool (9/9/8 × the provider's highest quote) | $10.023570 |
  | **Total** | **$292.860094** |

  | Provider | Hold |
  |---|---:|
  | Google | $226.691380 |
  | MiniMax | $42.558898 |
  | OpenRouter | $23.609816 |

## Release proposal

- `proof()` on scratch copies re-derives the release from revision 4's closed CAS book: 1,093 positions totalling $314.513257 (606 first, 487 E8), with every object verified.
  - The named slot's two never-sent review positions are released and then reserved again inside the named allocation, so nothing is counted twice.
- **Retained.** $4.691991 stays protected: known cost $4.514376 plus UNKNOWN and content-block reserves of $0.177615.
- **Position.** $243.537438 retained after release plus $292.860094 held makes $536.397532, under the unchanged $947.203378 cap.
- **Registry.** It is unchanged (`de04b0e9…db8e`), and its 5 prior claims equal `required_prior_claim_ids`.

## Tests and pins

- All 49 targeted cases pass in my rerun of `test_runtime`, `test_rate_limits`, `test_envelopes`, `test_guards`, `test_preflight`, `test_releases`, `test_package` and `test_monitor`. Nothing was written into the package.
- The coverage includes judge recovery after an E8 429, a recovery boundary failure pausing before any send, atomic rollback, and uncertain commit.
- All 1,366 preparation pins and 1,091 history pins verify. The preparation hash before the fix is `b4eb997d…a2af`.

## Notes (non-blocking)

1. **Duration.** The recovery phase adds at least 15 minutes after the last ordinary 429. Its free boundary must pass, or the run pauses for an owner decision.
2. **Rate limits sent as HTTP 200.** A provider that signals a rate limit inside an HTTP 200 body would still be a generic UNKNOWN stop, because the amendment covers complete 429s only. Neither provider has done this in about 600 Batch 2 calls.

## Next

1. Make the required fix and regenerate the preparation.
2. Apply the release.
3. Run the free re-quote, then seal and run `freeze_checks`.
4. Claude's seal check, which covers the fix.
5. The owner's paid go, with yes/no minima of Google $226.70, MiniMax $42.56 and OpenRouter $23.61.
