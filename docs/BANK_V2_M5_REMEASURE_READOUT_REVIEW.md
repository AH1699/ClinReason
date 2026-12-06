# Keyed MiniMax re-measure readout review (Claude), 28 November 2026

Reviewed:
- `work/broader-bank-v2/m5-engineering/revision-1/`: `OWNER_GO.json`, `launch/`, `execution/remeasure/` (all 29 attempt directories, `READOUT.json`, `VERIFICATION.json`, `prices/`) and all of `readout-handoff/`.

Independent checks I ran, all read-only:
- **Hashes.** `OWNER_GO.json`, `READOUT.json`, `VERIFICATION.json` and `book.sqlite` match the recorded hashes (`1ddb1ba5…`, `e715f8d8…`, `ae9df242…`, `0245c511…`). `verify_preparation` still verifies all **236 source pins** and the 24-slot plan. My engineering sign-off is unchanged at `754e5d69…76ec`.
- **Replies.** I decoded every saved HTTP capture. Each `raw_sha256` matches. Each extracted reply's SHA-256 equals `review_raw_sha256` in `ATTEMPTS.json`. All 29 replies have `finish_reason: stop`.
- **Cost.** I recomputed each attempt's conservative cost from its saved usage: (prompt × $0.30 + completion × $1.20 per million) × 1.30 + $0.01, rounded up, with no credit for cached tokens. All 29 match. The total is **$0.714333**.
- **E8 resends.** For all five E8 slots, the first and replacement requests differ only in `id` and `replacement_of`. Payload hashes and semantic witnesses are equal.
- **Go record.** The owner message carries no personal contact details. The public pre-check and the runtime's own price fetch both succeeded, and the rates are $0.30 / $1.20.

No decoder was rerun to produce grades. I read the rejected bytes only to confirm why they were rejected.

**Verdict:**
- **The collection is valid and correctly accounted for, but the fixed gate failed.** There were 5 first rejects (the limit is 1), 2 residual failures (the limit is 0), and two new failure types. No stop fired, nothing is UNKNOWN or terminal, and nothing was resent, regraded or relaunched.
- **The keyed contract as prepared is not adopted for Batch 2.** No fallback applies.

## The seven rejected replies

Every rejection is a genuine model-caused violation of the stated contract. None is a host fault or a misclassification.

| Slot | Attempt | Code | What MiniMax wrote |
|---|---|---|---|
| 02 (EN) | first and E8 | `level_type` | `"level":"4"`, a string instead of a bare integer |
| 03 (ZH) | first | `conflict_variant` | the conflict key misspelled as `inpatibility` (this reply also omitted `opposition` on o3) |
| 12 (ZH) | first and E8 | `observation_fields` | `opposition` omitted on a `supported` row |
| 14 (ZH) | first | `observation_fields` | `opposition` omitted on three `supported` rows |
| 15 (EN) | first | `observation_fields` | `opposition` omitted on a `supported` row |

The 22 accepted replies contain no omission and no string level.

Two of the failure modes trace back to our own instruction text:
1. **The template we send shows the level in quotes.** `structural_example` renders the level placeholder as a JSON string: `"level":"<final integer or null, determined from the unchanged ladder>"`. I confirmed that text on the sent wire. Slot 02 copied the quotes on both of its identical attempts. The instruction does say "numeric level", but the template contradicts it. Only the keyed path has this placeholder; the Google flat path does not.
2. **Empty `opposition` arrays are dropped.** This is the dominant failure: 4 of the 7 rejects, plus a latent case in slot 03. It happens only on `supported` rows, where `opposition` is necessarily `[]`. The instruction tells the model that critical `evidence` is "always an array … including []", but it says nothing equivalent for `support`/`opposition`.

The misspelled key is a one-off token glitch, and the E8 recovered it.

## Gate, controls and protection

- **Collection.** 24/24 first attempts, 29 physical attempts, 22 accepted and numeric, 2 missing, 0 terminal.
- **First rejects by stratum.** 3/13 round-1 rejects, 2/4 round-3 rejects, 0/7 controls. These are deliberately selected challenge counts, not a population rate.
- **Controls.** All 7 were accepted and match their saved levels exactly (six 4→4, one 2→2). This is descriptive only.
- **Protection.** The book holds $2.361215: known cost $0.714333 plus 19 unused E8 reserves of $0.086678 each, which is $1.646882. The full ceiling of **$4.160544 stays protected** until a separately reviewed release, so:
  - the aggregate protected base is 275.643124 + 4.160544 = **$279.803668**;
  - uncommitted under the unchanged $300 cap is **$20.196332**.

  **Any later freeze must start from $279.803668.** The round-3 release of $68.305098 is still unapplied.

## What this means for Batch 2

On this sample, MiniMax ended with 2 slots out of 24 lost after its one resend. If anything like that rate held, Batch 2 would hit the E7 stop and the coverage pause well before 504 reviews. So the problem has to be fixed rather than tolerated.

Both main failure modes are narrow format issues with a clear cause, and both can be fixed in the instruction text without any decoder leniency.

## Recommendation: a format-only contract revision 2 and a new bounded measurement

This is the owner's decision. My recommendation is the first of the listed options.

1. **Instruction and template.**
   - Render the level slot so that it is not a JSON string, and do not anchor a number. One way: leave `level` out of the JSON template and state separately that it is a bare integer 0–4, such as `3` and never `"3"`, or `null`.
   - Add the missing sentence in both EN and ZH: `support` and `opposition` are always present in every observation value, as `[]` when empty. This mirrors the existing critical `evidence` sentence.
2. **Leave the meaning alone.** No other wording changes, and the semantic rubric text stays identical across both judges. These are format-contract sentences, the same kind of text the keyed contract already carries. They do not rephrase the task for one model.
3. **No decoder leniency.** Do not default missing arrays and do not coerce string levels. Either would be repair, which the contract rules out. The decoder, the error codes and the E8 rule stay as they are, and the Google flat path is untouched.
4. **New measurement.**
   - Use a new write-once revision-2 destination. Revision 1 stays as consumed history.
   - Use the same 24 inputs and the same pre-registered gate, under a ceiling of at most $4.160544. That would make the aggregate protection $283.964212 and leave $16.035788 uncommitted under the $300 cap.
   - It needs a fresh price check, its own Claude review and its own owner go with a yes/no balance confirmation.
5. **Fold in the launcher fixes from my last review.**
   - Do every free check, including the public price fetch, before consuming the go.
   - Check price expiry before `claim`.
   - Write the capture hash in the same transaction as settlement.
   - Bound the go message's age.

If revision 2 also fails its gate, the next decision is between Google-only judging and stopping or deferring Batch 2. I would not amend E7 or the missingness rules. At this residual rate, that would just move the losses into the reported results.

## Next

1. The owner chooses an option.
2. If it is revision 2: Codex prepares it offline (contract, tests, re-prepared plan, launcher), with no paid call. Claude reviews.
3. The owner gives a separate paid go, confirming yes/no that the MiniMax balance is enough.
4. After that, the contract decision, then the Batch 2 unit pinning, freeze, final re-quote and owner go.
