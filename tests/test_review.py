"""Tests for weekly-prompt-review/scripts/review.py. Run: python3 tests/test_review.py"""
import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "weekly-prompt-review"
SCRIPT = SKILL / "scripts" / "review.py"
spec = importlib.util.spec_from_file_location("review", SCRIPT)
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)

TODAY = dt.date(2026, 12, 30)


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(os.path.realpath(tmp.name))
        self.config = self.dir / "config"
        self.shop = self.folder("shop", git=True)
        self.wiki = self.folder("wiki", git=True)
        self.serial = 0
        env = mock.patch.dict(os.environ, CLAUDE_CONFIG_DIR=str(self.config), CLAUDE_CODE_SESSION_ID="none")
        env.start()
        self.addCleanup(env.stop)

    def folder(self, name, git=False):
        path = self.dir / name
        (path / ".git" if git else path).mkdir(parents=True)
        return path

    def said(self, text, days_ago=0, cwd=None, **over):
        """One record of a message the user typed, `days_ago` days before TODAY at local noon."""
        self.serial += 1
        noon = dt.datetime.combine(TODAY, dt.time(12)) - dt.timedelta(days=days_ago)
        stamp = (noon + dt.timedelta(seconds=self.serial)).astimezone(dt.timezone.utc)
        record = {
            "type": "user", "uuid": f"{self.serial:08x}-0000", "cwd": str(cwd or self.shop),
            "timestamp": stamp.strftime("%Y-%m-%dT%H:%M:%S.000Z"), "origin": {"kind": "human"},
            "entrypoint": "cli", "message": {"role": "user", "content": text},
        }
        record.update(over)
        return record

    def result(self, text):
        """The output of a command that Claude ran."""
        return {"type": "user", "uuid": "r", "message": {"content": [{"type": "tool_result", "content": text}]}}

    def talk(self, name, *records):
        path = self.config / "projects" / "folder" / f"{name}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
        return path

    def run_script(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            review.main(list(argv), today=TODAY)
        return out.getvalue()

    def error_of(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as stop:
            review.main(list(argv), today=TODAY)
        self.assertEqual(out.getvalue(), "")
        return str(stop.exception)

    def shown(self, *argv):
        """Message text by id from the `messages` command."""
        return dict(re.findall(r"^([0-9a-f]{8}) \d\d-\d\d (.*)$", self.run_script("messages", *argv), re.MULTILINE))


class WhatCounts(Case):
    def test_only_what_a_person_typed(self):
        self.talk("a", self.said("typed"),
                  self.said("machine", origin={"kind": "task-notification"}),
                  self.said("no origin", origin=None),
                  self.said("meta", isMeta=True),
                  self.said("subagent", isSidechain=True),
                  self.said("script", entrypoint="sdk-cli"),
                  self.said("", message={"content": [{"type": "text", "text": "from the editor"}]}))
        self.assertEqual(list(self.shown().values()), ["typed", "from the editor"])

    def test_message_added_while_claude_works(self):
        record = self.said("")
        del record["message"], record["origin"]
        record.update(type="attachment", attachment={
            "type": "queued_command", "prompt": "do not touch the rules", "origin": {"kind": "human"}})
        self.talk("a", record)
        self.assertEqual(list(self.shown().values()), ["do not touch the rules"])

    def test_wrappers_are_removed_and_own_words_stay(self):
        self.talk("a", self.said('<pasted_content id="1">a long\nlog</pasted_content> what is <b>this</b>?'),
                  self.said("<command-name>/deploy</command-name><command-args>to staging</command-args>"),
                  self.said("<command-name>/clear</command-name><command-args></command-args>"),
                  self.said("[Image #1] look"))
        self.assertEqual(list(self.shown().values()), ["what is <b>this</b>?", "to staging", "look"])

    def test_copied_messages_count_once(self):
        first, second = self.said("show me first"), self.said("and then this")
        self.talk("a", first)
        self.talk("b", first, second)
        self.assertIn("2 messages", self.run_script("projects"))

    def test_first_new_message_after_a_copied_review_counts(self):
        review_talk = [self.said("weekly review please"), self.result(review.MARK + "projects]\n..."), self.said("none")]
        self.talk("a", *review_talk)
        self.talk("b", *review_talk, self.said("now fix the bug"))
        self.assertEqual(list(self.shown().values()), ["now fix the bug"])

    def test_the_request_for_this_review_does_not_count(self):
        self.talk("a", self.said("fix the bug"))
        self.talk("now", self.said("weekly review please"))
        with mock.patch.dict(os.environ, CLAUDE_CODE_SESSION_ID="now"):
            self.assertIn("1 conversations, 1 messages", self.run_script("projects"))

    def test_only_the_last_four_weeks(self):
        self.talk("a", self.said("too old", 28), self.said("oldest day", 27), self.said("today", 0))
        self.assertEqual(list(self.shown().values()), ["oldest day", "today"])

    def test_asking_for_the_review_does_not_count(self):
        self.talk("a", self.said("weekly review please"), self.result(review.MARK + "projects]\n..."),
                  self.said("leave out the wiki"), self.said("now fix the bug"))
        self.talk("b", self.said("weekly review please"), self.result(review.MARK + "projects]\n..."))
        self.talk("c", self.said("explain this file"), self.result("MARK = " + review.MARK + "projects]"))
        self.assertEqual(list(self.shown().values()), ["now fix the bug", "explain this file"])
        self.assertIn("2 conversations", self.run_script("projects"))


class Projects(Case):
    def test_groups_by_repository_and_shows_no_message(self):
        sub = self.shop / "src" / "deep"
        sub.mkdir(parents=True)
        tree = self.folder("shop-fix")
        (tree / ".git").write_text(f"gitdir: {self.shop}/.git/worktrees/shop-fix\n", encoding="utf-8")
        plain = self.folder("notes")
        self.talk("a", self.said("secret words", cwd=sub))
        self.talk("b", self.said("x", cwd=tree))
        self.talk("c", self.said("x", cwd=plain), self.said("y", cwd=self.shop))
        self.talk("d", self.said("x", cwd=self.dir / "gone" / "old"))
        out = self.run_script("projects")
        self.assertRegex(out, r"(?m)^ +3  shop$")
        self.assertRegex(out, r"(?m)^ +1  notes$")
        self.assertRegex(out, r"(?m)^ +1  old$")
        self.assertIn("4 conversations", out)
        self.assertNotIn("secret words", out)

    def test_same_folder_name_twice_shows_the_paths(self):
        other = self.folder("backup/shop", git=True)
        self.talk("a", self.said("x"), self.said("y", cwd=other))
        out = self.run_script("projects")
        self.assertIn(str(self.shop), out)
        self.assertIn(str(other), out)

    def test_left_out_project_takes_the_whole_conversation(self):
        self.talk("a", self.said("mixed one"), self.said("wiki words", cwd=self.wiki))
        self.talk("b", self.said("only shop"))
        self.assertEqual(list(self.shown("--exclude", "wiki").values()), ["only shop"])

    def test_copy_of_a_left_out_conversation_stays_out(self):
        first = self.said("wiki words", cwd=self.wiki)
        self.talk("a", first)
        self.talk("b", first, self.said("later, in the shop"))
        self.assertEqual(self.shown("--exclude", "wiki"), {})

    def test_home_folder_can_be_left_out_without_quotes(self):
        with mock.patch.object(Path, "home", return_value=self.dir):
            self.talk("a", self.said("at home", cwd=self.dir))
            self.talk("b", self.said("in the shop"))
            self.assertIn("  ~  (home folder", self.run_script("projects"))
            self.assertEqual(list(self.shown("--exclude", str(self.dir)).values()), ["in the shop"])

    def test_folder_that_cannot_be_opened_is_its_own_project(self):
        self.talk("a", self.said("x"))
        review.project_folder.cache_clear()
        with mock.patch.object(Path, "exists", side_effect=PermissionError):
            self.assertRegex(self.run_script("projects"), r"(?m)^ +1  shop$")

    def test_unknown_name_stops_before_any_message(self):
        self.talk("a", self.said("words"))
        for command in (["messages"], ["count", "00000001"]):
            self.assertIn("wikii", self.error_of(*command, "--exclude", "wikii"))


class Reading(Case):
    def test_first_and_last_twenty_of_a_long_conversation(self):
        self.talk("a", *[self.said(f"m{i}") for i in range(50)])
        got = list(self.shown().values())
        self.assertEqual(got, [f"m{i}" for i in [*range(20), *range(30, 50)]])
        self.assertIn("40 of 50 messages", self.run_script("messages"))

    def test_total_limit_shrinks_every_conversation(self):
        for n in range(20):
            self.talk(f"t{n}", *[self.said(f"{n}-{i}") for i in range(40)])
        got = list(self.shown().values())
        self.assertEqual(len(got), 480)
        self.assertEqual({sum(v.startswith(f"{n}-") for v in got) for n in range(20)}, {24})

    def test_one_line_of_a_hundred_characters(self):
        self.talk("a", self.said("one\ntwo\x1b[31m  " + "가" * 200))
        text = next(iter(self.shown().values()))
        self.assertTrue(text.startswith("one two"))
        self.assertNotIn("\x1b", text)
        self.assertEqual(len(text), 100)

    def test_pages_cover_everything_once(self):
        for n in range(12):
            self.talk(f"t{n}", *[self.said(f"{n}-{i} " + "가" * 100) for i in range(40)])
        first = self.run_script("messages")
        pages = int(re.search(r"page 1 of (\d+)", first).group(1))
        self.assertGreater(pages, 1)
        ids = []
        for page in range(1, pages + 1):
            out = self.run_script("messages", "--page", str(page))
            self.assertLess(len(out), 28000)
            ids += re.findall(r"(?m)^([0-9a-f]{8}) ", out)
        self.assertEqual(len(ids), 480)
        self.assertEqual(len(set(ids)), 480)

    def test_secrets_are_hidden_before_the_cut(self):
        samples = {
            "sk-" + "ant-api03-" + "a1B2" * 10: "", "ghp_" + "a1B2" * 9: "", "AKIA" + "ABCD1234" * 2: "",
            "password: hunter2!": "hunter2!", "비밀번호는 hunter2!": "hunter2!", "API_KEY=abc123def": "abc123def",
            "https://me:pa55@example.com/x": "pa55", "Bearer " + "abcDEF123." * 4: "abcDEF123.",
            "0f1e2d3c4b5a69788796a5b4c3d2e1f0aa": "",
        }
        self.talk("a", *[self.said(("x" * 80 + " ") * (i % 2) + s) for i, s in enumerate(samples)])
        for (sample, secret), text in zip(samples.items(), self.shown().values()):
            self.assertIn("***", text)
            self.assertNotIn((secret or sample)[:8], text)

    def test_ordinary_words_are_not_hidden(self):
        words = ["비밀번호 규칙은 건드리지 마", "the token count is high", "https://example.com/a/b?c=d",
                 "/Users/me/projects/some-long-folder-name/another-long-name/file.py"]
        self.talk("a", *[self.said(w) for w in words])
        self.assertEqual(list(self.shown().values()), words)


class Counting(Case):
    def test_conversations_by_the_week_they_started(self):
        self.talk("a", self.said("start", 25), self.said("show me first", 5))
        self.talk("b", self.said("show me first", 3), self.said("show me first", 2))
        self.talk("c", self.said("show me before you commit", 1), self.said("shorter", 1))
        ids = {}
        for key, text in self.shown().items():
            ids.setdefault(text, []).append(key)
        same = ",".join(ids["show me first"] + ids["show me before you commit"])
        out = self.run_script("count", ids["shorter"][0], same)
        self.assertRegex(out, r"(?m)^weeks from +12-03 +12-10 +12-17 +12-24 +all$")
        self.assertRegex(out, r"(?m)^conversations +1 +none +none +2 +3$")
        self.assertRegex(out, r"(?m)^group 2 +1 +0 +0 +2 +3 ")
        self.assertRegex(out, r"(?m)^group 1 +0 +0 +0 +1 +1 ")
        self.assertLess(out.index("group 2"), out.index("group 1"))
        self.assertRegex(out, r"group 2 .*12-25, 12-27, 12-28, 12-29.*latest in shop")

    def test_a_week_is_the_last_seven_days(self):
        for days_ago in (0, 6, 7, 13, 14, 20, 21, 27):
            self.talk(f"t{days_ago}", self.said("x", days_ago))
        self.assertRegex(self.run_script("count", *self.shown()), r"(?m)^conversations +2 +2 +2 +2 +8$")

    def test_unknown_id_is_an_error(self):
        self.talk("a", self.said("x"))
        self.assertIn("ffffffff", self.error_of("count", "00000001,ffffffff"))


class Problems(Case):
    def test_no_records(self):
        self.assertIn("No conversation", self.error_of("projects"))

    def test_changed_format_is_not_reported_as_no_messages(self):
        self.talk("a", {"type": "human_turn", "body": "hello"})
        self.assertIn("format", self.error_of("projects"))

    def test_broken_lines_are_skipped(self):
        path = self.talk("a", self.said("fine"))
        with path.open("a", encoding="utf-8") as f:
            f.write('{"type":"user","origin":{"kind":"human"\n["human"]\nnull\n')
        self.assertEqual(list(self.shown().values()), ["fine"])

    def test_runs_as_a_lone_file_and_changes_nothing(self):
        self.talk("a", self.said("한국어도 나온다", days_ago=(TODAY - dt.date.today()).days))
        lone = self.dir / "copy.py"
        lone.write_bytes(SCRIPT.read_bytes())
        before = {p: p.stat().st_mtime_ns for p in self.config.rglob("*")}
        env = {**os.environ, "PYTHONIOENCODING": "ascii"}
        done = subprocess.run([sys.executable, str(lone), "messages"], capture_output=True, check=False, env=env)
        self.assertEqual(done.stderr, b"")
        self.assertIn("한국어도 나온다", done.stdout.decode("utf-8"))
        self.assertEqual(before, {p: p.stat().st_mtime_ns for p in self.config.rglob("*")})


class Package(unittest.TestCase):
    def test_front_matter(self):
        head = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---\n")[1]
        fields = dict(line.split(": ", 1) for line in head.strip().splitlines())
        self.assertEqual(fields["name"], "weekly-prompt-review")
        self.assertLessEqual(len(fields["description"]), 1024)
        # With many skills installed, Claude Code shows only about the first 60 characters of a description.
        self.assertRegex(fields["description"][:50], "(?i)weekly.*주간 회고")

    def test_script_only_reads_and_stays_offline(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertLess(len(source.encode()), 20000)
        imports = set(re.findall(r"(?m)^(?:import|from) (\w+)", source))
        self.assertLessEqual(imports, {"argparse", "collections", "datetime", "functools", "json", "os", "pathlib", "re", "sys"})
        self.assertNotRegex(source, r"os\.system|popen|write_|unlink|remove|rename|mkdir|open\([^)]*[\"'][wax+]")


if __name__ == "__main__":
    unittest.main()
