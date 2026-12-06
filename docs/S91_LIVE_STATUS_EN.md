# S91 execution status — window closed and replay verified

## Final window result: October 31, 9:21:05 p.m. EDT

S91 stopped normally at exactly 120 requests (117 accepted, three rejected) after 49 minutes 30 seconds; launcher exit 0. Read-only raw replay verifies the terminal report with no incomplete S91 tail. New estimate $1.185265; cumulative known estimate $16.225590 plus $5 non-bounding reserves = $21.225590 monitored. No new unknown-charge attempt, retry, resume or next window. Original S86 request 470 remains unknown and excluded.

The [consolidated S86+S91 report](S91_CONSOLIDATED_READOUT_EN.md) now records 90 Gemini /74 MiniMax full first-pass conversation scores across nine development families; 74 matched, nine gaps ≥10 and six provisional-pass differences. Repeats, confirmation and anchor-B remain unrun. Calibration is incomplete. The next decision is whether to complete that existing predeclared evidence under separate fresh authorization, not rerun S91. [Machine-readable report](../data/audit/s91_consolidated_readout.json).

The earlier checkpoints below are preserved historical observations, not current state. No replacement completion automation was created.

## Historical active checkpoint

Latest saved check: **October 31, 8:38:53 p.m. EDT** — 13/120 requests settled, all 13 accepted, request 14 in flight. All 12 planned controls have settled and candidate updates have started. Monitoring at the last settlement is **$20.186669**, including the unchanged $5 reserves. No stop or abnormal record is present; this is an active status snapshot, not final raw-replay verification. [Checkpoint](../data/audit/s91_active_checkpoint.json). The former completion reminder no longer exists; the attempted update did not recreate it. A replacement read-only reminder was offered to the owner and is not yet enabled.

## Historical: October 31, 8:31 p.m. New York (EDT) — admitted

The owner explicitly authorized the complete S91 scope directly in this chat. The exact frozen launcher was accepted and admitted run `7d597a0d-33a1-431f-a150-bd4229b785aa` at `2026-11-01T00:31:34.728740Z` under fresh approval `ec4763f3-c114-4ba1-b1f1-9fdab774de6a`. The earlier two blocked approval records remain held and were not reused. The first Gemini control request was accepted at an estimated $0.009114; MiniMax was next in the fixed order. These are live calls, not rehearsal results.

Limits remain 120 new requests /1,706 cumulative, $35 cumulative monitoring stop and one hour checked between requests (about 9:31 p.m. EDT), with possible final-request cost/time overrun. Initial bank: $20.040325 including $5 non-bounding unknown-charge reserves. After the first settlement: $20.049439. The active journal has not received final verification; no model rankings or completed-calibration claim follow from it. No retries, fallback, resume or automatic next window.

After the finite writer exits, replay the raw journal and report accepted/rejected/missing coverage, separate-judge results and cost/reserves. [Admission record](../data/audit/s91_live_admission.json). Read-only status: `python3 -m scripts.broad_window_s91 status --directory work/s91-runs/7d597a0d-33a1-431f-a150-bd4229b785aa`. Use `replay` only after closure or confirmed interruption.

Metadata caveat: the inherited S90 informational heartbeat hardcodes `simulation_only: true`; it does not select transport or control admission. The live approval, manifest, reservations and capture records identify this paid run. Do not mistake that heartbeat label for a rehearsal or alter frozen runtime files mid-run.

## Historical: October 31, 22:15 UTC — direct short approval blocked

The user directly replied “Approve” in this chat. A fresh consent record was created for the unchanged scope, and the exact existing launcher was submitted once. The execution safety review rejected process creation because the immediate short approval did not establish the exact paid-call scope and side effects in trusted user-visible context. This is an execution authorization blocker, not a provider failure. No alternative execution or retry followed this rejection.

Read-only checks confirm no S91 run, launch or claim exists. No key was read and no request was sent. The new unconsumed approval `b36eb08c-15b6-48cc-bdfb-824e6ee6fcc7` (proposed run `3ee70d87-81bc-43a0-81f4-2f200a715f86`) was moved byte-preserved to the private approval-holds directory, outside the accepted live path. The earlier held record is also untouched. Frozen files and original source journal still verify unchanged. Actual monitoring remains **$20.040325**, with no added cost or reserves. See [the second blocked-launch audit](../data/audit/s91_direct_approval_launch_blocked.json).

Needed next: the owner must explicitly confirm the full authorization text directly in this chat: one S91 window, at most 120 new requests / 1,706 cumulative, one-hour between-request boundary, public benchmark-material sharing to Google/MiniMax, the $35 cumulative stopping threshold (not a hard cap), accepted final-request cost/time overrun, incomplete coverage, unresolved-charge and executor-interruption risks, funded/ready provider projects, and no retries/fallback/resume/automatic next window. Admission guards must still be rechecked. Neither held record should be reused or promoted.

## Earlier event: October 31, 21:35 UTC

October 31, 2026, 21:35 UTC. The forwarded owner approval was received, but the execution authorization check rejected launching paid API calls because it could not treat the forwarded assistant/tool transcript as direct trusted user confirmation. **No live process started, no API key was read, no model request was sent, and no approval claim was consumed.** This was not a provider error.

The proposed approval ID was `c69493ab-daa4-4668-ac2e-a656fd6f5a64`; proposed run/launch ID was `1a289632-23b1-4ba7-9056-607bc578a6fb`. Neither run nor launch exists, and all four single-use claim paths are absent. The unconsumed consent record was moved out of the accepted approval directory into a private hold, preserving its contents. It is not executable consent in that location. No alternate launcher or retry was attempted.

The original 4,696-file S86 journal and S91 protocol remain unchanged. Real monitoring is still **$20.040325**: $15.040325 known estimate plus $5 non-bounding historical/pending reserves. Request 470 stays excluded and uncertain. The [ready-for-approval packet](S91_FIXED120_APPROVAL_READINESS_EN.md), 198 passing tests, fixed 120-request scope and $35 cumulative stop are unchanged.

**Needed next: direct owner confirmation in this chat** of the one S91 window: at most 120 requests /1,706 cumulative, one-hour between-request boundary, public benchmark-material disclosure to Google/MiniMax, $35 cumulative stop with possible last-request cost/time overrun, incomplete coverage and unresolved-charge exposure, funded/ready provider projects, and no retry/fallback/resume/automatic successor. Current evidence permits consent expiry no later than November 1, 20:29:12 UTC (3:29:12 p.m. EST). A direct approval is materially new authority evidence; before any subsequent launch, recheck current claims/run state and all admission guards.
