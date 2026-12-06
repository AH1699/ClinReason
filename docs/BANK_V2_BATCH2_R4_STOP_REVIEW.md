# Batch 2 revision-4 hard stop — review (Claude), 29 November 2026

Reviewed:
- Codex's `stop-handoff-1/`: the handoff, summary, stop observation, never-sent inventory and combined readout;
- a byte copy of the closed revision-4 run directory: book `cf038708…6177`, objects, attempts and readouts.

All checks were read-only. I never opened the live book.

**Verdict: the stop is correct and the closed run is sound.**
- The sealed rules classified the response correctly and stopped the run as designed.
- Nothing was resent or regraded, and every saved result verifies.

## What happened

- **The start.**
  - Launch at 23:35 EST passed every free check, including free memory (59%), and consumed the new go once.
  - The unit-4 boundary passed.
- **The stop.** At 23:52 OpenRouter returned a **complete HTTP 429** for `B2-B2V2-REASONING-2-04-m4-en` (GLM-5.3-Flash).
  - The response read: "temporarily rate-limited upstream", provider Z.AI, code 1302, `limit_source: upstream_provider_shared_pool`, with no usage.
- **Why that is a hard stop.** Under the sealed classification (`settle_wire_terminal`), a response is either:
  - a content block, when the body explicitly says so;
  - a transport UNKNOWN, which needs an *incomplete* response witnessed after the send;
  - or otherwise a generic `unknown`.

  A complete 429 is therefore a generic UNKNOWN, and any generic UNKNOWN is the `UNKNOWN_delivery_or_accounting` hard stop.
  - The response's suggestion to retry was not followed.
  - The full reserve of $0.023845 is kept.
- **The drain.** The launcher drained its in-flight work, closed the book itself and wrote `VERIFICATION.json` and `READOUT.json`. No owner closeout was needed.
  - The monitor halted on the stop.
  - The runner and caffeinate exited normally.
  - Sampled peak memory was 287 MiB. There was no memory problem and no crash.
- **The content block.** Earlier, Gemini 3.6 Flash returned a complete HTTP 400 with `content_blocked` for `REASONING-2-04` ZH.
  - This is a terminal `provider_content_block`, which is not a stop under the sealed rules. It keeps its $0.153770 reserve.
  - The lifetime Google content-block count is now 4. Content blocks have no count stop.

## Independent verification (byte copy)

- **Records.**
  - `verify_saved` on the copy equals `VERIFICATION.json`: 242 events, 551 immutable objects, 119 captures, replay equal, hold conserved.
  - A fresh `report()` equals `READOUT.json`.
  - Rerunning the combiner with revision 3's closed readout equals `COMBINED_READOUT.json`.
- **No resend.**
  - All 119 attempts are in approved continuation slots in unit 4, with exactly one attempt per slot. There were no E8s and no format rejects.
  - No request matches any blocked historical identity.
  - Completion orders run 800–918, continuing the revision-3 history.
- **Accounting.**
  - Known cost is $4.514376: Google $3.305681, MiniMax $0.444592, OpenRouter $0.764103. Every cost is at or below its quote.
  - Across both parts the known cost is $30.048421, well under the $160.118976 forecast stop.
  - The run holds $319.205248, so aggregate protection is $558.050695 under the $947.203378 cap.
- **Never-sent remainder.** 1,093 positions totalling $314.513257, matching Codex's inventory: 189 answers, 417 first reviews and 487 E8 reserves.
  - Sendable in a further continuation: **189 answers** (21 in unit 4, 84 in unit 5 and 84 in unit 6) and **413 reviews**. That includes 35 MiniMax reviews of unit-4 answers already accepted.
  - Never sendable: the 4 reviews of the two lost candidates, which stay missing.
- **Guards.**
  - Both 7-in-50 judge windows are clean: 0 residual and 0 unscored.
  - Transport UNKNOWNs: MiniMax 1 of 3; OpenRouter and Google 0.
  - Genuine answer losses by lane:

    | Lane | Losses | How |
    |---|---:|---|
    | Ling ZH | 2 | 1 final_missing + 1 closeout UNKNOWN |
    | MiniMax ZH | 1 | closeout UNKNOWN |
    | Gemini 3.6 Flash ZH | 1 | content block |
    | GLM EN | 1 | this 429 |

    None is near the 4-loss pause.

## Batch 2 position

| | Collected |
|---|---|
| Answers | 310 of 504 accepted |
| Reviews | 582 of 1,008 accepted (Google 309, MiniMax 273) |
| Units 1–3 | complete |
| Unit 4 | 59 of 84 answers |
| Units 5–6 | not started |

No saved score changed.

## The rule question for the owner

The sealed rules treat any complete non-success response, other than an explicit content block, as an UNKNOWN that stops the whole batch. GLM-5.3-Flash goes through OpenRouter's shared Z.AI pool, which produced one 429 in 45 GLM calls. At that rate a further continuation under identical rules has a real chance of stopping again on a single rate limit. Each stop costs a new package, release, seal and go, but very little money.

Options:

1. **Same rules (revision 5).** Continue the remaining 189 answers and 413 reviews under identical sealed rules, and accept the risk of another stop.
2. **Narrow prospective amendment (revision 5). Recommended.** A *complete* HTTP 429 that carries an explicit rate-limit error and no usage becomes a new UNPROVEN outcome, `rate_limited_unknown`, and stops being a batch-wide hard stop. That outcome would:
   - keep the full reserve;
   - never be resent;
   - lose the slot and its reviews permanently, counting toward the 4-loss coverage pause;
   - count toward the existing 3-per-provider transport-UNKNOWN stop and the 3-consecutive-errors stop.

   Everything else stays as sealed: other generic UNKNOWNs still stop at once, and prompts, routes, requests and scoring are unchanged. The amendment applies only to calls in the new continuation. This 429 stays a generic UNKNOWN in the closed book, and the report discloses the amendment.
3. **Stop Batch 2 collection here.** Report units 1–3 plus the partial unit 4. Units 5–6 would have no Batch 2 data.

Changing the route or provider for GLM is not an option. It would alter the pinned candidate requests.
