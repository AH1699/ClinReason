# Current: Batch 3 revision 3 completed — 6 December 2026

[Completion handoff](work/broader-bank-v2/m8-batch3-continuation-r3/completion-handoff/HANDOFF.md) · [Summary](work/broader-bank-v2/m8-batch3-continuation-r3/completion-handoff/SUMMARY.json) · [Independent verification](work/broader-bank-v2/m8-batch3-continuation-r3/completion-handoff/INDEPENDENT_VERIFICATION.json) · [Saved readout](work/broader-bank-v2/m8-batch3-continuation-r3/execution/batch3-r3/READOUT.json).

The owner-authorized unit-3 resume was validated on a byte copy and placed atomically. The same live process completed main units 4–6, Ling collection and the sealed recovery phase, then closed normally. Both processes exited. No further pause or hard stop occurred.

Combined collection: **501/504 answers, 1,000/1,008 accepted reviews**. Modes: **499 both, 2 Google-only, 3 missing, 0 pending**. All **10 named Ling recoveries succeeded**. Revision 3 had no new UNKNOWN, transient reply or content block. OpenRouter advisory warnings: **none**. Missingness labels, per-judge results and v2.1 sensitivity remain in the saved readout.

Known revision-3 cost **$40.245262**, all Batch 3 parts **$49.892036**. Closed current hold **$314.431728**; aggregate protection **$588.770009 / $1,050**. Independent byte-copy verification reproduced both closeout receipts and confirmed all **4,188 pins**. No release, cap change, regrading, commit or push occurred.

## Next work

Stop for Claude's completion review and Batch 3 analysis. No continuation, resend, release, new go or HT3 work has started. The existing reviews and earlier pause handoff remain history.

---

## Preserved preceding status — historical

# Current: Batch 3 revision 3 paused at unit 3 — 6 December 2026

[Checkpoint handoff](work/broader-bank-v2/m8-batch3-continuation-r3/checkpoint-3-units/HANDOFF.md) · [Summary](work/broader-bank-v2/m8-batch3-continuation-r3/checkpoint-3-units/CHECKPOINT_SUMMARY.json) · [Saved pause/readout](work/broader-bank-v2/m8-batch3-continuation-r3/checkpoint-3-units/PAUSE_WITH_READOUT.json).

The single detached run reached **three_unit_collection_validity_review_required** after main units 1–3. It is paused and open; Python **80718** and caffeinate **80719** remain alive. The copy-only monitor stopped. No decision file was placed, and no unit 4 or Ling work began.

Revision 3: **366 attempts, 107 accepted answers, 250 accepted reviews**; eight first format rejects received their single E8, seven recovered and one remained missing. No new UNKNOWN, transient reply or content block. Combined: **215/504 answers, 429/1,008 reviews**, with 214 both, one Google-only, three missing and 286 pending. OpenRouter warnings: **none**.

Known current cost **$11.976670**; current hold **$514.768618**; aggregate protection **$789.106899 / $1,050**. All 4,188 pins still match. No release, cap change, regrading, commit or push occurred during the run.

## Next work

Stop for Claude's checkpoint review and an explicit owner resume/stop decision. Canonical pause **0d6d553529e890010c72f0828ecc97497845051d71ba000e17ab03b0349dd31e**. Never place a decision automatically, relaunch, or touch pinned files. HT3 remains on hold while the run is live. Exact plan/go bindings and required checkpoint attestations are in the handoff.

---

## Preserved preceding status — historical

# Current: Batch 3 revision 3 running — 6 December 2026

[Start confirmation](work/broader-bank-v2/m8-batch3-continuation-r3/detached/start-attempt-1/START_CONFIRMED.json) · [Owner go](work/broader-bank-v2/m8-batch3-continuation-r3/OWNER_GO.json).

The single detached launch is running under the owner's paid go, SHA-256 **993f67b0d028bd95f32ee67afbd1b967df094503b9870ed3b49f2c51ace10329**, actual app-exposed arrival Unix time **1796533244**. Claude's seal check (1262ecb5…fb9c0) verifies. All 4,188 source pins match.

Wrapper/Python PID **80718**, caffeinate PID **80719**; double fork/setsid, stdin /dev/null and redirected log. AC power, lid open, memory >=30% and both shared writer locks passed. Fresh admission and main unit-2 boundary passed, go consumed and calls started. Admission memory **36%**. OpenRouter **$50.994886**, no warnings at admission or unit 2; advisory only.

## Next work

Monitor only with companions.bank_v2_batch3_r3.monitor_copy, runner first, caffeinate second, every 60 seconds, one scratch copy outside execution. Stop and report at unit 3, any pause/stop, process death or completion; report any main-to-Ling handover. Never place an owner decision or restart. No pinned file edits, HT3, commit or push while live. No regrading or unsealed resend.

---

## Preserved preceding status — historical

# Current: reviewed checkpoint pushed; Batch 3 revision 3 sealed — 5 December 2026

[Push confirmation](work/git-checkpoint-v1/HANDOFF.md) · [Revision-3 seal handoff](work/broader-bank-v2/m8-batch3-continuation-r3/HANDOFF.md) · [Future go materials, no authority](work/broader-bank-v2/m8-batch3-continuation-r3/GO_MATERIALS.md).

Part A: **0d46804fa2b07bb8a71729e71d76662d01ef26ac** is pushed and confirmed on origin/codex/beta-offline-workflow. Same parent; exact four-path removal from 5aeaab7. Original checkpoint retained under a local-only tag. No force, tags, main update or revision-3 work was pushed.

Part B: the two reviewed fixes pass the single **105/105 socket-blocked gate**. Failed receipts are preserved. The **2,136-unit / $616.933088 release** was applied once and independently reconciled on byte copies, retaining $2.523920 of donor cost/UNKNOWN protection. Actual aggregate protection is **$274.338281** under unchanged $1,050. The one free re-quote passed all 1,512 quotes/bounds. OpenRouter observed **$50.994886** versus $43.403426 hold, no warning (advisory).

Seal **bc90120d399edf9588ba91300cc16de608075771e627b5ba29cd4e09ebdbc4f0** binds 4,188 source pins. Offline seal check passed once. Proposed new hold $601.278384; conditional aggregate **$875.616665**, headroom $174.383335. Future owner minima: **Google $479.78 / MiniMax $78.10**. All go authority fields remain null; **no OWNER_GO or execution directory exists**. No model call, launch, regrading or additional resend. Hard track remains on hold.

## Next work

Stop for Claude's push confirmation and revision-3 seal check. A separate paid go is needed after review. Never repeat the consumed release, re-quote or seal. No further push is authorized.

---

## Preserved preceding status — historical

# Current: local Git checkpoint complete; Batch 3 r3 stopped at test gate — 5 December 2026

[Git checkpoint handoff](work/git-checkpoint-v1/HANDOFF.md) · [Revision-3 gate-stop handoff](work/broader-bank-v2/m8-batch3-continuation-r3/HANDOFF.md) · [Gate receipt](work/broader-bank-v2/m8-batch3-continuation-r3/freeze-path-receipts/TEST_GATE.json).

Part A made one local commit, **5aeaab712b6aa73a04ad633c341a0561d16d8a0f**, on codex/beta-offline-workflow: 5,123 files, with 53 content/large/credential paths held back and recorded in .git/info/exclude. Staged credential scan passed. No push.

Part B prepared the revision-3 continuation and local safety-block classifier/three-family guard. The single socket-blocked gate ran **105 tests: 101 passed, three errors and one failure**. Release tests expose mismatched proposal budget field names; a new reporting assertion incorrectly expects closed fallback pairs to stay finalized when never-sent second reviews return to pending. All 179 accepted review levels/hashes are retained. No fix or re-gate followed the failure.

**Stopped before release, re-quote or seal.** Actual protection remains **$891.271369 / $1,050**; the $616.933088 release and $601.278384 new hold are proposals only. No price/account fetch, paid call, go, execution or launch. Prior sealed files and Claude's docs remain unchanged; hard track remains on hold.

## Next work

Claude reviews the local checkpoint before any push, and the r3 package plus failed-gate blockers before any new correction/gate/release/re-quote/seal step. No automatic retry. The two handoffs are independent.

---

## Preserved preceding status — historical

# Current: Batch 3 revision 2 closed at UNKNOWN stop — 5 December 2026

[Stop handoff](work/broader-bank-v2/m8-batch3-continuation-r2/paid-run-stop-1/HANDOFF.md) · [Readout](work/broader-bank-v2/m8-batch3-continuation-r2/execution/batch3-r2/READOUT.json) · [Verification](work/broader-bank-v2/m8-batch3-continuation-r2/execution/batch3-r2/VERIFICATION.json).

The single paid launch closed during main unit 2 on `UNKNOWN_delivery_or_accounting`: Gemini 3.6 Flash ZH `KNOWLEDGE-3-02` returned complete HTTP 400, error code `safety`. The sealed classification stays UNKNOWN and its $0.153770 full reserve stays protected. Unit 3 and Ling were not reached; no resend or recovery occurred.

Revision 2: **36 accepted answers / 39 accepted reviews**, 76 attempts including the one UNKNOWN. Combined Batch 3: **108/504 answers / 179/1,008 reviews**; modes 84 both, 11 Google-only, 409 missing. Closeout verification passes. Python/caffeinate exited; copy-only monitor stopped. Known r2 cost **$2.370150**; aggregate protection **$891.271369 / $1,050**. OpenRouter warnings: **none** at admission and both boundaries. All 2,816 source pins match.

## Next work

**Stop for Claude's run-stop review and owner decision.** No restart, continuation, release, new go, regrading or push. Hard-track HT2 is complete; HT3 remains on hold. No owner pause decision was placed.

---

## Preserved preceding status — historical

# Current: Batch 3 revision 2 running — 5 December 2026

The owner paid go is recorded once in [OWNER_GO.json](work/broader-bank-v2/m8-batch3-continuation-r2/OWNER_GO.json), SHA-256 `6588c86d5a368655220d9ed3d35f1a3b41d3452e558232b0f8b65f62d0b40768`. Claude's seal check `docs/BANK_V2_M8_R2_SEAL_CHECK.md` verified. Actual app-exposed arrival Unix time: 1796528212 (seconds precision, unchanged).

One detached double-fork/setsid launch under caffeinate started. Wrapper/Python PID **75189**, caffeinate PID **75190**. AC power, lid open, memory ≥30%, no other writer and all 2,816 pins passed. Fresh preflight and the main unit-1 boundary passed; go consumed; calls started. [Start receipt](work/broader-bank-v2/m8-batch3-continuation-r2/detached/start-attempt-1/START_CONFIRMED.json). OpenRouter **$51.240804** versus **$48.865774** hold: no warning, advisory only.

Monitor with `companions.bank_v2_batch3_r2.monitor_copy` only, runner first, every 60 seconds, scratch outside execution. Stop at unit 3, any pause/stop, process death or completion; no automatic decision. No restart or extra resend. **Hard-track HT2 is complete per Claude's review; HT3 is on hold. No pinned files may change while this run is live.** No push.

---

## Preserved preceding status — historical

# Current handoff — 4 December 2026

Start at [STATUS.md](../STATUS.md). Both requested parts are complete and stopped for Claude: [Batch 3 r2 freeze](../work/broader-bank-v2/m8-batch3-continuation-r2/freeze-path-receipts/HANDOFF.md) and [hard-track blind comparison](../work/broader-bank-v2/hard-track/blind-solve-v1/HANDOFF.md). The release/re-quote/seal are consumed, no paid go/run exists, and the authoring comparison makes no material case/key change. All prior receipts and history remain in place.

---

## Preserved prior handoff

# Current: M8 sealed; HT2a revision 1 and HT2b ready for Claude — 3 December 2026

[Part A — M8 seal handoff](../work/broader-bank-v2/m8-batch3-freeze-v1/seal-attempt-1/HANDOFF.md) · [Part B — hard-track handoff](../work/broader-bank-v2/hard-track/ht2b-v1/HANDOFF.md) · [HT2a revision-1 check](../work/broader-bank-v2/hard-track/ht2a-v1/HANDOFF.md).

M8 records the owner amendment **“The openrouter balance check should never be a hard block”** verbatim, bound to the first failed re-quote and Claude's check. OpenRouter observations are now advisory at re-quote, admission, unit, recovery and resume boundaries; short/unavailable/expired observations warn in receipts, boundary records and reports. Price freshness and all other hard guards remain. Full holds and reply classification are unchanged; HTTP 402 remains generic UNKNOWN.

The **one authorized second free re-quote passed**, with all **1,512 quotes/bounds unchanged**. OpenRouter observed **$51.786984**, versus **$55.309941** full hold: advisory warning recorded, with unchanged scenario forecast **$23.489784**. Attempt 1's evidence is byte-preserved. No release was reapplied or cap changed. Retained protection stays **$264.182137**, full Batch 3 hold **$745.209423** (including recovery **$10.544751**), aggregate if admitted **$1,009.391560** under **$1,050**, leaving **$40.608440**.

**SEAL.json SHA-256 `1b5a69f374ef8bacc963ae62f54d41c97a86b7d19076ad224b4ab362bdb934d1`**. The single real-file offline seal check passed. Source-pinned preparation has **1,130 pins**. All **53 existing + nine new distinct native tests** pass with sockets blocked (67 executions including five imported duplicates). Go bindings are prepared with null authority fields; **no OWNER_GO.json or execution directory exists**. Future owner balance yes/no covers **Google $595.51 and MiniMax $94.40**, no competing spend and the recovery rule; OpenRouter is information only.

HT1 revision 1 is passed and unchanged. HT2a's three required fixes are applied with prior bytes/receipts preserved; the potassium pair is retained with rationale, and the conditional single-dose alternative is explicit. **Eight targeted tests**, validation and rendering pass. HT2b adds **12 bilingual Knowledge, Communication and Adversarial safety drafts**, completing all **24 authored matrix rows / three pairs / 21 clusters**. Full applicability, numeric references, record pins, source access limits and separate answers are included. **15 targeted tests**, final affected source/package checks, validation and rendering pass with sockets blocked. No blind solve or model call occurred. Claude should scrutinize the stated weak-answer/F2 boundaries; no clinical validity is asserted.

## Next work

**Stop for Claude's M8 seal check and hard-track review of both HT2a revision 1 and HT2b.** Paid Batch 3 launch needs a separate later go. This authoring session must not be the blind solver; the later key check requires a clean independent session under spec 5.2. No launch, model call, regrading, additional release, cap change or push occurred this turn. Batch 2 remains final.

---

## Preserved preceding status — historical

# Current: HT1 fixes / HT2a ready; M8 seal blocked by credit — 3 December 2026

[HT1 revision-1 handoff](../work/broader-bank-v2/hard-track/ht1-triage-v1/HANDOFF.md) · [HT2a authoring handoff](../work/broader-bank-v2/hard-track/ht2a-v1/HANDOFF.md) · [M8 seal-attempt handoff](../work/broader-bank-v2/m8-batch3-freeze-v1/seal-attempt-1/HANDOFF.md).

HT1’s two required changes are applied with prior bytes preserved. HT2a adds **four Medication-safety and four Reasoning families**, including both required pairs and two Reasoning H1 cases. They have bilingual prompts, applicability/source notes, numeric references and separate reference/weak answers. Emergency transfer is not the main graded action. The design matrix now has **12 authored / 12 proposed** rows. No blind solve or model call occurred. Validation, renders and **17 targeted authoring tests** pass.

M8 owner decision **“A, cap 1050, yes”** is recorded verbatim. The authorized **$52.561148 release (169 units) was applied once and independently reconciled on a registry byte copy**. Revision 6 retains **$7.218382**; aggregate protected is **$264.182137**. The new **$1,050** cap activation is applied; all earlier records remain history. The full Batch 3 hold with recovery is **$745.209423**, leaving **$40.608440** cap headroom if admitted. Nothing is admitted yet.

The Batch 3 native adapter is prepared and **53 targeted native tests pass with sockets blocked**. Original flat contracts/E8, CAS storage, historical identity blocking, all guards, strict units and unit-3 validity checkpoint remain. Batch 3 recovery is enabled under the owner amendment, with no historical exception carried over.

**Sealing stopped at the free OpenRouter credit guard.** Observed **$51.786984**, required **$55.309941**, shortfall **$3.522957**. Public prices/routes/settings passed; offline audit confirms all 1,512 quotes/bounds unchanged. `REQUOTE_FAILED.json` is preserved; no retry. No SEAL, OFFLINE_SEAL_CHECK, GO_BINDINGS, OWNER_GO or execution directory was created. The source-pinned execution preparation remains unsealed. Future owner balance minima: Google **$595.51**, MiniMax **$94.40**, OpenRouter **$55.31**, no competing spend.

## Next work

**Stop for Claude’s hard-track authoring review and M8 adapter/credit-failure review.** A later owner direction is needed for a new free check/seal attempt after sufficient OpenRouter headroom is available. Never reapply the release or reuse the failed attempt. No paid calls, launch, regrading, blind solve or push. Batch 2 collection remains final; Claude’s docs and sealed histories are unchanged.

---

## Preserved preceding status — historical

# Current: M8 preparation and HT1 Triage ready for Claude — 2 December 2026

[M8 Batch 3 handoff](../work/broader-bank-v2/m8-batch3-freeze-v1/HANDOFF.md) · [HT1 Triage handoff](../work/broader-bank-v2/hard-track/ht1-triage-v1/HANDOFF.md) · [HT1 24-row design matrix](../work/broader-bank-v2/hard-track/ht1-triage-v1/DESIGN_MATRIX.md).

The two owner-authorized unpaid tasks were completed in order. M8 copies **29 original v2 and seven signed-off v2.1 Batch 3 families**, with 504 candidate wires, 1,008 first-review bindings and 1,008 E8 reserves. Same candidates, original flat judges, settings and instruction; unit membership, Batch 3 guard scope, historical identity protection and v2.1 exclusion reporting are documented. The final reviewed revision-6 source lineage, including its classifier fix, is verified. No Batch 3 execution adapter is enabled.

**Budget needs an owner decision after Claude's review.** Base full hold is **$734.664672**, versus **$630.460093** headroom under the unchanged $947.203378 cap. Optional bounded transient recovery adds **$10.544751** and needs explicit Batch 3 approval. The proposed **$52.561148** revision-6 unused-reserve release alone does not close the gap. Release, staged-admission and cap options are documented; none applied. Current protection remains **$316.743285**. Public price/catalog GETs confirmed the frozen quotes; no account-changing call occurred.

HT1 contains **four new bilingual Triage drafts**: one H2 pair and two H1 cases, with four functions, narrow critical predicates, numeric references, source applicability, author notes and separate reference/weak answers. The matrix contains all 24 planned rows; **20 remain proposed, not authored**. Spec revision 3 is owner-approved with the 30% flagship weight. This authoring session did not perform the independent blind solve.

**20 distinct focused tests have passing latest results** (11 M8, nine HT1); 144 static judge-schema checks, family validation and HT1 rendering also pass. Initial failures/corrections remain preserved. Source access limits and clinical-validity risks are explicit. Final checks verified 749 M8 inventory files and 49 Claude-authored BANK_V2 documents unchanged. SQLite queries used only the byte copy outside execution.

## Next work

**Stop for Claude's review of both handoffs.** No M8 seal, go materials or launch, and no HT2 authoring yet. No model/candidate/judge calls, blind key solve, anchor checks, regrading, release application, registry write, cap change or push. Batch 2 remains final at 500/504 accepted answers and 995/1,008 accepted reviews; its closed runs and all sealed artifacts are history.

---

## Preserved preceding status — historical

# Current: Batch 2 collection final — awaiting Claude's M6 analysis

