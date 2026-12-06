# Keyed MiniMax revision 2 readout review (Claude), 29 November 2026

Reviewed:
- `work/broader-bank-v2/m5-engineering/revision-2/`: `OWNER_GO.json`, `launch/`, `launch-preflight/`, `execution/remeasure/` (all 31 attempt directories, `READOUT.json`, `VERIFICATION.json`) and all of `readout-handoff/`;
- the saved round-1 and round-3 format summaries, for comparison.

Independent checks I ran, all read-only:
- **Hashes.** These match the handoff:
  - `OWNER_GO.json` `293e2723…08b0`;
  - `READOUT.json` `fc789c83…f60f9`;
  - `VERIFICATION.json` `0ae7edf8…e0fe`;
  - `book.sqlite` `d351f8bd…f4`.
- **Pins.** All 388 revision-2 pins and all 236 revision-1 pins still verify. The revision-1 book and my revision-2 sign-off are unchanged.
- **Go record.** The owner message carries no personal contact details. The preflight passed before the go was consumed.
- **Replies.** I decoded all 31 captures. Every `raw_sha256` and every extracted-reply hash matches `ATTEMPTS.json`, and all finished with `stop`.
- **Cost.** I recomputed the conservative costs from saved usage. They total **$0.758855**, with no mismatch.
- **E8 resends.** All seven differ from their first attempts only in `id` and `replacement_of`.
- **Arithmetic.**
  - Held 2.232381 = 0.758855 + 17 × 0.086678 (1.473526).
  - Margin 4.160544 − 2.232381 = 1.928163.
  - Protected base 279.803668 + 4.160544 = **283.964212**, leaving **16.035788** uncommitted under $300.

No decoder was rerun to produce grades. I parsed the rejected bytes only to confirm why each was rejected.

**Verdict:**
- **The collection is valid and correctly accounted for, but the fixed gate failed again.** There were 7 first rejects (the limit is 1), 3 residual failures (the limit is 0), and new failure types `json_envelope` and `top_fields`. Nothing is UNKNOWN or terminal, and nothing was resent, regraded or relaunched.
- **The keyed MiniMax contract is not adopted.**

## Why the replies were rejected

All 10 rejected replies are genuine model-caused violations, correctly classified.

| Cause | Replies | Detail |
|---|---|---|
| Level written after the object was already closed | 5 (`json_envelope`: slots 05, 11, 13, 14 ×2) | Each reply copies the template's ending, `…"rationale":"…"}`, and then appends `,"level":N}` outside the object |
| Level left out entirely | 3 (`top_fields`: slot 12 E8, slot 23 ×2) | The reply follows the template exactly, and the template has no level |
| `opposition` omitted on a `supported` row | 2 (slot 12, first and E8) | The same pattern as revision 1 |
| `conflicted` state without its `conflict` object | 1 (slot 15 first) | A model error unrelated to the revision |

(Slot 12's E8 had two faults at once: no level and an omitted `opposition`.)

**8 of the 10 rejected replies come from the template change itself, which I recommended.** I suggested leaving `level` out of the JSON template and stating it separately. The model followed the template rather than the separate sentence. That was the wrong design, and I own it.

The two other edits worked as intended. String levels are gone; slot 02, which failed twice in revision 1, was accepted first time. Omitted empty arrays fell from 5 replies to 2.

**But even a perfect level fix would not have passed this run.** The failures not caused by the template still give 2 first rejects and 1 residual failure (slot 12), and both exceed the gate. The level fix only helps once the residual MiniMax rate is low enough.

## Controls and history

- **Controls.** 6 of the 7 were accepted, and 4 of those 6 match their saved level. Slot 20 went 4→2, slot 24 went 2→4, and slot 23 is missing. In revision 1, all 7 matched exactly. The semantic text was identical in both runs; only the format sentences differed. Agreement stays descriptive and is not part of the gate. Even so, two-level swings on unchanged inputs are worth knowing when choosing a judge.
- **Saved history on the original flat format.**
  - Google: **0 first rejects in 140 first attempts** (118 in round 1, 22 in round 3), with 0 residual failures.
  - MiniMax: 17 first rejects in 141 (about 12%), with 4 residual failures. That history is why the keyed contract was tried.
  - Google did have two provider content blocks and one transport UNKNOWN across those rounds. The existing transport and content-block rules cover these.

## Recommendation: Google-only judging for Batch 2

This is the owner's decision, between the two options my last readout review pre-stated. I recommend Google-only.
- **Don't try another MiniMax revision.**
  - The failures not caused by the template already fail the gate on their own.
  - A further revision would mean tuning the prompt to the same 24 inputs. The project's rules exist to prevent that.
  - A gate requiring ≤1 reject in 24 is passed only about a third of the time at an 8% underlying rate.
- **A different second judge isn't a quick path.** It would need its own pilot, and the difficulty pilots have ended.
- **What the amendment must cover:**
  - **Batch 2 is reported as single-judge.** It has no inter-judge agreement measure. Any comparison with the pilot rounds uses only the Google figures from those rounds, and the limitation is stated in the readout and, later, in the deck.
  - **The Google flat path, its decoder, E8 and every stop rule stay unchanged.** The stop rules are E7, the coverage pause at the fourth loss of 36 per lane, three transport UNKNOWNs per provider, the three-unit checkpoint and the 1.5× forecast stop.
  - **Fresh bounds and a re-quote** for 504 Google reviews plus 504 E8 reserves and the candidate answers, starting from the **$283.964212** protected base. The active cap stays $300 until the freeze and the paid go.
  - **Unit membership is pinned at the freeze.**
  - **The revision-2 launcher fixes carry over**, and the empty-final policy is decided explicitly.
  - **Releases stay proposals only.** These are the round-3 release of $68.305098 and the unused parts of the two measurement ceilings. None is applied.
- **Stopping or deferring Batch 2** remains a valid choice and costs nothing further.

## Next

1. The owner chooses Google-only judging, or stopping or deferring Batch 2.
2. If Google-only: Codex prepares the amendment and the Batch 2 freeze package offline, with no paid call. Claude reviews.
3. The final re-quote, then the owner's Batch 2 go with yes/no balance minima.
