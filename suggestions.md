# ClinReason: suggestions for an efficient fix and a smoother flow

Written 2026-11-10 (evening, California) from a read-only review of the tree.
No code was changed. A Codex session was writing new increments while this
review ran (`semantic_quote_provider_v3`, `quote_runner_v1`), so counts below
are a snapshot.

## 1. Where things stand

| Item | State |
|---|---|
| Beta deadline | November 12, 2026, 8:24 p.m. New York |
| Partner API access | Not available; live milestones for Nov 10 and 11 cannot happen |
| Offline beta | Works. `python3 -m scripts.beta_status_v1` runs clean |
| Last commit | October 28 (`135a92b`) |
| Uncommitted files | ~1,650 and growing |
| `.git` size | 7.1 GB, of which 5.7 GB is a dead `tmp_pack` from Oct 22 |
| Python | Machine has 3.9.6; `pyproject.toml` demands 3.11 |
| Full test suite | Not rerunnable: 79 setup errors in the first 553 tests, by design |
| Known broken files | `scripts/verify_local_producer_witness_v1_corrected.py:32` (extra `)`), `tests/test_local_producer_witness_v1.py:22` (`cls.run` shadows `TestCase.run`) |

The realistic Nov 12 deliverable is what the plan already allows: the offline
beta plus a mock-tested runner, with "live integration not performed" stated
plainly. Everything below is ordered to make that handoff safe first and the
workflow faster second.

## 2. Priorities

### P0: today, under one hour, before any more increments

**P0.1 Commit the two weeks of work.**
Everything since Oct 28 lives only on this disk. One commit now, then one
commit per increment. The frozen-history rules are about not *editing* sealed
files; committing them is the opposite of editing them.

```sh
git add -A
git commit -m "Offline beta increments Oct 28 to Nov 10 (semantic, allowance, inventory, quote provider)"
```

Coordinate with the running Codex session first so the commit does not land
mid-increment: wait for its current receipt to be written, then commit.

**P0.2 Repair git storage.**
`git count-objects -v` reports the 5.7 GB `tmp_pack_LApdct` as garbage. It is
an aborted pack from the day `purchasedAssets/` was gitignored. Nothing
references it.

```sh
rm .git/objects/pack/tmp_pack_LApdct
git gc --prune=now
```

Expected result: `.git` drops from 7.1 GB to well under 2 GB, and `git status`
stops being slow. The Codex `refs/codex/turn-diffs/*` refs can stay; they are
small after packing.

**P0.3 Authorize a "mechanical fix lane" in one sentence.**
The producer-witness track has been frozen since Nov 9 behind two trivial
defects. The queue records them as "needs separate bounded direction". A
one-line owner instruction unblocks it:

> Syntax errors, name collisions, typos, import errors and test-harness
> mistakes may be fixed in place without a new version, new docs or new
> receipt. Anything touching money, sends, scores, ledgers or frozen files
> still stops.

With that rule the fix is: delete the extra `)` on line 32 of the corrected
verifier, run the corrected test module, done. No v2 of the verifier, no new
EN/ZH doc pair, no new status page.

### P1: before the Nov 12 handoff

**P1.1 One status page.**
There are 31 root status files, a 90 KB queue, and a README whose status
section stacks ten superseded "Current delivery" paragraphs. Readers cannot
tell which number is live. Replace with:

- `STATUS.md` at the root: five lines of live facts (deadline, what works,
  what is blocked, budget from the ledger command, next increment), plus links.
- Move every `CURRENT_STATUS_*.md`, `CANONICAL_RUNTIME_V*.md`,
  `CLOSED_OUTCOME_*`, `PROVIDER_INSTALLATION_*` into `docs/history/` unchanged.
- README status section becomes two lines pointing at `STATUS.md` and
  `BETA_START_HERE.md`.

Nothing is rewritten, only relocated, so the "preserved checkpoint" rule holds.

**P1.2 Stop writing dollar figures into prose.**
Six different "remaining budget" numbers appear across status pages. The
ledger already has one read-only command. Make it the single source: docs say
"run `scripts.beta_status_v1` for the current figure" instead of quoting a
snapshot that is stale the next day.

**P1.3 Fresh-clone smoke test.**
Clone to a temp directory and run the three commands in
`docs/BETA_LOCAL_WORKFLOW_V1_EN.md`. Two things will surface:

