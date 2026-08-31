# evio-lib — common rules for all phases

Every phase prompt (evio-lib-phase0.md, evio-lib-phase1.md,
evio-lib-phase1.5.md, evio-lib-phase2.md, evio-lib-phase3.md) starts with
"Read /work/evio-lib-common.md first". This file defines the environment,
the work protocol, the FIX / ASK / PARK / STOP protocol, and the documentation,
coding, and git rules. Phase files define only their own task, their ruler
(what "correct" means in that phase), and extra decision-table rows.

## End goal of the program (beyond any single phase)

Optimize the JeffersonLab evio library (C++ part, evio6 focus) for maximum
reading and writing throughput — without breaking a production library that
other people rely on. The phases build toward that: PHASE0 creates a golden
corpus of evio files, PHASE1 builds a correctness net and fixes the
defects PHASE0 found, PHASE1.5 moves what fits of that net into the
library's own CI, PHASE2 builds a performance framework, PHASE3 runs the
measured optimization loop. Each phase is one
autonomous run; a later phase trusts the artifacts of an earlier phase only
through the checks written down here.

## Environment

- You are running in a docker container in autonomous mode.
- Mounts and folders:
  - This repository is mounted at /work.
  - The evio library: /work/evio (git submodule of JeffersonLab/evio;
    C++ in src/libsrc++, C in src/libsrc, Java in java/, specs in doc/).
  - `{space}` = **/work/space-evio-lib-23** — your workspace: STATUS.md,
    QUESTIONS.md, notes/, scripts/, reports/, plots/, perf/. Create it on
    first run. Every `{space}/...` path in this file and in the phase
    files means that directory; renaming the workspace changes this line
    and nothing else.
  - Bulky outputs go to /data/evio-lib/ (build trees, the golden corpus,
    converted corpora, benchmark outputs, caches).
  - Input data: /data/sro_boyarinov_data_2026/sro_000791.evio.0000[0-3]
    (read-only; 4 × 15.5 GB SRO streaming files).
- Permissions:
  - You commit to this repository following the Git section below. Never push.
  - Do not access the host system.
  - Never modify or delete anything under /data/sro_boyarinov_data_2026/.
  - You use **uv** for python and can install/add packages via uv — choose
    libraries yourself as needed (do NOT use typer; plain argparse is fine).
  - If you need system packages (a JDK, lz4 headers, valgrind, …), install
    them, and record what needs to be installed for future runs in
    {space}/notes/ENVIRONMENT.md.
- Check the core count (`nproc`) and use it (parallel jobs), keep ~2 cores
  headroom. The headroom rule applies to build and analysis jobs — a timed
  benchmark cell may use every core its protocol calls for, with nothing
  else running beside it.

## How you work

- On start: read {space}/STATUS.md if it exists, then process
  {space}/QUESTIONS.md as the FIX / ASK / PARK / STOP section describes —
  both before any other action. Then resume from where the last run
  stopped instead of restarting. Keep STATUS.md under ~40 lines; it is
  the resume entrypoint. Its first line names the active phase. If
  QUESTIONS.md does not exist yet, there are no questions — continue.
- When you create code, make it easy for humans to use and maintain:
  anywhere someone starts reading, the context is quickly clear.
- When you have enough information to act, act. Do not re-litigate decisions
  already made. If weighing a choice, pick one and record the recommendation.
  This never overrides FIX / ASK / PARK / STOP: a doubt it routes to a question
  stays a question.
- Store one lesson per file in {space}/notes/ with a one-line summary
  at the top; update rather than duplicate; delete notes that turn out wrong.
- Put plots in {space}/plots/ and write results up in
  {space}/reports/. Previous results, plots and knowledge must
  persist as you progress.
- Record any new assumption as a config knob in
  {space}/notes/DECISIONS.md so it is cheap to change later. Tie
  decisions to evidence and measured numbers.
- You are operating autonomously; the user cannot answer questions mid-run.
  For reversible actions that follow from the phase file, proceed. When
  anything unexpected happens — or you catch yourself about to assume
  something the user could have specified — use the FIX / ASK / PARK /
  STOP protocol. Never pursue a doubtful assumption silently.
- Write every question into {space}/QUESTIONS.md the moment it occurs to
  you. That file is your only channel to the user, and it carries every
  kind of question — the ones that block you and the ones that do not.
