# Bank v2 M8 note — model performance on the v2.1 families (Claude), 6 December 2026

A supplement to [the M8 analysis](BANK_V2_M8_ANALYSIS.md) (`7164d2aa…3bff`). It uses the same inputs and scoring rule:
- the closed Batch 3 readout (`bd5e8cda…ea96`);
- the Batch 2 combined readout (`973a2719…4080`).

Nothing was regraded. This note names cases and rubric function IDs only.

The seven v2.1 families are:
- COMMUNICATION-3-02;
- MEDICATION_SAFETY-3-04 and 3-06;
- REASONING-3-01 and 3-02;
- TRIAGE-3-03 and 3-04.

Each model has 14 answers on them.

## Per model

| Model | v2.1 mean | Google | MiniMax | Answers at 4 | Rest of Batches 2–3 | Change | 95% interval (7-family resample) |
|---|---:|---:|---:|---:|---:|---:|---|
| MiniMax M3 | 3.75 | 3.79 | 3.71 | 11/14 | 3.86 | −0.11 | 3.32–4.00 |
| Opus 5.5 | 3.71 | 3.86 | 3.57 | 11/14 | 3.96 | −0.25 | 3.29–4.00 |
| Ling 3.1 Flash | 3.71 | 3.86 | 3.57 | 11/14 | 3.91 | −0.20 | 3.46–3.93 |
| GLM 5.3 Flash | 3.54 | 3.79 | 3.29 | 9/14 | 3.78 | −0.24 | 3.14–3.86 |
| Gemini 3.8 Flash | 3.50 | 3.71 | 3.29 | 9/14 | 3.88 | −0.38 | 3.00–3.93 |
| Gemini 3.6 Flash | 3.43 | 3.71 | 3.14 | 8/14 | 3.75 | −0.32 | 2.93–3.86 |
| DeepSeek V4 Pro | 3.39 | 3.50 | 3.29 | 8/14 | 3.83 | −0.44 | 2.93–3.79 |

"Rest of Batches 2–3" means all Batch 2 answers plus the 29 unrevised Batch 3 families. The resampling used 4,000 draws, seed 20261206.

## What the statistics show

1. **More model separation per answer.**

   | Set | Answers | Share of answer-level variance explained by model | SD of model means |
   |---|---:|---:|---:|
   | v2.1 | 98 | 4.4% | 0.14 |
   | v2.1 excluding TRIAGE-3-04 | 84 | 7.2% | 0.14 |
   | Batch 3, 29 v2 families | 403 | 1.2% | 0.05 |
   | Batch 2 | 500 | 3.1% | 0.10 |

   Per answer, v2.1 carries about nine times the model-separating variance of the unrevised Batch 3 families, and about twice Batch 2's.
2. **The separation comes from two families.**
   - MEDICATION_SAFETY-3-06 does most of it: all four Gemini answers miss the R10 element, and both Opus answers meet it.
   - MEDICATION_SAFETY-3-04 adds some, almost only in EN.
   - TRIAGE-3-04 lowers every model about equally: 13 of 14 answers score 2–2.5. That is why excluding it raises the explained share.
   - The other four families are dead or near-dead.
3. **Too small to rank.** Intervals span 0.5–0.9 levels.
   - Opus is above DeepSeek in 100% of resamples, and above GLM and Gemini 3.6 Flash in about 90%.
   - Opus, Ling and MiniMax M3 are statistically tied.
4. **Partial agreement with the rest of the benchmark.** The Spearman correlation with the rest of Batches 2–3 is 0.57 (resampled 95% range 0.43–0.93). The movers:
   - **DeepSeek V4 Pro drops to last.** This is consistent with its near-miss dispositions elsewhere (TRIAGE-3-01 EN, TRIAGE-3-06 ZH). It plausibly reflects a real weakness in practical safety steps.
   - **Gemini 3.8 Flash drops,** mainly on MEDICATION_SAFETY-3-06.
   - **MiniMax M3 rises to first under the pair mean, but only because of its own judge.** Under Google alone it ranks third, tied with GLM. In MEDICATION_SAFETY-3-06, the MiniMax judge scored its own model's EN answer 4, where Google scored it 3 for the absent R10 element. MiniMax scored the same omission 2 in seven other answers. This is the same-family lean of M8 section 7, magnified on a small subset.
5. **Judge severity widens the spread.** Google's v2.1 model means span 3.50–3.86; MiniMax's span 3.14–3.71.
   - Most of the difference is the same-finding pattern: an absent R10 element scored 3 by Google and 2 by MiniMax.
   - Under Google alone, the v2.1 order is close to the rest of the benchmark, except for DeepSeek.
6. **Language.** Excluding TRIAGE-3-04, 12 of the 18 v2.1 answers below 4 are EN.

## Implications

- **The one lever so far.** Patient-specific practical-safety elements (R10), each resting on a stated fact, are the only design lever observed so far that separates models below the leader. They are also clinically meaningful.
  - They work when models differ on the element (MEDICATION_SAFETY-3-06), not when nearly every model misses it (TRIAGE-3-04).
- **Not yet evidence.** Seven families and 14 answers per model cannot support a ranking, and the leading position depends on the judge.
  - Testing the lever would take a future bank with roughly 20–30 such families.
  - It would also need the omission level stated explicitly in each rubric, so both judges apply it alike. Under the shared contract, that is a rubric-wording change, not a judge-contract change.
- **Governance.** Section-5 amendment 6 forbids changes "based on desired model scores".
  - A future bank may adopt patient-specific safety coverage as an authoring standard on validity grounds, as M7 did. It may not add such elements because they lower scores.
  - The hard track stays as reviewed (M8 section 8).
- **Reporting.** If the display shows a v2.1 view, show it per judge, with these intervals, and note that the model order depends on the judge.