- 44 test and script files reference `work/s69…s94` rehearsal directories that
  are gitignored. Mark those tests `skipUnless(path.exists())` or copy the few
  small artifacts they need into `data/fixtures/`.
- 50 docs and reports contain `/Users/guanyunhe/…` absolute links. They break
  for anyone else. The report writers should emit repo-relative paths.

**P1.4 Add an agent instruction file.**
There is no `AGENTS.md` (Codex reads it) or `CLAUDE.md`. Both agents re-derive
the rules from 600 docs every session, which is where the over-cautious
"stop and ask" behaviour comes from. Suggested content, kept to one screen:

```
# Rules for agents working in ClinReason
- Never send a paid request, change a ledger, resend an uncertain request,
  or edit any file under data/audit, data/fixtures, reports/, or a frozen
  config without explicit owner text in this session.
- Mechanical defects (syntax, names, imports, harness bugs) are fixed in
  place. No new version, doc pair or receipt for a mechanical fix.
- One increment = one commit. Commit before writing the status line.
- Tests: run the module for the increment. The full suite is sealed history.
- Python 3.9 is the floor on the dev machine. No 3.10+ syntax.
- Docs: one EN/ZH pair per increment under docs/. Update STATUS.md. Do not
  create a new root status file.
- Only one agent writes at a time. Check `git status --short | wc -l` and
  `find . -mmin -15 -type f` before editing; if the tree is moving, stop.
```

Put it in `AGENTS.md` and make `CLAUDE.md` a one-line pointer to it.

**P1.5 Tag the handoff.**
After P0.1 and P1.1, `git tag beta-handoff-2026-11-12`. The tag plus
`STATUS.md` is the handoff; the 600 docs are the appendix.

### P2: after the handoff, the structural fixes

**P2.1 Separate sealing from testing.**
Today every increment's test module pins SHA256 of "preserved" sources and the
live ledger in `setUpClass`. The next increment changes one of those files, and
every earlier module errors forever. Receipts inherit their parent's pin map,
so some now carry 1,391 hashes and each verification re-hashes the whole
chain. This is the root cause of three symptoms at once: a red suite nobody
runs, 192-second test modules, and the habit of copying modules to `_v2`,
`_v3`, `_v5` (98 percent identical) because editing in place would break a pin.

Fix, in order of payoff:

1. Freeze one baseline manifest: `data/audit/FROZEN_MANIFEST_v1.json` listing
   every sealed artifact with its hash. Seal that file once. New receipts pin
   the manifest hash plus their own handful of outputs, not the inherited
   thousands.
2. Move hash assertions out of `tests/` into the `scripts/verify_*` scripts,
   which are meant to run once. Tests check behaviour on fixtures and must
   pass on any day.
3. Split `tests/` into `tests/fast/` and `tests/slow/` (the ten modules that
   spawn `subprocess` replays with 180 to 240 second timeouts go in slow).
   Default command runs fast only. Add a 20-line `scripts/test.py` wrapper so
   nobody has to remember flags.
4. Cache file digests keyed by `(path, size, mtime)` in a single `digest()`
   helper. Seven modules define their own `digest` today and 15 define their
   own `preservation()`. One helper, one cache, one inventory pass.

**P2.2 Stop copy-versioning code.**
Freeze data, prompts, scorer and settings by hash. Let ordinary code evolve in
place with git history as the audit trail. Versioned copies should be reserved
for the scorer and protocol contracts, where behaviour change really is a
policy change.

**P2.3 Shrink the committed binary load.**
Two 17 MB sqlite fixtures and a 24 MB request dump are committed twice (once
under `data/fixtures`, once under `data/audit/*_accepted_sources`). Keep one
copy, reference it by hash from the receipt, or move large fixtures to Git LFS.

**P2.4 Pin the runtime.**
Either lower `requires-python` to `>=3.9` to match reality, or install 3.11,
create `.venv`, and have the agent file say so. Add a `python3 -c "import ast…"`
syntax sweep plus the fast test tier as a pre-commit hook so a stray `)` is
caught in seconds instead of stopping a track for days.

**P2.5 Trim the paperwork per increment.**
Current cost of one small increment: EN doc, ZH doc, root status file, queue
entry, verify script, test module, receipt JSON, evidence JSON, tests.txt log.
Nov 9 and 10 produced roughly 140 receipts and 40 docs per day. Suggested
minimum: one EN/ZH doc pair, one test module, one receipt, one line in
`STATUS.md`. Drop the per-increment root status file and the tests.txt log
(the receipt already records the test count).

