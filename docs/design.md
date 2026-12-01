# why-did-i-do-that: design

Status: awaiting approval

## Why

Record product decisions while the reasoning is still fresh, then turn them into portfolio case studies for junior product owner and product manager roles.

**Goals:** entries in the author's own reasoning; low interruption; one portable skill; honest case studies with real numbers and what went wrong.

**Not in scope:** backfilling past decisions, a cross-project master log.

**Failure looks like:** invented rationale, a log full of trivia, or an interview follow-up the author can't answer because the thinking wasn't theirs.

## Approaches to the end-of-session sweep

| Approach | Trade-off |
|---|---|
| A. Wrap-up phrase hook | Immediate; missed if the window is closed |
| B. Next-session catch-up | Catches closed windows; memory is staler |
| **C. Both (chosen)** | Most reliable; more script and some state to track |

A `Stop` hook was rejected because it fires after every reply. `SessionEnd` cannot talk to Claude, so it only records that a session ended unswept.

## Structure

```
~/why-did-i-do-that/          # local git repo
├── README.md
├── docs/design.md
├── why-did-i-do-that/        # the only folder to copy or symlink
│   ├── SKILL.md
│   ├── entry-template.md
│   ├── commands/{log,case-study}.md
│   └── hooks/sweep.py
└── tests/test_sweep.py
```

```
<project>/decisions/
├── brief.md
├── index.md                  # newest first, one line per decision
├── YYYY-MM-DD-short-title.md
└── case-study-YYYY-MM-DD.md
```

## Behaviour

**What gets logged.** At least two real options, and an effect on scope, users, cost, timeline or direction. Technical choices count only on those grounds. Naming and styling never count.

**Drafting.** At the next natural pause, Claude drafts a short entry and asks: approve, edit or skip. A skipped decision is raised once more in the sweep (including a catch-up sweep); skipped again, it is dropped.

**Entry headings.** Decision (one line), Context, Options considered, Trade-offs, Choice and rationale (including who proposed the chosen option, "me" or "Claude"), Success measure, Confidence, Revisit trigger, Outcome.

**Honesty.** Missing reasons, measures or confidence are asked for. Unknown answers are written as "not decided". Thin reasons are recorded as given.

**Outcomes.** Start as "not yet known". The sweep asks only when the session's work touched that entry's success measure or revisit trigger. Results are appended with a date; original reasoning is not edited.

**Project brief.** On first use, ask: what problem, for whom, what counts as success. Later changes are appended with a date.

**First use.** Create `decisions/` with a `.gitignore` containing `*` (so it stays out of git on every branch), `brief.md` and `index.md`. The project's own files are not changed. A `decisions/` folder without that file, or with tracked files, is not the skill's: stop and ask. In a git worktree, use the main checkout's `decisions/`.

**Commands.** `/why-did-i-do-that log [note]` and `/why-did-i-do-that case-study`.

**Case study.** One to two pages: problem, key decisions and pivots, trade-offs, outcomes, what went wrong. Uses only numbers from the entries or supplied by the author. Says where a result is unknown, and does not present Claude's proposals as the author's ideas.

**Hooks** (one script, enabled by a settings block from the README):

- `UserPromptSubmit`: on a wrap-up phrase, tell Claude to run the sweep.
- `SessionEnd`: if the session was not swept, note its transcript path in `decisions/.sweep.json`.
- `SessionStart`: remind Claude to watch for decisions, and offer to sweep any noted session.

## Calls made by Claude (change any of these)

- Hooks stay silent in a project with no `decisions/` folder. The first decision there depends on invoking the skill or Claude judging that it applies.
- The case study is written in the first person.
- The hook script is Python using only the standard library.
- Wrap-up phrases are a short fixed list in the script ("wrapping up", "done for today" and similar).

## Known limits

- `decisions/` is not in git, so it has no backup there. Deleting the project or running `git clean -x` erases it.
- Mid-session drafting relies on Claude's judgment and can miss decisions. `log` covers the misses.
- A catch-up sweep depends on the old transcript still existing.