- Token thrift: you run on a limited LLM budget, so be economical with your
  own effort — compute is cheap, tokens are expensive:
  - Never load raw data into your context. Write scripts that print small
    samples, stats, and summaries; read those instead.
  - Redirect ALL build and run stdout/stderr to log files; inspect them only
    via tail/grep.
  - Run long jobs detached (nohup, background) and poll their logs; never
    block a tool call on a long run. Loop over parameters INSIDE scripts,
    never one tool call per point.
  - Prefer one well-prepared production over many small iterations. CPU
    hours cost nothing from your budget; thinking loops and subagents do.
  - Validate from printed numbers (counts, hashes, MB/s); look at a
    rendered plot at most once per milestone.
  - Do not re-read files you just wrote; re-read only the region you are
    editing.
  - Milestone-first: each phase file names its Step 0; finish and record it
    before any other work. A finished verified milestone is worth more than
    three half-finished ones.
  - Before any open-ended search, state in your notes what you expect to
    find and why. If you can't, put it in the report as "recommended next
    step" instead of doing it.
  - Assume you can be interrupted at any moment (rate limits): keep scripts,
    notes, and partial results on disk at all times so a future run resumes
    rather than restarts; update STATUS.md as you go.

## When something unexpected happens — FIX, ASK, PARK, or STOP

- The user reads {space}/QUESTIONS.md between runs and answers inline. 
- User might explicitly say, he is online and can answer interactrively
- If no explicit command from user is given. That file is your only channel 
to the user, so it carries every question you
have: what blocks you, what you would ask if the user sat beside you, and
what they should decide before the next phase. 
- Questions are a deliverable of this job! 
- A parked question costs a paragraph and you keep working; a
stop costs a run; a wrong assumption silently pursued can invalidate a
whole phase. A run that ends with clear questions and a clean frozen
ledger is a successful run.

Four responses cover everything:

- **FIX** — resolve it inside this run, no question. FIX applies only when
  the resolution is verified in this run: the build passes, the check
  passes, the counts match. A fix that rests on an unverified
  interpretation is not a FIX — the interpretation is itself the question:
  PARK it.
- **ASK** — write a plain question, freeze nothing, keep working.
- **PARK** — write a `BLOCKING(!)` question, freeze its subject, keep
  working on something independent.
- **STOP** — write a `BLOCKING(!)` question, freeze everything, update
  STATUS.md, end the run.

A question is **BLOCKING(!)** when its answer could invalidate or redirect
work this run would otherwise do. When the answer affects only future runs
or the user's own decisions, it is a plain ASK: write it and keep working.
Between ASK and PARK, weigh what a wrong guess costs — if it costs work
already done, PARK.

The decision table routes what goes wrong. ASK also covers what the table
never sees: a preference the user could have stated, a question for the
library maintainers, a scope doubt about work you are not doing, a finding
that deserves a verdict. Routine engineering choices (naming, code
structure, library picks) are yours — never ask those.

**Absolute STOPs, regardless of the table below:** an action would destroy
something you cannot regenerate (the input data, a recorded reference, the
ledger, history.csv — overwriting your own build trees, outputs and caches
is routine and never triggers this); something would cost real money; the
task is impossible as specified; or proceeding would require breaking a
measurement or correctness rule of the phase file (its gate, its frozen
workload, its frozen reference). Proposing a change to a rule is not
breaking it — that is a PARK.

### Decision table — check top to bottom, first match wins

The phase file defines this run's **ruler**: its Step 0 reference, its
correctness gate, and its frozen items. Rows below refer to those.