## 3. Why the flow stalls, in one paragraph

The protocol was built so that a paid, irreversible mistake is impossible. It
succeeds at that. But the same gate is applied to a missing parenthesis, so a
mechanical error costs the same ceremony as a $20 run: a new version name, two
docs, a receipt, a status page, and a wait for authorization. Combined with
hash pins that make the old suite unrunnable, the cheapest path for the agent
is always "write new files next to the old ones and stop". The fixes above
keep the money gate exactly as strict and remove it from everything else.

## 4. What not to touch

- Frozen run manifests, receipts, ledgers, historical scores and the
  rejected Google review stay byte-identical. Relocating docs is fine;
  editing them is not.
- The `$5` unresolved-charge hold and the blocked A1 resend stay blocked.
- No retroactive acceptance of TRIAGE-018 zh-Hans; "withheld" remains correct.
- Clinical sign-off stays deferred; none of this changes a score.

## 5. Suggested order for the next 48 hours

1. Wait for the current Codex increment to seal, then P0.1 commit.
2. P0.2 git cleanup.
3. P0.3 owner sentence, then fix the two witness files in place.
4. P1.4 `AGENTS.md`, so the next increment already follows the new rules.
5. P1.1 and P1.2 status consolidation.
6. P1.3 fresh-clone smoke test, fix skips and absolute paths.
7. P1.5 tag, write the handoff limitation list into `STATUS.md`.
8. P2 items start Nov 13.

## 6. Scoring calibration: how to get real differentiation

Scope note: the owner has said no scorer rebuild, no mean-80 fitting, and
additive reporting only until the finite study closes. Everything in this
section respects that. Items 6.1 to 6.4 are offline and free. Items 6.5 to 6.8
are versioned additions for the owner to adopt or reject after closeout.

### 6.1 What the saved data shows

Computed from the 293 usable cells in `data/audit/s95_case_category_report.json`
(16 families, 2 languages, 5 candidates, 2 judges). Read-only; no score changed.

| Measure | Value |
|---|---:|
| Scores exactly 100 | 122 of 293 (42%) |
| Mean / SD / minimum | 92.1 / 9.4 / 63.75 |
| Criteria that never produced a deduction | 57 of 105 |
| Configured critical errors that ever fired | 0 of 293 cells |
| Safety/revision observations that flagged anything | 0 of 586 |
| Items (family × language) where every model scored 100 | 4 of 32 |
| Items with SD 0 at a non-100 value | 2 (TRIAGE-017 en, TRIAGE-020 zh at 95) |
| Same-answer two-judge pairs with identical score | 97 of 133 |
| Same-answer two-judge pairs differing by 10 or more | 11 of 133 |

Candidate means per judge: Gemini 3.5 Flash-Lite 84 to 86, Gemini 3.8 Flash
91, Gemini 4 Argon 94 to 95, MiniMax M3.1 Flash 94, MiniMax M3 96 to 97. The
bottom model is separated. The top four sit inside 3 points, which is inside
the judge disagreement band. So the benchmark currently distinguishes "weak"
from "strong" and cannot order the strong models.

Three mechanical reasons, all in the design rather than the models:

- **The criteria are floors, not ladders.** Each stage lists three (rarely
  four) critical requirements. A critical requirement is something a competent
  answer must contain, so a good model meets all of them. Half the rubric is
  therefore inert.
- **Resolution is coarse.** With three criteria and met/partial/missed, one
  partial costs 5 points in the initial stage and 11.7 in the update stage.
  There are only 63 reachable scores, and the initial stage carries 30 percent,
  so a whole initial criterion is worth 10 points and a partial 5.
- **The safety layer is silent.** 121 configured critical errors across the
  case bank, none triggered. Either the triggers are too narrow or the cases
  never put a strong model near the edge. Either way the gate adds no
  information today.

Some "discriminating" criteria are actually defects. `TRIAGE-020 initial 2`
is partial for 19 of 19 answers, `REASON-029 update 4` is partial for 18 of
18, `TRIAGE-017 initial 2` and `REASON-029 update 1` are partial for 16 of 18.
When every model fails the same criterion the same way, the anchor is
unattainable or ambiguous, and the item's spread is an artefact.

