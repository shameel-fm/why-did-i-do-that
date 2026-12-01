# /why-did-i-do-that log [note]

Log a decision that was missed, or add a result to an existing one. The rules in `SKILL.md` apply, including first use.

The user asked for this, so do not refuse a decision for looking minor.

If `decisions/` does not exist, or is not this skill's (see "First use" in `SKILL.md`), follow first use now. If they then have no decision to log, stop there: tracking is set up.

**New decision**
1. Draft from the note and this conversation using `../entry-template.md`. With no note, ask which decision they mean.
2. Ask for each missing field. Do not fill gaps yourself.
3. Show the draft: approve, edit or skip.
4. On approval, write the entry and update `index.md`.

**Outcome for an existing decision**
1. Find the entry through `index.md`; if more than one could match, ask.
2. Ask for expected, actual and what they'd do differently.
3. Show the addition; on approval, append it under Outcome as `### YYYY-MM-DD`, replacing "Not yet known". Change nothing above Outcome.
