# Batch 3 revision 2 package, HT2b revision 1 and blind packet — Claude review, 4 December 2026

Reviewed:
- **Part A:** `work/broader-bank-v2/m8-batch3-continuation-r2/` and `companions/bank_v2_batch3_r2/`;
- **Part B:** `hard-track/ht2b-v1/` revision 1, `hard-track/blind-packet-v1/` and `hard-track/blind-map-v1/`.

All checks were read-only, on byte copies where a book was involved. With network calls blocked:
- r2 tests: 13 of 13 pass;
- the sealed M8 suite: 67 of 67 pass, so M8 is unchanged;
- `test_packet`: 5 of 5; `test_ht2b`: 15 of 15; `test_ht2b_r1`: 3 of 3; `test_ht2a`: 8 of 8; `test_ht1`: 9 of 9.

The adapters, both Batch 3 packages, the hard track, `docs/`, the live registry and the revision-6 book are byte-identical before and after.

## Part A — Batch 3 revision 2

**Verdict: pass with two required changes.** The design implements option 1 as decided, and the release and carry-forward reconcile exactly.

### What holds up
- **Owner record.** `OWNER_INSTRUCTION.json` carries the decision verbatim. It binds the stop-1 handoff (`1dd13658…d223`) and my stop review (`9cf347e6…83d`). It authorizes no release, seal or paid call, and has no contact details.
- **Plan.**
  - All 1,512 slots are field-identical to the sealed M8 plan. Only continuation metadata is added.
  - The main phase is 360 answers and 724 reviews, with no Ling.
  - The Ling phase is 70 answers (60 ordinary plus 10 named) and 140 reviews, all on Ling answers.
  - The four prepared MiniMax review requests are field-for-field what the sealed M8 runtime would have built from the closed book.
- **Carry-forward.**
  - History equals the closed book's 225 attempts field for field, with completion order resuming at 226.
  - All 72 inlined accepted answers equal their CAS objects.
  - Slot changes are exactly:
    - 1,264 closeout losses reset to pending;
    - 10 Ling slots back to pending recovery;
    - their 20 reviews back to waiting.
  - The two `final_missing` slots and their four reviews stay lost.
  - Every route's cooldown starts at 0.
  - `donor-copy/` is byte-identical to the closed run.
- **Runtime.**
  - These modules are byte-identical to M8: transport, storage, scoring, prices, credit, journal and the copy monitor.
  - **Cooldowns and limits.** Cooldowns and transient counters are keyed by route: model for OpenRouter, provider for Google and MiniMax. There is still one call in flight per provider stream.
    - A 10th transient reply on any route except Ling stops the run.
    - Ling's 10th marks the remaining Ling answers lost with reason `provider_failure:ling_transient_limit`. Reviews of accepted Ling answers still drain, and the coverage pause is lifted only for Ling's lanes during that drain.
  - **Phase order.**
    - Ling is ineligible during the main phase.
    - `begin_ling` requires the main phase, including its recovery phase, to be final, drained and free of stops, plus a fresh free boundary.
    - A main phase with nothing to recover still opens its recovery boundary first, so the handover cannot stall.
  - **Unit-3 checkpoint.** It counts main-phase units only, so it fires once.
  - **Recovery limits.** The named recoveries are checked separately (at most 10). The dynamic pools are checked per route (at most 9 each).
- **Source pins.** All 2,666 verify, including all 1,130 M8 pins with unchanged hashes. The bindings are unchanged (`496700b4…`). This covers the family, candidate-request, unit and owner-instruction checks dropped from launch preflight, because those files' bytes are pinned to what the M8 seal verified.
- **Release, recomputed from the closed book.**
  - 1,288 never-sent first positions, 1,007 unused E8 positions and 27 unused pool positions: 2,322 rows totalling **$685.469313**.
  - The rows match by slot, position and amount.
  - No attempted position is released.
  - The retained amount is $7.276624 of cost plus $0.355600 of transient reserves.
  - The proposal revision only added registry metadata.
