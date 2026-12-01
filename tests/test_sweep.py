import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "why-did-i-do-that" / "hooks" / "sweep.py"
PHRASES = ["wrapping up", "done for today", "calling it a day", "that's it for today", "end of session"]


class SweepTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "proj"
        self.root.mkdir()
        self.transcript = self.root.parent / "s1.jsonl"
        self.transcript.write_text("{}")

    def decisions(self):
        (self.root / "decisions").mkdir(exist_ok=True)
        (self.root / "decisions" / ".gitignore").write_text("*\n")

    def run_script(self, args=(), stdin=""):
        r = subprocess.run([sys.executable, str(SCRIPT), *args], input=stdin,
                           capture_output=True, text=True, cwd=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def hook(self, event, session="s1", cwd=None, prompt=""):
        return self.run_script(stdin=json.dumps({
            "hook_event_name": event, "session_id": session, "prompt": prompt,
            "transcript_path": str(self.transcript), "cwd": str(cwd or self.root)}))

    def state(self):
        return json.loads((self.root / "decisions" / ".sweep.json").read_text())

    def test_silent_without_decisions_folder(self):
        for event in ("SessionStart", "UserPromptSubmit", "SessionEnd"):
            self.assertEqual(self.hook(event, prompt="wrapping up"), "")
        self.run_script(["swept", "s1"])
        self.assertFalse((self.root / "decisions").exists())

    def test_silent_for_a_decisions_folder_the_skill_did_not_make(self):
        folder = self.root / "decisions"
        folder.mkdir()
        (folder / "0001-use-postgres.md").write_text("existing record")
        for event in ("SessionStart", "UserPromptSubmit", "SessionEnd"):
            self.assertEqual(self.hook(event, prompt="wrapping up"), "")
        self.run_script(["swept", "s1"])
        self.assertEqual([p.name for p in folder.iterdir()], ["0001-use-postgres.md"])

    def test_start_reminds(self):
        self.decisions()
        self.assertIn("why-did-i-do-that", self.hook("SessionStart"))

    def test_wrap_phrases(self):
        self.decisions()
        for phrase in PHRASES + ["That’s it for today"]:
            out = self.hook("UserPromptSubmit", prompt=f"OK, {phrase.upper()} now")
            self.assertIn("swept s1", out, phrase)
        self.assertEqual(self.hook("UserPromptSubmit", prompt="wrap this in a function"), "")

    def test_unswept_session_offered_next_start(self):
        self.decisions()
        self.hook("SessionEnd")
        self.hook("SessionEnd")
        self.assertIn(str(self.transcript), self.hook("SessionStart", session="s2"))
        self.assertEqual(len(self.state()["pending"]), 1)

    def test_swept_session_not_offered(self):
        self.decisions()
        self.run_script(["swept", "s1"])
        self.hook("SessionEnd")
        self.assertEqual(self.state()["pending"], [])

    def test_swept_removes_pending(self):
        self.decisions()
        self.hook("SessionEnd")
        self.run_script(["swept", "s1", str(self.root)])
        self.assertEqual(self.state()["pending"], [])

    def test_corrupt_state_backed_up(self):
        self.decisions()
        (self.root / "decisions" / ".sweep.json").write_text("{oops")
        self.hook("SessionEnd")
        self.assertEqual((self.root / "decisions" / ".sweep.json.bak").read_text(), "{oops")
        self.assertEqual(len(self.state()["pending"]), 1)

    def test_subfolder_and_worktree_use_main_root(self):
        def git(*a):
            subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                           check=True, capture_output=True)
        git("init", "-q")
        git("commit", "-q", "--allow-empty", "-m", "x")
        worktree = self.root.parent / "wt"
        git("worktree", "add", "-q", str(worktree))
        self.decisions()
        (self.root / "sub").mkdir()
        self.hook("SessionEnd", session="a", cwd=self.root / "sub")
        self.hook("SessionEnd", session="b", cwd=worktree)
        self.assertEqual([p["session_id"] for p in self.state()["pending"]], ["a", "b"])

    def test_bad_input(self):
        self.decisions()
        for stdin in ("", "nope", "[1]"):
            self.assertEqual(self.run_script(stdin=stdin), "")

    def test_current_session_not_offered(self):
        self.decisions()
        self.hook("SessionEnd")
        self.assertNotIn(str(self.transcript), self.hook("SessionStart"))

    def test_missing_transcript_dropped(self):
        self.decisions()
        self.hook("SessionEnd")
        self.transcript.unlink()
        self.assertNotIn(str(self.transcript), self.hook("SessionStart", session="s2"))
        self.assertEqual(self.state()["pending"], [])

    def test_wrong_shape_state_backed_up(self):
        self.decisions()
        path = self.root / "decisions" / ".sweep.json"
        for bad in ('{"swept":[],"pending":[1]}', '{"swept":[],"pending":[{}]}',
                    '{"swept":[],"pending":"ab"}', '{"swept":[],"pending":[{"session_id":"x"}]}'):
            path.write_text(bad)
            self.hook("SessionStart", session="s2")
            self.assertEqual(path.with_name(".sweep.json.bak").read_text(), bad)

    def test_transcript_prints_only_dialogue(self):
        def rec(kind, content, **extra):
            return json.dumps({"type": kind, "message": {"content": content}, **extra})
        self.transcript.write_text("\n".join([
            rec("user", "use sqlite, no server to run"),
            rec("assistant", [{"type": "text", "text": "Agreed."}, {"type": "tool_use", "input": {"x": "NOISE"}}]),
            rec("user", [{"type": "tool_result", "content": "NOISE"}]),
            rec("user", "NOISE", isMeta=True),
            json.dumps({"type": "attachment", "content": "NOISE"}),
            "not json"]))
        out = self.run_script(["transcript", str(self.transcript)])
        self.assertEqual(out, "user: use sqlite, no server to run\nclaude: Agreed.\n")

    def test_catch_up_offer_gives_transcript_command(self):
        self.decisions()
        self.hook("SessionEnd")
        self.assertIn("sweep.py transcript ", self.hook("SessionStart", session="s2"))

    def test_simultaneous_session_ends_all_noted(self):
        self.decisions()
        ids = [f"s{i}" for i in range(40)]
        procs = [subprocess.Popen([sys.executable, str(SCRIPT)], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in ids]
        for proc, session in zip(procs, ids):
            proc.stdin.write(json.dumps({"hook_event_name": "SessionEnd", "session_id": session,
                                         "transcript_path": str(self.transcript), "cwd": str(self.root)}))
        for proc in procs:
            proc.stdin.close()
            proc.stdin = None
        for proc in procs:
            _, err = proc.communicate()
            self.assertEqual(proc.returncode, 0, err)
        self.assertEqual(sorted(p["session_id"] for p in self.state()["pending"]), sorted(ids))

    def test_readme_hooks_never_block(self):
        readme = (SCRIPT.parents[2] / "README.md").read_text()
        commands = [line for line in readme.splitlines() if '"command":' in line]
        self.assertEqual(len(commands), 3)
        for line in commands:
            self.assertIn("|| true", line)


if __name__ == "__main__":
    unittest.main()
