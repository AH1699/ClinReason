# ClinReason working rules

- Start at `STATUS.md` for current state and next work; use
  `docs/BETA_WORKFLOW.md` for durable commands and decision rationale. Treat
  root `README.md`, `BETA_START_HERE.md` and numbered status files as preserved
  history, not competing current instructions. Keep this file stable and short.
- Preserve frozen prompts, scoring policies, receipts, source-bound paths,
  historical results and ledgers. Do not move them just to tidy the tree.
- Honor the user's standing authority and CC coordination; do not invent
  per-session consent requirements. Paid work still needs a specific bounded
  design and the existing source, no-resend and atomic budget safeguards.
  Completed or uncertain calls, UNKNOWN A1 and retained holds stay protected.
- The maintained beta runtime is Python 3.11.13 (`python3.11` here). Do not
  change the interpreter of an active or frozen run. No installation is needed
  on this machine. Never print or commit local credentials.
- Fix unsealed mechanical code/harness defects in place with focused tests.
  Do not rewrite a sealed failure, rerun a consumed sealing script or hide a
  meaningful failure behind blanket skips. Distinguish runnable behavior tests
  from historical, one-time acceptance records.
- Use `python3.11 -m scripts.beta` as the user-facing offline entry point.
  Run `python3.11 -m scripts.beta check` for portable behavior tests; native
  transaction tests and sealed acceptance records are separate, explicit lanes.
  Keep `STATUS.md` current; link older documents in place. No new root status
  file or bilingual document pair for each typo.
- Preserve unrelated changes. Make recoverable, allowlisted local checkpoints;
  never bulk-stage credentials/raw purchased assets or delete Git objects.
  Do not push or publish unless requested.
- Diagnose scoring descriptively with judge, language, settings and planned/
  missing counts explicit. No target-mean fitting, silent denominator changes,
  retroactive regrading, inferred clinical validation or exposed-holdout reuse.
