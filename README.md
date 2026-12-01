# Why did I do that?

A Claude Code skill that writes down my product decisions while I still remember why I made them.

I'm aiming for a junior product role, and I don't have a PM job title to point at. What I can show is how I think. This skill logs each real decision as I make it: the options, the trade-offs, what I picked, and how I'll know if I was right. When a project wraps up, it turns the log into a case study.

## Install

Download the repo:

```sh
git clone https://github.com/shameel-fm/why-did-i-do-that.git ~/why-did-i-do-that
```

Then copy or symlink the inner `why-did-i-do-that/` folder. Choose one level.

```sh
# every project
mkdir -p ~/.claude/skills && cp -R ~/why-did-i-do-that/why-did-i-do-that ~/.claude/skills/

# one project (run from that project's root)
mkdir -p .claude/skills && cp -R ~/why-did-i-do-that/why-did-i-do-that .claude/skills/
```

Needs Python 3.

## Turn on the hooks

Copying the folder does not enable them. Merge this into `~/.claude/settings.json`, keeping any hooks you already have:

```json
{
  "hooks": {
    "SessionStart": [{"hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/skills/why-did-i-do-that/hooks/sweep.py\" || true"}]}],
    "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/skills/why-did-i-do-that/hooks/sweep.py\" || true"}]}],
    "SessionEnd": [{"hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/skills/why-did-i-do-that/hooks/sweep.py\" || true"}]}]
  }
}
```

For a project-level install, put it in `.claude/settings.local.json` and replace `$HOME` with `${CLAUDE_PROJECT_DIR}` in all three commands. Enable the hooks in one place only, or each will run twice. Keep the `|| true`: without it, a moved or deleted skill folder makes Claude Code reject every prompt.

## Use

| Command | What it does |
|---|---|
| `/why-did-i-do-that` | Start tracking in this session |
| `/why-did-i-do-that log [note]` | Log a missed decision, or add a result to an old one |
| `/why-did-i-do-that case-study` | Draft a case study from `decisions/` |

Run `log` once in a new project: the hooks stay silent until `decisions/` exists.

Claude drafts entries at natural pauses; you approve, edit or skip. Saying "wrapping up", "done for today", "calling it a day", "that's it for today" or "end of session" starts the sweep. If you just close the window, your next session in that project offers a catch-up.

## Your logs stay private

`decisions/` contains its own `.gitignore`, so git ignores it on every branch and your project files are not changed. This does not cover `git add -f`, or sharing the project folder as a zip or copy. Check a case study for confidential details before you publish it.

If a project already has its own `decisions/` folder, the skill stops and tells you instead of writing into it.

## Known limits

- `decisions/` is kept out of git, so it has no backup there. Deleting the project or running `git clean -x` erases it. Back it up yourself.
- Spotting decisions mid-session relies on Claude's judgment and can miss some.
- A catch-up sweep needs the old transcript to still exist.
- Decisions made after a sweep in the same session are not caught up.
- On Windows, two sessions ending at the same moment can lose one catch-up note.

## License

[MIT](LICENSE)

## Test

```sh
python3 -m unittest discover -s tests
```