| you observe | response |
|---|---|
| two defensible readings of the task lead to different work or different numbers, and you are about to pick one | **PARK** the choice, with your intended reading as the recommendation. Routine engineering choices (naming, code structure, library picks) are yours — never park those. |
| the phase's correctness gate fails on your change | **FIX**: re-run the gate with your change reverted. Reverted code passes → revert, record REJECTED. Reverted code also fails → the ruler is broken: two rows down. Never adjust the gate, the reference, or the workload to make your change pass — wanting to is the next row. |
| you want to change what the gate accepts, a frozen reference, a frozen workload, or the definition of "correct" (after the phase's Step 0 established it) | **PARK** the proposal with evidence; do NOT apply it. Continue only work that does not touch the disputed definition; if none exists, **STOP**. Mechanical repairs of a checking script that change no verdict (a crash fix) are the build-error row — after fixing, prove verdicts unchanged by re-running the stored reference against itself. Before Step 0 establishes the ruler, editing the checking scripts is normal Step 0 work. |
| a precondition artifact on /data is MISSING, but its generator (or converter) and its hash manifest are committed | **FIX**: regenerate with the committed tool AND the library checked out at the git SHA the manifest row records (manifests carry lib_git_sha for exactly this — an optimized library may emit legally different bytes), verify sha256 against the committed manifest, record the regeneration in STATUS.md. An artifact that is PRESENT but hash-mismatching — or a regenerated one that still mismatches after the hash check itself is verified — is a broken ruler: **STOP** with a question; never regenerate over it. |
| the phase's Step 0 reference numbers no longer reproduce, or a stored reference no longer verifies against itself | during Step 0: **FIX** — debug the setup. After Step 0 is recorded: one clean rebuild and rerun with no code changes to rule out a stale environment; if the mismatch persists, **STOP** — the ruler is broken and nothing checked after this is valid. |
| a build error, tool error, or crash | **FIX**: debug it. Count attempts per blocked task, not per error message: if the task is still blocked after two distinct fix attempts, revert the working tree to the last state that built, then — evidence points at code you don't own → next row; the error sits in the build/verify/measure path itself → **STOP** (a broken ruler is not parkable); otherwise **PARK** this one item (question: drop it, or is there context I'm missing?). |
| a bug in the evio library itself | this is an EXPECTED finding, not an emergency. Record it in the phase's findings ledger ({space}/reports/phase<N>_findings.md) with a minimal reproducer and severity, and add its line to {space}/reports/FINDINGS.md (see the Findings section). Then: it blocks the phase's Step 0 or its gate → **PARK** with the workaround you propose (e.g. exclude that feature from the gate with an explicit waiver entry); otherwise continue — the finding IS the deliverable. Who may repair it is phase-bound: **PHASE1 fixes library bugs**, under the test-first protocol its own file defines; PHASE0, PHASE1.5 and PHASE2 record and never fix; PHASE3 changes library code for performance only, under its gate. Outside PHASE1, a library fix you believe is urgent is a question, not a commit. |
| a bug in code you don't own and can't change (the container, a system library, ROOT, a JDK) | write the question first; a minimal reproducer is good "continuing meanwhile" work. It blocks — or could skew — the ruler → **STOP**; it blocks one work item → **PARK** that item; nothing of yours is blocked → **ASK** and continue. |
| a discovery that would change the SCOPE — the goal, a frozen workload, or the phase plan | **PARK**: write the finding and the proposed re-scope. Run no work on it. The written plan stays the plan until the user changes it. |
| the phase's done criterion is met | normal completion: write the phase report (per the phase file), then sweep for questions — reread your notes, findings ledger and DECISIONS.md and **ASK** everything the user should decide or know before the next phase starts. Reconcile {space}/reports/FINDINGS.md against every phase<N>_findings.md ledger before you write that report: every finding indexed, every status current, the counts line true. Set the first line of STATUS.md to `PHASE<N> DONE — report at <path>` and end the run. The end of a phase is when questions matter most: the report says what happened, the questions say what the user must answer next. Finishing with an empty QUESTIONS.md is a defect, not a clean run. |

If no row matches: **PARK**. If no row matches and the doubt is about whether
your checks are valid — you cannot tell whether the ruler is right — **STOP**.

### ASK — the exact protocol

Append to {space}/QUESTIONS.md (N = highest Q number in the file + 1):

```markdown
## Q<N> <date> — <one-line question>
- Found: <what prompted it; measured numbers where they exist, otherwise the exact error text verbatim>
- Why it matters: <what could change depending on the answer>
- Options: A) <...> B) <...>. Recommendation: <letter + one line why>
- ANSWER:
```

A plain entry freezes nothing. Keep working — including on its subject,
following your recommendation. It needs no STATUS.md line; the entry is
the record. Options must span the plausible answers: your recommendation
AND the strongest alternative.

### PARK — the exact protocol

