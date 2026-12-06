# Batch 2 launcher death after the checkpoint resume (Claude), 29 November 2026

This note follows Codex's `checkpoint-3-units/resume-1/process-death-handoff/`. Every check was read-only, and the live book was only byte-copied.

## What happened

- **The resume worked.** The checkpoint decision was placed atomically once, the resume price and credit checks passed, and unit 4 started in the same process.
- **The crash.** At **18:06:44** the launcher (PID 16195) crashed with **SIGSEGV**.
  - The macOS crash report is `~/Library/Logs/DiagnosticReports/Python-2026-11-29-180644.ips`.
  - The faulting main thread was inside CPython's cyclic garbage collector (`visit_decref` ← `gc_collect_main`), triggered during `_json` decoding of book rows.
  - That is the book reload the runner performs on every loop.
  - Nothing reached the log, which fits a hard crash rather than a Python exception.
- **The probable contributor (not proven).** This was memory pressure.
  - The Mac has 8 GB of RAM, and the book is about 333 MB of JSON, including every saved request and response. Each reload parses all of it, and each write transaction also copies it.
  - After the crash, swap use stood at **5.76 GB of 7.17 GB**. Once the launcher was gone, free memory recovered to 49%.
  - A segfault is not the usual symptom of running out of memory, so the root cause remains open. The continuation design must still treat the runner's memory footprint as the main risk.

## State of the dead run (byte copy, SHA-256 `23018c1a…c5b8`)

- **The book is intact.**
  - There was no hot journal, and the crash happened during a read.
  - Native `verify` passes: 1,601 events replay into equal tables, and reserve conservation holds.
  - The checkpoint review is recorded as passed with my review's hash, and the decision was consumed once.
- **Unit 4.**
  - 12 answers and 12 reviews are accepted.
  - **3 intents are unresolved:** the Ling ZH candidate (OpenRouter; its capture was saved), the MiniMax-M3 ZH candidate and one Google judge review (no capture for either). Their reserves total $0.686018.
  - 70 answers and 155 reviews were never sent.
- **Units 5–6** were never sent.
- **Known cost** is $25.534045, and the book holds $549.506589.
- **Leftover processes.** Four spawned helpers from the launcher's process group (16215, 16216, 16218, 16219) are still alive. They are idle, with no network connections, and hold neither the book nor its lock. Nothing else holds the book or its writer lock.

## Recovery path

The dead launcher must not be restarted. The sealed route is the **owner-instructed offline closeout** (`closeout.py`), which:
- makes zero network calls and zero claims;
- turns the 3 unresolved intents into UNKNOWN with full reserves;
- marks the never-sent slots lost with the reason `undispatched_at_close`;
- writes `VERIFICATION.json` and `READOUT.json`.

If the closeout is interrupted, rerunning it with the identical instruction completes the same write-once outputs.

Batch 2 then has units 1–3 complete plus 12 unit-4 answers. The 238 never-sent answers (the rest of unit 4, plus units 5–6) need a new continuation package, with:
- a memory-footprint fix and a crash-safety review;
- a reviewed release of the never-sent reserves;
- account minima, a seal and a new paid go.

Nothing about the scoring or the sealed rules changes.
