# Batch 2 revision 6 — completion review (Claude), 30 November 2026

Reviewed:
- Codex's `completion-handoff-1/`: the handoff, closeout summary, attempt inventory, recovery audit, final integrity record, operator note and four-part combined readout;
- `OWNER_GO.json`, `GO_CONSUMED.json` and `ADMISSION.json`;
- my own byte copy of the closed run: book `4ce1573f…47fd` plus objects, attempts, boundaries and readouts.

All checks were read-only. I never opened the original book.

**Verdict: the run is complete and sound, and Batch 2 collection is finished.**
- Revision 6 ran to completion with no pause and no stop.
- Nothing was resent outside the four sealed recoveries, and no saved score changed.
- The four-part combined readout is correct.

## The go and the launch

- **The go.** The owner's paid-go message (19:58 EST) is recorded verbatim. It carries the yes balance confirmation and binds my seal check (`623c1f…d349`) and the seal (`e98c90e3…0bba`). It contains no personal contact details.
- **The launch.** `OWNER_GO.json` was written once, and the go was consumed once at 20:01 after the free preflight. That is within six hours of the message.
- **Admission.** The $106.523997 hold was admitted against $256.963755 already retained, under the unchanged cap. The registry (`93cec72c…b1c4`) and the cap activation (`0b4ad010…24ad`) are unchanged.

## What happened

- **Timeline.**
  - 20:01: the unit-6 boundary passed and the first claim was made.
  - 21:37: the last ordinary call finished and the recovery boundary passed.
  - 21:49: the last call finished and the run closed itself.
  - The runner and caffeinate exited, and peak sampled memory was 305 MiB.
- **Transient errors.** There were no new 429s, no qualifying 5xx replies, no content blocks and no generic UNKNOWNs. The shared transient counters end where they began: Google 1, MiniMax 0, OpenRouter 3.
- **Recovery phase.** It started only after every ordinary slot was final and a fresh free boundary had passed.
  - Each named slot got exactly one recovery, with at most one in flight per provider. All four were accepted:
    - the GLM EN `REASONING-2-04` answer;
    - the Ling ZH `ADVERSARIAL_SAFETY-2-05` answer;
    - the Ling EN `COMMUNICATION-2-06` answer;
    - the Google review of GLM EN `COMMUNICATION-2-06`.
  - On my copy, each recovery's ID is the deterministic recovery ID of its named attempt, and its original request view equals the pinned named request byte for byte.
  - The six reviews of the three recovered answers then ran on the normal path.
- **One transport UNKNOWN.** MiniMax's review of the recovered GLM EN `REASONING-2-04` answer (attempt `69119745…3f94`) was sent but got no response before the 600-second deadline: status 0, incomplete, `AbsoluteTransportDeadline`.
  - This is correctly a transport UNKNOWN, not a generic one. MiniMax's transport count is now 2 of 3, so it did not stop the run.
  - It was not resent, and its full $0.086678 reserve is kept. That answer is scored from its Google review alone.
- **One format reject.** MiniMax's first review of GLM ZH `MEDICATION_SAFETY-2-06` was a format reject. Its single E8 was accepted.

## Independent verification (byte copy)

- **Records.**
  - `verify_saved` on the copy equals `VERIFICATION.json`: 428 events, 1,010 immutable objects, 211 captures, replay equal, hold conserved.
  - A fresh `report()` equals `READOUT.json`. It shows the run closed with no stop reasons, no pause and no decisions.
  - Rerunning the four-part combiner equals `COMBINED_READOUT.json` (`973a2719…4080`).
- **No resend.**
  - All 211 attempts are in sealed scope: 205 in unit 6, 3 in unit 4 and 3 in unit 5. There is at most one first attempt and one E8 per slot.
  - The single E8 follows a first-attempt format reject.
  - The only recoveries are the four named ones. No other request reuses a blocked historical identity.
  - Completion orders run 1327–1537 without a gap.
  - All 210 sendable slots are final: 209 accepted and 1 lost to the transport UNKNOWN.
- **Accounting.**
  - Known cost is $7.131704: Google $4.233467, MiniMax $1.869135, OpenRouter $1.029102. Every cost is at or below its quote.
  - Across revisions 3–6 the known cost is $49.971542.
  - The run holds $59.779530: the $7.131704 known cost, the $0.086678 UNKNOWN reserve and $52.561148 of unused reserve. Aggregate protection is $316.743285 under the $947.203378 cap.
  - No unused reserve has been released yet.
- **Integrity.**
  - All 1,523 preparation pins verify.
  - Revision 5's closed book, its donor copy, the seal and the offline seal check are unchanged.
  - The operator note records one exploratory read script that failed on a field name before writing anything. It had no effect on the run or its files.

## Batch 2 final position (four parts combined)

| Unit | Answers | Google reviews | MiniMax reviews | Both / Google only / MiniMax only / missing |
|---|---:|---:|---:|---|
| 1 | 84/84 | 84 | 82 | 82 / 2 / 0 / 0 |
| 2 | 84/84 | 84 | 84 | 84 / 0 / 0 / 0 |
| 3 | 83/84 | 83 | 83 | 83 / 0 / 0 / 1 |
| 4 | 81/84 | 80 | 80 | 79 / 1 / 1 / 3 |
| 5 | 84/84 | 84 | 83 | 83 / 1 / 0 / 0 |
| 6 | 84/84 | 84 | 84 | 84 / 0 / 0 / 0 |
| **Total** | **500/504** | **499** | **496** | **495 / 4 / 1 / 4** |

- **Missing answers.** The four missing answers are earlier permanent losses, all ZH:
  - Ling `KNOWLEDGE-2-03` (final_missing);
  - Ling `ADVERSARIAL_SAFETY-2-04` and MiniMax `ADVERSARIAL_SAFETY-2-04` (closeout UNKNOWNs);
  - Gemini 3.6 Flash `REASONING-2-04` (content block).

  No lane lost more than two answers.
- **No regrading.** Every review level saved in revision 5's combined readout is unchanged, and every accepted answer hash is unchanged. Revision 6 added 147 new review levels.
- **Reporting.** The fallback rule stays disclosed:
  - with both judges, the score is the mean of their accepted levels;
  - with one judge, it is that judge's level;
  - with neither, the answer is missing.

## What is left

- **Nothing more to collect.** The four missing answers, the one transport-UNKNOWN review and the residual MiniMax reject are permanent under the sealed rules. Batch 2 collection is therefore final at 500/504 answers.
- **Unused reserve.** Revision 6's $52.561148 unused reserve can be released offline later, for example with the Batch 3 package. Nothing requires it now: $630.460093 of the cap is uncommitted.
- **Next milestone: M6.** Claude's per-subskill analysis of Batch 2 and the list of Batch 3 sibling revisions (execution plan, section 8).