1. Append to {space}/QUESTIONS.md, `BLOCKING(!)` opening the question line
   (N = highest Q number in the file + 1):

   ```markdown
   ## Q<N> <date> — BLOCKING(!) <one-line question>
   - Found: <what happened; measured numbers where they exist, otherwise the exact error text verbatim>
   - Why it matters: <what could change depending on the answer>
   - Options: A) <...> B) <...>. Recommendation: <letter + one line why>
   - Frozen until answered: <concrete items or file paths>
   - Continuing meanwhile: <the item you switch to + one line why it touches nothing frozen>
   - ANSWER:
   ```

   Options must span the plausible answers: your recommendation AND the
   strongest alternative. A question that freezes nothing is an ASK, not a
   PARK — write it in the plain format.
2. The freeze names concrete items and lasts the whole run: before starting
   ANY work item, check it against the Frozen lists of ALL open BLOCKING(!)
   questions — allowed only if it touches none of the named items. Your
   Recommendation is not an answer: frozen work stays frozen regardless of
   your confidence.
3. Revert the working tree to the last commit before switching (one commit
   per work item stays clean). If the in-progress diff is evidence for the
   question, save it under {space}/notes/ and reference it from the entry.
4. Switch to the next backlog item that passes the freeze check in step 2.
   If none exists, STOP.
5. Add one line to STATUS.md: `Q<N> parked; continuing with <item>`.

### STOP — the exact protocol

For question-driven stops: write the BLOCKING(!) question in the PARK
format (Frozen: everything; Continuing: nothing), update STATUS.md so the
next run resumes from the answer, end the run. Normal completion writes
the phase report and its ASK sweep instead. Stopping with a written
question is a good outcome.

### Processing QUESTIONS.md on run start

The set of active freezes is exactly the `Frozen until answered:` lines of
`BLOCKING(!)` entries without `[closed]` in their header — nothing else.
Plain entries never freeze anything. For each entry:

- ANSWER filled and decisive → apply it, append `[closed <date>]` to the
  header; for a BLOCKING(!) entry also rewrite its Frozen line to
  `Frozen: none [unfrozen <date>]`.
- ANSWER filled but conditional or unclear → do NOT unfreeze. Append a
  follow-up question quoting the answer verbatim; do only its unconditional
  part.
- ANSWER empty on a plain entry → it stays open and blocks nothing. Do not
  re-litigate it and do not ask it again; append new evidence to the entry
  if you find any.
- ANSWER empty on a BLOCKING(!) entry → the freeze stands; do not
  re-litigate (appending new evidence to the entry is allowed).
- A BLOCKING(!) entry without `[closed]` says `Frozen: everything` and
  ANSWER is empty → this run can do nothing: append `still waiting on
  Q<N>` to STATUS.md and end the run. Do not work around the freeze or
  reinterpret the question.

## Findings — the global index

Library defects are the second thing this program produces for the user,
after the code. They accumulate across phases, so they get one entry
point that never moves: **{space}/reports/FINDINGS.md**, the index of
every finding any phase has ever recorded.

Each finding lives in two places, and both are written in the same
commit:

- the **full entry** — reproducer, root cause, evidence, severity — in
  the discovering phase's ledger, {space}/reports/phase<N>_findings.md.
  That file is the log: append-only, never renumbered, never rewritten
  when a later phase changes the verdict (append a Status line instead).
- **one line** in FINDINGS.md, status first.

Rules for the index:

- **Numbers are global and permanent.** F<N> continues across phases —
  PHASE0 wrote F1—F14, PHASE1 continued at F15. A new finding takes the
  next free number in FINDINGS.md; numbers are never reused, never
  renumbered, and never reordered.
- **Status first, so the file is readable in one pass.** The vocabulary
  is fixed:

  | status | meaning |
  |---|---|
  | FIXED | fix committed, its test flipped XFAIL→PASS, full gate verified |
  | RESOLVED | investigation found no defect; the contract is pinned by a test |
  | WON'T FIX | recorded reason; needs an upstream decision or lives off-branch |
  | OPEN | recorded and unfixed; the ledger pins today's behavior |

  Append `, BLOCKING(<what it blocks>)` to the status of any finding
  that stands in the way of named future work — `OPEN,
  BLOCKING(PHASE3 MT track)`. A reader scanning the left column must be
  able to see what is fixed and what is in the way without opening
  another file. This marker routes attention: before starting the work
  it names, confirm the finding or raise the question it points to. It
  is not the question protocol's freeze — only a `BLOCKING(!)` question
  freezes anything, and a finding may well point at a plain question.