[Claude's passed completion review](../docs/BANK_V2_BATCH2_R6_COMPLETION_REVIEW.md) · [Final four-part readout](../work/broader-bank-v2/m5-batch2-continuation-r6/completion-handoff-1/COMBINED_READOUT.json) · [Completion handoff](../work/broader-bank-v2/m5-batch2-continuation-r6/completion-handoff-1/HANDOFF.md).

Claude's revision-6 completion review **passed**: the run is complete and sound, and the four-part combined readout is correct. Review SHA-256: **46b1a5807410965ee74209d5e2f60e9c4d04deef325483017ff5572dd917b670**.

**Owner decision: Batch 2 collection is final at 500/504 accepted answers and 995/1,008 accepted reviews.** Google has 499 accepted reviews and MiniMax 496. Modes remain **495 both / 4 Google-only / 1 MiniMax-only / 4 missing**, with no pending scores. The saved results, permanent missingness and disclosed fallback rule remain unchanged.

## Next work

**Stop and wait for Claude's M6 analysis.** The owner prohibits any continuation, resend, release, new go or Batch 3 work. No such work is authorized by the completion review or this status update. This step changes only the navigation/status files; Claude's documents, results, receipts, ledgers and retained reserves remain untouched. No tests, model calls or push.

---

## Preserved preceding status — historical

# Current: Batch 2 revision 6 completed — awaiting Claude's readout review

[Completion handoff](../work/broader-bank-v2/m5-batch2-continuation-r6/completion-handoff-1/HANDOFF.md) · [Accepted-only four-part readout](../work/broader-bank-v2/m5-batch2-continuation-r6/completion-handoff-1/COMBINED_READOUT.json).

The single authorized detached revision-6 continuation completed and closed **without a pause or hard stop**. Python **57726** and caffeinate **57727** exited, and the copy-only monitor stopped. No restart, decision file or resend outside the sealed recovery/E8 rules occurred.

Revision 6 made **211 attempts**, adding **62 accepted answers and 147 accepted reviews** (Google 67, MiniMax 80). **All four named recoveries were accepted** with identical wire bytes. MiniMax's one first format reject was recovered by its single E8. One new MiniMax review, GLM EN **REASONING-2-04**, ended as a transport UNKNOWN; **$0.086678** remains protected and the review stays missing. Its answer has an accepted Google review. The MiniMax batch transport counter is **2/3**. No new generic UNKNOWN, content block, 429 or qualifying 5xx occurred.

The completed four-part collection contains **500/504 accepted answers** and **995/1,008 accepted reviews**: Google **499**, MiniMax **496**. Modes: **495 both / 4 Google-only / 1 MiniMax-only / 4 missing**, no pending scores. All four missing answers are earlier permanent losses. The combiner ran once outside execution, with fixed 36-answer model × language denominators and accepted reviews only. No regrading.

Revision-6 known cost **$7.131704**; all-part Batch 2 known cost **$49.971542**. Revision-6 retained protection **$59.779530**, including **$52.561148** of unused reserve and the new uncertain reserve. Aggregate protection **$316.743285** under unchanged cap **$947.203378**. No release or cap change occurred in this paid step; no future release is authorized.

Native verification passed **428 events, 1,010 immutable objects and 211 captures**. All **1,523 preparation pins** are unchanged. Peak sampled runner RSS **305.05 MiB**; closed book **13,320,192 bytes**, SHA-256 **4ce1573fe2273de89ef0324dc854177ee94d6886bbd7c5082c378741718147fd**. The original book was never opened with SQLite by the operator; final accounting extraction used a verified byte copy.

## Next work

**Stop for Claude's completion/readout review and the owner's next decision.** [VERIFICATION.json](../work/broader-bank-v2/m5-batch2-continuation-r6/execution/batch2/VERIFICATION.json) and [READOUT.json](../work/broader-bank-v2/m5-batch2-continuation-r6/execution/batch2/READOUT.json) are final native receipts. Never relaunch this consumed run. No continuation, release, cap change, new go, regrading, Batch 3 work or push is inferred or performed.

---

## Preserved preceding status — historical

# Current: Batch 2 revision 6 running — copy-only monitoring

[Start verification](../work/broader-bank-v2/m5-batch2-continuation-r6/detached/start-attempt-1/START_VERIFIED.json) · [Paid go](../work/broader-bank-v2/m5-batch2-continuation-r6/OWNER_GO.json) · [Claude seal check](../docs/BANK_V2_BATCH2_R6_SEAL_CHECK.md).

The owner paid go was written once with actual unrounded Unix time **1796086718.132362** (2026-11-30T19:58:38.132362-05:00), file SHA-256 **64675fa2e5db10399bf5e20febce7c1bdb219470d7d9a94af89933846b7acefc**. The single reviewed double-fork/setsid launch succeeded: wrapper/Python **57726**, caffeinate **57727**. AC power, open lid, no competing writer and 53% free memory passed before launch. Native fresh-price/credit preflight passed with **56% free memory**, the go was consumed once, and the **unit-6 boundary passed**. Calls have started.

Sealed scope is **59 ordinary answers / 141 first reviews**, the three named candidate recoveries and six waiting reviews, the named Google 503 judge recovery, ordinary E8 and the bounded 429/qualifying-5xx recovery phase. Maximum new hold **$106.523997**; aggregate at admission **$363.487752** under unchanged cap **$947.203378**. No pinned file was edited, no new release or cap change, no regrading or push.

## Next work

**Monitor until any pause, stop, process death or completion, then stop and hand off to the owner and Claude.** Use only `companions.bank_v2_batch2_r6.monitor_copy`, runner PID **57726** first, caffeinate **57727** second, scratch under `detached/start-attempt-1/copy-monitor/`, interval **60 seconds**. Never open live SQLite or its journal, write into execution/, touch the launcher/caffeinate, restart or relaunch. Cooldowns and the sealed recovery phase are expected. Never place a decision without explicit owner direction. Preserve all named-exception, no-resend, coverage, judge-window, counter and forecast rules. The previous three-unit checkpoint remains passed.

---

## Preserved preceding status — historical

# Current: Batch 2 revision 6 sealed — awaiting Claude's seal check

[Fix, release and seal handoff](../work/broader-bank-v2/m5-batch2-continuation-r6/seal-attempt-1/HANDOFF.md) · [Future go materials](../work/broader-bank-v2/m5-batch2-continuation-r6/seal-attempt-1/GO_MATERIALS.md).

The owner-authorized fix removes only the any-depth model comparison in the qualifying 5xx path. The existing top-level model rule, 429 path and recursive usage/token/content exclusions are unchanged. **49 focused tests passed**, including revision 5's real OpenRouter capture with status 502/503 and the negative cases. Prior sources, manifest and receipts are preserved. New preparation SHA-256 **e68c298d7bac19fdce297ec9460d4f61f6949267ec9684dbf9873e6cac6559df**; all **1,523 pins** verify.

The release ran **once** under the actual shared lease and reconciled independently: **638 never-sent reservations / $189.018811**. The donor retains **$13.426317**, comprising known cost and uncertain reserves; no sent settlement margin was released. Registry SHA-256 **93cec72c01a1638deb6ac04a095b83c3351565fa2de09d4d1ec866e9b9b1b1c4**. Current aggregate protection is **$256.963755**, with **$690.239623** uncommitted under unchanged cap **$947.203378**. No new hold was admitted.

Fresh free checks confirmed all **1,512 quotes and bounds unchanged**, including the full **$106.523997** continuation hold. Future incremental minima remain Google **81953300**, MiniMax **15688718**, OpenRouter **8881979** micro-dollars (owner wording **$81.96 / $15.69 / $8.89**, rounded up). OpenRouter credit/key headroom was **$52.270821** at the saved observation; it must be checked again before admission. Seven public GETs and two account GETs; zero model calls.

Seal SHA-256 **e98c90e3aa415419cfd1ce77f8e7a45f8229b3abc38c47f3b21c83ac78120bba**. The offline `companions.bank_v2_batch2_r6.freeze_checks` command ran **exactly once and passed**, binding the new preparation, applied receipt, donor and existing cap activation. A future full admission would make aggregate protection **$363.487752**. Scope, recovery exceptions, source identities, scoring and stop rules remain as reviewed.

## Next work

**Stop for Claude's revision-6 seal check.** Go materials are prepared with the owner evidence, actual paid-go time, balance confirmations and future Claude seal-check evidence unset. **No OWNER_GO.json or execution/ exists.** This release/seal authorization is not a paid go. No launch, paid/model call, regrading, cap change or push occurred. Never reapply this release or rerun the consumed sealing step. Paid execution needs a separate owner go after Claude's seal check; retain every existing source, memory, detached-launch, no-resend and copy-only monitoring safeguard.

---

## Preserved preceding status — historical

# Current: Batch 2 continuation revision 6 prepared — awaiting Claude's offline review

[Revision-6 handoff](../work/broader-bank-v2/m5-batch2-continuation-r6/HANDOFF.md) · [Preparation check](../work/broader-bank-v2/m5-batch2-continuation-r6/PREPARATION_CHECK.json) · [Owner amendment](../work/broader-bank-v2/m5-batch2-continuation-r6/OWNER_AMENDMENTS.md).

The owner accepted [Claude's revision-5 stop review](../docs/BANK_V2_BATCH2_R5_STOP_REVIEW.md) and selected option 2. Revision 6 is prepared offline from verified byte copies of the closed revision-5 donor. It covers **59 never-sent unit-6 answers, 141 never-sent reviews, three named candidate recoveries and their six waiting reviews, and the one named Google 503 judge recovery**. All other permanent losses remain excluded. Closed parts 3–5 and their saved classifications are unchanged.

The prospective amendment extends the one-shot recovery path to narrowly defined complete JSON 500/502/503/504 replies. The shared transient counters start **Google 1 / MiniMax 0 / OpenRouter 3**; the tenth reply stops. Cooldowns, recovery timing and fresh boundary checks are retained. History orders **1–1326**, judge windows, coverage losses and transport counters carry forward; the cumulative forecast stop stays **$160.118976**. Requests, scoring, RULES and UNIT_MEMBERSHIP are unchanged.

**61 distinct focused tests have passing latest results**. The initial three test errors and their affected passing rerun are preserved. All **1,523 preparation pins**, **1,375 historical pins**, and **2,805 donor-copy files** verify. Preparation SHA-256: **20b62067777f4a61d13a780b42c71209117a88a096a09712d726c1f98e3697f1**. The four-part combiner reproduces the prior combined readout exactly when no new work is collected; no saved result was regraded.

The proposal releases **638 never-sent reservation units / $189.018811**, retaining the donor's **$13.426317** known cost and uncertain reserves. Maximum new hold is **$106.523997**. Current actual aggregate remains **$445.982566**; after a separately authorized release and admission it would be **$363.487752**, under the unchanged **$947.203378** cap. Future incremental balance minima are Google **$81.96**, MiniMax **$15.69**, OpenRouter **$8.89**, rounded up. No authority or balance confirmation has been inferred.

## Next work

**Stop for Claude's offline review of revision 6.** No release, seal, price fetch, go, launch, paid/model call, cap change or push occurred. Do not run any consumed predecessor or send any request. Further release/freeze steps and paid execution require separate owner direction. The reviewed candidate pinned-digest check, original flat contracts, E8, CAS storage, memory check, detached-launch requirements and copy-only monitoring remain in place.

---

## Preserved preceding status — historical

# Current: Batch 2 revision 5 closed after hard stop — awaiting Claude and owner

[Stop/closeout handoff](../work/broader-bank-v2/m5-batch2-continuation-r5/stop-handoff-1/HANDOFF.md) · [Accepted-only three-part readout](../work/broader-bank-v2/m5-batch2-continuation-r5/stop-handoff-1/COMBINED_READOUT.json).

The single authorized detached run reached unit 6, then stopped on **UNKNOWN_delivery_or_accounting**: Google's Argon judge returned a complete **HTTP 503 UNAVAILABLE** for GLM EN `COMMUNICATION-2-06`. Its full **$0.563780** reserve remains protected. The runner drained outstanding work, verified and closed automatically; Python **42834** and caffeinate **42835** exited. The copy-only monitor stopped. No restart or resend.

Revision 5 added **128 accepted answers and 266 accepted reviews**, across **408 attempts**. MiniMax E8: 10 replacements, 9 accepted, 1 residual reject. Two new OpenRouter 429s took the rate-limit counter to **3/10 including the named historical slot**. **Recovery never started**; all three pending recoveries were abandoned at close. There was no owner pause, new content block or new transport-UNKNOWN.

Three-part collection is **438/504 accepted answers** and **848/1,008 accepted reviews** (Google 432, MiniMax 416): **415 both / 17 Google-only / 1 MiniMax-only / 71 missing**. Units 4 and 5 passed their barriers; unit 6 is partial. This is interrupted collection, not a completed benchmark. Accepted-only reporting and fixed denominators are unchanged; the combiner ran once after closeout, with no regrading.

Known revision-5 cost **$12.791417**, all-part known cost **$42.839838**. Revision-5 protection **$202.445128**; aggregate **$445.982566** under unchanged cap **$947.203378**. All uncertain and unused reserves remain held. No release or cap change occurred during this paid step.

Verification passed 822 events, 1,929 immutable objects and 408 captures. All **1,366 pins** remain unchanged; peak sampled runner RSS **296.75 MiB**. Closed book SHA-256 **a63404ad0bf291b5d09244f6493816768996c6055eeb61c9080fe9c29b230624**.

## Next work

**Stop for Claude's hard-stop/closeout review and the owner's decision.** No new go, continuation, release, cap change, resend, regrading or push. Never relaunch this consumed run. [VERIFICATION.json](../work/broader-bank-v2/m5-batch2-continuation-r5/execution/batch2/VERIFICATION.json) and [READOUT.json](../work/broader-bank-v2/m5-batch2-continuation-r5/execution/batch2/READOUT.json) are the final native receipts. Post-close coverage missingness includes never-sent work and is not the triggering stop rule.

---

## Preserved preceding status — historical

# Current: Batch 2 revision 5 running — copy-only monitoring

[Start verification](../work/broader-bank-v2/m5-batch2-continuation-r5/detached/start-attempt-1/START_VERIFIED.json) · [Paid go](../work/broader-bank-v2/m5-batch2-continuation-r5/OWNER_GO.json) · [Claude seal check](../docs/BANK_V2_BATCH2_R5_SEAL_CHECK.md).

The owner paid go was written once at actual Unix time **1796018560.33831** (30 November 2026, 01:02:40.33831 EST), file SHA-256 **a0e1399ff48949b888f7bb41d880472cfd2476f800faba25500fd2a91915ce48**. The single reviewed double-fork/setsid launch succeeded: wrapper/Python **42834**, caffeinate **42835**. AC power, open lid, free writer locks and 47% free memory were checked before launch; native preflight passed with **53% free memory**, GO_CONSUMED exists, and the **unit-4 boundary passed**. Calls have begun.

Sealed scope remains **189 ordinary answers / 413 first reviews**, the named historical GLM recovery and its two reviews, E8 and the bounded rate-limit recovery phase. Maximum new hold **$292.860094**; aggregate at admission **$536.397532** under unchanged cap **$947.203378**. No pinned file was edited, no new release or cap change, no regrading or push.

## Next work

**Monitor until any pause, stop, process death or completion, then stop for the owner and Claude.** Use only `companions.bank_v2_batch2_r5.monitor_copy`, runner PID first and caffeinate second, scratch under `detached/start-attempt-1/copy-monitor/`, interval 60 seconds. Never open the live book or its journal with SQLite, write into execution/, touch the runner/caffeinate, restart or relaunch. Rate-limit cooldowns and the recovery phase are expected; all sealed limits remain. Never place a decision without explicit owner direction. On completed closeout, report VERIFICATION/READOUT and run the offline three-part combiner once outside execution.

---

## Preserved preceding status — historical

# Current: Batch 2 revision 5 sealed — awaiting Claude's seal check

[Fix, release and seal handoff](../work/broader-bank-v2/m5-batch2-continuation-r5/seal-attempt-1/HANDOFF.md) · [Future go materials](../work/broader-bank-v2/m5-batch2-continuation-r5/seal-attempt-1/GO_MATERIALS.md).

The owner-authorized fix now checks every candidate request's pinned original-view digest at claim and verification, including recovery. Only `native.py` and the one added test in `test_runtime.py` changed. **25 tests passed** in the three requested modules; the old manifest and sources are preserved. New preparation SHA-256 **975e9ff4cb2aec7bea01f26a432aa9b8aa6a2bbd32b2c72056c02ea9a7fb2f50**. All **1,366 pins** verify; revisions 3 and 4 remain unchanged.

The release ran **once** under the shared lease and reconciled independently: **1,093 never-sent reservations, $314.513257**. Registry SHA-256 **ec304696e8cfeb887496c542b703a26667a42d73cc102ca8e055a050e9fc4fad**. Donor protection **$4.691991** remains, including all known costs and uncertain reserves. Aggregate protection is now **$243.537438**, leaving **$703.665940** uncommitted under the unchanged **$947.203378** cap. No new hold is admitted. A future full **$292.860094** admission would make aggregate **$536.397532**.

One free re-quote passed: all frozen prices, routes, settings, 1,512 slot quotes and recovery bounds unchanged. OpenRouter credit/key availability **$53.104129** exceeded its **$23.609816** minimum. No model/paid call. Native account balances are not inferred; future admission rechecks fresh prices and OpenRouter credit.

**SEAL.json SHA-256: ec7abadf8298ca571400f85b930fbb5bd82f8ccaf74523877fed4a8c0311c356.** The offline freeze check ran once and passed, binding the new preparation, applied receipt, donor and existing cap. No new cap activation.

## Next work

**Stop for Claude's seal check.** Exact future OWNER_GO fields/hashes are prepared; owner evidence, actual go time, balance confirmation and later Claude seal-check evidence remain unset. **No OWNER_GO.json, execution directory, admission, launch, regrading or push.** A separate future paid go must confirm Google ≥ **$226.70**, MiniMax ≥ **$42.56**, OpenRouter ≥ **$23.61**, with no competing spend. Original flat judges/E8, scoring, carried counters, source guards, memory check and the bounded rate-limit amendment remain unchanged. Never reapply the release, rerun the consumed freeze check or relaunch revision 3/4.

---

## Preserved preceding status — historical

# Current: Batch 2 revision 5 prepared offline — awaiting Claude

[Revision-5 handoff](../work/broader-bank-v2/m5-batch2-continuation-r5/HANDOFF.md) · [Owner amendment](../work/broader-bank-v2/m5-batch2-continuation-r5/OWNER_AMENDMENTS.md) · [Validation receipt](../work/broader-bank-v2/m5-batch2-continuation-r5/PREPARATION_CHECK.json).

The owner accepted the revision-4 stop review and authorized an unpaid prospective package: **189 never-sent answers, 413 first reviews** (35 bound to saved accepted unit-4 answers), plus the **one named historical GLM EN 429 recovery and its two reviews**. Source: `companions/bank_v2_batch2_r5/`; preparation: `work/broader-bank-v2/m5-batch2-continuation-r5/`. The original 429 remains UNKNOWN in the closed revision-4 book, with its full reserve protected.

Complete 429/error/no-usage replies prospectively become `rate_limited`: full reserve kept, **5-minute provider-only cooldown**, one wire-identical recovery **after unit 6 and a fresh boundary**, **at least 15 minutes after the 429**. Pending recoveries finish the unit barrier without entering coverage/judge windows. Any nonaccepted recovery is permanent; the **10th rate-limit reply per provider stops**. Every other UNKNOWN/content-block/transport/final-missing/residual-reject safeguard stays unchanged. No other historical identity can resend.

Both histories and guards carry forward: **918 completions, next 919**; coverage Ling ZH 2 / MiniMax ZH 1 / Gemini 3.6 Flash ZH 1; MiniMax transport UNKNOWN 1/3; OpenRouter rate limit 1/10; checkpoint already passed. Fixed denominators, original flat judges/E8, scoring, requests and CAS/memory protections remain.

**49 distinct targeted tests passed**; all **1,366 pins** verify. Preparation SHA-256 **b4eb997db008ef0248ed96b0d9d86fbbcf06ed9bbd0af94347f4390f637aa2af**. Initial test failures and the earlier unsealed manifest are preserved; no historical or sealed file was edited. The three-part report is prepared but no real revision-5 collection/readout exists.

Proposals only: release **$314.513257** (1,093 never-sent revision-4 reservations); new full hold **$292.860094**, including named/recovery reserves. Provider minima **$226.691380 Google / $42.558898 MiniMax / $23.609816 OpenRouter**. Conditional aggregate **$536.397532** under unchanged cap **$947.203378**. **Actual aggregate remains $558.050695**; no release or new admission occurred. Saved quotes only; original cumulative forecast stop unchanged at $160.118976.

## Next work

**Stop for Claude's offline revision-5 review.** No price fetch, model/paid call, release application, cap change, seal, go, launch, regrading or push. Any later application/freeze and paid execution need separate owner authority; never relaunch revision 3 or 4. The single named recovery is prospective and specifically authorized for revision 5, not a change to its prior classification.

---

## Preserved preceding status — historical

# Current: Batch 2 revision 4 closed after hard stop — awaiting Claude and owner

[Stop and closeout handoff](../work/broader-bank-v2/m5-batch2-continuation-r4/stop-handoff-1/HANDOFF.md) · [Combined accepted-only readout](../work/broader-bank-v2/m5-batch2-continuation-r4/stop-handoff-1/COMBINED_READOUT.json).

The single authorized detached launch passed preflight and the unit-4 boundary, then stopped at **119 attempts** on **UNKNOWN_delivery_or_accounting**: GLM-5.3-Flash through OpenRouter returned a complete HTTP 429 upstream rate-limit response without usage. Full reserve **$0.023845** remains protected. An earlier Gemini 3.6 Flash ZH content block retains **$0.153770**. Neither was resent. The launcher drained outstanding work, closed and verified the book, and exited; the copy-only monitor stopped automatically.

Revision 4 added **47 accepted answers and 70 accepted reviews** (51 Google, 19 MiniMax); no E8 attempt was needed. Combined collection is **310/504 accepted answers and 582/1,008 accepted reviews**: 272 both, 37 Google-only, 1 MiniMax-only, 194 missing. Unit 4 is partial; units 5–6 were never started. This is interrupted collection, not a completed benchmark. Fixed planned denominators and fallback disclosure remain intact.

Known revision-4 cost **$4.514376**; both-part known cost **$30.048421**. Revision-4 protection **$319.205248**; aggregate **$558.050695** under unchanged cap **$947.203378**. The **$314.513257** never-sent capacity remains held. No new release or cap change.

Verification passed 242 events, 551 immutable objects and 119 native captures. All **1,084 source pins** remain unchanged. Closed book SHA-256 **cf0387084e092ba6c36f5986c427408679c8109b9d585f73153f88a9b7bc6177**. The offline combiner ran once after native closeout. No regrading or push.

## Next work

**Stop for Claude's hard-stop/closeout review and the owner's decision.** Never relaunch this consumed run or resend UNKNOWN/content-block calls. No decision file, continuation, release or new go without separate authority. [VERIFICATION.json](../work/broader-bank-v2/m5-batch2-continuation-r4/execution/batch2/VERIFICATION.json) and [READOUT.json](../work/broader-bank-v2/m5-batch2-continuation-r4/execution/batch2/READOUT.json) are final closed-run receipts.

---

## Preserved preceding status — historical

# Current: Batch 2 continuation revision 4 sealed — awaiting Claude's seal check

[Release and seal handoff](../work/broader-bank-v2/m5-batch2-continuation-r4/seal-attempt-1/HANDOFF.md) · [Future go materials](../work/broader-bank-v2/m5-batch2-continuation-r4/seal-attempt-1/GO_MATERIALS.md). Owner-authorized release applied once under the actual shared lease and independently reconciled: **1,721 never-sent reservation units, $523.199848**, disposition release. Registry SHA-256 is **de04b0e918da567f1256ba538c85085fe73c62e2d8657579738923fbe325db8e**; prior rows and the closed donor remain unchanged.

Aggregate protection is now **$238.845447** under unchanged cap **$947.203378**, leaving **$708.357931** uncommitted. The donor's **$26.306741** in known cost and UNKNOWN reserves stays protected. No continuation hold is admitted; a later full **$352.648716** admission would make the aggregate **$591.494163**. No sent-call margin, UNKNOWN reserve or historical hold was released.

Nine targeted release/preflight tests passed. Seven public price GETs and the two OpenRouter credit/key GETs passed; all frozen quotes, routes, settings and bounds are unchanged. OpenRouter's observed account/key-constrained availability was **$53.423726**, above **$23.903564**. This is a time-limited free check, not a paid go or native-account balance confirmation.

SEAL.json SHA-256: **bdf0a2dbe60fabae38f339c9d337068ea5e169c1b4bb8a82f2a0ce2d113e8df1**. The single offline freeze check passed, binding preparation **da767a69600678808558840eb771fd73daba4f7c69d890f70047e83569afa35b**, the applied release and the unchanged revision-3 cap record. All **1,084 source pins** verify, including the 786 historical pins. No pinned file was edited.

## Next work

**Stop for Claude's seal check.** Exact future OWNER_GO fields/hashes are prepared, but owner evidence, actual go time, balance confirmation and Claude's later seal-check evidence remain unset. **No OWNER_GO.json, paid/model call, execution directory, launch, new cap activation or push.** A later paid go must confirm Google ≥ **$283.33**, MiniMax ≥ **$45.42**, OpenRouter ≥ **$23.91**, with no competing spend. All source/no-resend/guard/E8 rules and the 30% launch-memory gate remain unchanged.

---

## Preserved preceding status — historical

# Current: Batch 2 continuation revision 4 prepared offline — awaiting Claude

[Revision-4 review handoff](../work/broader-bank-v2/m5-batch2-continuation-r4/HANDOFF.md). New source: `companions/bank_v2_batch2_r4/`; package: `work/broader-bank-v2/m5-batch2-continuation-r4/`. Preparation SHA-256 **da767a69600678808558840eb771fd73daba4f7c69d890f70047e83569afa35b**; unsealed, no execution authority.

Scope is exactly **238 never-sent candidates + 487 reviews**, including 11 reviews bound to accepted saved answers, plus 487 E8 reserves. Candidate request bytes, families, prompts, flat judges, scoring and guards are unchanged. The six candidate-dependent reviews, all four UNKNOWNs and the residual reject remain permanently missing. Coverage losses and judge histories carry forward; MiniMax retains **1/3** Batch 2 transport UNKNOWNs. Strict unit order is the rest of 4, then 5, then 6. The passed three-unit checkpoint is not repeated.

The runner now stores large immutable payloads as hash-addressed files and uses slim journal records. **31 distinct targeted tests passed**, with no full-suite run. On the same 800-attempt synthetic fixture, book size fell from **315.1 MB to 12.5 MB** and peak runner RSS from **924.5 MB to 119.3 MB**, passing both targets. Future admission requires at least 30% free memory; copy-only monitoring records RSS. This does not establish the original crash's root cause.

Proposals only: release **$523.199848** of never-sent capacity; new full hold **$352.648716**; conditional aggregate **$591.494163** under unchanged cap **$947.203378**. Incremental minima are Google **$283.325880**, MiniMax **$45.419272**, OpenRouter **$23.903564**. Actual aggregate protection remains **$762.045295**: no release or new admission has occurred.

## Next work

**Stop for Claude's offline review.** No price fetch, paid call, real launch, release application, cap change, seal, new go or push. All 786 revision-3 source pins and the closed donor book remain unchanged. Future release/freeze/paid execution requires separate owner authority as detailed in the new OWNER_GO_REQUIREMENTS.md.

---

## Preserved preceding status — historical

# Current: Batch 2 closed offline — awaiting Claude's closeout review

[Closeout handoff](../work/broader-bank-v2/m5-batch2-native-r3/checkpoint-3-units/resume-1/closeout/HANDOFF.md) · [Receipts and hashes](../work/broader-bank-v2/m5-batch2-native-r3/checkpoint-3-units/resume-1/closeout/REVIEW_INDEX.json). The owner-authorized sealed offline closeout completed on its **first detached invocation**, with **zero network calls and zero claims**. The book is closed; independent native verification replayed **1,603 events**, confirmed table equality and reserve conservation. All **786 source pins** remain unchanged. The four idle helper processes exited after SIGTERM; no SIGKILL was needed. The crash report is preserved and hash-bound.

Accepted results: **263/504 answers and 512/1,008 reviews** (Google 258, MiniMax 254). Modes: **254 both, 4 Google-only, 0 MiniMax-only, 246 missing**; 258 answers have a numeric score. Units 1–3 were collected before the checkpoint; Unit 4 contributed 12 accepted answers and 12 accepted reviews before the crash; Units 5–6 were never sent. Missing includes uncollected slots; this is an interrupted batch, not completed collection.

The three closeout UNKNOWNs retain **$0.686018**; with the earlier MiniMax transport UNKNOWN, **$0.772696** remains protected. Known cost is **$25.534045**, current book protection **$549.506589** (including that cost), and aggregate protection **$762.045295** under the unchanged **$947.203378** cap. **$523.199848** of never-sent capacity remains held: 238 candidate first attempts, 493 judge first attempts and 990 unused E8 reserves. The inventory is for a future release proposal only; no release was applied.

## Next work

**Stop for Claude's closeout review.** No continuation package, restart/relaunch, resend, regrading, release, cap change, new go or push in this step. Preserve all UNKNOWN identities and reserves. The single owner instruction, closed-book hash, receipts, per-unit/per-model-language counts and never-sent inventory are linked from the handoff.

---

## Preserved prior status (superseded by authorized offline closeout)

# Current: Batch 2 process death — stopped for owner and Claude

[Process-death handoff](../work/broader-bank-v2/m5-batch2-native-r3/checkpoint-3-units/resume-1/process-death-handoff/HANDOFF.md). The authorized checkpoint resume passed, and Unit 4 began. Both launcher **16195** and caffeinate **16196** were last observed alive at **18:06:02 EST** and absent at **18:07:03 EST** on 29 November 2026; an independent native process check confirmed absence at **18:08:35 EST**. The copy-only monitor stopped automatically. No new pause or closeout files were present; the launcher log is empty, and the cause is undetermined.

The last valid scratch snapshot recorded Unit 4 with **20 accepted slots, 3 in flight and 229 pending**; Units 5–6 remained pending. It showed **$25.400852** known cost and **$550.623194** book protection, including settled costs. These are interim observations, not final accounting. Preserve all unresolved attempts and reserves.

## Next work

**Stop for Claude and the owner's decision. No restart or relaunch. Offline closeout only on explicit owner instruction.** No closeout, resend, regrading, new decision, source change or push has been performed. The live book and its journal were never opened with SQLite by this monitoring work.

---

## Preserved prior status (superseded by process-death observation)

# Current: Batch 2 resumed — collecting Units 4–6 in the same process

[Resume verification](../work/broader-bank-v2/m5-batch2-native-r3/checkpoint-3-units/resume-1/RESUME_VERIFIED.json) · [Atomic placement receipt](../work/broader-bank-v2/m5-batch2-native-r3/checkpoint-3-units/resume-1/PLACEMENT.json) · [Claude checkpoint review](../docs/BANK_V2_BATCH2_CHECKPOINT_REVIEW.md).

The owner explicitly resumed the three-unit checkpoint. The decision preserves the full owner message and its exact creation time **1795993170.082386** (2026-11-29 17:59:30.082386 EST), without rounding or refresh. The Claude review hash and all three checkpoint fields were checked; `NativeRuntime(copy).validate_decision` passed on a fresh plain-copy scratch book. The file was fsynced in same-filesystem staging, then placed with one `os.rename`; staged and placed SHA-256 are **604f9c654f87d11e0962cf921ccbdcb8fa4072dc1d7da9f836f4aed5fd5cb71e**.

The native resume boundary passed, and **Unit 4 request/capture files exist**. Python **16195** and caffeinate **16196** remain alive; neither was restarted or touched. All 786 pinned paths and the original paid go remain unchanged. No regrading, resend, cap change, release or push.

## Next work

**Monitor until a new pause, hard stop, process death or completion/closeout, then stop and report for Claude and the owner.** Do not write any further decision without explicit owner direction; do not relaunch. Copy-only monitoring is running from `checkpoint-3-units/resume-1/monitor_copy.py`, preserving the previous script/history and acknowledging only the already-resumed pause. It reuses the one scratch `detached/start-attempt-2/copy-monitor/book.latest.sqlite`, at least 60 seconds between copies. Never open the live book or journal with SQLite and never write under execution/ during observation.

The previous checkpoint remains authoritative history: Units 1–3 had 251 accepted answers, 500 accepted reviews, known cost $24.799765, one missing Ling ZH answer and two Google-only fallbacks. All uncertainty protection and sealed guards remain unchanged.

## Preserved preceding checkpoint — historical

# Current: Batch 2 paused after three units — Claude/owner checkpoint

[Checkpoint handoff](../work/broader-bank-v2/m5-batch2-native-r3/checkpoint-3-units/HANDOFF.md) · [Machine-readable summary](../work/broader-bank-v2/m5-batch2-native-r3/checkpoint-3-units/SUMMARY.json) · [Native pause/readout](../work/broader-bank-v2/m5-batch2-native-r3/execution/batch2/pauses/591145a724f75747e5c9898bb52fb602d2d0604d3031ebca923549405f5c231c.json).

Units **1–3 are complete**: **251/252 accepted answers and 500/504 accepted reviews**, across 772 distinct attempts. There are 249 complete judge pairs, two Google-only fallbacks and one missing answer (Ling ZH final_missing). MiniMax has one residual format reject and one transport-UNKNOWN after E8; no unknown was resent. Recorded conservative known cost **$24.799765**; aggregate protection **$767.763155** under unchanged cap **$947.203378**. No hard stop or coverage/judge-health trigger is active.

**Units 4–6 remain entirely unsent.** Python **16195** and caffeinate **16196** are alive and waiting; the book is open and the existing leases remain held. Both monitors are stopped. No decision file, resume, relaunch, closeout, regrading, release, cap change or push occurred. All 786 preparation pins and attempt-1 history remain unchanged.

## Next work

**Stop for Claude's collection/validity checkpoint review and the owner's explicit resume or stop decision.** Do not write a decision file without that direction. The handoff lists the exact canonical pause/plan/go bindings; the go-file hash is distinct from its canonical digest. A resume requires the actual new decision timestamp, Claude evidence and native fresh boundary checks. Never restart or relaunch this run.

The owner-required monitoring rule persists: **never open the live book or its journal through SQLite and never write under execution/ during observation.** Any later monitoring uses plain `cp` to the single overwritten scratch copy, integrity checks/query only the copy, skips unusable copies, and checks process/file existence at least 60 seconds apart. Keep all source pins and account protections intact while the run is paused.

## Preserved preceding checkpoint — historical

# Current: Batch 2 revision 3 running — detached start attempt 2 admitted

**Monitoring method amended by owner:** the old live-SQLite monitor (PID 16418) was stopped. Use only [monitor_copy.py](../work/broader-bank-v2/m5-batch2-native-r3/detached/start-attempt-2/monitor_copy.py): plain `cp` to the single overwritten `detached/start-attempt-2/copy-monitor/book.latest.sqlite`, `integrity_check` and queries on that scratch copy only, skipping torn copies. Interval is at least 60 seconds, with PID 16195/16196 liveness and pause/VERIFICATION/READOUT existence checks. **Never open the live book or journal through SQLite, write under execution/, or restart the retired monitor.** Launcher/caffeinate are untouched. [Change record](../work/broader-bank-v2/m5-batch2-native-r3/detached/start-attempt-2/MONITOR_CHANGE.json).

[Start verification](../work/broader-bank-v2/m5-batch2-native-r3/detached/start-attempt-2/START_VERIFIED.json) · [Probe result](../work/broader-bank-v2/m5-batch2-native-r3/detached/probe-1/RESULT.json) · [Run directory](../work/broader-bank-v2/m5-batch2-native-r3/execution/batch2/).

The owner authorized one second detached start under the unchanged go. The local-only double-fork/setsid probe survived an ended tool call and advanced its heartbeat over 52 seconds. Attempt 2 used that proven method once, on AC power with the lid open. Python PID **16195** and caffeinate assertion PID **16196** are alive; the original wrapper exec PID is also 16195. New log: `detached/start-attempt-2/batch2-attempt-2.log`. Every attempt-1 file remains unchanged.

Fresh public prices and automated OpenRouter credit/key-limit checks passed. The original go was consumed before its deadline; candidate and judge calls are settling. Whole-batch admission: **504 answers, 1,008 reviews, 1,008 E8 reserves**, maximum new hold **$734.664672** under cap **$947.203378**. No source/rule/cap/release changes, regrading or push.

## Next work

**Monitor the existing process read-only. Never restart or relaunch.** Stop and report at the first owner pause (including the three-unit checkpoint), hard stop or process death. Never create a decision file without explicit owner direction. If the process dies, closeout requires an explicit instruction. All 786 pinned paths remain frozen, with no competing account spend; keep AC power and the lid open. The shared and run leases belong to the active launcher.

## Preserved preceding checkpoint — historical

# Current: Batch 2 detached start failed before Python — owner/Claude decision required

[Failure handoff](../work/broader-bank-v2/m5-batch2-native-r3/launch-authorization/LAUNCH_FAILURE_HANDOFF.md) · [Failure receipt](../work/broader-bank-v2/m5-batch2-native-r3/detached/DETACHED_START_FAILED.json).

The owner paid go was created once from the actual **29 November 11:47:07 EST** message, bound to the reviewed revision-3 seal. One prescribed detached launch was attempted on AC power with the lid open. Its recorded wrapper PID **15122** is no longer running; no Python process record, preflight directory or execution directory exists, and the log is empty. Cause not established. **No paid calls; go unconsumed; no retry.**

All **786 pins** and the existing cap/seal/receipt bindings verify. No hold admission, new release, cap change, regrading, owner decision file or push. The original go expires at **17:47:07 EST**. A new launch requires explicit owner direction; do not fabricate a preflight failure receipt, reuse the initial log, or automatically restart.

## Next work

**Stop for owner and Claude review of the detached-start failure.** All sealed paths remain frozen. Historical checkpoints follow unchanged.

## Preserved preceding checkpoint — historical

# Current: Batch 2 native revision 3 sealed — awaiting Claude

[Seal handoff](../work/broader-bank-v2/m5-batch2-native-r3/seal-attempt-2/HANDOFF.md) · [Current go materials](../work/broader-bank-v2/m5-batch2-native-r3/seal-attempt-2/GO_MATERIALS.md) · [Seal](../work/broader-bank-v2/m5-batch2-native-r3/SEAL.json) · [Real offline check](../work/broader-bank-v2/m5-batch2-native-r3/OFFLINE_SEAL_CHECK.json).

The corrected gate passed **46 tests across ten modules, with no failures, errors or skips**. The two copied historical pre-application modules remain byte-identical, with their retirement reason in the gate receipt. Only the authorized unpinned allowed-diff expectation changed. The failed twelve-module attempt remains preserved.

Seven fresh public unauthenticated GETs passed the fixed observer and `check_prices`. All **1,512 slot quotes, routes, settings and bounds** are unchanged. The full envelope remains **504 answers / 1,008 reviews / 1,008 E8 reserves**, maximum new hold **$734.664672**. SEAL.json was written once; immediately afterward, the real `freeze_checks` command passed and saved OFFLINE_SEAL_CHECK.json. All **786 preparation pins** remain unchanged.

Cap **$947.203378**, retained history **$212.538706**, uncommitted **$734.664672**. No Batch 2 admission or paid authority yet. The registry, three applied releases, cap records, consumed histories and donor books are unchanged. No OWNER_GO.json, retry record, execution directory, paid call, operational launch, new release, cap change, regrading or push.

## Next work

**Stop for Claude's seal check.** After that, a separate owner paid go confirms Google ≥ $590.44, MiniMax ≥ $93.62, OpenRouter ≥ $50.62 and no competing spend. The current addendum contains the exact seal/cap/receipt hashes; original pinned go documents stay unchanged. Launch must be detached under `caffeinate -i` on AC power, within six hours of the actual go, after fresh price/credit checks.

**Do not edit any path in SEAL.json's 786 source pins until Batch 2 closes**, including shared files used by concurrent work. Do not rerun consumed preparers, release applications, measurements, seal commands or write-once freeze checks. The ordinary offline entry remains `python3.11 -m scripts.beta` on Python 3.11.13.

## Preserved preceding checkpoint — historical

# Current: Batch 2 revision-3 seal attempt stopped at test gate

[Failed-gate handoff](../work/broader-bank-v2/m5-batch2-native-r3/seal-attempt-1/HANDOFF.md) · [Complete test receipt](../work/broader-bank-v2/m5-batch2-native-r3/seal-attempt-1/TARGETED_TESTS_01.log).

The two authorized preflight fixtures were updated to revision-3 cap lineage; both tests pass with their original assertions. All **12 revision-3 test modules** ran once: **54 tests / 45 passed / 2 failures / 7 errors / 0 skipped**. Six release-test setup errors come from copying the already-applied registry and then attempting historical fixture release setup. Two copied package tests expect revision-1/pre-release files/state. One source-diff assertion excludes the newly authorized fixture edit. No additional tests or runtime files were changed to hide these failures.

Per the owner's gate, **stopped before any price fetch or seal**. All **786 pinned files** remain unchanged. The registry, existing releases and cap are untouched: **$947.203378 cap / $212.538706 retained / $734.664672 uncommitted**. No SEAL.json, OFFLINE_SEAL_CHECK.json, OWNER_GO.json, operational launch, paid call, release, cap change or push.

## Next work

**Stop for Claude's review of the test-gate failures.** Further changes are confined to historical test fixtures/state expectations if subsequently authorized; the current instruction allowed only the two preflight fixtures. Do not fetch or seal before the complete required gate passes. Preserve the failed receipt and all applied release history. Ordinary offline entry remains `python3.11 -m scripts.beta` on Python 3.11.13.

## Preserved preceding checkpoint — historical

# Current: Batch 2 native revision 3 ready for Claude

[Revision-3 handoff](../work/broader-bank-v2/m5-batch2-native-r3/REVIEW_HANDOFF.md) · [Owner-go and retry requirements](../work/broader-bank-v2/m5-batch2-native-r3/OWNER_GO_REQUIREMENTS.md) · [Future go wording](../work/broader-bank-v2/m5-batch2-native-r3/GO_MATERIALS.md).

The observer now accepts absent/null `supported_efforts` only for a pinned null, and preserves exact equality otherwise. The factored validator passed on both real saved catalogs without fetching prices. The future real-file offline seal check shares launch's static authority checks and saves a required receipt. Exactly one zero-send preflight retry can be authorized by an owner record bound to the failure hash; it never extends the six-hour go or permits run reuse/resends.

The three existing releases were reconciled read-only. Revision 3's CAP_ACTIVATION.json binds the **same $947.203378 cap and same receipt hashes** to the new preparation, citing revision 2's activation. **$212.538706 retained / $734.664672 uncommitted; no Batch 2 admission.** No release was reapplied and no cap amount changed.

**15 targeted tests passed; 786 preparation pins and 1,325 historical files verified unchanged.** Only the four authorized existing source files differ; all other copied source files and the 19 input/reference files are byte-identical. Revision 2 and its freeze record remain preserved. No price fetch, operational launch, paid call, seal, go/retry record, regrading or push.

## Next work

**Stop for Claude's revision-3 review.** Later owner direction authorizes a fresh public re-quote and seal, then `python3.11 -m companions.bank_v2_batch2_r3.freeze_checks` on the real sealed files, then Claude's freeze check. The full real after-seal check is pending, not claimed as run now; only real pre-seal preparation/cap/receipt checks ran. A separate paid go follows, confirming Google ≥ $590.44, MiniMax ≥ $93.62, OpenRouter ≥ $50.62 and no competing spend. Never reapply releases or rerun consumed preparation/application commands. Ordinary offline entry remains `python3.11 -m scripts.beta` on Python 3.11.13.

## Preserved preceding checkpoint — historical

# Current: Batch 2 freeze stopped — releases/cap applied, no seal

[Freeze handoff for Claude](../work/broader-bank-v2/m5-batch2-native-r2/freeze/FREEZE_HANDOFF.md) · [Failure diagnosis](../work/broader-bank-v2/m5-batch2-native-r2/freeze/FAILURE_DIAGNOSIS.json) · [Future go wording](../work/broader-bank-v2/m5-batch2-native-r2/freeze/GO_MATERIALS.md).

The owner's authorized release route was applied **once**, in order under the shared lease, and every receipt independently reconciled: **$71.425506 / 247 never-sent units**. Retained history is now **$212.538706**; no sent-call margin was released. CAP_ACTIVATION.json records the **$947.203378** cap with exact owner/preparation/receipt bindings. **$734.664672 remains uncommitted; Batch 2 is not admitted.**

The seven public pricing GETs succeeded, but the pinned observer failed on Ling's absent `supported_efforts` key. The field was absent in the prior saved catalog too, and the profile records `null`: this is an existing preflight defect, not observed reasoning-capability drift. The final re-quote validation did not complete. **No seal, paid go or execution directory exists. No retry, paid call, launch or push.**

Nine targeted release/price tests passed before application. All 778 preparation pins and 1,277 of 1,278 protected files remain byte-identical. The sole authorized change is the allocation-registry append; all earlier logical rows and donor books remain intact. Full evidence is in the freeze verification and receipts. Historical preparation/unapplied-registry receipts remain unchanged, but their pre-freeze state is no longer the active state.

## Next work

**Stop for Claude's review** of the completed release/cap steps and the price-observer defect. A narrowly reviewed correction, explicit binding of the already-applied authority, and a new quote attempt are needed before sealing. Never rerun the consumed release application or reapply its claims. The owner's separate paid go still comes only after a completed freeze check, with Google ≥ $590.44, MiniMax ≥ $93.62, OpenRouter ≥ $50.62 and no competing spend. No OWNER_GO.json was created. Ordinary offline entry remains `python3.11 -m scripts.beta` on Python 3.11.13.

## Preserved preceding checkpoint — historical

# Current: Batch 2 native preparation revision 2 ready for Claude

[Revision-2 review handoff](../work/broader-bank-v2/m5-batch2-native-r2/REVIEW_HANDOFF.md) · [Future owner-go requirements](../work/broader-bank-v2/m5-batch2-native-r2/OWNER_GO_REQUIREMENTS.md).

Implemented the owner's four fixes from Claude's native revision-1 review. Failed unit-boundary, resume and claim-price checks now produce saved **no-send owner pauses**, leaving the book open; successful resumes repeat the free checks, while failed resumes create a new pause. Argon pricing accepts the exact current two-value schedule or single $4/$20 ceiling. An explicit-owner-only offline closeout command acquires the execution leases, turns unresolved intents into UNKNOWN with full reserves, and writes verification/readout without sending or regrading. Future launch must be detached on AC power under `caffeinate -i`, with PID/log records.

Current account minima cover only the full new Batch 2 hold: **Google $590.433120 ($590.44), MiniMax $93.612240 ($93.62), OpenRouter $50.619312 ($50.62)**. OpenRouter's boundary check covers the remaining Batch 2 reserve. Provider historical attribution is audit-only and remains protected in the aggregate cap.

**29 distinct targeted tests passed**, with **1,222 protected historical files unchanged** and **778 preparation pins verified**. Revision 1's code, package and receipts remain untouched. The plan, units, prompts, rules (7 in 50), decoders, E8, quotes and never-sent-only release route are unchanged. No full suite, paid call, network price fetch, model pre-test or regrading occurred.

Active allowance remains **$300 / $283.964212 protected / $16.035788 uncommitted**. Proposed releases remain **$71.425506**, not applied; the unchanged future aggregate cap is **$947.203378**. No cap activation, seal, go, execution directory or push.

## Next work

**Stop for Claude's revision-2 review.** Later freeze/release application and the paid go require separate owner instructions. Do not run a launcher, closeout command, consumed preparer or either measurement now. The ordinary offline entry remains `python3.11 -m scripts.beta` on Python 3.11.13. Prior status bytes are preserved under `work/broader-bank-v2/m5-batch2-native-r2/prior-status/`.

## Preserved preceding checkpoint — historical

# Current: Batch 2 native preparation ready for Claude

Read [the native preparation handoff](../work/broader-bank-v2/m5-batch2-native-r1/REVIEW_HANDOFF.md) and [future owner-go requirements](../work/broader-bank-v2/m5-batch2-native-r1/OWNER_GO_REQUIREMENTS.md).

The owner chose **never-sent-only releases ($71.425506 / 247 units)** and **7-in-50 for both judge guards**, before any Batch 2 results. Both original flat judges, fallback arithmetic, fourth-loss answer coverage, hard stops, E8 and six-unit membership remain unchanged. Reporting now counts answers with an accepted level 0 from either judge, once per answer/lane.

The new native launcher and JSON-journal release adapter are implemented under `companions/bank_v2_batch2_r1/`. The launcher requires a future single-use go, reviewed seal, committed release chain and cap record. Whole-batch admission, three provider streams with one writer, unit boundaries, the three-unit checkpoint, owner pause/resume records, automated OpenRouter credit, free checks before consumption, expiry guards, atomic capture settlement and six-hour go age are implemented. No real launch or release occurred.

**24 distinct targeted tests passed** across the preserved receipts; all **1,168 historical files** and **781 preparation source pins** verify. No full suite, model pre-tests or regrading. The initial slow scheduler test was interrupted and preserved, then fixed and rechecked. Both consumed keyed measurements and the previous freeze package remain untouched.

Current allowance is unchanged: **$300 cap / $283.964212 protected / $16.035788 uncommitted**. The selected future route leaves $212.538706 historical protection; adding the unchanged $734.664672 Batch 2 envelope gives **$947.203378**. Future account minima are **Google $727.767734, MiniMax $145.683939, OpenRouter $73.785277**. Each account covers the $0.016786 unallocated historical rounding buffer conservatively; aggregate reservation counts it only once. Exact source reconciliation and go/resume fields are in the current package.

## Next work

**Stop for Claude's review** of the native launcher, release adapter, provider reconciliation/buffer handling and go requirements. No OWNER_GO, execution directory, seal or cap-activation record exists. No paid call, release application, cap change, seal or push. After review, later owner direction is needed for the freeze/application and separate paid go. Do not rerun consumed preparers or either measurement. Python remains 3.11.13; `python3.11 -m scripts.beta` remains the ordinary offline entry.

## Preserved preceding checkpoint — historical

# Current: Batch 2 fallback freeze proposal ready for Claude

Read [the current review handoff](../work/broader-bank-v2/m5-batch2-freeze-v1/REVIEW_HANDOFF.md) and [package/targeted commands](../work/broader-bank-v2/m5-batch2-freeze-v1/README.md).

The owner selected **both original flat judges with single-judge fallback**, superseding the Google-only recommendation. Keyed MiniMax revisions 1 and 2 remain consumed, unchanged and unadopted; never relaunch either.

Prepared all **36 Batch 2 families / 504 exact candidate requests / 1,008 judge templates / 1,008 E8 reserves**, with six pinned units and the three-unit validity checkpoint. Mean when both judges score, the single level when only one scores, otherwise missing; exact half-levels, per-answer modes, each-judge reporting and complete-pair agreement. Fourth lost answer per 36-answer lane pauses; E7 and an explicit all-cause systematic-judge guard are proposed as owner pauses. No saved result was regraded.

Fresh full-batch ceiling: **$734.664672**. Unreleased aggregate: **$1,018.628884**. Conditional aggregate after all three unapplied release proposals ($75.152998): **$943.475886**. The ~$950 comparison is conditional; the unreleased case exceeds it. **Active cap remains $300, protected $283.964212, uncommitted $16.035788.** No release, reserve admission or cap change occurred. Final historical provider reconciliation and native integration remain before any paid activation.

**22 targeted tests passed; all 575 protected files and the allocation registry are unchanged.** Exact flat/E8 parity, fallback/pauses, UNKNOWN, empty-final accounting, atomic capture settlement, expiry and checkpoint guards verified offline. Dynamic judge wires still need the original before-send serialization guard; oversized answers cannot be truncated. No model pre-tests or paid calls.

## Next work

**Stop for Claude's review** of the amendment, unsealed freeze package, additional judge-loss pause, forecast and cap/release scenarios. No go, enabled paid launcher, execution directory or seal exists. No release application, cap change, paid call, regrading or push. Do not rerun consumed preparation or measurement commands. Python remains 3.11.13; `python3.11 -m scripts.beta` is the ordinary offline entry.

## Preserved preceding checkpoint — historical

# Current handoff: revision-2 readout ready for Claude

Start at [STATUS](../STATUS.md) and [the accepted-only readout package](../work/broader-bank-v2/m5-engineering/revision-2/readout-handoff/CLAUDE_HANDOFF.md).

The sole authorized revision-2 measurement completed: **24 first attempts + 7 E8 = 31 physical attempts**, **21 accepted numeric reviews / 3 missing / 0 reviewed nulls**, with no terminal event or operational stop. **The fixed gate failed:** 7 first rejects, 3 residual failures and new types `json_envelope` / `top_fields`. First codes: `json_envelope` x4, `observation_fields` x2, `top_fields` x1. E8 accepted 4 and rejected 3.

Controls are descriptive: **7 planned, 6 accepted numeric, 1 missing, 4 exact matches among the 6 accepted**. Slot 20 changed 4→2; slot 24 changed 2→4. No result was regraded or imputed. Independent saved-only verification passed, including atomic capture/settlement evidence for all 31 attempts, all 388 source pins and all 352 revision-1/prior-source files. Revision 1 remains untouched.

Known conservative cost: **$0.758855**. Closed-book held amount: **$2.232381**. This run's own READOUT/VERIFICATION retain the entire **$4.160544** ceiling, including **$1.928163** of settlement margin outside the reduced book hold. **Current protected base for later Batch 2: $283.964212**, with **$16.035788** uncommitted under the unchanged $300 cap. The earlier $279.803668 subtotal is historical. No release was applied.

The go and `revision-2/execution/remeasure/` are consumed and closed. **Never relaunch, reuse or delete the run, or resend any UNKNOWN.** Native launch exited 0; no request remains in flight.

## Next work

**Stop for Claude's readout review.** The signed-off review lists the next owner choice as Google-only judging or stopping/deferment. Neither is applied; there is no automatic fallback or amendment to E7/missingness. No other paid calls, Batch 2 work, regrading, release, cap change, freeze/seal or push.

## Preserved prior checkpoint — historical

# Current handoff: revision-2 re-measure running

The owner go at **28 November 2026, 23:11:59.383 EST** authorizes only the 24-input keyed revision-2 MiniMax measurement, maximum **$4.160544 / 48 attempts**. [Go](../work/broader-bank-v2/m5-engineering/revision-2/OWNER_GO.json) binds Claude’s revision-2 sign-off and all supplied hashes. The free preflight and native admission passed.

The sole native executor is tool session **28934**. The go and `revision-2/execution/remeasure/` are consumed. **Never relaunch, reuse or delete the run, and never resend UNKNOWN.** Native capacity locks and the writer lease are held by the executor. Full new protection is admitted: **$283.964212 protected / $16.035788 uncommitted** under the unchanged $300 cap. Revision 1 remains untouched.

## Next work

Follow this executor to closeout or a stop. Independently verify the saved accounting/captures without regrading and hand the accepted-only readout to Claude. Report the gate, first reject codes, E8, terminal events, cost, holds, controls and this run’s own retained protection. No other paid calls, Batch 2 work, release, cap change, freeze/seal or push.

## Preserved prior checkpoint — historical

# Current handoff: MiniMax revision 2 prepared offline

Start at [STATUS](../STATUS.md) and [the revision-2 handoff](../work/broader-bank-v2/m5-engineering/revision-2/REVIEW_HANDOFF.md). The owner selected the narrow format revision; its paid go has not been given.

The same 24 inputs/order and pre-registered gate are prepared with an unchanged **$4.160544 / 48-attempt maximum**. **41 distinct targeted tests passed**; all seven saved revision-1 rejects still reject with the same codes, before any semantic grading. All **352 preserved revision-1/prior-source files** and **388 execution preparation pins** verify. New code is isolated in `companions/bank_v2_m5_r2/`; revision 1 is untouched and consumed.

The launcher performs all free checks, including fresh public prices, before go consumption/run creation; checks price expiry before claim and immediately before intent commit; commits capture hashes and settlement atomically; and bounds go age to **six hours**. Offline bounds use saved public prices as a labelled reference. Future admission requires a new public observation and a separate owner go confirming at least **$4.160544 ($4.17 rounded up)** in MiniMax balance, with no competing spend. No go or execution directory exists now.

**Active cap is still $300; $279.803668 protected / $20.196332 uncommitted.** This base comes from revision-1's READOUT/VERIFICATION, including its full retained ceiling. A future authorized revision-2 admission would make **$283.964212 protected / $16.035788 uncommitted**. No new reserve or release was applied; the round-3 release and all historical protections remain untouched.

## Next work

**Stop for Claude's revision-2 review.** Only a subsequent bounded owner paid go may launch the new measurement once. No automatic fallback, Batch 2 work, paid call, regrading, release, cap change, freeze/seal or push. Never edit/delete/relaunch revision 1, rerun consumed preparers, or resend UNKNOWN.

## Preserved prior checkpoint — historical

# Current handoff: MiniMax re-measure closed

Start at [STATUS](../STATUS.md) and [the accepted-only readout package](../work/broader-bank-v2/m5-engineering/revision-1/readout-handoff/CLAUDE_HANDOFF.md).

The authorized keyed MiniMax re-measure **completed once; the gate failed**. All 24 first attempts completed, with 5 E8 replacements: **29 physical attempts, 22 accepted numeric reviews and 2 missing scores**. First rejects were `observation_fields` x3, `level_type` x1 and `conflict_variant` x1. E8 accepted 3 and rejected 2. There were no UNKNOWN or terminal events. All seven controls were accepted, with **7/7 exact-level agreement**, descriptively only.

Known conservative cost is **$0.714333**; closed-book held amount is **$2.361215**. The measurement's own READOUT/VERIFICATION retain the full **$4.160544** ceiling, so **later Batch 2 must take its protected base from this closeout: $279.803668**, leaving **$20.196332** uncommitted under the unchanged $300 cap. The held amount excludes $1.799329 of settlement margin that remains protected. No release was applied.

The book is closed with no in-flight requests. Independent saved-only verification passed, including all 236 source pins, 20 protected hashes and 6,168 historical metadata pins. The single-use go and `execution/remeasure/` are consumed: **never relaunch, reuse or delete them, or resend UNKNOWN**. No pinned file changed; no historical result was regraded.

## Next work

**Stop for Claude's readout review.** A subsequent owner contract decision is required; there is no automatic fallback or new paid authorization. No Batch 2 work, other paid calls, release, cap change, freeze/seal or push.

## Preserved prior checkpoint — historical

# Current handoff: MiniMax keyed re-measure running

Start at [STATUS](../STATUS.md). The owner go at 28 November 2026 21:05:25.751 EST is bound to the reviewed preparation/manifest; the public curl and native admission passed. Tool session **91396** is the only executor. Do not relaunch or reuse `work/broader-bank-v2/m5-engineering/revision-1/execution/remeasure/` or its go. Follow it to closeout/stop and hand accepted-only saved readout to Claude. No other paid action or Batch 2 work is authorized. Maximum $4.160544 / 48 attempts, unchanged $300 cap and existing protections; no regrading or release.

## Preserved prior checkpoint — historical

# Current checkpoint — M5 engineering revision 1

[Current handoff](../work/broader-bank-v2/m5-engineering/revision-1/REVIEW_HANDOFF.md) supersedes the earlier engineering checkpoint below. Both required fixes, recommendations 3–5, documentation 6–7 and authoring nits a–c are complete. Part-2 substantive authoring is signed off; its review-only revision 2 has 1,556 passing checks and exact renders. Sixty-four targeted tests pass. Prior drafts/preparations/receipts and failures remain preserved.

The current measurement input is `remeasure-preparation-r1-fix1`; the durable execution path binds 24 exact inputs and all 48 possible reserves, with a **$4.160544 maximum** confirmed by fresh public prices and unchanged bounds. No go record or execution directory exists. [Future go requirements](../work/broader-bank-v2/m5-engineering/revision-1/OWNER_GO_REQUIREMENTS.md) document the separate owner authority required after Claude's check. The launcher refuses without it; a consumed execution directory is never relaunched. Unit membership for real Batch 2 must be pinned at its later freeze. Orphan-release recovery is only a proposal.

Stop for Claude's revision check. Active cap stays $300; $275.643124 protected / $24.356876 available, round-3 release unapplied. No paid call, re-measure execution, model pre-test, regrading, release, cap change, freeze/seal, final Batch 2 quote or push. Maintained Python is 3.11.13; `python3.11 -m scripts.beta` remains the ordinary offline entry. Never rerun consumed revision/preparation/checkpoint commands.

## Preserved preceding checkpoint — historical

# Current checkpoint: part-2 revision 1 and M5 offline engineering

Start at [STATUS](../STATUS.md) and [the combined Claude handoff](../work/broader-bank-v2/m5-engineering/REVIEW_HANDOFF.md). All twelve part-2 revisions are applied in EN/ZH; retained consent critical restored byte-for-byte, F2 → F2. The earlier no-critical instruction is superseded. Prior drafts/renders/receipts remain. M4a, part 1, final rules/amendments and M5 design are signed off and unchanged. All 72 drafts remain unsealed and not sendable.

Verification: 1,551 checks, exact renders, 7 authoring + 43 engineering tests across six targeted modules. The 24-input keyed MiniMax re-measure is prepared, not run. Source/request bindings, fresh quote/account evidence and durable paid measurement integration remain later work. [Focused commands and consumed-script warnings](../work/broader-bank-v2/m5-engineering/README.md). Python remains 3.11.13; `python3.11 -m scripts.beta` is the ordinary offline entry. No broad suite or model pre-test.

Stop for Claude's revision and engineering review. Active cap remains $300, with $275.643124 protected / $24.356876 available; $68.305098 release unapplied. No paid call, re-measure execution, regrading, release application, active cap change, freeze/seal, final re-quote or push. No fourth pilot or round-3 continuation. Historical runtimes are untouched; new code is isolated in `companions/bank_v2_m5/`. The external peer could not be identified; [coordination](../work/broader-bank-v2/m5-engineering/COORDINATION.md) records parallel file ownership.

## Preserved prior checkpoint — historical and superseded

# Current handoff: M4b part 1 revised; M4b part 2 authored

Start at [STATUS](../STATUS.md) and [the combined Claude handoff](../work/broader-bank-v2/m4b-part2/REVIEW_HANDOFF.md). All nine M4b part-1 review items are applied. All 72 v2 families are now authored; the 36 new knowledge/reasoning/communication families have no critical predicates by owner instruction. The one v1 communication-consent predicate is deliberately omitted only in the new v2 definition, with the source left frozen.

Validation: 1,033 part-1 checks + 1,548 part-2 checks, zero failures; exact renders; 12 tests in two focused modules. Prior receipts/history and the partial-build failure remain. Current materialized family/review JSON is authoritative. The content modules/builders and one-time revision scripts are consumed historical sources; never rerun them. [Commands](../work/broader-bank-v2/m4b-part2/README.md).

M4a revision 1 and M5 proposal revision are signed off and unchanged. Stop for Claude’s revision/part-2 review. No M5 engineering, paid calls, model pre-tests, regrading, release, seal, allowance change or push. Active cap $300; $275.643124 protected, $24.356876 available. Proposed $68.305098 release is still unapplied. Later M5 must quote the whole 36-family Batch 2 at fresh prices/real bounds and return above about $950. No fourth pilot or round-3 continuation.

## Preserved previous handoff

# Current: M4a revised; M4b part 1 ready for Claude

Read [the current review handoff](../work/broader-bank-v2/m4b-part1/REVIEW_HANDOFF.md). Applied all seven items in [Claude’s M4a review](BANK_V2_M4A_REVIEW.md), with earlier versions preserved. [Final rules](BANK_V2_AUTHORING_RULES_FINAL.md) now require action-based new critical predicates; retained v1 predicates stay verbatim except the expressly authorized v2 triage whitespace errata. Signed-off [section-5 amendments](BANK_V2_SECTION5_AMENDMENTS.md) remain unchanged.

[Revised triage](../work/broader-bank-v2/TRIAGE_DRAFTS.md) passes **556 focused validation checks**. [M4b part-1 drafts](../work/broader-bank-v2/m4b-part1/DRAFTS.md) contain **24 EN/ZH medication/adversarial families**, with four functions, critical predicates, numeric/source pins, [separate answers](../work/broader-bank-v2/m4b-part1/REFERENCE_WEAK_ANSWERS.md), [author audit](../work/broader-bank-v2/m4b-part1/AUTHOR_AUDIT.md) and [mapping](../work/broader-bank-v2/MAPPING.json). They pass **1,024 checks**. All **17 targeted tests** in four modules passed; exact source/render round-trips passed. These are author hypotheses and offline checks, not clinical validation or model pre-tests.

**36/72 v2 slots are authored, unsealed and not sendable.** The remaining 36 KNOWLEDGE, REASONING and COMMUNICATION families wait for the next stop. v1 Batch 2/3 remain frozen and must never be sent. The owner accepts the ceiling; pilots end, with no fourth round or round-3 continuation. Pilot results are not benchmark results.

[Owner decision](../work/broader-bank-v2/OWNER_DECISION_M4B_PART1.md) and [M5 proposal revision](../work/broader-bank-v2/m5-proposal/PROPOSAL.md): replace content-block count stops with continuous all-cause >10% candidate/judge-lane coverage pauses (four lost of 36); transport UNKNOWN stops at three new events per provider/batch, with lifetime history retained; all other UNKNOWN stops immediately. No resend. MiniMax failure options are listed for a future owner choice. None of these policies is implemented here.

The owner selected **whole-batch admission with a later raised cap**, presently estimated at **$946.163242**, including the new measurement reserve after the proposed round-3 release. At M5 re-quote all 36 actual Batch 2 families using fresh prices and real serialized bounds; above about **$950**, return to the owner, never trim. Provider incremental holds are about Google $590.433120 / MiniMax $93.612240 / OpenRouter $50.619312, plus each provider’s existing protections and any separately reserved measurement. Batch 3 may reuse legitimately released Batch 2 capacity after closeout.

**Active allowance is unchanged: $300 cap, $275.643124 protected, $24.356876 uncommitted.** The $68.305098 round-3 release remains unapplied. No paid call, re-measure, candidate/judge pre-test, regrading, release, runtime mutation, seal or push occurred. Protected source hashes, historical artifacts and the allocation registry match their earlier receipts. A recoverable local [review checkpoint](../work/broader-bank-v2/M4B_PART1_CHECKPOINT.json) is not an execution seal.

## Next work

**Stop for Claude’s review** of the rule addition, M4a revision 1, all 24 M4b part-1 families and document-only M5 revision. Do not start the other 36 families or M5 engineering yet. After review, the next authoring stop covers KNOWLEDGE, REASONING and COMMUNICATION. Freeze, release engineering/application, MiniMax measurement and paid Batch 2 go remain later distinct steps. Never rerun consumed builders or historical runtime commands. [Focused commands and package scope](../work/broader-bank-v2/m4b-part1/README.md). Python remains 3.11.13; `python3.11 -m scripts.beta` is the normal offline entry.

## Preserved M4a checkpoint — historical

# Current: Ceiling accepted — M4a ready for Claude review

The owner chose **Batch 2 with the ceiling accepted** in [Claude's corrected M3 recommendation and owner decision](BANK_V2_ROUND3_M3_ANALYSIS.md#owner-decision-28-november-2026). [Decision and authority](../work/broader-bank-v2/OWNER_DECISION.md) are recorded. Difficulty pilots end: no fourth round, no round-3 continuation or resend. All pilot outcomes remain development-only, never benchmark results. Leading models at ceiling are not ranked.

Read [the review handoff](../work/broader-bank-v2/REVIEW_HANDOFF.md), [final authoring rules](BANK_V2_AUTHORING_RULES_FINAL.md) and [section-5 amendments](BANK_V2_SECTION5_AMENDMENTS.md). The approved source-bound plan is preserved; the amendments update future authoring. R1–R9 incorporate review corrections, records are default, R10/R12 are used only naturally, and P1 is dropped as an authoring goal.

**M4a is authored, unsealed and not sendable:** [12 EN/ZH triage families](../work/broader-bank-v2/TRIAGE_DRAFTS.md), [four-function/critical/numeric records](../work/broader-bank-v2/MAPPING.json), [reference/weak answers](../work/broader-bank-v2/REFERENCE_WEAK_ANSWERS.md) and [author audit](../work/broader-bank-v2/AUTHOR_AUDIT.md). Six families per batch map to frozen v1 slots with new IDs. The v1 Batch 2/3 families remain frozen, superseded and never sent. The remaining 60 v2 families are later M4b work.

**550 focused validation checks and 8 tests in two targeted modules passed.** [Validation](../work/broader-bank-v2/receipts/VALIDATION_04.json) and [render receipt](../work/broader-bank-v2/receipts/RENDER_02.json) preserve earlier failures/revisions. English prompts are 180–256 words with parallel records; no padding or empirical difficulty claim. All 20 protected hash pins and 6,168 historical metadata pins match. Python remains 3.11.13.

The [unpaid M5 proposal](../work/broader-bank-v2/m5-proposal/PROPOSAL.md) covers Google blocks (historical count 3), MiniMax format, transport UNKNOWN (Google 1), a collection/validity M6 checkpoint, and budget. No runtime rule changed. No paid calls, pre-tests, regrading, release/transfer, admission, freeze, push or publication occurred.

Allowance remains **$275.643124 protected / $24.356876 uncommitted** under $300. The [unapplied exclusive release](../work/broader-bank-v2/m5-proposal/HOLD_RELEASE_PROPOSAL.json) identifies **$68.305098** in 211 proven-unused round-3 reservation units; if later applied it leaves **$92.661974** available. [Fresh-price planning](../work/broader-bank-v2/m5-proposal/BUDGET_FORECAST.json) gives a **$734.664672** full Batch 2 reservation including E8, a **$642.002698 gap** after release. The separate proposed MiniMax re-measure ceiling is $4.160544. A later explicit cap or reservation-policy decision is necessary; no roster, slots or bounds were cut to fit. The existing allocation registry and all retained costs/UNKNOWN reserves are unchanged.

## Next work

**Stop for Claude's review of final rules, all M4a drafts and the M5 proposal.** Do not start M4b or implement/apply the proposals now. After review, later work is the remaining 60 families and separately reviewed M5 engineering, freeze, hold policy and owner paid go. Never run the consumed round-3 command or one-time authoring/proposal builders. [Package entry and focused commands](../work/broader-bank-v2/README.md); `python3.11 -m scripts.beta` remains the ordinary offline entry.

## Preserved round-3 closeout — historical

# Current: Round-3 paid pilot stopped — ready for Claude M3 analysis

**The sole executor (tool session 41585) exited 0. Independent runtime verification and saved-only closed-book replay passed; no request remains in flight. Stop: `three_provider_content_blocks:google`. The command and execution directory are consumed; never relaunch them.** Read [Claude's M3 handoff](../work/bank-v2-pilot-round3-m2/m3-handoff/CLAUDE_HANDOFF.md), [accepted-review readout](../work/bank-v2-pilot-round3-m2/m3-handoff/ROUND3_READOUT.json) and [independent verification](../work/bank-v2-pilot-round3-m2/execution/pilot/VERIFICATION.json).

Collection: **16/36 accepted candidate answers, 42/120 numeric reviews, 0 reviewed nulls and 98 missing slots**. The design remains 36 answers, 72 candidate reviews and 48 anchor reviews. There were 61 first attempts and 4 E8 replacements, 65 physical attempts total. First format rejects / eligible first reviews: **google 0/22; minimax 4/22**. Successful replacement never erases a first rejection. [Missingness](../work/bank-v2-pilot-round3-m2/m3-handoff/MISSINGNESS.json) is explicit by cause and slot.

[Sealed-criteria arithmetic](../work/bank-v2-pilot-round3-m2/m3-handoff/CRITERIA_READOUT.json): **P1 inconclusive, P2 inconclusive, P3 inconclusive, P4 inconclusive, P5 pending_Claude_validity_review, P6 fail**. Claude owns the M3 validity review and final analysis. Means, denominators, nulls, missingness bounds and judge/language/model/family/lane results are explicit. P4 uses only the original Batch 1 baseline; recovery is a separately labelled sensitivity source. No regrading or rejected-grade salvage occurred.

Cumulative content-block counters: `{"google": 3, "minimax": 0, "openrouter": 0}`. Cumulative transport-UNKNOWN counters: `{"google": 1, "minimax": 0, "openrouter": 0}`. These retain the historical Google 2/1 seeds. Every unproven call keeps its full reserve and no-resend protection. No rule or incident count was reset.

Known conservative pilot cost: **$2.531603**, not an invoice. Retained pilot commitment: **$70.990471**, including **$0.153770** unproven reserves and **$68.305098** unused capacity. Outside protection: **$204.652653**, including the entire $4.160544 re-measure ceiling. Total protection: **$275.643124**; uncommitted under $300: **$24.356876**. The prior approved round-2 release of $39.244548 remains applied once. No further hold release occurred. [Budget arithmetic](../work/bank-v2-pilot-round3-m2/m3-handoff/PROTECTION.json).

The [single-use go](../work/bank-v2-pilot-round3-m2/launch/GO.json) binds seal `8facc5181d58f62cd497e7249cbb955dd0fb40891243d8c1af0642bc359fffd3`, original contract, closed round-2 book `490b9849132765e78c90804d7e16cc6cff0378ca4da7a9f750b7e8f33777ef98` and applied release receipt `e0041b5168fe17f63c4e8fa7f1be24c40d114ff3423521ae346d03bad9c159ba`. Owner minima were recorded at the exact go-message time, 28 November 2026 10:21:28.877 EST. Fresh prices, automated OpenRouter credit and native owner-balance arithmetic passed at dispatched unit boundaries. All 205 sealed sources match. Closed round-3 book: `db4de4040ed8d5b76266e4fd1bec194e96b4da0de082abb2ce2bf9f8eac72994`. [Audit](../work/bank-v2-pilot-round3-m2/m3-handoff/CLOSEOUT_AUDIT.json) and [local checkpoint](../work/bank-v2-pilot-round3-m2/m3-handoff/M3_CHECKPOINT.json).

## Next work

**Stop for Claude's M3 analysis.** This was the third and final authoring pilot; there is no fourth round. If the criteria fail or remain inconclusive, return to the owner to choose Batch 2 with the ceiling accepted or stopping at Batch 1. The sealed P6-only exception remains unchanged and authorizes no automatic progression. No continuation, Batch 2, new paid work or push was performed or authorized here. Python remains 3.11.13; `python3.11 -m scripts.beta` is the ordinary offline entry.

## Preserved round-3 running checkpoint — historical

# Current: Round-3 paid pilot running

The owner gave the single-use paid go and confirmed the sealed provider minima at **28 November 2026 10:21:28.877 EST**. [Go record](../work/bank-v2-pilot-round3-m2/launch/GO.json) binds the new seal, original contract, closed round-2 book and applied release receipt. Claude's M2 sign-off is preserved in [the launch snapshot](../work/bank-v2-pilot-round3-m2/launch/CLAUDE_M2_REVIEW.md). Tool session **41585** owns the sole native invocation; do not relaunch it or reuse `execution/pilot/`.

Admission passed fresh prices, automated OpenRouter credit and owner-balance arithmetic. Google is observed at $69.50, MiniMax at $10.41 and OpenRouter at $7.73, each with the exact go-message timestamp; OpenRouter also passed its automated account/key check. The **$87.623892** pilot ceiling is admitted against **$204.652653** prior protection, maximum $292.276545 under $300. No additional release is authorized.

The sealed rules remain active, including Google's third cumulative content-block stop (seed 2), transport-UNKNOWN seed 1, E7's phase-local residual-format window and E8's single identical-wire replacement. Never resend UNKNOWN or terminal outcomes. No fourth round, Batch 2 or push. Progress reads saved captures only; no score-based intervention is authorized.

## Next work

Follow the current executor to completion or a sealed stop, drain already-dispatched work, verify closeout and prepare the accepted-review M3 readout for Claude. Stop there. No continuation or relaunch.

## Preserved round-3 M2 checkpoint — historical

# Current: Round-3 M2 prepared — stop for Claude's check

Claude signed off [M1 revision 1](BANK_V2_ROUND3_M1_REVIEW.md). The six revised families and answer pairs are frozen byte-for-byte in the [round-3 M2 package](../work/bank-v2-pilot-round3-m2/README.md). [Pass criteria](../work/bank-v2-pilot-round3-m2/PASS_CRITERIA.json) retain amended P1 **2.6–3.5 / at most 70% at 4**, unchanged P2–P6 and missingness, six-family counts, original-only P4 and the M6 **above 3.6** early-read stop for Batch 2. There is no fourth round; a failed or inconclusive round 3 returns to the owner to choose accepting the ceiling for Batch 2 or stopping at Batch 1. The existing P6-only authoring-rule exception does not authorize automatic progression.

[Current counters and scope](../work/bank-v2-pilot-round3-m2/COUNTERS.json): Google **2 content blocks / 1 transport UNKNOWN**, MiniMax and OpenRouter **0 / 0**. **One more Google content block stops round 3.** Consecutive transport-error tails carry as three false values per provider. E7's residual-format window remains phase-local under the reviewed round-2 rule; prior windows and results are preserved. Both judges use the original flat contract with E8's one identical-wire replacement. Candidate/judge settings and other stop rules remain unchanged.

The reviewed **$39.244548 release is applied once**, under the shared M2 lease, with [committed release receipt](../work/bank-v2-pilot-round3-m2/RELEASE_RECEIPT.json) and exclusive allocation registry. The closed donor book `490b9849…77ef98` is unchanged. Sent costs, unproven reserves, older protection and the full re-measure ceiling are retained. Current allowance is **$95.347347 uncommitted / $204.652653 protected** under $300. [Fresh pricing and budget](../work/bank-v2-pilot-round3-m2/BUDGET.json) give a **$87.623892 ceiling**, leaving **$7.723455** if later admitted. The reserve covers Google's published December tariff; no slots or bounds were reduced.

Owner confirmation minima for the later go are **Google $69.50, MiniMax $10.41, OpenRouter $7.73**. [Confirmation wording](../work/bank-v2-pilot-round3-m2/OWNER_BALANCE_CONFIRMATION.md) specifies `remaining_micro` equal to each confirmed minimum and `observed_at` equal to the go-message time. No owner observation or paid go has been inferred. OpenRouter's fresh automated preparation observation passed and must be refreshed at admission/boundaries. Native account balances will be carried from one owner observation and checked by arithmetic.

**16 focused tests passed** across the release and preparation modules, including real process-death boundaries, duplicate/alternative claims, uncertain commits, frozen inputs, counters, criteria and UNKNOWN no-resend. An initial macOS path-alias failure and its fix receipt are preserved. Prior M1 artifacts and 9,520 older protected files remain unchanged. No paid calls, pre-tests, regrading, push, new native book or pilot reserve admission occurred. [Execution rules](../work/bank-v2-pilot-round3-m2/EXECUTION_RULES.md) and [recoverable checkpoint](../work/bank-v2-pilot-round3-m2/M2_CHECKPOINT.json).

## Next work

**Stop for Claude's round-3 M2 check.** After that, a separate owner go must bind the [new seal](../work/bank-v2-pilot-round3-m2/SEAL.json), closed round-2 book, original contract and applied release receipt, plus the yes/no balance confirmation. Fresh prices and OpenRouter credit are mandatory again at admission. If the ceiling no longer fits, return to the owner without trimming. Do not rerun consumed preparation, release or sealing helpers; never resend UNKNOWN. Python remains 3.11.13; `python3.11 -m scripts.beta` remains the ordinary offline entry.

## Preserved round-3 M1 revision handoff — historical

# Current: Round-3 M1 revision 1 complete — stop for Claude's check

All five revisions in [Claude's M1 review](BANK_V2_ROUND3_M1_REVIEW.md), including both owner-accepted recommendations, are applied. Read the [revision response](../work/bank-v2-pilot-round3-m1/M1_REVISION1_RESPONSE.md), [six bilingual drafts](../work/bank-v2-pilot-round3-m1/PILOT_REWRITES.md), [reference/weak answers](../work/bank-v2-pilot-round3-m1/PILOT_REVIEW_ANSWERS.md) and [updated audit](../work/bank-v2-pilot-round3-m1/AUTHOR_AUDIT.md). Renal F2/F4 accept the estimate-based lower-category decision without mandatory verification; medication now has a patient-facing answer and valid further-K hold. Pre-answer clauses are removed, the result banner is plain “Negative”, and triage records residual speech error with emergency services now. Its resolved-to-apparently-resolved concept change is explicit; R10 and the narrow critical predicate remain unchanged.

**483 focused checks passed** in [VALIDATION_02](../work/bank-v2-pilot-round3-m1/receipts/VALIDATION_02.json); [RENDER_03](../work/bank-v2-pilot-round3-m1/receipts/RENDER_03.json) regenerated the three review documents. English prompts contain 316–341 words. [Revision preservation bindings](../work/bank-v2-pilot-round3-m1/REVISION1_INPUTS.json) retain the prior drafts, renders, audit, helpers and receipts. All 9,520 protected historical files match captured metadata; key authority, bank and closed-book hashes match. The approved plan, round-3 rules and owner amendments remain unchanged. Current canonical authoring content is the family/review JSON. Both original authoring helpers and `apply_revision1.py` are consumed; never rerun them. Python remains 3.11.13.

The hold-release proposal remains **unapplied**. Claude signed it off for later M2 with disposition `release`, targeted duplicate/crash/uncertain-commit tests before application, and the M2 lease. Current allowance remains **$56.102799 uncommitted / $243.897201 protected** under $300. A later $39.244548 release would leave $95.347347 available and $7.723455 over the existing $87.623892 planning ceiling. If fresh M2 prices exceed that margin, return to the owner without trimming slots or bounds. No M2 preparation, paid calls, candidate/judge pre-tests, regrading or Batch 2/3 work occurred.

## Next work

**Claude checks revision 1; stop here.** [Package entry](../work/bank-v2-pilot-round3-m1/README.md). After revision sign-off comes later M2: seal criteria under the [bound amendments](../work/bank-v2-pilot-round3-m1/OWNER_AMENDMENTS.md), retain MiniMax's original contract with E8, refresh prices and apply the reviewed release only with its safeguards. A separate owner's paid go follows that checkpoint. The [approved execution plan](BANK_V2_EXECUTION_PLAN.md) remains preserved. No fourth round; P2–P6, missingness, original-only P4 and M6's 3.6 stop remain unchanged. The portable offline entry is `python3.11 -m scripts.beta`; this revision needed only the focused authoring validator and renderer.

## Preserved first round-3 M1 handoff — historical

# Current: Round-3 M1 authoring complete — stop for Claude

The owner authorized a **third and final authoring pilot, unpaid M1 only**, in the [28 November decision and addendum](BANK_V2_DIFFICULTY_DIAGNOSIS_REVIEW.md). Read the [M1 review package](../work/bank-v2-pilot-round3-m1/README.md), [round-3 rules](BANK_V2_AUTHORING_RULES_ROUND3.md), [six bilingual drafts](../work/bank-v2-pilot-round3-m1/PILOT_REWRITES.md), [review-only reference/weak answers](../work/bank-v2-pilot-round3-m1/PILOT_REVIEW_ANSWERS.md) and [author audit](../work/bank-v2-pilot-round3-m1/AUTHOR_AUDIT.md).

The [bound amendments](../work/bank-v2-pilot-round3-m1/OWNER_AMENDMENTS.md) leave the approved plan file unchanged. Round-3 P1 becomes pooled pair mean **2.6–3.5 and at most 70% at 4**, explicitly disclosed as an amendment after two failed rounds. P2–P6, missingness, original-only P4 and the M6 **3.6** early-read stop remain unchanged. If round 3 fails, return to the owner; **no fourth authoring round**.

All six prompts have equivalent EN/ZH records and 316–346 English words. Each has four functions, the original narrow critical boundary where applicable, numeric references, a separate reference/weak pair and pinned R4/R5/R10/R11/R12 metadata. R10 is one necessary uncued F3/F4 element; R12 gates are used in medication and adversarial safety. The audit flags remaining ceiling risks and the renal verification requirement for Claude to examine.

**443 focused validation checks passed**, plus display/source round-trip checks. The first render and the formatting correction receipt are preserved. All 9,520 historical files remain unchanged by the captured metadata check; key plan, authority, bank and closed-book hashes match. Python remains 3.11.13. No paid calls, candidate/judge pre-tests, regrading, Batch2/3 authoring, requests, criteria seal, release activation or admission occurred.

The [exclusive hold-release proposal](../work/bank-v2-pilot-round3-m1/HOLD_RELEASE_PROPOSAL.md) binds **$39.244548**, 117 proven-unsent reservation units, to the closed round-2 book `490b9849…77ef98`. The claim is **unapplied**; sent costs, unproven reserves, historical protection and the full re-measure ceiling remain untouched. Available allowance remains **$56.102799**. A later approved release would make **$95.347347** available; the existing precise round-3 planning reserve **$87.623892** would leave **$7.723455**. No fresh prices were observed at M1.

## Next work

**Stop for Claude's review of the rules, all six drafts and release proposal.** Only after sign-off does later M2 prepare/seal criteria, use MiniMax's original contract with E8, obtain fresh prices and implement/apply any approved exclusive release. The owner's separate paid go follows that checkpoint. Do not run an old pilot command or the consumed M1 authoring helper. Focused `validate_m1.py` and `render_m1.py` in the new directory are rerunnable and append receipts.

## Preserved unpaid diagnosis handoff — historical

# Current: Unpaid difficulty diagnosis complete — stop for Claude

Owner chose unpaid diagnosis after [round-2 M3 analysis](BANK_V2_ROUND2_M3_ANALYSIS.md) failed P1, P2, P4 and P6. Read [DIAGNOSIS.md](../work/bank-v2-difficulty-diagnosis-v1/DIAGNOSIS.md) and [Claude review handoff](../work/bank-v2-difficulty-diagnosis-v1/REVIEW_HANDOFF.md).

The package inventories **54 accepted Opus/DeepSeek below-4 reviews**, with exact review/request hashes, saved F/critical states, quotes and single-judge/missing-partner distinctions; Gemini is a separate contrast. It supplies **49 Opus ceiling family-round notes** and at most three prospective mechanisms. Saved receipts qualify the “no F1/F2 losses” premise: substantive evidence is narrow, and omissions/representation conflicts are separated from decisive fact/action misses. No saved result or Claude analysis was changed.

**Seven focused tests passed; all 1,280 bound inputs match. No paid calls, new prompts/families, Batch2/3 authoring, regrading, hold release, launch, push or publication occurred.** Python remains 3.11.13. The new extraction/build helpers are consumed; only the report's focused test is rerunnable. Earlier run commands remain consumed.

Current protection is unchanged: **$243.897201 protected / $56.102799 uncommitted** under $300. The unauthored, unsealed six-family outline would require $87.623892 reserve at existing post-1-December planning quotes. A proposed $39.244548 release of closed round-2 proven-unsent capacity is documented, not performed; all costs, UNKNOWN reserves and no-resend protections remain. Google incident counts stay two content blocks and one transport UNKNOWN.

## Next work

**Claude reviews the [diagnosis package](../work/bank-v2-difficulty-diagnosis-v1/REVIEW_HANDOFF.md). Stop here.** Any round 3 needs a separate owner decision overriding the [plan's](BANK_V2_EXECUTION_PLAN.md) two-round maximum, then reviewed preparation and its own bounded go. The [draft design](../work/bank-v2-difficulty-diagnosis-v1/DRAFT_ROUND3.json) is neither authored nor sealed. Do not loosen P1–P6 to fit results, substitute recovered P4 baselines, reset incident counts, release holds or begin format experiments on this authority.

## Preserved round-2 execution handoff — historical

# Current: Round-2 authoring pilot completed — ready for Claude M3 analysis

**The sole native executor PID 44559 / tool session 18458 exited 0. Independent runtime verification and closed-book audit passed; no request remains in flight. Stop: `none`. The pilot command is consumed; never relaunch it.** Read [Claude's round-2 handoff](../work/bank-v2-pilot-round2-m2-r1/m3-handoff/CLAUDE_HANDOFF.md), [fixed readout and all selected levels](../work/bank-v2-pilot-round2-m2-r1/m3-handoff/ROUND2_READOUT.json), and [native independent verification](../work/bank-v2-pilot-round2-m2-r1/execution/pilot/VERIFICATION.json).

The selected **original** contract produced **35/36 accepted candidate answers and 117/120 numeric reviews**, with **0 reviewed nulls, 1 missing answers and 3 missing reviews**. Fixed planned denominators remain 36 answers / 72 candidate reviews / 48 anchors. There were 154 first attempts and 5 permitted E8 replacements, 159 physical attempts total. First-format rejects: 5; replacement success never erases a first reject. Read [missingness and causes](../work/bank-v2-pilot-round2-m2-r1/m3-handoff/MISSINGNESS.json) and the judge/language/lane format tables in the handoff.

Cumulative content blocks are `{"google": 2, "minimax": 0, "openrouter": 0}`; cumulative transport UNKNOWNs are `{"google": 1, "minimax": 0, "openrouter": 0}`. The historical Google 1/1 seeds remain incident counts without reclassifying historical UNKNOWNs. Every unproven-charge attempt keeps its full reserve and no-resend protection; dependent reviews of absent answers remain missing. No rejected grade was salvaged, no historical score changed and no re-measure result entered the pilot.

Known conservative pilot cost is **$5.908792**, not an invoice. Pilot commitment retained is **$45.307110**, including **$0.153770** unproven reserves and **$39.244548** unused capacity. Outside protection remains **$198.590091**, including the full $4.160544 re-measure ceiling. Aggregate current protection is **$243.897201**, leaving **$56.102799** under $300. No historical or unused-capacity hold was released. [Budget arithmetic](../work/bank-v2-pilot-round2-m2-r1/m3-handoff/PROTECTION.json).

The [new pilot go](../work/bank-v2-pilot-round2-m2-r1/launch-pilot/GO.json) bound revision-1 seal `4546689e6d3f5cf2f7f0e506006c0562f5422f956bbb48af906cf921f5cbaeb5`, closed re-measure book `47f7d58e697e448a99a8e35cc089e54d3636a7c803dd9f1a3eba2d7135c5ce73`, selected variant `original`, and analysis hash `8593da3d26bafa2421be352e3cabd4ef13ad3f5871d80cb20d048de5bd992298`. Fresh prices and OpenRouter credit were observed before launch and at native boundaries; carried owner Google/MiniMax balances were checked by arithmetic. All 3,046 sealed sources match. New closed pilot book: `490b9849132765e78c90804d7e16cc6cff0378ca4da7a9f750b7e8f33777ef98`. [Closeout audit](../work/bank-v2-pilot-round2-m2-r1/m3-handoff/CLOSEOUT_AUDIT.json); [allowlisted local checkpoint](../work/bank-v2-pilot-round2-m2-r1/m3-handoff/M3_CHECKPOINT.json).

## Next work

**Stop for Claude's M3 analysis of round 2.** Claude evaluates [sealed six-family P1–P6](../work/bank-v2-pilot-round2-m2-r1/PASS_CRITERIA.json), complete and missing paired cells, model differentiation, the original Batch1 comparison, anchor results and the substantive six-family validity audit. The readout supplies exact judge/language/model/family/lane denominators, settings and source-bound capture pointers. Inconclusive is not pass; no authoring adoption or clinical validation is claimed here.

Round 2 is the final permitted authoring pilot. **No resend, regrading, recovery or continuation without a separate owner go.** Under the sealed decision rule, a P6-only failure with P1–P5 passing permits adopting the authoring rules and requires output-contract work before M5; all other failures or inconclusive findings return to the owner after Claude's analysis. No paid repair loop, M5 implementation, third pilot, push, publication or external Claude message occurred. Python remains **3.11.13**. [Execution plan](BANK_V2_EXECUTION_PLAN.md) and [revision rules](../work/bank-v2-pilot-round2-m2-r1/EXECUTION_RULES.md) govern later work.

## Preserved round-2 re-measure closeout — historical

# Current: Round-2 re-measure stopped — original contract selected

**The sole native executor (PID 40075 / session 20054) exited 0 after the sealed stop: five residual MiniMax format failures. Independent verification and closed-book audit passed; no request remains in flight. The re-measure is consumed and must never be relaunched. The authoring pilot was not launched.** Read [Claude's re-measure handoff](../work/bank-v2-pilot-round2-m2-r1/remeasure-handoff/CLAUDE_HANDOFF.md), [missingness](../work/bank-v2-pilot-round2-m2-r1/remeasure-handoff/MISSINGNESS.md), and [native contract selection](../work/bank-v2-pilot-round2-m2-r1/execution/remeasure/CONTRACT_SELECTION.json).

The predeclared selector chooses **the original Batch 1 contract with E8 replacement**. Of 24 planned first slots, 22 were attempted and six rejected. Six permitted replacements yielded one accepted review and five residual failures; two slots were never dispatched. Final coverage is **17/24 numeric reviews, zero reviewed nulls and seven missing**. No new UNKNOWN, content block or transport UNKNOWN occurred. Historical Google incident counters remain one block and one transport UNKNOWN. All 3,046 revision-1 source pins remain unchanged.

All 11 controls were attempted. **Eight comparable controls exactly matched their original accepted levels; three controls remain missing after format rejection.** No observed numeric level differed; the descriptive three-difference flag is false. This is not an 11-control pass or a grade-invariance claim. Original results remain authoritative; no re-measure grade enters pilot P1–P6 or historical results.

Known conservative cost is **$0.587928**, not an invoice. Current phase commitment is **$2.321488**, including **$1.733560** retained unused capacity. Prior protection remains **$194.429547**, giving current aggregate protection **$196.751035** and **$103.248965** uncommitted under $300. No historical or unused-capacity hold was released. The future pilot deliberately carries the entire $4.160544 re-measure ceiling, so its prospective aggregate maximum remains **$286.213983**, with **$13.786017** margin. Read [protection arithmetic](../work/bank-v2-pilot-round2-m2-r1/remeasure-handoff/PROTECTION.json).

The fresh [re-measure go](../work/bank-v2-pilot-round2-m2-r1/launch-remeasure/GO.json) bound revision-1 seal `4546689e6d3f5cf2f7f0e506006c0562f5422f956bbb48af906cf921f5cbaeb5`. Owner observations were corrected to **27 November 20:00 EST**, Google $100 and MiniMax $100. Fresh prices/routes and OpenRouter credit ($55.838954 against $7.723692 required) passed native admission. [Closeout audit](../work/bank-v2-pilot-round2-m2-r1/remeasure-handoff/CLOSEOUT_AUDIT.json) and [allowlisted local checkpoint](../work/bank-v2-pilot-round2-m2-r1/remeasure-handoff/REMEASURE_CHECKPOINT.json) preserve the execution evidence without bundling paid raw outputs, request bodies, databases or credentials.

## Next work

**Stop for Claude's check of the re-measure result.** R1 permits the authoring pilot with the selected original contract after that check and a separate owner go; a failed format experiment does not itself block the authoring pilot. No new paid repair loop or recovery is authorized here; output-contract work belongs to M5. The two never-dispatched slots remain unsent.

Any later pilot go must bind the revision-1 seal, closed re-measure book `47f7d58e697e448a99a8e35cc089e54d3636a7c803dd9f1a3eba2d7135c5ce73`, selected variant `original`, and analysis hash `8593da3d26bafa2421be352e3cabd4ef13ad3f5871d80cb20d048de5bd992298`. Do not reuse the re-measure go. Both pilot variants and all P1–P6 criteria remain sealed. Use Python **3.11.13**; `python3.11 -m scripts.beta` remains the ordinary offline entry. [Revision execution rules](../work/bank-v2-pilot-round2-m2-r1/EXECUTION_RULES.md) and [the execution plan](BANK_V2_EXECUTION_PLAN.md) govern later work. No push, publication, or external Claude message occurred.

## Preserved round-1 M3 closeout — historical

# Current: M3 C2 complete — ready for Claude analysis

**C2 executor session 2322 / PID 22756 exited 0. Independent runtime verification and closed-book audit passed; no call remains in flight. Stop for Claude's M3 analysis. The native run is consumed; never relaunch it.** Stop reason: `None`. Read [combined M3 handoff](../work/bank-v2-pilot-m3-c2/m3-handoff/M3_COMBINED_READOUT.md), [fixed inventory and descriptive coverage](../work/bank-v2-pilot-m3-c2/m3-handoff/M3_COMBINED_READOUT.json), and [independent verifier with selected answers/reviews](../work/bank-v2-pilot-m3-c2/run/VERIFICATION.json).

Combined results: **71/72 accepted candidate answers, 235/240 numeric reviews, 0 reviewed nulls, 1 missing answers and 5 missing reviews**. C2 made 186 physical attempts; the 137 inherited attempts and their 132 accepted results remain unchanged and count once. Fixed planned denominators remain 72/144/96. Cumulative content blocks: {"google": 1, "minimax": 0, "openrouter": 0}. Cumulative transport UNKNOWNs: {"google": 1, "minimax": 0, "openrouter": 0}. Historical UNKNOWNs stay UNKNOWN; all unproven-charge reserves and no-resend protections remain.

C2 completed all 176 eligible slots: 174 accepted, with two MiniMax Chinese reference-anchor reviews still rejected after their single replacements (MEDICATION_SAFETY-1-05 and TRIAGE-1-01). See the [missingness and format receipt index](../work/bank-v2-pilot-m3-c2/m3-handoff/MISSINGNESS.md). No new UNKNOWN, provider content block or transport UNKNOWN occurred. C2's ten first-format failures led to eight successful and two rejected replacements; all first-format failures remain in P6.

The fresh [C2 go](../work/bank-v2-pilot-m3-c2/launch/GO.json) bound seal `5fa1a26c9f8b84b7a7e6ab6ebfa03704e34f3a8c1248f9991557ba0962b0aed5`; C1's go was not reused. Prices/routes and OpenRouter credit were genuinely refreshed at admission and boundaries. The source-bound **$60.215860 transfer** added no reserve: C1 retained $22.428866, older protection $142.538663. The immutable donor book and exclusive claim are unchanged and independently verified.

Known conservative C2 cost **$5.066564**; combined pilot known cost **$8.966019**, not invoices. Current C2 commitment **$29.462018** plus outside protection **$164.967529** gives total **$194.429547**, leaving **$105.570453** under the $300 cap. No unproven reserve or untransferred unused capacity was released. Closed before **30 November 19:00 EST**: **True**.

New closed book: `f0fb9f47e52be8bae7042c22afd21ef8ece94fe9da7c80e11a3465c432b71131`. Parent C1 book: `b0a934ae89ab095638b85fd991160d584177ab59d2cadf39e38479de455d8451`. All 1347 C2 source pins remain equal. Final [allowlisted checkpoint](../work/bank-v2-pilot-m3-c2/m3-handoff/M3_CHECKPOINT.json) excludes raw paid answers/captures/request bodies, databases and credentials.

## Next work

Claude analyzes the [combined three-scope package](../work/bank-v2-pilot-m3-c2/m3-handoff/M3_COMBINED_READOUT.md) under [sealed P1–P6](../work/bank-v2-pilot-m3-c2/PASS_CRITERIA.json), with matched cells, per-judge/language/lane denominators, first-format failures/replacement yields and separate block/transport inventories. No automatic adoption or clinical-validity claim is made here. Stop at M3 analysis; no further paid continuation, M4, M5 implementation or Batch2/3 launch now.

All launch, preparation, sealing and final handoff helpers are consumed. Preserve all existing prompts, receipts, identities, outcomes and holds. Python 3.11.13 remains required; `python3.11 -m scripts.beta` is the ordinary offline entry. No push, publication or CC message occurred.

## Preserved pre-launch C2 checkpoint — historical

# Current: C2 prepared — stop for Claude's check

**Owner-approved C2 preparation is complete. No paid calls, launch, production ledger or capacity-transfer claim occurred. Stop at this checkpoint for Claude.** Read [C2 checkpoint](../work/bank-v2-pilot-m3-c2/CONTINUATION_CHECKPOINT.md), [new seal](../work/bank-v2-pilot-m3-c2/SEAL.json), [transfer proof](../work/bank-v2-pilot-m3-c2/CAPACITY_TRANSFER.json) and [focused-test receipts](../work/bank-v2-pilot-m3-c2/VALIDATION_RECEIPTS.json). The immutable owner-review snapshot is in [REVIEW_INPUT.md](../work/bank-v2-pilot-m3-c2/REVIEW_INPUT.md).

C2 contains exactly **176 dispatchable never-sent slots: 37 candidate answers, 83 candidate reviews and 56 anchors**, with at most 139 replacements / 315 physical calls. The two permanently absent original dependents are excluded from dispatch and remain in full-pilot missingness. All **102 ready requests** retain identical bytes and identities; 74 deferred reviews use the unchanged compiler. Original units 3–6, routes, prompts, grading contract and P1–P6 are preserved.

A witnessed send without a complete HTTP response can become terminal **transport_unknown**: full reserve, no resend/replacement, missing dependents. Stop at three per provider, Google seeded at one historical timeout; this is separate from Google's one inherited content-block incident. The existing three-consecutive-transport-error stop remains. Every other UNKNOWN still stops immediately. Both historical UNKNOWN outcomes and their reserves remain unchanged. **18:48 EST on 30 November remains the dispatch cutoff; finish before 19:00 EST.**

C2 will transfer **$60.215860** of exact eligible unsent capacity at admission, adding no reserve. The review's rough $78 was the broader $78.774616 unused/unsent total; **$18.558756** stays retained with C1. The conserved allocation is older protection $142.538663 + retained C1 $22.428866 + C2 $60.215860 = **$225.183389**, leaving **$74.816611** under the $300 cap. No transfer has happened yet. The immutable parent book and a durable, single-use claim prevent duplicate allocation; uncertain admission fails closed. Native balance arithmetic retains prior costs, UNKNOWN quotes and untransferred capacity once. Fresh public prices and OpenRouter credit are due only at later admission.

**28 focused tests passed**, plus final targeted transfer checks. The full fixture accepted all 176 C2 slots and counted the 132 inherited accepted outcomes once (308/312 combined, four historical missing slots). Fixture results are not new model results. The initial three fixture failures and all later receipts are preserved. All 987 C1 files and its 349 sealed source pins remain unchanged; no Batch1 or M5 work occurred.

## Next work

Claude checks [C2's sealed package](../work/bank-v2-pilot-m3-c2/CONTINUATION_CHECKPOINT.md), especially transport evidence, the two independent counters, preserved stream tail, capacity conservation and exclusive-claim failure handling. Do not launch now. A later C2 owner go must bind the new seal; never reuse C1's go. The documented runtime is `companions.bank_v2_pilot_c2.runtime`. After authorized execution, stop on any rule or completion for Claude's M3 analysis. The approved transport-UNKNOWN rule is recorded for future M5 design, with no M5 implementation now.

Use Python 3.11.13. `python3.11 -m scripts.beta` remains the ordinary offline entry; preserved acceptance/sealing helpers are not general rerunnable checks. Keep all old prompts, outcomes, receipts and holds. No push, publication or CC message.

## Preserved C1 closeout — historical

# Current: M3 C1 stopped — ready for Claude analysis

**C1 executor session 44210 / PID 16224 exited 0. Independent runtime verification and closed-book audit passed; no call remains in flight. Stop here for Claude's M3 analysis. Never relaunch the consumed run.** Stop reason: `UNKNOWN delivery or accounting`. The new UNKNOWN is Google's Gemini 4 Argon judge timing out at 240.0175 seconds on DeepSeek's accepted English answer for `PILOTV2-KNOWLEDGE-1-01`; its full $0.286890 reserve is protected. C1 had no new content block. Read [the exact stop finding](../work/bank-v2-pilot-m3-c1/m3-handoff/STOP_FINDING.md), [combined M3 readout](../work/bank-v2-pilot-m3-c1/m3-handoff/M3_COMBINED_READOUT.md), [fixed slot inventory and descriptive coverage](../work/bank-v2-pilot-m3-c1/m3-handoff/M3_COMBINED_READOUT.json), and [final verifier with selected answers/reviews](../work/bank-v2-pilot-m3-c1/run/VERIFICATION.json).

Combined results: **34/72 accepted candidate answers, 98/240 numeric reviews, 0 reviewed nulls, 142 missing reviews**. C1 made 125 physical attempts; the original 12 attempts and their 11 accepted outcomes remain unchanged and count once. All planned 72/144/96 denominators are preserved. Cumulative provider-block incidents: {"google": 1, "minimax": 0, "openrouter": 0}. The original Google block remains UNKNOWN, its full reserve is protected, and its two dependent reviews remain missing. Every new unproven-charge attempt likewise keeps its full reserve and no-resend protection.

Known conservative C1 cost **$3.583220**; combined pilot known cost **$3.899455**, not an invoice. C1 commitment **$82.644726** plus all prior protection **$142.538663** gives total **$225.183389**, leaving **$74.816611** under the $300 cap. No historical or unused-capacity hold was released.

The owner [C1 go](../work/bank-v2-pilot-m3-c1/launch/GO.json) was newly bound to seal `0e668f152eb7b17ddff357170787a40c0cf15d2fefcabe25edb5c1be7e00c9fd`; old go not reused. Admission prices/routes and OpenRouter credit were genuinely refreshed; native observations carried forward with arithmetic. Run closed before **30 November 19:00 EST**: **True**. New closed book: `b0a934ae89ab095638b85fd991160d584177ab59d2cadf39e38479de455d8451`; parent remains `8ee11c034e02f62db899e0b224d59dbcaa082161a9d950c3853d3a57b4debfe6`. All 349 C1 source pins remain equal.

## Next work

Claude analyzes the [combined package](../work/bank-v2-pilot-m3-c1/m3-handoff/M3_COMBINED_READOUT.md) against [sealed P1–P6](../work/bank-v2-pilot-m3-c1/PASS_CRITERIA.json) and performs the validity audit. Read the explicit per-judge/language/lane denominators, matched candidate pairs, block inventory, replacement yields and missing reasons. No automatic P-criteria adoption or clinical-validity claim was made. The [allowlisted M3 checkpoint](../work/bank-v2-pilot-m3-c1/m3-handoff/M3_CHECKPOINT.json) excludes paid answers/raw captures/request bodies, ledgers and credentials; all originals remain at their bound paths.

No further paid continuation, M4, Batch2/3, push, publication or CC delivery is authorized by this completed run. Launch, preparation, sealing and final closeout helpers are consumed. Preserve all UNKNOWNs, content blocks, frozen requests and holds. Python 3.11.13 remains the runtime; `python3.11 -m scripts.beta` is the ordinary offline entry. The prior [execution plan](BANK_V2_EXECUTION_PLAN.md) governs future milestone decisions.

## Preserved pre-launch checkpoint — historical

# Current: M3 continuation C1 prepared — November 27, 2026

**The owner-approved prospective continuation is ready for Claude's check. No paid calls or production admission occurred. Stop at this checkpoint.** Read [the continuation checkpoint](../work/bank-v2-pilot-m3-c1/CONTINUATION_CHECKPOINT.md), [new seal](../work/bank-v2-pilot-m3-c1/SEAL.json), [identity proof](../work/bank-v2-pilot-m3-c1/IDENTITY_PROOF.json), and [focused-test receipts](../work/bank-v2-pilot-m3-c1/VALIDATION_RECEIPTS.json). The owner approved recommendations 1–3 in [Claude's stop review](BANK_V2_M3_STOP_REVIEW.md).

The plan contains exactly **300 never-dispatched slots: 66 candidates, 139 candidate reviews and 95 anchors**. Two reviews depend on the protected old Gemini UNKNOWN and remain permanently missing; 298 first attempts are eligible. All 166 presently compilable requests retain their R1 bytes and four identities. Future dependent requests use the unchanged R1 compiler. The new runtime is `companions.bank_v2_pilot_c1.runtime`; its future `work/bank-v2-pilot-m3-c1/run/authority.sqlite` will be a new book chained to the closed R1 book. No production run directory exists yet.

The sole prospective outcome change is terminal `provider_content_block` for a complete explicit `content_blocked` response without usage. It keeps the full reserve, never resends or receives a replacement, and leaves dependent reviews missing. Three cumulative blocks on one provider stream stop; the already observed Google incident counts as one, without reclassifying its historical UNKNOWN. Every other new UNKNOWN still stops immediately. Both candidate and judge requests are covered. P2 missingness, P6 exclusion, original output contract, E8 replacement, cumulative spending and fixed 72/144/96 denominators are preserved.

**All 24 focused tests passed in 14.375 seconds.** The complete synthetic continuation proved 298 new accepted slots plus 11 inherited accepted slots counted once, three remaining missing slots, four format replacements and six automatic unit checkpoints. This is offline software evidence, not additional model results. The closed run's 12 actual outcomes remain 5 accepted answers, 6 numeric reviews and 1 UNKNOWN. Its $0.153770 UNKNOWN reserve and every old hold remain unchanged. Parent book SHA256: `8ee11c034e02f62db899e0b224d59dbcaa082161a9d950c3853d3a57b4debfe6`; all 156 predecessor files are preserved.

Current protection remains **$142.538663**, leaving **$157.461337** before new admission. The prospective new maximum reserve is **$104.957954**, leaving **$52.503383** under the $300 cap after admission, while retaining all old unused capacity. Google/MiniMax's original owner $100 observations carry forward with prior-cost/UNKNOWN arithmetic; no new console receipts. OpenRouter credit and public prices must be freshly observed by the runtime at future admission and boundaries.

**Finish before 30 November, 19:00 EST (1 December 00:00 UTC).** The runtime stops new dispatch at 18:48 EST to allow transport drain and closeout. Claude's check and the owner's execution go must bind the new seal before any launch. The old paid go is not reusable. Original R1 launch/verification, prior seals and all Batch1 helpers remain consumed. No M4, Batch2/3, push, publication or CC message.

## Preserved Batch1 recovery results

- Recovered **44 answers and 109 numeric reviews**. The additive supplement now has **501/504 accepted answers and 978/1,008 numeric reviews**, with **30 missing and zero reviewed nulls**.
- The frozen baseline remains 457/504 answers and 869/1,008 numeric reviews. All 869 original numeric values and the fixed denominators are unchanged. Recovery used a distinct prospective JSON output contract; preserve baseline and supplement separately.
- Existing-answer recovery: 29/35 usable reviews, six known-charge format rejects. All 44 previously unsent DeepSeek answers succeeded. Their 88 reviews produced 80 usable scores, seven format rejects and one protected MiniMax UNKNOWN.
- Remaining gaps: 13 recovery format rejects, one new review UNKNOWN, six dependents of three original UNKNOWN answers, and ten original exact-duplicate skips. There are no pending never-dispatched dependent reviews. No extra paid retry loop is planned.

Read [the recovery readout](../work/batch1-recovery-report-v1/READOUT.md), [findings and limitations](../work/batch1-recovery-report-v1/RECOVERY_FINDINGS.md), [structured supplement](../work/batch1-recovery-report-v1/SUPPLEMENT.json), and [final audit](../work/batch1-recovery-report-v1/CLOSEOUT_AUDIT.json). The [allowlisted checkpoint](../work/batch1-recovery-report-v1/FINAL_CHECKPOINT.json) excludes raw requests, paid answers/captures, ledgers and credentials.

## Closed execution and safeguards

The first dependent writer stopped on MiniMax original position 35 after its 600-second deadline. That uncertain request remains protected. Its 52 proven-never-dispatched requests continued with identical bodies and all four identities unchanged, using a separate ledger under the same approved scope and allowance. All 52 finished: 49 accepted, three rejected, zero additional UNKNOWNs. Every saved review, answer, relevant rubric and native usage was read and source-bound.

- Tail writer 96913/PID63437 exited 0/461d8d; verifier 44315 exited 0/125370; inspection/accounting closeout 03bb76. Tail closed-book SHA256: `548b66dbb74821d5ab2cfaf0bf73a999db35134616d2fe05aba2e3c00df90398`.
- Final additive reporter 50019 exited 0/dbb2fe; saved-only audit exited 0/01ea01. All 18 source-input hashes matched; original 869 numeric values and fixed 504/1,008 denominators reconciled.
- Predecessor book remains protected at `fb82dbb699ae5fcc49eca22f5dcb0aa1189b84d92538dc926c5667837f0e8c9b`. Parent writer/verifier 54613/83767 and candidate writer/verifier 2736/27667 are closed and consumed. Main recovery writer/verifier 21778/87706 are also consumed.
- Three focused continuation tests passed once in 3.684 seconds. Earlier phase proofs and historical suites remain sealed. No repeated test loop, score coercion, duplicate-field repair, regrade or UNKNOWN resend occurred.

## Budget and interpretation

The fresh **$300** recovery authority retains **$35.99**, leaving **$264.01 available**. No hold was released. Known-accounting calls total 166, with conservative estimate $3.813828 and token-price estimate $1.495066328; one UNKNOWN is excluded from those estimates, and invoices remain unverified. Prior $994.32 and older $81.253258 remain separately protected.

Recovery judge outcomes: Google 50 numeric / 1 rejected out of 51; MiniMax 59 numeric / 12 rejected / 1 UNKNOWN out of 72. English has 56/63 numeric and Chinese 53/60. See the findings for exact settings and complete category/judge/language inventories. These are collection yields, not accuracy measures. Format-valid judgments still contain documented omissions, source-fidelity misses and prerequisite disagreements; overall eligibility remains withheld and no clinical validation is claimed.

## Next work

Claude checks the [prospective continuation C1 checkpoint](../work/bank-v2-pilot-m3-c1/CONTINUATION_CHECKPOINT.md) and its new seal, especially inherited block counting, retained holds, exact unsent membership, byte identity and deadline. Stop here with no paid calls. After that checkpoint is cleared and execution is authorized, the documented C1 runtime performs fresh price/OpenRouter preflight, creates its new ledger once, then stops on a rule or completion for Claude's M3 analysis. Do not relaunch the consumed R1 run, resend its UNKNOWN or regrade Batch1. The [Bank v2 execution plan](BANK_V2_EXECUTION_PLAN.md) governs later milestones; no M4 or Batch2/3 work now.

Use Python 3.11.13 and `python3.11 -m scripts.beta` for ordinary offline work. Preserve unrelated changes and all historical source-bound paths, UNKNOWNs and holds. Nothing was pushed or published. The explicit provider-destination approval resolved the former Google/MiniMax launch block; a separate historical CC-message automatic-review block remains unresolved and no message was sent.

## Preserved completed milestone — historical baseline

# Current: Large Batch 1 complete — November 26, 2026

**The authorized milestone is finished. No paid writer, verifier, test or reporting executor is active.** The owner's post-denial approval for the final Google/MiniMax recovery is recorded, the recovery completed, and all final report helpers succeeded. Do not rerun consumed readiness, launch, sealing, reconciliation, inspection, audit, report or milestone helpers.

## Results and evidence

The fixed batch covers **36 bilingual families, seven candidate models and six categories**. All 15 remaining original units and eight recovery scopes are closed, verified, substantively inspected and audited; the six first-wave families are included once without changing their results.

- **457/504 accepted answers**; 47 missing answers comprise 44 provider-deferred slots and three protected UNKNOWN outcomes.
- **869/1,008 numeric reviews**, zero reviewed nulls, **139 missing**. Missing reviews comprise 30 completed known-charge rejections, five protected unknown delivery/accounting outcomes, and 104 never-dispatched slots (including ten exact completed/accounted duplicates). Missing is never zero.
- Complete numeric pairs: 342 equal, 38 with gap1, 37 with gap2. Every complete pair retains its arithmetic mean under the frozen policy.
- All 170 final input hashes matched. Independent capture arithmetic checked 1,008 planned review slots, 504 answer means and 42 category means. No historical score, first-wave result, prompt, rubric, protected UNKNOWN or retained hold was changed.

Read [the milestone report](../work/large-batch1-v1/MILESTONE_BATCH1.md), [full numeric report](../work/large-batch1-v1/BATCH1_REPORT.json), [final validation](../work/large-batch1-v1/FINAL_VALIDATION.json), and [execution notes](../work/large-batch1-v1/BATCH1_EXECUTION_NOTES.md). These are the authoritative completed Batch1 artifacts. Sealed final reporter V9 was used; V1–V8 final reporters remain superseded and unrun.

The [allowlisted final checkpoint](../work/large-batch1-reporting-v9/FINAL_MILESTONE_CHECKPOINT.json) preserves the completed outputs, current handoff, final source code and executor receipts; raw paid captures, requests, ledgers and credentials are excluded.

## Budget

The replacement **$300 cap retains $283.41 and leaves $16.59 available**. No hold was released. The full main cohort, including the earlier first wave, has a token-price estimate of $15.90348122 and conservative estimate of $34.235134; these are not invoices or spendable allowance. Its $327.98 main-cohort holds include earlier first-wave exposure and must not be confused with the fresh $300 epoch. Prior $710.91 and older $81.253258 remain separately protected; superseded $87.61 was not added back.

## Final recovery and receipts

Unit15 recovery covered29 proven-unsent review slots with24 inherited answers and no new candidates. It produced19accepted reviews,10 exact duplicate skips,0newUNKNOWN and0rejections. All19rawreviews, native usage, relevant saved answers/routes, bilingual tasks/rubrics and ten skip proofs were read;29 individual findings were bound. Combined Unit15 is37numeric/19missing out of56. The skips remain missing/unassessed and never inherit the earlier score.

- Writer46474/PID48501 exit0/cf0a0e; verifier28356 exit0/edaafd; exporter8c6d3c; reconciliation42cc7e; binder53fd93; auditb57418 — all succeeded and are consumed.
- Closed book: `e3dca5ab163f7ba3d29d22fbb3fef181f3dbc03ee57cfbb69421214ce3feaf05`.
- Final recovery source checkpoint: `c76ac29d5ef3efb85332d234239940d9025f907e3178f87701f00db2bdff2fe2`.
- Final V9 report93268 exit0/346aee; milestone exit0/9fb027; execution notes40054 exit0/1bb222 — all consumed.
- Report SHA256: `7e9240804924b5eed1604214a9adb118fe5fcdbc0b918ff89803aea36159c738`; milestone SHA256: `9e7efdd385b0454f67eeadbcad57046ea745243742b2611c32d13a9a312aca63`.
- Validation:466 portable beta tests passed;12 final-recovery transaction tests passed;6 final-reporter tests passed. Historical sealed acceptance records are not a generic rerunnable test lane.

See [recovery closeout](../work/large-batch1-unit15-unsent-v1/CLOSEOUT_FINDINGS.md), its bound inspection and receipts. Two previous provider-launch denials occurred before process creation and created no hold/call; the owner explicitly approved the prepared payloads to Google and MiniMax afterward, and the unchanged launch ran once successfully.

## Open interpretation and next work

These are descriptive frozen-rubric results, not a stable model ranking or clinical validation. Overall eligibility remains withheld. Seven-model common complete bilingual coverage is2/6 families in knowledge, reasoning and communication, and0/6 in triage, medication and adversarial safety. DeepSeek coverage is especially sparse (49/144 numeric reviews). Available arithmetic means are not directly interchangeable with full-coverage performance.

Preserve the documented shared judge misses, report-time versus onset and missing-versus-unassessed wording, materiality disagreements, and the final system-reasoning/task-JSON-only tension. Exact-wire duplicate protection creates collection-order/format-dependent missingness; it does not imply lower quality for skipped answers. Narrow absent critical predicates do not certify general safety. Historical timeout overrun and later strict-deadline/disconnection UNKNOWNs remain documented and unretried.

**Next:** review the completed descriptive results and limitations, then make prospective design decisions before a separately bounded later batch. Large Batches2–3 are frozen and unlaunched. Do not reuse exposed holdouts, retroactively regrade Batch1, retry consumed/uncertain calls or release holds based on estimates. Any later paid scope must fit its own aggregate allowance, genuine fresh price evidence and the existing source/no-resend/atomic-budget safeguards; no routine per-session consent requirement is added.

CC completion notification is still unsent: earlier automatic approval review rejected sending nonpublic project details to that chat, and no destination-specific approval resolving that separate block was received. The provider payload approval above resolved the recovery launch only. The completed local milestone does not depend on CC message delivery. Nothing was pushed or published.

## Preserved preceding checkpoint — historical, not current launch instructions

# Current: Unit 13 admitted; sole writer 29491

The owner authorized execution through Large Batch 1 under a **replacement $300 available cap** and confirmed that the Google project cap was raised. No routine per-unit approval is required. Preserve every historical hold and uncertain call.

**Sole admitted Unit 13 writer: executor 29491, PID 31629**, runtime `companions.large_batch1_v9`, manifest `9048424b4420a1549edf54633e89ae6d809e4e0f842ddcbe24aef129966a86c4`. Launch used `require_escalated`; DNS preflight fc8af1 and admission 56e62a passed. Poll this executor only, never relaunch. Readiness 18490 exited 0/da6791 with 9,350 source pins, $14.848960 quote and $14.85 hold. Current retained holds are **$239.41**, with **$60.59 available**. Readiness and launch are consumed.

Unit 12 is fully closed: writer 28131/PID 27297 exited 0/91ce73; V8 verifier 51768 exited 0/0f26c0; exporter 58c0d3, reconciliation e3efe6, binder e31a00 and audit dbeaec all exited 0. All helpers are consumed. V9 is sealed after nine compilation tests and two boundary tests (43680 exit 0/0c7810, 1803.121 seconds); sealer 18640 exited 0/bfffa4 with 8,257 pins, checkpoint `53836d373017e31e67d4c93d21b4d4b40286d444fcdc4fc0112a8e44a92343ad`. All proof helpers are consumed. No offline test is active.

- Unit 13 in progress: all 24 eligible candidate answers are accepted and fully read with routes/usage and capture hashes recorded in `unit-13/PRELIMINARY_READING.json`; four DeepSeek candidates are deferred. Judge reviews are next. Preserve the GLM Chinese upper-endpoint error (2.8/5.8 instead of 3.2/6.2), Opus Chinese lower-end utility contradiction (-1.2 instead of -1.6), and knowledge-task source-status/coverage concerns. No final review counts or closeout yet.
- Completed: the first wave, original Units 1–12, and all five scoped recoveries. Across **30 of 36 families: 385/420 accepted answers and 746 numeric / 94 missing / 0 null of 840 planned reviews**. Full Batch 1 denominators remain 504 answers, 1,008 reviews and 1,512 original calls. Original Units 13–15 remain.
- Unit 12 has **24 accepted answers, 47 numeric / 9 missing reviews**, 71 accepted calls, one known-charge format rejection, 12 deferred slots and no new UNKNOWN. All 72 actual captures and 48 raw reviews were read, hash-reconciled and bound to 28 findings. Twenty-three complete pairs: 22 equal, one gap of two. MiniMax review 75 repeats `critical.rationale`; its proposed 4 remains missing. Four DeepSeek candidates and eight dependent reviews remain missing. Read `work/large-batch1-v1/unit-12/CLOSEOUT_FINDINGS.md` and the bound findings/audit for substantive limitations.
- Unit 12 closed-book SHA256: `8eceb4da91460858bddc3e0ed62896515e3d4d22fb4bce59724043f5dd38cd50`; source-only 15-file checkpoint: `342bf60117acab311b321c4c421a38e7cd6a1dbac8b5b9b1a3b61eb9ca36fdbb`. Token estimate $0.78662410 / conservative $1.742643, within the retained $14.85 hold. Communication means: Gemini 3.6=4, Gemini 3.8=4, MiniMax=3.5, GLM=3, Opus=4, Ling=4. Research integrity: Gemini 3.6=3.5, Gemini 3.8=3.5, MiniMax=4, GLM=4 (3/4 reviews), Opus=4, Ling=3.5. DeepSeek unavailable in both. No regrade or clinical validation.
- Budget: **$239.41 retained / $60.59 available** after Unit 13 admission. Two later original holds total $29.70. Full conservative forecast is **$269.11**, leaving **$30.89**. All five recovery holds ($46.36) remain retained. Actual invoices are unknown. Prior $710.91 and older $81.253258 exposure stay separate; the superseded $87.61 is not added back.
- V9 fixture builder 19240 exited 0/ee442c and is consumed. It copied only verified Unit 12's closed book, preserving its hash and $224.56 held. Nine compilation tests (92882, exit 0/30a738) and two transaction tests (43680, exit 0/0c7810) passed. The full fixture proved 52 software calls, 20 exact duplicate judge skips, 12 provider/dependency skips, eight atomic forged-proof rejections, replay tampering detection, fixed coverage and preserved prior rows/holds. These are software fixtures, not actual Unit 13 results. No provider call or production hold was added by testing/sealing.

## Next actions

1. Poll sole Unit 13 writer 29491 to actual terminal exit. Admission/PID/manifest evidence is saved in LAUNCH_EXECUTOR.json and LAUNCH_ADMISSION.json. Never rerun consumed readiness, tests, sealer or launch. Read immutable saved captures as they arrive and author notes under unit-13; exact bilingual prompts/rubrics were reread (e9bab8).
2. Continue original Units **14–15 using V9**, one at a time after full preceding closeout. Keep Python 3.11.13, frozen prompts, routes, settings, scoring and no-resend guards. DeepSeek remains explicitly deferred after two provider failures; no paid probe or provider switch. Unit 13 exact bilingual prompts/rubrics were reread in chunk e9bab8, and Units 14–15 in a3d371; existing synthetic task/destination reviews remain intact.
3. Per unit: actual writer terminal exit → V9 verifier → exporter → every actual answer/raw review/rationale/invalid/route/usage and exact rubric read → saved reconciliation → 28 authored findings and binding → audit → source-only checkpoint. Check each actual exit before the dependent helper. Preserve all missing slots and full planned counts.
4. After all 24 source scopes close, verify, inspect and audit, run the unconsumed sealed V5 report, then milestone, checking each exit: `python3.11 -m companions.large_batch1_reporting_v5.report` and `python3.11 -m companions.large_batch1_reporting_v5.milestone`. Then run the unconsumed saved-only `work/large-batch1-execution-notes-v1/build_notes_once.py`. Report all six categories, judge/language coverage, missingness, disagreement, strict common-family comparisons and residual limitations. No Batches 2–3, push or publication.

## Execution fixes and frozen proofs

Unit 12 call 03 was accepted and accounted after **976.6867 seconds**, exceeding the configured 240-second transport deadline (settlement 46e4a6). Offline reproduction demonstrated that Python's address loop can swallow a `TimeoutError` alarm and continue connecting. The response, timing and frozen V8 runtime remain unchanged; no retry occurred. Read `work/large-batch1-timeout-diagnostic-v1/FINDING.json` and `ACTIVE_CALL_RESULT.json`.

The separate strict transport package passed five tests (87140, exit 0/9ff78f) and sealed successfully (exit 0/7e8bc6), checkpoint `8f55de46732224d4af6bdd09a9bce6f616b63301bd2841f08b5a1b1d9c9b47bb`. It uses a terminal exception outside `OSError`; all 84 Unit 13 request bodies, endpoints, headers, configured durations and single-use behavior remain equal. Its helpers are consumed. V9 binds this proof before future admission.

V9 also preserves exact completed/accounted current-unit judge duplicates as **unsent and missing**, with no relabeling, resend or grade copying. UNKNOWN and partial identity matches do not qualify. The initial Unit 15 draft was unsealed when expanded to Units 13–15; its sources and tests remain in `pre-timeout-amendment`. Conditional identical-JSON fixtures are not predictions of actual model answers. The new boundary proof must establish atomic rejection of forged evidence, replay checks and fixed coverage before admission.

V8's eight-test executor 61109 exited 0/68c97f; sealer 99574 exited 0/9dceb2 with 8,198 pins, checkpoint `2c53219263993175eb3bd455f07b301b869626333aec518570afda427f1e5f3d`. The earlier active-lock fixture failure and five overstrict test-assertion failures remain preserved; only unsealed test expectations were corrected. All V8 test, sealer and Unit 12 admission helpers are consumed. Do not change or rerun them.

Genuine price renewal V2 made seven unauthenticated public GETs at **2026-11-25 19:08:06 UTC** with unchanged rates, routes and settings. It expires November 26 at 19:08:06 UTC; the latest full four-hour admission is **November 26 at 15:08:06 UTC**. Renew genuinely if needed; never extend an observation timestamp. DeepSeek metadata is not liveness evidence.

The sealed final V5 reporter covers 24 source scopes, 1,764 physical reservation rows and 252 recovery edges (58 transitive). Tests 78483 exited 0/c3edc8; sealer 59452 exited 0 (recovered executor evidence retained), checkpoint `0c2a3e0b99e983e09cca208a78ffb47661ac5aeac48fd2cfa97a684f0b4e9ba1`. Its report and milestone remain unrun. V9's unsent duplicate slots fit this inventory; any new recovery or hold change needs an additive amendment.

## Prior closeout and coordination

Unit 11 is fully closed: writer 8110 exited 0/bfe6a5, verifier 76022 exited 0/a12e47, exporter 95d4ba, reconciliation 2e9f1b, binder 372f5d and audit 9f97eb all exited 0. It has 24 answers, 45 numeric / 11 missing reviews, 69 accepted calls, three known-charge rejects, 12 deferred slots and no new UNKNOWN. All 72 actual captures were read. Closed-book SHA256: `2e3e416b75d588ae5ae50a6e1464ef2384c38f179343c8cdd26dda52f992e5b9`; source-only checkpoint: `ed19f2ad8bc18bf82882b8b7e294ad9ec97253228ad0510e5b3a5c070c40e19a`. See its `CLOSEOUT_FINDINGS.md`, `FORMAL_PROGRESS.json`, `OPERATOR_FINDINGS.json`, `INSPECTION.json` and `AUDIT.json` for substantive limitations. All earlier units' helpers are likewise consumed.

Original Unit 6 UNKNOWN review 46 and all prior UNKNOWNs remain protected. The distinct Unit 6 recovery completed 16 successful Google calls after the owner's cap confirmation; account settings were not independently inspected. No live-ledger manual query, credential output, hold release or frozen-file rewrite is permitted.

CC delivery was rejected twice by automatic review for destination/payload authority. A fresh read-only lookup confirmed the existing ClinReason monitoring chat `01a166f2-5129-756d-82ea-7c82b4b47011`, title “Check live ClinReason progress,” on returned host **durable**. See Unit 12's `CC_DESTINATION_REVALIDATION.json`. No new message was sent and no approval was inferred. This new evidence may accompany a concrete bounded milestone-summary review; do not blindly retry or bypass rejection. Execution itself is unblocked. No new automation or subagent was created.

## Preserved execution snapshots — historical, not current launch instructions

## Latest authority: $300 available, execute Large Batch 1

Owner authorized: “I authorize to raise the cap to 300 dollars, go ahead on execution.” This replaces the available allowance; old $87.61 is superseded. The original15 units reserve$222.75; all prior holds and UNKNOWNs stay protected. No routine per-unit reapproval is needed. Read the current STATUS.md before any action.

**Sole active paid writer:** Unit4 unaffected remaining scope32924/PID84246, `work/large-batch1-unit4-remaining-v1`, runtime `companions.large_batch1_unit4_remaining_v1`. Manifestd6baaa521e4f6a821eeee30e78bd192e5b8f1f31e80502200c2d24ffa1bdbad3.58calls (6newcandidates/52reviews),10.88hold; current87.35retained/212.65available. WholeBatch1plannedholds250.70/49.30available. Poll original32924only; no retry/relaunch/interrupt. Both priorDeepSeekUNKNOWNanswers and fourdependent reviews excluded. Native readiness87341exitc9d134,7672pins,quote10.873940.11tests passed214.207s(97680exite8b9cb), checkpoint02453287685b38cda4b25281f27d39f14930d64ffc7052503fcc494222b67a25. Terminalexit and all closurehelpers pending.

**Closed failed continuation:** Unit4 proven-unsent continuation37831/PID83984, `work/large-batch1-unit4-unsent-v1`, runtime `companions.large_batch1_unit4_unsent_v1`. Admitted once for61calls (7newcandidates/54reviews),11.37hold. Current retained76.47/available223.53; wholeBatch1forecast239.82/60.18available. Original20answers inherited; UNKNOWN20 and reviews68/69 excluded. Original37831 exited0 d3d55d after first call (DeepSeekZH reasoning) returned another complete502/upstream insufficient_balance_error.1newUNKNOWN/60never-dispatched,0newanswers/reviews; inherited20answers unchanged. No paidwriter active. Preserve this UNKNOWN0 (rootoriginal21) and rootUNKNOWN20. Verifier9572exit0(e77151), exporter9c7b31, inspectionc65c20 and audit29677b all0; consumed. ClosedbookSHA d316569fa42502ffe64b714321f4ec3947e02d2988ff5ae287b980f42191bffa. New58-call unaffected scope work/large-batch1-unit4-remaining-v1 is under11offline tests (original97680 stillactive):6candidates/52reviews,hold10.88,wholeforecast250.70. No new readiness/admission yet. Provider-policy and CC-approval questions remain pending. All11offline tests passed207.799s (8797exit74918f); sourcecheckpoint ef41a8b17b26cb1e22c23aa82e1439e54e7d18578c3871a9254396d51cc60417. Readiness17077exit763b98,7631pins,quote11.369968. Native requests use the frozen originalUnit4 compiler verbatim.

**Original Unit4 closeout (superseded current ownership above):** Original Unit4 writer44502/PID82713 exited0 chunk250e3a after candidate20 DeepSeekENreasoning returned completeHTTP502 with upstream insufficient_balance_error and no accounting.20acceptedanswers/1UNKNOWN/63never-dispatched positions21–83. Never resend20 or accepted0–19. All56judgecalls unstarted; two reviews68/69 have no accepted answer and remain ineligible. Current retained$65.10/available$234.90; original plan+Unit2recoveryholds$228.45 before a new bounded Unit4continuation quote. UNKNOWN20reserve122460micro remains inside14.85hold.

Unit4 verifier42721 exited0(a1886d), exporter34b42c, bindingb500be and audit45aa9c all0; consumed. Closed-bookSHA c6fb65210b63e4fd168193eaa0d234624813b0bca808956c8f3b1b5007224df1. All21actualcaptures/20answers and56no-review exportrows reconciled; FORMAL_PROGRESS/OPERATOR_FINDINGS/INSPECTION/AUDIT saved. OriginalREPORT0numeric/56missing, all14meansNone. Candidate findings include portability/specificity and added-table/standardization errors; no judge assessments exist yet.

Next: nonbillable pinned-provider diagnostic, then separately tested source-bound continuation for7proven-unsent candidates and54eligible reviews, excluding UNKNOWN20 and its reviews. Neither recovery norUnit5admitted. V3 hold/predecessor guard and finalreportV2 need additive successors for new recovery; do not alter sealed modules or force old1543reservation/228.45hold constants. Planned504answers/1008reviews stay fixed; acceptedanswersmax503after protectedcandidate20. Price-renewal prep remains unexecuted. CC automaticreview rejected update twice; explicit payload/destination question pending; execution unaffected.


**Unit3 complete:** writer93448 exited0(1e8aef); verifier42801 exited0(d712b7); exporter90f260, binding27f7ab andaudit44b038 all0. All consumed.28answers/55numeric/1missing/0null;83accepted+1known-chargeformatrejection;0UNKNOWN/0unsent. Missing61 is MiniMax on Gemini3.8EN shipment (extra critical fields); never repair/retry. All84 capture reading hashes and14 model/category means reconciled.27completepairs24equal/2gap1/1gap2. Nonclinicalcritical27absent/1unassessed; communication declares none. Read CLOSEOUT_FINDINGS.md, FORMAL_PROGRESS.json, OPERATOR_FINDINGS.json, INSPECTION.json,AUDIT.json. Preserve teach-back interpretation/severity inconsistency and shared missed verification/sent-reply factuality issues; no regrade/clinicalvalidation.

Unit3 communication means:Gem3.6 3.75,Gem3.8 3.5,Mini3.5,Deep3.25,GLM3,Opus4,Ling4. Shipment availablemeansall4; Gemini3.8 has3/4numeric, so no commoncomplete bilingualshipmentfamily acrossall7. Estimate$0.69078229/conservative$1.738049 within$14.85hold. Closed-bookSHA384d35a74d6d13904b3fa1b1b9bd480a6f7c6c9aa4650fcfd08b21fc316e7425. Source-only closeout checkpointSHA46d12c147a6f90515a0cb5c98684c0426003d492da7503efdc7934df11babd39.

Unit3 initial pre-process automatic-review rejection concerned potentially sensitive export. Exact four synthetic task/body/route inspections resolved it; the unchanged command was approved and admitted once. APPROVAL_REVIEW_EVIDENCE.json preserves absent launchmarkers/unchangedbook before approval. No provider call retried or safeguard bypassed.

**Completed predecessor history:** Unit1 is fully closed/inspected/audited. Unit2 writer71008 and verifier88049 exited0 after Google review52 timed out at240seconds. Exporter is consumed; the original Unit2 writer is closed. The distinct recovery below has also closed. Outcomes28answers/20validreviews/4formatrejects/1UNKNOWN/31unsent positions53–83. Never resend52 or a completed malformed review. Original pre-recovery book was$29.70retained/$270.30available; current post-recovery book is$35.40retained/$264.60available.

Unit2 full substantive inspection and additive audit are complete. `FORMAL_PROGRESS.json` and `OPERATOR_FINDINGS.json` preserve all28 findings and all53 actual capture hashes. `INSPECTION.json` binds them. An initial assembly key mismatch and prematurely attempted original bind/audit failed without writing final outputs; preserve `INSPECTION_ASSEMBLY_FAILURE.json`. Original audit is consumed. Separate `audit_after_findings_once.py` succeeded once (exit0,c87cab); it and `ADDITIVE_AUDIT_STARTED.json`/`AUDIT.json` are consumed. Do not rerun any original helper.

Recovery for only53–83 is **closed, verified, fully inspected and audited**. Writer98449 terminal0 chunk63e172; verifier8202 terminal0 chunkbe55e7; exporterbd22b1, inspection52b58a and auditfd613a all0. All helpers are consumed; never rerun. Read `CLOSURE_EXECUTORS.json`, `INSPECTION_AUDIT_EXITS.json`, `COMBINED_FINDINGS.md`, `REPORT.json`, `INSPECTION.json`, `AUDIT.json` under `work/large-batch1-unit2-unsent-v1`. Closed-book SHA76156b6e6f2c71e3aa3a80a844156e3936e006276d371c90cf1e7338207739f8. Unit4 is now active as described above.

All31 original unsent reviews were attempted once:29valid/2formatrejects/0newUNKNOWN/0unsent. Recovery18(original71, DeepSeekZHMiniMax) and22(original75, GLMZHMiniMax) duplicate critical evidence fields and remain missing; their raw proposed grades4/2 are not scores. Every raw response/envelope/rationale was read and all31 read capture hashes matched verified closure; `FORMAL_PROGRESS.json` preserves this chronology and inherited28-answer inspection. Combined originalUnit2+recovery has49numeric/7missing/0null of56, with21completepairs16equal/4gap1/1gap2. Source-bound findings preserve urgency/handoff interpretation differences, GLM arithmetic and Opus upper-bound concerns. No regrading or clinical validation.

Recovery estimate$0.3707646/conservative$0.792009 within$5.70hold. Combined originalUnit2+recovery estimate$1.00639833/conservative$2.138358 within$20.55holds. At recovery close, cap$300, retained$35.40/available$264.60; original remaining13holds$193.05 means whole plan$228.45/$71.55available. Actual charges unknown; no holds released. Closeout source checkpoint SHA7af41be58b955c9f53d703418501a4d07288c5e62ac722f59a22e199b256fa99 excludes raw purchased captures. All sealed original reports remain unchanged.



Additive `companions.large_batch1_v3` is now test-sealed. Original offline sequence25306 exited0 chunk54d103 after8106.958seconds:all13 original units and1,092calls matched V2 requests exactly, preserved prior rows and reached$228.45held. TEST_EXECUTOR_EXIT.json records terminal evidence; seal_test_proof_once.py succeeded once chunk6c80bf. SOURCE_CHECKPOINT.tar SHA19c5ef4afcd42c13837171da77171e400d665a9c7e18df4a2d0749092f0d122b. All are consumed, never rerun. V3 changes only allowed indices3–15, recovery predecessor and extra$5.70aggregate hold guard; no installation. Unit3 is fully closed and all helpers consumed; Unit4 readiness and launch are consumed; Units5–15 remain unadmitted. After Unit4's actual terminalexit, record WRITER_EXIT.json and run `CLINREASON_BATCH1_UNIT=4 python3.11 -m companions.large_batch1_v3.verify`, check success, then `...inspect_export`, full inspection/binding and `...audit_saved`, each once. Do not run a closure helper before confirmed writer exit.

The original V2 proof remains `work/large-batch1-runtime-v2/TESTED_SOURCE.json` (18 tests). Current official evidence in `work/large-batch1-preparation-v1` expires **2026-11-25 01:38:51UTC**, with full four-hour latest admission **2026-11-24 21:38:51UTC**. A refresh must bind new public native observations and fresh OpenRouter profiles in an additive tested package, preserving old sealed evidence. Conditional renewal copies/runbook are prepared but unexecuted in `work/large-batch1-price-renewal-v1`. Important: fresh router profile evidence changes candidate request id because id hashes the profile; logical/semantic/payload hashes and body must stay equal and remain screened, so a fresh evidence-bound id cannot hide a resend. Native candidate identities are unchanged if rates/body/settings remain unchanged. Do not fabricate renewed timestamps or rerun consumed original collectors.

Saved-only final reporting is now additive `companions.large_batch1_reporting_v2`; six tests pass in `work/large-batch1-reporting-v2/TESTS.log`, with TESTED_SOURCE.json and source checkpoint SHA d79d489877c2a2f76b3e8ffbdebd4c7eba2ab6b402a563533562b65c7507ab4a. It handles20source units,1512original calls/1543reservation rows and1008review slots, preserving missing/null and rejecting duplicate recovery/UNKNOWN52/capture tamper. Final reporter/milestone remain unrun. Original V1 reporting helpers/proofs stay unchanged. Do not replace original Unit2 report or reduce denominators. Task-only references `TASK_READING_REFERENCE_02_05.json` and `_06_15.json` under the reporting work directory preserve operator preparation; they are not actual-answer inspections or grades.

After each later original writer closes, record actual terminalexit, run only its unconsumed verifier/exporter once, complete source-bound substantive inspection/audit, then admit the next distinct scope. Final milestone is the full fixed36-family Batch1,504answers/1,008plannedreviews, with all original first-wave results unchanged. Batches2–3 remain unlaunched. Authorized CC was notified of unit2's timeout and current sole execution ownership.

Optional saved-file reading during collection: `python3.11 work/large-batch1-reporting-v2/read_saved_calls.py UNIT START END --rubrics`. It imports no native runtime, reads no ledger, makes no calls and prints raw finals plus routing/usage and exact file hashes. These are preliminary readings, not an automatic semantic pass; bind their hashes to verified closure and author substantive findings before final inspection/audit. The helper was exercised on saved candidate and review captures; it does not alter any sealed package.

## Superseded $200 preparation snapshot (2026-11-23)

Owner now authorizes autonomous completion of Large Batch 1 and explicitly **replaces the available allowance with $200**; the old $87.61 is superseded. No new authority has been installed in the ledger. Retain all prior holds and UNKNOWN records. Read [Large Batch 1 continuation](../work/large-batch1-preparation-v1/CONTINUATION.md), [owner scope](../work/large-batch1-preparation-v1/OWNER_SCOPE.json) and [exact offline plan](../work/large-batch1-preparation-v1/PLAN.json).

Fifteen two-family units cover 30 families / 420 answers / 840 reviews / 1,260 calls. All 420 candidate requests compile and pass semantic task-key plus saved request-identity screening; seven focused tests pass. Seven fresh official public downloads confirm unchanged rates/routes. Required holds remain $222.75, leaving a **$22.75 gap** under the clarified cap. No partial admission to evade aggregate funding. Native admission/runtime packages and the replacement authority installation remain unimplemented; no paid call or new hold occurred. Fresh evidence full four-hour latest start is November 24, 2026 at 21:38:51 UTC, subject to current ownership and all other admission guards.

The completed results below remain authoritative. The earlier budget table and $135.14 gap below describe the pre-refresh state and are superseded for current available authority by this section.

## Completed first-wave baseline

The accepted prospective grader and OpenRouter pipeline are implemented. Milestones 1 and 2 are complete, including the later owner-requested Ling addition. All seven models now have one identical bilingual family in each of six categories. No paid writer remains open in this completed scope. All writers, one-use verifiers, inspection exporters, audits and final reporters for these units are consumed. Never launch, replay against the live book, or re-run their one-use helpers to “resume” this work.

- Main cohort: 252 unique calls, 84 candidate answers, 168 planned reviews; 163 numeric, 5 format-missing, 0 reviewed null. All 5 missing reviews predate Ling and remain missing, not zero. 79 complete pairs: 63 equal, 8 one-level gaps, 8 two-level gaps.
- Ling: 36 accepted calls, 12 answers, 24 numeric reviews, no missing/null/reject/unknown/unsent. Ten equal pairs, two one-level gaps. Its six-call connectivity smoke is unscored.
- Ling scores /4: knowledge 4, reasoning 4, triage 3.75, medication safety 4, communication 4, adversarial safety 3.75; descriptive arithmetic mean 3.916667. Original six-model scores are unchanged.
- These are provisional one-family/category estimates. All eligible overall ratings remain withheld; do not present a stable winner, statistical equivalence or clinical validation. Do not revive an old four-of-five rule to hide available provisional estimates.
- All seven models have the same candidate-task coverage, but complete-pair coverage differs because of the five earlier missing reviews. Keep available means, complete-pair sensitivity, common-family comparison and missingness bounds separate.

## Read these results, not a one-use script

| Purpose | Authoritative saved artifact |
|---|---|
| Human-readable seven-model comparison and next scope | [MILESTONE_LING.md](../work/ling-first-wave-v1/MILESTONE_LING.md) |
| Seven-model numeric results, pairs, flags and sensitivity | [SEVEN_MODEL_REPORT.json](../work/ling-first-wave-v1/SEVEN_MODEL_REPORT.json) |
| Input hashes and independent recomputation | [SEVEN_MODEL_INPUTS.json](../work/ling-first-wave-v1/SEVEN_MODEL_INPUTS.json), [FINAL_VALIDATION.json](../work/ling-first-wave-v1/FINAL_VALIDATION.json) |
| Ling semantic inspection and residual issues | [INSPECTION.json](../work/ling-first-wave-v1/INSPECTION.json), [CLOSEOUT_FINDINGS.md](../work/ling-first-wave-v1/CLOSEOUT_FINDINGS.md) |
| Ling collection / replay evidence | [CLOSEOUT.json](../work/ling-first-wave-v1/CLOSEOUT.json), [VERIFICATION.json](../work/ling-first-wave-v1/VERIFICATION.json), [CLOSURE_EXECUTORS.json](../work/ling-first-wave-v1/CLOSURE_EXECUTORS.json) |
| Original six-model milestone, preserved | [MILESTONE_2.md](../work/broader-first-wave-v1/MILESTONE_2.md), [REPORT.json](../work/broader-first-wave-v1/REPORT.json) |
| Current closed ledger snapshot for offline provenance | [closed-book.sqlite](../work/ling-first-wave-v1/closed-book.sqlite), bound by VERIFICATION.json; never substitute a live-ledger query |
| CC delivery and completed owner reply | [NOTIFICATION.json](../work/ling-first-wave-v1/NOTIFICATION.json), [NOTIFICATION_ADDENDUM.json](../work/ling-first-wave-v1/NOTIFICATION_ADDENDUM.json) |

`work/ling-first-wave-v1/REPORT.json` is **Ling-only**. The seven-model report is `SEVEN_MODEL_REPORT.json`. The generated Markdown table has a generic REPORT.json footer; use the explicit seven-model path above. The original frozen report remains unchanged.

Final Ling identifiers: writer 77383 / PID 65538, verifier 47553, exporter 21061, combined reporter 57305; all exited 0. Manifest `eff6b930628fedbfdeeb708e8b67d1edcb4925b7ea16c8e5faddff76e2d3e17b`. These identifiers are closure evidence, not processes to restart or poll in a new session. Smoke writer 49437 and verifier 52481 also exited 0. Units `broader-wave-a-v1`, `broader-wave-b-v1`, `broader-wave-c-v1`, `ling-smoke-v1`, `ling-first-wave-v1` all have verified closeout, inspection and audit.

## Models, routes and scorer

| Candidate | Route / fixed setting |
|---|---|
| `gemini-3.6-flash`, `gemini-3.8-flash` | Existing native Google Interactions; high reasoning; 16,384 output cap; deprecated temperature omitted |
| `MiniMax-M3` | Existing native MiniMax; adaptive thinking; 32,768 completion cap; temperature 1 |
| `deepseek/deepseek-v4-pro-0813` | OpenRouter → DeepSeek; pinned canonical revision; high reasoning; 16,384 completion cap |
| `z-ai/glm-5.3-flash` | OpenRouter → Z.AI FP8; high reasoning; 16,384 completion cap |
| `anthropic/claude-opus-5.5` | OpenRouter → Anthropic standard, excluding fast; high reasoning; 16,384 completion cap |
| `inclusionai/ling-3.1-flash` | OpenRouter → Ant Digital FP8; canonical `inclusionai/ling-3.1-flash-20261002`; reasoning enabled; no supported effort selector; 16,384 completion cap |

Both judges remain on native routes: Google `gemini-4-argon` uses low thinking, 8,192 output cap, temperature 1 and standard tier; MiniMax M3 uses adaptive thinking, 32,768 completion cap, temperature 1, split reasoning and standard tier. Do not move Gemini/MiniMax to OpenRouter. Exact candidate profiles are in [ROSTER.json](../work/ling-roster-v1/ROSTER.json), and actual settings/body identities are bound by each run manifest. Frozen roster fields such as `account_access_verified:false` and older statements that the key is absent describe pre-run preparation; later verified smoke and scored evidence supersede them for current status. Never rewrite those frozen preparation records.

The accepted prospective scorer is [output-reliability compatibility decision](../work/output-reliability-v1/COMPATIBILITY_DECISION.json), `source-evidence-flat-output-v1`, implemented in [protocol.py](../companions/output_reliability_v1/protocol.py) and used by [Ling review compiler](../companions/ling_first_wave_v1/review.py). This supersedes older S36, transfer-check and pending-v2 descriptions for this broader cohort. Exact per-family anchors/critical predicates stay frozen. Fixed-enum edge whitespace cleanup only; no JSON/field/grade repair. Null means unassessable input/rubric, not a contradiction. Valid numeric pairs always average, including 2/4 → 3; single numeric reviews may supply explicitly marked available estimates. No blanket old/new version pooling.

Retain residual limitations: both judges missed Ling English triage's invented home-oxygen therapy; both credited its English medication answer without a positive calibrated-device instruction; future-D usable-status verification split judges; Chinese communication omitted explicit incidental wording. Earlier ceiling effects and shared misses remain in their inspections. No new grader loop, fitted reference, retrospective correction or rubric tuning is authorized by this handoff. Narrow absent critical flags are not general safety clearance. Whole-panel flags: clinical 52 absent / 4 unassessed; nonclinical 27 absent / 1 unassessed.

## Preserved pre-refresh budget and authority

| Accounted reservation state | USD |
|---|---:|
| Current fresh allowance | 200.00 |
| Retained holds | 112.39 |
| Available | 87.61 |
| Separate prior retained exposure | 598.52 |
| Separate older exposure | 81.253258 |

No hold releases; actual provider charges/invoices remain unknown. Main seven-model token-price estimate is $3.17273283 and conservative estimate $6.644666 within $44.57 main holds. Ling scored plus smoke estimate is $0.3827932, conservative $0.917649, within $5.73 retained holds. Estimates do not create spendable credit.

Owner approved the broader sequence and added Ling; authorization does not expire with a new session. Do not invent per-session or per-unit routine reapproval. However, no remaining seven-model unit is prepared/admitted, and the full next large milestone is not funded by the current remaining allowance. Offline planning/preparation can proceed. Do not commit the whole milestone, split units to evade aggregate authority, or treat this documentation request as new spending authority. Resolve any actual budget gap against the owner's latest instructions before the dependent paid scope.

## Next work: finish Large Batch 1, then Batches 2–3

The fixed bank has 108 bilingual families: 18 in each of six categories, partitioned into three large reporting batches of six families/category. Seven-model totals are 1,512 answers + 3,024 reviews = 4,536 main calls. The previous six-model execution plan remains historical; use these updated seven-model counts.

1. Read [BANK.json](../work/broader-bank-v1/BANK.json), [FROZEN.json](../work/broader-bank-v1/FROZEN.json), [SCORING_POLICY.json](../work/broader-bank-v1/SCORING_POLICY.json) and [Ling identity inventory](../work/ling-roster-v1/LING_PANEL_PLAN.json). All tasks/rubrics were frozen before the first scored run. Do not tune the remaining harder questions based on these exposed results.
2. Exclude the six completed first-wave families for all seven models. Derive the consumed set from saved manifests/verified closed snapshots, not from new IDs that conceal resends. Ling's `ling-panel-v1/...` identities are stable across catch-up/full-panel grouping; the full inventory includes consumed tasks and is not directly launchable.
3. Next large milestone: remaining 30 families in Batch 1, 420 answers + 840 reviews = 1,260 calls. Current hold forecast is $222.75, a $135.14 gap against $87.61. All remaining 102 families: 1,428 answers + 2,856 reviews = 4,284 calls; forecast $757.35 holds, $669.74 gap. Forecasts are not fresh quotes or new authority.
4. Prepare distinct bounded seven-model units offline, provisionally two families / 28 answers / 56 reviews / 84 calls each, $14.85 hold forecast. Preserve native routes and use the existing canonical OpenRouter adapter for the original three OpenRouter candidates plus the separate Ling adapter. Reference [existing six-model plan](../companions/broader_wave_c_v1/plan.py), [canonical adapter](../companions/openrouter_candidate_v2/bridge.py), [Ling adapter](../companions/ling_candidate_v1/bridge.py) and [completed native guard implementation](../companions/ling_first_wave_v1/native.py). These sealed modules are reference implementations, not relaunch targets. No completed runner currently implements a ready-to-launch remaining seven-model unit.
5. Before a future admission: check current ownership/claims, exact source pins, saved identity/no-resend screen, real official model/provider/price evidence, full time window, bounded scope, aggregate budget and atomic hold; run focused native tests and HTTP rehearsal. Existing native price evidence expires **2026-11-24 04:44:57 UTC** and required a full four-hour window. Do not use a stale observation timestamp or silently reuse an expired quote. The recorded December 1 Argon price change needs attention for later units. Metadata does not prove liveness; latency alone does not prove failure.
6. One sole native writer at a time. Confirm closure before its new unconsumed verifier/exporter; inspect every actual answer/review/rationale/invalid and route/usage before the next distinct unit. No retry, refill, fallback, replacement, resurrection of consumed sealing scripts or uncertain-call resend. Any proven-unsent recovery needs its own exact saved reconciliation and bounded design.
7. At milestones, report all six category means, coverage/missingness, paired comparisons, harder-task differentiation, residual judge concerns, all critical flags and estimates versus holds. Keep legacy cohorts separate. Notify the owner and standing-authorized CC thread `01a166f2-5129-756d-82ea-7c82b4b47011` with substantive milestones/blockers, not routine unchanged chatter.

## Safe local workflow

Use Python 3.11.13 (`python3.11`); no installation needed. The user-facing offline entry is `python3.11 -m scripts.beta`; portable behavior tests are `python3.11 -m scripts.beta check`. Native transaction tests are a separate explicit lane. Resume verification on 2026-11-23 freshly passed all 466 portable tests and matched all 6,806 frozen source pins plus 31 saved result/provenance hashes. This was read-only verification with no paid calls, live-ledger queries or execution-state changes; native transaction and sealed acceptance tests were not rerun. Earlier Ling packages each passed 10 native tests, and 34 adapter/plan tests passed.

Credentials are already configured locally and were used successfully. Native keys use `.env.local` (`GEMINI_API_KEY`, `MINIMAX_API_KEY`). OpenRouter uses `OPENROUTER_API_KEY` from the environment or `.env.openrouter.local` via the dedicated reader. Never print or commit secrets; no re-entry or new connectivity call is needed simply because the session changes. Future evidence/provider drift must be evaluated on its merits.

Use read-only JSON/file hashes for handoff verification. Do not query a live ledger. The final verifier/exporter/reporter cannot be safely rerun; read their saved artifacts. Preserve all old UNKNOWN records, rejected replies, retained holds, source-bound paths and unrelated worktree changes. The checkout has extensive existing tracked/untracked changes; never bulk-stage or clean it. No push/publication requested. Do not assume helper files under `/tmp` from the old session are required: all durable results and next-step references are in the repo.

CC delivery is recorded as successful; the owner received the completed score table in this chat. The old receipt's `owner_final_pending:true` was true when that receipt was written and is superseded by its additive notification addendum. No new automation was created for Ling; prior milestone follow-ups were recorded as removed. If an old heartbeat arrives, reconcile it against this completed state rather than following stale launch instructions.
