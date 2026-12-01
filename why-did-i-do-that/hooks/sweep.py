#!/usr/bin/env python3
"""Hooks for why-did-i-do-that. Detects moments and tracks unswept sessions; never writes entries.

shortcut: decisions made after a sweep in the same session are not caught up; track a
sweep timestamp if that starts losing entries.shortcut: the state lock uses fcntl, so Windows runs unlocked; add msvcrt locking if needed there.
"""
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None

PHRASES = ("wrapping up", "done for today", "calling it a day", "that's it for today", "end of session")


def project_root(cwd: str) -> Path:
    """Main git checkout (so worktrees share one log), else cwd."""
    try:
        common = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--path-format=absolute", "--git-common-dir"],
            capture_output=True, text=True, check=True).stdout.strip()
        return Path(common).parent
    except (OSError, subprocess.CalledProcessError):
        return Path(cwd)


def is_ours(decisions: Path) -> bool:
    """The skill's folder ignores itself; any other `decisions/` belongs to the project."""
    try:
        return "*" in (decisions / ".gitignore").read_text(encoding="utf-8").split()
    except (OSError, ValueError):
        return False


def load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        swept, pending = data["swept"], data["pending"]
        if not (isinstance(swept, list) and isinstance(pending, list)
                and all(isinstance(p["session_id"], str) and isinstance(p["transcript_path"], str)
                        for p in pending)):
            raise ValueError("unexpected state shape")
        return {"swept": swept, "pending": pending}
    except FileNotFoundError:
        pass
    except (ValueError, KeyError, TypeError):
        path.replace(path.with_name(path.name + ".bak"))
    return {"swept": [], "pending": []}


def save(path: Path, state: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def script_command(*args: str) -> str:
    return shlex.join(["python3", str(Path(__file__).resolve()), *args])


def swept_command(session: str, cwd: str) -> str:
    return script_command("swept", session, cwd)


def print_dialogue(path: str) -> None:
    """Only what was said: raw transcripts are mostly tool output and too big to read whole."""
    with open(path, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                record = json.loads(line)
                speaker = {"user": "user", "assistant": "claude"}[record["type"]]
                content = record["message"]["content"]
                if isinstance(content, str):
                    content = [{"type": "text", "text": content}]
                text = "\n".join(b["text"] for b in content if b["type"] == "text")
            except (ValueError, KeyError, TypeError):
                continue
            if text and not record.get("isMeta"):
                print(f"{speaker}: {text}")


def main(argv: list) -> int:
    if argv[:1] == ["transcript"] and len(argv) == 2:
        print_dialogue(argv[1])
        return 0
    if argv[:1] == ["swept"] and len(argv) >= 2:
        session, cwd = argv[1], argv[2] if len(argv) > 2 else os.getcwd()
        event, data = "swept", {}
    else:
        try:
            data = json.load(sys.stdin)
            event, session, cwd = data["hook_event_name"], data["session_id"], data.get("cwd") or os.getcwd()
        except (ValueError, KeyError, TypeError):
            return 0

    decisions = project_root(cwd) / "decisions"
    if not is_ours(decisions):
        return 0
    path = decisions / ".sweep.json"
    # Held until the file closes, so the read-modify-write below is one step.
    with open(decisions / ".sweep.lock", "a") as lock:
        if fcntl:
            fcntl.flock(lock, fcntl.LOCK_EX)
        handle(event, session, cwd, data, path)
    return 0


def handle(event: str, session: str, cwd: str, data: dict, path: Path) -> None:
    state = load(path)

    if event == "swept":
        state["pending"] = [p for p in state["pending"] if p["session_id"] != session]
        if session not in state["swept"]:
            state["swept"].append(session)
        save(path, state)

    elif event == "SessionStart":
        print("This project tracks product decisions. Use the why-did-i-do-that skill: "
              "draft qualifying decisions and offer them at natural pauses.")
        kept = [p for p in state["pending"] if os.path.isfile(p["transcript_path"])]
        if kept != state["pending"]:
            state["pending"] = kept
            save(path, state)
        for p in kept:
            if p["session_id"] != session:
                print(f"Session {p['session_id']} ended without a decision sweep. Transcript: "
                      f"{p['transcript_path']}\nOffer the user a catch-up sweep. If they accept, read it with: "
                      f"{script_command('transcript', p['transcript_path'])}\nWhether they accept "
                      f"or decline, then run: {swept_command(p['session_id'], cwd)}")

    elif event == "UserPromptSubmit":
        prompt = str(data.get("prompt", "")).lower().replace("’", "'")
        if any(phrase in prompt for phrase in PHRASES):
            print("If the user is ending the session, run the why-did-i-do-that end-of-session "
                  f"sweep, then run: {swept_command(session, cwd)}")

    elif event == "SessionEnd":
        transcript = data.get("transcript_path") or ""
        known = session in state["swept"] or any(p["session_id"] == session for p in state["pending"])
        if not known and os.path.isfile(transcript):
            state["pending"].append({"session_id": session, "transcript_path": transcript})
            save(path, state)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