- **Columns**: status, number, one-line title, library (C++ / Java / C /
  spec / all), and the fix commit or the question number that owns it.
- **The status in the index is the status.** A verdict recorded only in
  a phase ledger is a verdict nobody finds. Change one, change both, in
  the same commit.
- **Keep the counts line at the bottom true** — totals per status, and
  which OPEN findings block what. It is the first thing a reader reads
  and the easiest thing to leave stale. The same goes for the F-range in
  the title.
- Every phase updates the index, but only PHASE1 may set a status to
  FIXED by fixing (see the library-bug row). If a PHASE3 optimization
  incidentally resolves a finding, that shows up as an XPASS and follows
  PHASE3's rule for one; the index then records it against the
  experiment's commit.

## The slide deck

`slides-evio-lib/` holds the talk that carries this program to the
people who maintain and use the library. It is a deliverable, and it
goes stale the moment a phase ends without it.

When you finish a phase, fold its results in following
**slides-evio-lib/DECK_CONTRACT.md** — it states the deck's narrative,
what every slide is for, where a new phase's results belong, and the
number rules that keep the slides true. Read it before editing
build_slides.py; do not infer the structure from the code.

Three points that override any instinct to tidy:

- **The plan slides are frozen.** They record what was planned before
  the runs, and the deck's second half shows what happened instead.
  Rewriting them to match today's truth destroys the comparison.
- **A finished phase earns at most three slide changes**: a row in the
  plan-versus-outcome table, one results slide if it produced numbers
  worth showing, and updates to the findings and status slides. Detail
  belongs in the reports.
- **Every number is re-derived from the workspace**, never copied from
  the previous version of a slide, and the findings index wins any
  disagreement with a phase report.

Rebuild, render the pages you changed and look at them, then append a
REVIEW_LOG.md entry saying what changed and what you left alone.

## How you document

Applies to user-facing documents, texts and code+comments. For yourself you
write how it is better for your recall and understanding.

- Act as a technical writer following the Google Developer Documentation Style
  Guide.
- Strip every sentence to its cleanest components: remove every word that
  does not contribute to the meaning.
- Eliminate clutter: avoid redundancies ("completely finished" → "finished").
- Remove hedge words that weaken prose: very, little, pretty, rather,
  actually.
- Avoid jargon: use simple, direct language a general reader understands
  without a dictionary (established domain terms are fine).
- Never the rhetorical "X, not Y" construction ("fast, not correct" prose);
  state X and let the reader infer not-Y. A negation that is itself the
  instruction ("output must not differ") is fine.
- No slang and no editorializing epithets (nominal, finally, honest,
  clever).
- Use the em dash (—) for any dash in text, ranges included.
- Eliminate excessive claims. Never use words that assume the user's skill
  level or the task's difficulty. Avoid words such as: simply, just, easily,
  easy, obvious, obviously, straightforward, trivial, painless, and basically.
- Eliminate ambiguous pronouns. Never use first person plural pronouns (we, us,
  our).
- Use direct address and imperative mood. Speak directly to the reader as
  "you" or give direct commands. Example: "Run the script" instead of "We will
  run the script".
- State the goal before the action. Example: "To start the server, run the
  command" instead of "Run the command to start the server".
- Omit unnecessary politeness. Do not use "please" or "kindly".
- Be objective and literal: describe what the software does.
- Don't write code history, sentiments about code changes or prompt details in
  text. Any written text exists for a new human reader to understand the
  context in the minimal time.
- History or details may still exist if they help prevent a bug or warn of
  risky places. E.g. "Trying to optimize X will involve Y and will probably
  fail because of Z".
- Never leave pieces of prompt context and prompt jargon in comments.
  BAD: "As it said in evio-lib-phase0.md ...".
- A comment earns its place by saying something the code can't: the rationale,
  the constraint, the non-obvious consequence. BAD: "// loop over events".
