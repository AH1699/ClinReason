# MiniMax M3 saved-answer compatibility

This additive offline contract handles one conversation: HC-MT-MEDSAFE-013,
English, MiniMax-M3. It does not call a provider or change a model's score.

## What is imported

The two candidate answers come specifically from S69 events 0038 and 0054.
The older S97A audit binds their reservation, acceptance, response and transport
files. The new reader verifies those original bytes and reconstructs each request
from the adopted case and the preceding accepted answer. It keeps M3's original
adaptive thinking, separated reasoning, standard service tier and 32,768-token
output setting. Only visible answer text is imported; private reasoning is not
sent onward. Import is a read of accepted history, not another executed request.

S86 also produced answers for the same logical conversation. Those remain separate
consumed records. The reader never mixes the two attempts or chooses the better
answer. This contract selects the exact S69 pair before any new judgment.

## What the duplicate check covers

The prospective exclusion builder retains every v5 exclusion and adds records
from 19 independently anchored journals: the S62 standalone run, the S69–S82
chain, and S86 through all nine S94 windows. Together these contain 2,619 events.
It preserves original job names and their supported aliases, both saved-file and
compact-JSON hashes, model/settings, case, language, stage, outcome and source.
Accepted, rejected, consumed and uncertain attempts all remain blocked.
Original uncertain request 470 is never made reusable.

Pretty JSON and compact JSON can have different byte hashes but the same payload.
Likewise, appending a model name or changing a run UUID does not make a request
new. The sealed v5 snapshot is **not edited** and is not retrospectively described
as complete.

The new exclusion manifest binds the source closure and deterministic in-memory
inventory; it is not an installed production ledger. Some earlier diagnostics
and later current-protocol banks are not yet semantically reconciled. Their
existing opaque exclusions remain, but absence from the checked inventory does
not certify a new request. Unseen or ambiguous measurements fail closed.

## Scores and next decision

The original 68-conversation / 272-row plan and stage order remain. Per-language
coverage floors remain 7 triage, 12 medication-safety and 13 clinical-reasoning
conversations. Missing is not zero; intervals are not replaced by midpoints.

Old S65 judgments remain historical evidence. They do not become Gemini catalog-ID
judgments. Both candidate answers are available, so the current judge payloads
can be reconstructed exactly offline, but their logical slots are consumed and
project-wide novelty is not certified. No new request ID, grade, ranking or
production registration is issued. All new category and overall scores stay null.

The remaining decision is whether a separately versioned current-protocol
measurement of these fixed saved answers is appropriate, after complete semantic
history reconciliation. A new name alone is insufficient. The old no-import
runtime is unchanged; this contract is an explicit prospective compatibility
layer, not a flag that bypasses it.

## Verification

The declared acceptance contains 28 fail-fast, offline tests, one invocation,
zero benchmark lifecycles and zero sends. Actual results are in
`data/audit/m3_import_compatibility_v1_verified.json`; this document is not itself
a test-success assertion. Any unexpected failure stops the milestone without a
repair loop. All historical files, 24 actual ledgers and retained holds must remain
unchanged. The current $50 allowance is not reset and no reservation is created.