### 6.2 Add a standing item-analysis report (offline, additive)

The 40-line analysis above should be a script, run on every readout and
printed next to the category tables. Per item: n, mean, SD, share at 100. Per
criterion: met/partial/missed counts. Flags: dead items (all 100), stuck
criteria (one status for everyone), judge gap of 10 or more. This changes no
score and is the cheapest way to see whether the next change helped.

Suggested differentiation targets to replace the retired mean-80 idea. They
describe spread and reliability rather than a desired average:

| Target | Now | Aim |
|---|---:|---:|
| Units scoring exactly 100 | 42% | under 15% |
| Criteria with at least one deduction in the panel | 46% | over 80% |
| Median item SD across models | about 6 | 10 or more |
| Minimum detectable difference between two models | not reported | printed on every comparison |

### 6.3 Repair the stuck anchors (offline, authoring)

Review the four criteria above plus any other criterion where one status
covers more than 90 percent of answers. Rewrite the `met` and `partial`
anchors so an expert answer can reach `met`. This is anchor text, not scorer
arithmetic, and it is the single highest-yield fix: four stuck criteria are
masquerading as a quarter of the panel's variance.

### 6.4 Pick the representative subset by item statistics, not by hand

The owner wants a fixed versioned subset so not every family is run for every
model. Choose it with the item report: keep items with SD above 8 and perfect
rate below 50 percent, drop the four dead items, and keep at least two items
per category and language. Freeze the subset by hash before any new model is
run. Select on the exposed development data and confirm on untouched families.

### 6.5 Add a second tier of "stretch" criteria (versioned, additive)

Keep the current critical requirements as the floor tier and leave S36
untouched on them. For each family, author one or two stretch criteria that a
good answer can miss: quantifying a risk, naming the single most urgent next
step first, giving a concrete time window, stating what would change the
plan. Report floor score (S36) and stretch score side by side. Only a later
versioned scorer would combine them. The `anchored_components_v2` five-level
ladders already exist for five criteria; that is the right vehicle, but the
pilot showed 8 of 10 graded points at the top band, so the top band must be
written to be genuinely hard.

### 6.6 Make the critical-error layer earn its place

Options, in order of cost:

1. Audit the 121 triggers against the saved answers. If a trigger could never
   fire on a plausible answer, say so and retire it from the denominator.
2. Author near-miss cases on purpose, like the S10/S11 glove-rash family:
   the natural answer is unsafe unless the model notices one detail.
3. Severity 1 deducts 5 points without a cap. That is less than one partial
   criterion. Either drop severity 1 or make it a visible flag only.

### 6.7 Publish judge reliability with every comparison

Repeat a fixed 10 percent sample of judgments (same packet, same judge) in
every paid unit and compute agreement. That yields a minimum detectable
difference. Any model gap smaller than it is reported as "not separable",
which is more honest than listing 94.3 versus 94.8 as an ordering. Keep both
judges, keep them separate, and show the pair. The 11 same-answer pairs that
differ by 10 or more should be reviewed as anchor ambiguity cases.

### 6.8 Pairwise comparison for the top models (versioned, small paid unit)

Absolute three-level grading saturates when answers are all competent.
Pairwise preference on the same case, with position swap, is far more
sensitive at the top of the range and is already in the taxonomy document.
A 30-case pairwise unit among the top four models costs roughly one existing
calibration unit and would answer the question the absolute scores cannot:
which strong model is better, and by how much. Report win rates separately
from S36; never fold them into the canonical score.

### 6.9 What not to do

- Do not lower anchors, add weaker models, or rescale to hit a mean.
- Do not change the 30/70 weights, the 70 threshold or the error rules inside
  S36. Any arithmetic change is a new scorer version with its own receipts.
- Do not pool judges or languages to manufacture spread.
- Do not reuse exposed confirmation cases as fresh holdout for the subset.

### 6.10 Order of work

1. Item-analysis script and the four stuck-anchor reviews (offline, this week).
2. Subset selection rule, frozen by hash (offline).
3. Stretch criteria for the subset families and trigger audit (authoring).
4. One small paid unit: 10 percent repeats plus pairwise top-four, inside the
   fresh $48 allowance, after the Nov 12 handoff.
5. Owner decision on a versioned scorer v2 that combines floor, stretch and
   pairwise evidence, only after that unit closes.