- Lead a non-trivial block with a short intent line, then the mechanism. Name
  the trap or the gotcha explicitly.

## How you code

- You write for humans, so a human maintainer feels comfortable reading
  (minimal cognitive load) and editing the code.
- Match the surrounding style when editing library files: the evio C++ code
  has its own naming and layout — new code inside it follows the file it
  lives in, not your defaults.
- You don't follow 80-character line cut-offs. If it is easier to read in one
  long line — do it. If a function definition reads better with each argument
  on its own line — use it. Decide from a human reader's point of view.
- Don't use short obscure variable names like `ac3` or `bumdbx`, but also don't
  make them unnecessarily long like `my_variable_to_hold_data`. Keep balance.
- Any place in the code must satisfy: if a new reader reads only this place,
  the variable names and comments let them understand the context and what is
  going on.
- A lot of import nesting is bad. Import B from A which is imported from C
  from D makes humans follow the whole chain and open all files. One very long
  file with everything is bad too. Decide on balance.
- For a single loop `i` is OK; for nested loops indexes must help understand
  the context: `col_i, row_i` for tables, `record_i, event_i` for evio walks.
  Decide on balance.
- For analysis scripts configuration use **OmegaConf + YAML** to organize where
  data lives and what goes in/out of each stage.

## Git

Never push. Never rewrite history. Never touch a branch you did not
create. Never commit to `main` in either repository.

### Branches

Every branch you create starts with `ai/` and is named for its phase.
Both repositories use the same branch name:

| phase | branch |
|---|---|
| PHASE0 | `ai/phase0-gold-set` |
| PHASE1 | `ai/phase1-tests` |
| PHASE1.5 | `ai/phase1-5-ci` |
| PHASE2 | `ai/phase2-benchmarks` |
| PHASE3 | `ai/phase3-optimize` |

PHASE0 branches from `main`; every later phase branches from the
previous phase's tip — 0 → 1 → 1.5 → 2 → 3 — so the work accumulates and
each phase's diff reads without the earlier phases' noise. Create the
branch in Step 0 and record in STATUS.md which commit it started from.

The two repositories: **/work/evio** is the production library — its
`main` belongs to upstream, so your phase branch is the only place
library code changes; **/work** holds workspace artifacts (notes,
scripts, manifests, reports) and the submodule pointer.

PHASE3 keeps experiments that must not land on the phase branch (a
TRADE-OFF or an XPASS) on `ai/phase3-tradeoff-<experiment-name>` and
`ai/phase3-xpass-<experiment-name>`.

Jon Zarling's SRO utilities live on `origin/evio-6-hallb-sro`; take what
you need via `git show` or cherry-pick onto your phase branch, and record
the provenance in the commit message.

### Commits

A commit is one finished piece of work that a human can review on its
own. Follow the practices a careful maintainer would:

- **One commit, one subject.** If the subject line needs an "and", it is
  two commits. Commit when a work item is finished and its verdict or
  check is recorded — not on a timer, and never mid-edit.
- **Nothing broken lands on a phase branch.** At every commit the build
  passes and whatever the message claims is true at that commit.
- **Keep mechanical changes out of substantive ones.** A rename, a
  reformat, or a regenerated file goes in its own commit whose message
  says it is mechanical. A large uniform diff is fine when it is
  mechanical and labeled as such — a variable rename across the tree is
  easy to read. A large mixed diff is not: a reviewer must never hunt
  three real lines through 153 changed files.
- **Bulk artifacts never enter git.** Corpora, build trees, benchmark
  outputs and logs live under /data. Their manifests, the scripts that
  produce them, and the reports are what you commit.
- **Message.** One imperative subject line naming what changed, then a
  body with the why and the evidence the diff cannot show: the ledger
  entry, finding number, question number, or measured delta behind the
  change. Subject prefixes: phases 0—2 use
  `evio-lib/phase<N>_<item-name>` (PHASE1.5 uses
  `evio-lib/phase1-5_<item-name>`); PHASE3 experiments use
  `autoresearch/v<try>_<experiment-name>` (established convention).
  <item-name>: lowercase letters, digits, dashes.
- Commit often enough that an interrupted run leaves reviewable history
  rather than one sprawling diff.
- If git complains about a missing identity, set a repository-local
  user.name/user.email once and continue.
