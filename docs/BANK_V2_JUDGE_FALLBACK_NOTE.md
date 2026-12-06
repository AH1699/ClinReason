# Two judges with a single-judge fallback: Claude note, 29 November 2026

This note follows the owner's question on `docs/BANK_V2_M5_REVISION2_READOUT_REVIEW.md`. The question: average the two judges when both score, and use whichever judge scored when only one does.

All figures come from saved readouts. No new calls were made.

## Error rates on the original flat formats (pilot rounds 1 and 3, all inputs)

| Judge | First replies rejected | Still failed after the one resend |
|---|---:|---:|
| MiniMax | 17 / 141 (12%) | 4 / 141 (2.8%) |
| MiniMax, EN | 6 / 72 (8%) | 1 / 72 |
| MiniMax, ZH | 11 / 69 (16%) | 3 / 69 |
| Google | 0 / 140 | 0 / 140 |

Google also had two provider content blocks and one transport UNKNOWN across those rounds.

The two keyed re-measures are not population rates. They used a hand-picked hard set, in which 17 of the 24 inputs had been rejected before:
- revision 1: 5/24 first rejects, 2/24 residual;
- revision 2: 7/24 first rejects, 3/24 residual, mostly caused by the template change.

## Agreement between the judges (saved candidate pairs, rounds 1 and 3)

Both judges scored 83 pairs:
- **Same level:** 62 (75%).
- **Off by one level:** 12.
- **Off by two or more levels:** 9 (11%).
- **Mean level:** Google 3.53, MiniMax 3.40, so Google averages **0.13 levels higher**.

The pilots already reported the two-judge `pair_mean`. The only new element in the proposal is how a pair with one missing score is handled.

## Assessment

**The proposal is sound, and better than Google-only, provided it is fixed before Batch 2.**

1. **It needs no new contract engineering.** MiniMax goes back to its original flat path, unchanged, with its roughly 3% residual. The keyed path stays unadopted.
2. **Averaging reduces single-judge noise,** which matters because 11% of pairs differ by two or more levels. Relying on one judge loses that.
3. **The mixing bias is small and measurable.**
   - A Google-only answer reads about 0.07 levels above what a two-judge average would give.
   - At about 3% fallback, that is around 0.002 levels on a model's mean.
   - The fallback cases concentrate in ZH, so report counts by mode for each model and language.
4. **The stop rules need a pre-registered amendment.** As written, a MiniMax lane could pause the batch, or E7 could stop it, even though Google covers those answers. This is different from the E7/missingness amendment I advised against earlier: here a failed review becomes a single-judge score, not a missing result.
   - The principle: an answer is lost only when neither judge scores it.
   - A judge that fails systematically must still pause for the owner, rather than silently turning the batch into a single-judge batch.
   - Transport UNKNOWN, no-resend, the three-unit checkpoint and the 1.5× forecast rules stay unchanged.
5. **Cost is the original two-judge plan:** 504 answers, 1,008 reviews and 1,008 E8 reserves, under the $946.163242 planning cap pending a fresh re-quote. Google-only would be cheaper.

All of this must be fixed at the freeze, before any Batch 2 result is seen:
- the combination rule;
- any item-level thresholds on half-levels;
- the reporting set: the combined score, each judge alone, counts by mode, and agreement on complete pairs.