- **Budget.**

  | Item | USD |
  |---|---:|
  | Retained after release | 271.814361 |
  | New hold: ordinary 612.913984 + named 13.364760 + pools 12.181536 | 638.460280 |
  | Aggregate after admission | 910.274641 |
  | Headroom under $1,050 | 139.725359 |

  - Owner go minima: **Google $508.38, MiniMax $81.22**. OpenRouter's $48.87 is information only.

### Required changes

1. **Label missing answers by cause. This corrects my stop review.** My sentence "Ling's missing Batch 3 answers are provider failures" was too broad. `PERMANENT_MISSING.json` and `report()` currently label both stop-1 `final_missing` slots "provider_failure", but only one was.
   - `TRIAGE-3-01-m6-en`: **provider stream error** (`finish_reason: error`, no content, OpenRouter billed $0).
   - `KNOWLEDGE-3-01-m6-en`: **no final answer within the token limit** (`finish_reason: length` after 16,384 reasoning tokens). This is model output, not a provider failure.
   - **In `report()`:**
     - Losses from the Ling transient limit, or from a failed transient recovery on any route, are provider failures.
     - The two historical slots carry the labels above.
     - Any other `final_missing` is "no final answer", not attributed to the provider.
   - **Disclosure text:** "Missing answers are excluded from scores, never scored zero; each is labelled by its recorded cause."
   - Update `AMENDMENT.md` to match.
   - This changes reporting labels only, not classification or scoring.
2. **Carry the sealed M8 tests over to r2.** Thirteen modules changed, but only the 13 new tests run against them. The M8 suite (67 executions) still runs only against M8.
   - Port the M8 test modules to r2, changing only the fixtures and expectations the amendment changes. List each changed expectation with its reason.
   - **If a ported test exposes a runtime defect** needing a code change beyond change 1, stop and report before any release or re-quote.

### Recommendation (not required)
- Restore the M8 launch-time cross-checks in `verify_preparation`:
  - family bytes against `INPUTS.json`;
  - the family compilation binding;
  - per-slot unit assignment;
  - candidate-request digests.

  They are currently implied by pins of identical bytes. Re-checking them costs nothing.

### Note for the owner
Ling's EN lane already has two lost answers. Under the existing coverage guard, a fourth lost Ling EN answer pauses the run for an owner decision. That loss could come from a failed recovery or another missing answer. It is a pause, not a stop, and it is expected behaviour.

## Part B — HT2b revision 1 and the blind packet

**HT2b revision 1: pass.**
- Only KNOWLEDGE-01 and KNOWLEDGE-03 changed, with the exact wording required. KNOWLEDGE-01 changed in EN and ZH, plus the applicability conditions and record pin; KNOWLEDGE-03 changed its F2 and askedness note.
- The other 10 families and all 12 reference and weak answers are byte-identical to `preparation-history/before-claude-r1/`.
- HT1 and HT2a are unchanged.

**Blind packet: pass. The packet may go to a clean solver.**
- **Contents.** Exactly 26 files and no hidden files:
  - `case-01.md` to `case-24.md`, each byte-equal to the current EN prompt of its mapped family, all 24 families once;
  - `INSTRUCTION.md`, equal to the shared candidate instruction in `INVARIANTS.json`, which is the text inside the real Batch 3 candidate requests;
  - `MANIFEST.json`, with hashes only.
- **Pairs.** Pair members are at positions 4/12, 5/23 and 7/15, never adjacent.
- **Leak scan.**
  - No family ID, category, hardness label, pair label, rubric or function term, answer text, URL or author note.
  - The five matches for "author" are "authorize" or "authority" in clinical text.
- **CG32 in case-21.** This is the convention sentence this review process required (R12). It is ordinary prompt content and not a key leak. I confirm Codex's interpretation.
- **Map.** The map, seed and receipts are outside the packet in `blind-map-v1/`, and the map hash is recorded.

**For the solve:** the clean session must see only the packet. Copy `blind-packet-v1/` to a folder **outside the repository** and open the new Codex session there, so it cannot read the map, keys or catalogue. The solver's decisions are saved and hashed in that folder before the authoring session compares them with the keys.

This review authorizes no release, re-quote, seal, go, launch, model call or blind solve.
