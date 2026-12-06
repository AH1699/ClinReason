# Git checkpoint and Batch 3 revision-3 gate stop — Claude review, 5 December 2026

All checks were read-only.

## Part A — the local checkpoint commit `5aeaab71…a0f`

**Verdict: pass after four more files are held back. Then push.**

### What I checked
- **Tree.**
  - The commit's parent is `50d73e7`.
  - It adds 5,123 files (712,230,316 bytes), and no file in the tree is over 50 MB.
  - Of the 53 held-back paths, only `STATUS.md` is in the tree, at its unchanged parent version. The modification stays unstaged.
- **Scope of a push.** The branch has never been pushed, so a push publishes **114 commits**: the 113 older commits since `origin/main`, plus the checkpoint. I scanned every blob those commits add, not just the checkpoint: 5,112 blobs, 570 MB.
- **Credentials.** There are no real key formats in any of those blobs: OpenRouter, Anthropic, Google, GitHub, Slack, private-key blocks, or long `sk-` keys.
  - The three files Codex flagged hold fixture or example strings, and they stay held back. Keys come from environment variables.
- **Benchmark content.**
  - **Method.** I used a stricter method than Codex's: 40-character spans instead of 60, raw and JSON-decoded text, and all versions of every family and review file under `work/broader-bank-v2`, including the hard track and history. Matches inside URLs and shared boilerplate were set aside.
  - **Remaining matches.** Every match left was checked against the family it came from:
    - **Hold back. These share wording with a key, function or deliverable of an unfinished family:**
      - `companions/broader_next_batch_2/material.json`
      - `companions/broader_next_batch_2/material_v3.json`
      - `docs/BANK_V2_ROUND3_M1_REVIEW.md`
      - `data/audit/saved_extension_v1_terminal.json`

      They match a Batch 3 adversarial-safety function, a Batch 3 medication deliverable and a hard-track reasoning function. All four are new in the checkpoint, so holding them back needs no change to older history.
    - **Generic wording, keep:**
      - `companions/balanced_beta_v1/material.json` and `data/audit/beta_saved_interpretation_v1.json`. These are generic emergency-referral phrasing; the latter is a different, completed case.
      - `reports/m31_full_saved_submission/submission.json`, in older history: an answer to a different, completed case. It shares only a generic emergency sentence.
      - `docs/BETA_WORKFLOW.md` and `docs/SESSION_HANDOFF.md`: authoring-status text only.
- **Older commits.** Apart from the generic match above, they contain no hard-track or Batch 3 content. They predate both tracks.

### How to finish
1. Amend the **unpushed** checkpoint commit, keeping the same parent, so its tree is exactly `5aeaab7`'s tree minus the four paths above.
   - Add those paths to `.git/info/exclude` and the manifest.
   - Keep `5aeaab7` reachable locally under a local tag, which is not pushed.
2. Verify the amended tree differs from `5aeaab7`'s only by those four removals.
3. Push that exact commit to a new remote branch. Do not push tags, do not force, and do not touch `main`.
4. Confirm the remote ref equals the amended hash.

## Part B — revision-3 gate stop

**Verdict: the stop is correct. Both blockers are bounded fixes. The design passes my review.**

- **Blocker 1 (3 errors) is real.**
  - `RELEASE_PROPOSAL.json` `budget_micro` uses `aggregate_before` and `retained_after`.
  - The unchanged registry validator, and revision 2's applied receipt, use `cap`, `protected_before`, `protected_after`, `uncommitted_before` and `uncommitted_after`.
  - **Fix:** regenerate the proposal in that schema, and preserve the failed proposal. Amounts are unchanged:
    - release $616.933088 (2,136 units);
    - retained $2.370150 cost plus the $0.153770 UNKNOWN reserve.
- **Blocker 2 (1 failure) is a test defect.**
  - Eleven closed-run Google-only answers have their never-sent MiniMax review restored to pending. That is correct, and revision 2 did the same for M8.
  - **Fix:** the test should assert those eleven pending paths explicitly, compare complete-pair scores, and compare every saved accepted review's level and receipt hash, of which there are 179.
- **The classifier extension matches my stop review:**
  - Google only, complete HTTP 400, strict JSON with `error.code == "safety"`, and no usage, answer, content or candidate fields;
  - a terminal `provider_content_block` with full reserve and no resend;
  - in revision 3's own module, with the shared classifier untouched.
- **The guard** pauses at 3 distinct families per route, after in-flight work drains. The historical block counts as one family. A later block re-pauses past the owner watermark.
- **Scope reconciles:**
  - 383 ordinary answers (420 − 36 accepted − 1 UNKNOWN);
  - 803 first reviews (844 − 39 accepted − 2 dependents);
  - 10 named recoveries and 20 reviews unchanged;
  - 1,216 sendable in all;
  - main phase 323 answers and 683 reviews, then Ling.
- **Budget:**

  | Item | USD |
  |---|---:|
  | Retained after release | 274.338281 |
  | New hold | 601.278384 |
  | Aggregate after admission | 875.616665 |
  | Headroom under $1,050 | 174.383335 |

  - Minima: Google $479.78, MiniMax $78.10. OpenRouter's $43.41 is information only.
- **Next.** Apply both fixes, rerun the whole gate once, and continue to the release, one free re-quote and seal under the owner's revision-3 instruction. Stop for my seal check.

This review authorizes no paid call, go or launch.
