import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import venv


RUNNER = Path(__file__).resolve().parents[1] / "skills/readme-replay/scripts/replay.py"


class ParserOnlyAuditTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="replay-audit-test-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.repo = self.root / "source"
        self.repo.mkdir()
        self.git("init", "--quiet", "-b", "main")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True,
                                       stderr=subprocess.PIPE).strip()

    def commit(self, files):
        for name, content in files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
        self.git("add", ".")
        self.git("-c", "user.name=Audit test", "-c", "user.email=audit@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "Update docs")
        return self.git("rev-parse", "HEAD")

    def cli(self, *args, validator=None):
        method = ["--inventory-only"] if validator is None else ["--validator", sys.executable,
                                                              "--validator-arg", str(validator)]
        return subprocess.run([sys.executable, str(RUNNER), "audit", "--repo", str(self.repo),
                               "--command", "tool", *method, *args], capture_output=True,
                              text=True, encoding="utf-8", timeout=30)

    def json_result(self, result, status):
        self.assertEqual(result.returncode, status, result.stderr or result.stdout)
        return json.loads(result.stdout)

    def adapter(self, body, name="adapter.py"):
        path = self.root / name
        path.write_text(body, encoding="utf-8", newline="\n")
        return path

    def test_validator_uses_the_selected_virtual_environment(self):
        self.commit({"README.md": "```sh\ntool check\n```\n"})
        target = self.root / "parser env"
        venv.EnvBuilder(with_pip=False, symlinks=os.name != "nt").create(target)
        python = target / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        adapter = self.adapter("""
import json
import os
import sys

selected = os.path.samefile(sys.prefix, sys.argv[1])
report = json.load(sys.stdin)
print(json.dumps({"schema": "readme-replay/parser-results-v1", "results": [
    {"id": case["id"], "accepted": selected} for case in report["cases"]
]}))
""")
        env = os.environ.copy()
        env["PATH"] = str(python.parent) + os.pathsep + env["PATH"]
        for name in (str(python), str(python.relative_to(self.root)), python.name):
            with self.subTest(validator=name):
                result = subprocess.run(
                    [sys.executable, str(RUNNER), "audit", "--repo", str(self.repo),
                     "--command", "tool", "--validator", name,
                     "--validator-arg", str(adapter), "--validator-arg", str(target)],
                    cwd=self.root, env=env, capture_output=True, text=True,
                    encoding="utf-8", timeout=30,
                )
                report = self.json_result(result, 0)
                self.assertEqual(report["validation"]["accepted"], 1)

    def test_source_commands_work_with_python_isolation(self):
        self.commit({"README.md": "```sh\ntool check\n```\n"})
        for command, option in (("audit", "--inventory-only"), ("locations", "--require-each")):
            with self.subTest(command=command):
                flags = [str(RUNNER), command, "--repo", str(self.repo), "--command", "tool", option]
                normal, isolated = [
                    subprocess.run([sys.executable, *mode, *flags], cwd=self.root,
                                   capture_output=True, text=True, encoding="utf-8", timeout=30)
                    for mode in ([], ["-I"])
                ]
                self.assertEqual(self.json_result(normal, 0), self.json_result(isolated, 0))

    def test_missing_companion_reports_an_input_error_only_for_scanner_commands(self):
        copy = self.root / "replay.py"
        copy.write_bytes(RUNNER.read_bytes())
        for command in ("audit", "locations", "inspect"):
            with self.subTest(command=command):
                result = subprocess.run([sys.executable, "-I", str(copy), command, "--help"],
                                        cwd=self.root, capture_output=True, text=True, timeout=30)
                if command == "inspect":
                    self.assertEqual(result.returncode, 0, result.stderr)
                else:
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("audit.py beside replay.py", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)

    def locations(self, *args):
        return subprocess.run([sys.executable, str(RUNNER), "locations", "--repo", str(self.repo),
                               "--command", "tool", *args],
                              cwd=self.root, capture_output=True, text=True, encoding="utf-8", timeout=30)

    def test_locations_separate_prefixed_lines_without_returning_values_or_arguments(self):
        content = (
            "~~~sh\r\ntool --name direct-canary\r\n"
            "  MODE=hidden-canary CACHE= tool run <input>\r\n"
            "PLACE='some words' DATA=\"two words\" tool read --topic private-canary\r\n"
            "NAME=$LOCAL_ONLY tool check\r\nNAME=\"${LOCAL_ONLY}\" tool check\r\n"
            "toolbox run\r\n# tool ignored\r\necho tool\r\n~~~\r\n"
            "~~~console\r\ntool output\r\n$ TEMP=demo tool cli\r\n~~~\r\n"
        )
        commit = self.commit({"README.md": content})
        result = self.locations()
        data = self.json_result(result, 0)
        self.assertEqual(data["schema"], "readme-replay/command-locations-v1")
        self.assertEqual(data["commit"], commit)
        self.assertEqual(data["documents"][0]["direct_lines"], [2])
        self.assertEqual(data["documents"][0]["prefixed_lines"], [3, 4, 5, 6, 13])
        self.assertEqual(data["totals"], {"documents": 1, "matched_documents": 1, "direct": 1, "prefixed": 5})
        self.assertEqual(data["validation"]["status"], "not_run")
        self.assertNotIn("cases", data)
        for marker in ("MODE", "LOCAL_ONLY", "canary", "--name", "some words", "two words", "<input>"):
            self.assertNotIn(marker, result.stdout + result.stderr)
        direct = self.json_result(self.cli(), 0)
        self.assertEqual([c["line"] for c in direct["cases"]], [2])

    def test_locations_never_evaluate_expansions_or_scan_inside_assignments(self):
        content = (
            "~~~bash\nMODE=$(touch RAN_THIS) tool ignored\n"
            "MODE='see tool inside' other\nMODE=${V:-fallback} tool ignored\n"
            "env MODE=demo tool ignored\nVAR=1 other | tool ignored\n"
            "NAME=abc toolish\nNAME=\"broken tool\n"
            "MODE=ok tool $(touch RAN_THIS)\n~~~\n"
            "~~~python\ntool()\n~~~\n~~~pwsh\ntool hidden\n~~~\n"
        )
        self.commit({"README.md": content})
        data = self.json_result(self.locations(), 0)
        self.assertEqual(data["documents"][0]["direct_lines"], [])
        self.assertEqual(data["documents"][0]["prefixed_lines"], [9])
        for folder in (self.root, self.repo):
            self.assertFalse((folder / "RAN_THIS").exists())

    def test_locations_can_require_a_match_in_each_committed_document(self):
        old = self.commit({"guide/a.md": "~~~sh\nK= tool run\n~~~\n", "guide/b.mdx": "No commands\n"})
        self.commit({"guide/b.mdx": "~~~bash\ntool\n~~~\n"})
        (self.repo / "guide/a.md").write_text("not committed\n", encoding="utf-8")
        opts = ("--scan", "guide", "--scan", "guide/a.md")
        data = self.json_result(self.locations(*opts, "--require-each"), 0)
        self.assertEqual(data["totals"]["matched_documents"], 2)
        partial = self.json_result(self.locations(*opts, "--ref", old), 0)
        self.assertEqual(partial["totals"]["matched_documents"], 1)
        strict = self.json_result(self.locations(*opts, "--ref", old, "--require-each"), 2)
        self.assertEqual([x["path"] for x in strict["diagnostics"]], ["guide/b.mdx"])

    def test_locations_do_not_pass_empty_or_unclosed_input(self):
        self.commit({"README.md": "~~~sh\nother tool\n~~~\n"})
        self.assertTrue(self.json_result(self.locations(), 2)["diagnostics"])
        self.commit({"README.md": "~~~bash\ntool\n~~~\n~~~sh\ntool cat\n"})
        data = self.json_result(self.locations(), 2)
        self.assertEqual(data["diagnostics"][0]["line"], 4)

    def test_locations_never_start_a_validator_or_accept_argument_options(self):
        marker = self.root / "ran"
        validator = self.adapter(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
        for flags in (("--validator", str(validator)), ("--inventory-only",), ("--join-options",),
                      ("--replace-token", "example", "replacement")):
            self.assertEqual(self.locations(*flags).returncode, 2)
        self.assertEqual(self.cli("--require-each").returncode, 2)
        self.assertFalse(marker.exists())

    def test_locations_preserve_the_existing_command_count_limit(self):
        self.commit({"README.md": "~~~sh\n" + "MODE=canary tool\n" * 10001 + "~~~\n"})
        result = self.locations()
        self.assertEqual(result.returncode, 2)
        self.assertIn("10000", result.stderr)
        self.assertNotIn("canary", result.stderr + result.stdout)

    def test_indented_option_lines_are_opt_in_and_keep_source_ranges(self):
        text = ("~~~bash\r\ntool post 'https://api.invalid/list?p=demo&limit=5' \\\r\n"
                "  -H 'Content-Type: application/json' \\\r\n"
                "\t--data '{\"text\": \"a & b\"}'\r\ntool help\r\n~~~\r\n")
        self.commit({"README.md": text})
        self.json_result(self.cli(), 2)
        data = self.json_result(self.cli("--join-options"), 0)
        first, second = data["cases"]
        self.assertEqual((first["line"], first["end_line"], second["line"]), (2, 4, 5))
        self.assertNotIn("end_line", second)
        self.assertEqual(first["argv"], ["tool", "post", "https://api.invalid/list?p=demo&limit=5",
                                         "-H", "Content-Type: application/json", "--data", '{"text": "a & b"}'])
        self.assertEqual(data["validation"]["status"], "not_run")

    def test_bad_continuations_block_the_validator(self):
        marker = self.root / "must-not-exist"
        adapter = self.adapter(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
        examples = ["tool p\\\n  --flag", 'tool "broken\\\n  --flag"',
                    "tool p \\\n  # comment", "tool p \\\n  tool other",
                    "tool p \\\n--flat", "tool p \\\n  --name $USER",
                    f"tool p \\\n  --name $(touch '{marker.as_posix()}')",
                    "tool p \\\n  -H h && do_more", "tool p \\\n  --arg x > file",
                    "tool p \\  \n  --flag", "tool p \\\n  --bad\001arg",
                    "$ tool p \\\n  --flag", "tool p \\"]
        text = "".join("~~~sh\n" + src + "\n~~~\n" for src in examples)
        text += "~~~console\n$ tool p \\\n  --flag\n~~~\n~~~sh\ntool ok\n~~~\n"
        self.commit({"README.md": text})
        data = self.json_result(self.cli("--join-options", validator=adapter), 2)
        self.assertEqual(len(data["diagnostics"]), len(examples) + 1, data)
        self.assertEqual([c["argv"] for c in data["cases"]], [["tool", "ok"]])
        self.assertEqual(data["validation"]["status"], "blocked")
        self.assertFalse(marker.exists())

    def test_comments_escaped_slashes_and_query_separators(self):
        self.commit({"README.md": "~~~sh\ntool x # skip \\\ntool y \\\\\n"
                                   "tool https://api.invalid/list?p=demo&limit=5\n"
                                   "tool z \\\n  --opt 'p & q' | tail\n~~~\n"})
        data = self.json_result(self.cli("--join-options"), 2)
        self.assertEqual([c["argv"] for c in data["cases"]], [["tool", "x"], ["tool", "y", "\\"],
                                                              ["tool", "z", "--opt", "p & q"]])
        self.assertTrue(data["cases"][-1]["pipeline_tail_not_checked"])
        self.assertEqual(len(data["diagnostics"]), 1)
        self.assertIn("quote the full URL", data["diagnostics"][0]["reason"])

    def test_continued_option_reaches_native_parser(self):
        adapter = self.adapter('''import argparse, json, sys
parser = argparse.ArgumentParser()
parser.add_argument("--name", required=True)
case, = json.load(sys.stdin)["cases"]
value = parser.parse_args(case["argv"][1:]).name
print(json.dumps({"schema": "readme-replay/parser-results-v1", "results": [
    {"id": case["id"], "accepted": value == "A & B"}]}))
''')
        self.commit({"README.md": "~~~bash\ntool \\\n  --name 'A & B'\n~~~\n"})
        data = self.json_result(self.cli("--join-options", validator=adapter), 0)
        self.assertEqual(data["validation"]["accepted"], 1)

    def test_real_direct_argv_quotes_pipelines_and_representative_tokens(self):
        substitution = '"$(git merge-base main HEAD)"'
        marker = self.root / "never-created"
        readme = ("# Tool\n" "```text\n" "tool output --not-a-command\n" "```\n"
                  "```bash\n" "tool check # explanation\n"
                  "tool judge --reason \"a | b # c\" '#literal' '' foo#bar\n"
                  "tool report --literal \\$HOME --single '$USER' | cat\n"
                  f"tool gate --since {substitution}\n"
                  f"tool print | touch '{marker.as_posix()}'\n"
                  "toolbox not-matched\n" "```\n")
        self.commit({"README.md": readme, "site/content/one.md": "~~~console\n$ tool --version\ntool output\n~~~\n",
                     "site/content/extra.mdx": "# No command\n", "site/data.txt": "tool not-doc\n"})
        result = self.json_result(self.cli("--scan", "README.md", "--scan", "site/content",
                                           "--scan", "site/content/one.md", "--replace-token", substitution, "HEAD"), 0)
        self.assertEqual(result["validation"]["status"], "not_run")
        self.assertTrue(result["inventory_complete"])
        self.assertEqual(len(result["documents"]), 3)
        self.assertEqual(len(result["cases"]), 6)
        expected = [["tool", "check"], ["tool", "judge", "--reason", "a | b # c", "#literal", "", "foo#bar"],
                    ["tool", "report", "--literal", "$HOME", "--single", "$USER"],
                    ["tool", "gate", "--since", "HEAD"], ["tool", "print"], ["tool", "--version"]]
        self.assertEqual([case["argv"] for case in result["cases"]], expected)
        self.assertEqual(result["cases"][3]["substitutions"], [{"token": substitution, "literal": "HEAD"}])
        self.assertEqual([case["id"] for case in result["cases"] if case["pipeline_tail_not_checked"]], [3, 5])
        self.assertFalse(marker.exists())
        self.assertEqual(result["cases"][0]["line"], 6)

    def test_unsupported_syntax_and_empty_scans_cannot_pass(self):
        marker = self.root / "adapter-ran"
        adapter = self.adapter(f"from pathlib import Path\nPath({str(marker)!r}).write_text('ran')\n")
        self.commit({"README.md": "```sh\ntool gate --since \"$(git rev-parse HEAD)\"\n"
                                   "tool check && tool status\n"
                                   "tool print > output\n"
                                   "tool check \\\n  --flag\n"
                                   "tool say \"unfinished\n```\n"
                                   "```pwsh\ntool check\n```\n"
                                   "```bash\ntool check\n"})
        blocked = self.json_result(self.cli(validator=adapter), 2)
        reasons = " ".join(item["reason"] for item in blocked["diagnostics"])
        for detail in ("dynamic shell token", "chaining", "redirections", "multiline", "pwsh", "unclosed shell fence"):
            self.assertIn(detail, reasons)
        self.assertEqual(blocked["validation"]["status"], "blocked")
        self.assertFalse(marker.exists())
        self.commit({"README.md": "# Nothing\n```text\ntool check\n```\n"})
        empty = self.json_result(self.cli(), 2)
        self.assertFalse(empty["inventory_complete"])
        self.assertIn("empty check", empty["diagnostics"][0]["reason"])
        self.assertEqual(self.cli("--scan", "../").returncode, 2)

    def test_a_real_argparse_adapter_fails_a_stale_flag_without_running_commands(self):
        adapter = self.adapter('''import argparse
import contextlib
import io
import json
import sys

parser = argparse.ArgumentParser(prog="tool")
sub = parser.add_subparsers(required=True)
sub.add_parser("check").add_argument("--strict", action="store_true")
sub.add_parser("init").add_argument("--template", choices=["sample", "minimal"])
manifest = json.load(sys.stdin)
outcomes = []
for case in manifest["cases"]:
    message = io.StringIO()
    with contextlib.redirect_stderr(message), contextlib.redirect_stdout(message):
        try:
            parser.parse_args(case["argv"][1:])
            accepted = True
        except SystemExit as error:
            accepted = error.code == 0
    outcomes.append({"id": case["id"], "accepted": accepted, "message": message.getvalue()})
print(json.dumps({"schema": "readme-replay/parser-results-v1", "results": outcomes}))
''')
        good = self.commit({"README.md": "```sh\ntool init --template sample\ntool check --strict\n```\n"})
        passed = self.json_result(self.cli(validator=adapter), 0)
        self.assertEqual(passed["validation"]["accepted"], 2)
        self.assertEqual(passed["commit"], good)
        self.commit({"site/docs.md": "```sh\ntool check --removed-flag\n```\n"})
        failed = self.json_result(self.cli("--scan", "README.md", "--scan", "site", validator=adapter), 1)
        self.assertEqual(failed["validation"]["status"], "failed")
        self.assertEqual(failed["validation"]["rejected"], 1)
        self.assertEqual(failed["cases"][-1]["path"], "site/docs.md")
        self.assertIn("--removed-flag", failed["validation"]["results"][-1]["message"])
        # The inventory reads the committed revision, not the changed worktree.
        (self.repo / "README.md").write_text("```sh\ntool check --bad\n```\n", encoding="utf-8")
        pinned = self.json_result(self.cli("--ref", good, validator=adapter), 0)
        self.assertEqual(pinned["validation"]["accepted"], 2)

    def test_adapter_must_report_every_case_and_replacements_must_be_used(self):
        self.commit({"README.md": "```sh\ntool check\ntool init\n```\n"})
        for code in ('''print('{"schema":"readme-replay/parser-results-v1","results":[{"id":1,"accepted":true}]}')''',
                     '''print('{"schema":"readme-replay/parser-results-v1","results":[{"id":1,"accepted":true},{"id":1,"accepted":true}]}')''',
                     '''print('{"schema":"readme-replay/parser-results-v1","results":[{"id":1,"accepted":true},{"id":2,"accepted":"true"}]}')''',
                     "print('not JSON')"):
            outcome = self.json_result(self.cli(validator=self.adapter(code + "\n")), 2)
            self.assertEqual(outcome["validation"]["status"], "error")
        unused = self.json_result(self.cli("--replace-token", '"$HOME"', "/tmp"), 2)
        self.assertIn("unused", unused["diagnostics"][0]["reason"])


if __name__ == "__main__":
    unittest.main()
