"""Check the browser's line picker against the CLI, without running snippets."""
import json
import re
from pathlib import Path
import runpy
import shutil
import subprocess
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
RUNNER = runpy.run_path(str(ROOT / "skills/readme-replay/scripts/replay.py"))
JS = ROOT / "docs/inspect/fences.js"
TICKS = chr(96) * 3


def block(tag, body="echo hi", marker=TICKS):
    return f"{marker}{tag}\n{body}\n{marker}"


def pick(text, line, python):
    def fake_git(repo, *args):
        if args[0] == "rev-parse":
            return b"a" * 40
        if args[0] == "show":
            return text.encode()
        raise AssertionError(args)

    load = RUNNER["load_snippet"]
    with patch.dict(load.__globals__, git=fake_git):
        try:
            return load(".", "HEAD", "README.md", None, None, line=line, python_example=python)
        except RUNNER["ReplayError"]:
            return None


def preview(inputs):
    script = """
      const f = require(process.argv[1]);
      const cases = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
      const out = cases.map(pair => {
        const result = f.compare(...pair);
        return {error: result.error, blocks: result.blocks.map(b=>({
          ...b, cmd: f.command(b), inventory: f.inventory(b), note: f.outcome(b), hint: f.transcriptHint(b)
        }))};
      });
      process.stdout.write(JSON.stringify(out));
    """
    return json.loads(subprocess.check_output(
        ["node", "-e", script, str(JS)], input=json.dumps(inputs).encode("ascii"), timeout=20))


@unittest.skipUnless(shutil.which("node"), "preview tests require Node.js")
class FencePreviewTests(unittest.TestCase):
    def test_inline_example_only_becomes_selectable_after_fencing(self):
        page = (JS.parent / "index.html").read_text(encoding="utf-8")

        def example(key):
            match = re.search(r'<code id="inline-' + key + r'"[^>]*>(.*?)</code>', page, re.S)
            self.assertIsNotNone(match)
            return "## Run locally\n\n" + match.group(1)

        before, after = example("before"), example("after")
        self.assertIn(chr(96) + "node --test" + chr(96), before)
        prose, fenced = preview([[before, None], [after, None]])
        self.assertEqual(prose["blocks"], [])
        self.assertIsNone(pick(before, 3, False))
        self.assertEqual(len(fenced["blocks"]), 1)
        self.assertEqual(fenced["blocks"][0]["line"], 4)
        self.assertEqual(fenced["blocks"][0]["why"], "ready")
        self.assertEqual(pick(after, 4, False).script.strip(), "node --test")

    def test_highlighting_labels_do_not_enable_python_execution(self):
        for tag in ("pycon", "Python-Console"):
            text = block(tag, ">>> 1 + 1\n2")
            row = preview([[text]])[0]["blocks"][0]
            self.assertEqual((row["hint"], row["why"]), ("display", "unsupported"))
            self.assertEqual((row["cmd"], row["inventory"]), ("", ""))
            self.assertEqual(row["note"], ["unsupported", ""])
            self.assertIsNone(pick(text, 2, True))

    def test_prompt_hint_never_relabels_a_script_or_guesses_a_test_count(self):
        examples = [block("python", ">>> sum(\n...     [1, 2])\n3"), block("py", "  >>> 4"),
                    block("python", "print('>>> ')"), block("pycon", ">>>bad"),
                    block("pycon {1}", ">>> 4"), block("sh", ">>> 4"),
                    TICKS + "pycon\n>>> 4", block("python", "print(1)\n>>> 4")]
        rows = [d["blocks"][0] for d in preview([[e] for e in examples])]
        self.assertEqual([r["hint"] for r in rows], ["prompts", "prompts"] + [""] * 6)
        for row in rows[:2]:
            self.assertEqual(row["cmd"], "python readme-replay.pyz inspect --repo . --line 2 --python-example")
            self.assertEqual(row["note"], ["python", ""])

    def test_selection_matches_runner(self):
        examples = [block(label) for label in (
            "sh", "bash", "  SHELL ", "PoWeRsHell", "pwsh", "py", "python", "python3",
            "bash {1}", "sh [pnpm]", "sh:line-numbers", "py{1}", "json", "fish",
            "shell-session", "console", "ps1", "", "toString", "constructor", "\x1cbash\u00a0",
        )]
        examples += [
            block("console", "$ echo ok\nok"), block("shell-session", "$ "),
            block("console", "$ cmd\n> another"), block("console", "$ cmd \\  "),
            block("console", "$ a\nout\n$ b"), block("bash", ""),
            block("sh", "  \n\t\n "), block("sh", marker="~~~~"),
            "   ~~~sh\n  echo ok\n   ~~~~\t", "    " + TICKS + "sh\nignored",
            "\ufeff" + block("sh", "echo hello").replace("\n", "\r\n"),
            TICKS + "bash\nnot closed", TICKS + "\n" + TICKS,
            block("md", block("sh"), TICKS + chr(96)),
            block("sh", "echo a\n"+TICKS+"\nnext", "~~~~"),
        ]
        for text, result in zip(examples, preview([[s] for s in examples]), strict=True):
            with self.subTest(text=text[:42]):
                self.assertFalse(result["error"])
                browser = [b for b in result["blocks"] if b["why"] == "ready"]
                cli = [s for py in [False, True] if (s := pick(text, 2, py))]
                self.assertEqual([(b["line"], b["mode"], b["body"]) for b in browser],
                                 [(s.first_line, s.mode, s.body) for s in cli])
                for b in result["blocks"]:
                    self.assertEqual(bool(b["cmd"]), b["why"] == "ready")
                    if b["cmd"]:
                        self.assertEqual("--python-example" in b["cmd"], b["mode"] == "python")

    def test_console_prompts_match_the_commands_map_even_when_output_looks_like_input(self):
        transcript = block("console", "Session ready\n$ echo '$ echo blue'\n$ echo blue\n$ echo done\ndone")
        examples = [
            "# Terminal log\n\n" + transcript,
            block("shell-session", "demo@host:~$ echo other\n$ echo selected\n  $ echo padded"),
            "  ~~~console\r\n  Intro\r\n  $ echo hi\r\n   $ echo indented\r\n  ~~~",
            block("console", "Header\n" + "\n".join("$ echo item" for _ in range(20))),
        ]
        rows = preview([[s] for s in examples])
        for text, row in zip(examples, rows, strict=True):
            block_info = row["blocks"][0]
            line = int(block_info["cmd"].split("--line ")[-1])
            selected = pick(text, line, False)
            self.assertIsNotNone(selected)
            self.assertEqual(block_info["promptLines"], list(selected.commands))
            self.assertEqual(line, min(selected.commands))
            self.assertEqual(block_info["note"], ["ready", ""])
            self.assertNotIn("echo", block_info["cmd"])
        self.assertEqual(rows[0]["blocks"][0]["promptLines"], [5, 6, 7])

    def test_output_block_and_rejected_transcripts_have_no_prompt_navigation(self):
        cases = [block("text", "$ echo blue"), block("sh", "$ echo blue"),
                 block("console", "$ echo a\n> b"), block("console", "no prompt"),
                 block("shell-session", "$ "), block("console", "$ echo a")[:-3]]
        rows = [r["blocks"][0] for r in preview([[s] for s in cases])]
        self.assertTrue(all(row["promptLines"] == [] for row in rows))
        self.assertEqual([r["why"] for r in rows],
                         ["other", "ready", "continuation", "prompt", "incomplete", "open"])

    def test_unique_moved_ambiguous_and_changed(self):
        current = "# Heading\n\n" + block("sh")
        variants = [block("bash"), block("sh") + "\n" + block("bash"),
                    block("sh", "echo hello"), block("powershell"), current]
        rows = [x["blocks"][0] for x in preview([[current, v] for v in variants])]
        self.assertEqual([r["matches"] for r in rows], [1, 2, 0, 0, 1])
        self.assertEqual([r["oldLine"] for r in rows], [2, None, None, None, 4])
        self.assertEqual(rows[1]["alternatives"], [2, 5])
        self.assertEqual([r["cmd"].endswith(" --base HEAD~1") for r in rows],
                         [True, False, False, False, True])
        self.assertTrue(all("--line 4" in r["cmd"] for r in rows))

    def test_fence_selection_and_commands_only_use_trusted_flags(self):
        data = "\n\n".join([block("bash {1}", "npm test"), block("sh", "echo $TOKEN"),
                             block("sh $(bad)", "ignored"), block("python", "print(42)")])
        rows = preview([[data]])[0]["blocks"]
        self.assertEqual([r["why"] for r in rows], ["metadata", "ready", "metadata", "ready"])
        self.assertEqual(rows[1]["cmd"], "python readme-replay.pyz inspect --repo . --line 6")
        self.assertEqual(rows[3]["cmd"], "python readme-replay.pyz inspect --repo . --line 14 --python-example")
        self.assertEqual(rows[0]["cmd"] + rows[2]["cmd"], "")
        self.assertEqual(rows[0]["inventory"],
                         "python readme-replay.pyz audit --repo . --scan README.md --command npm --inventory-only")
        self.assertFalse(any(r["inventory"] for r in rows[1:]))

    def test_transcript_opt_in_preserves_existing_documents(self):
        first = block("pycon", ">>> 6 * 7\n42")
        script = block("python", ">>> 6 * 7\n42")
        second = "Intro\n" + block("PYTHON-CONSOLE", ">>> 6 * 7\n42")
        invalid = block("pycon", "print(42)")
        samples = [[second, first], [second, script], [first, first + "\n" + first], [invalid, first]]
        source = """
            const f = require(process.argv[1]);
            const pairs = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
            process.stdout.write(JSON.stringify(pairs.map(([now, old]) => {
              const a = f.compare(now, old).blocks[0];
              const b = f.compare(now, old, true).blocks[0];
              return [f.reviewCommand(a), f.reviewCommand(b), f.outcome(b), b.matches, f.transcriptHint(b)];
            })));
        """
        results = json.loads(subprocess.check_output(
            ["node", "-e", source, str(JS)], input=json.dumps(samples).encode(), timeout=20))
        self.assertEqual([row[0] for row in results], [""] * 4)
        self.assertEqual(results[0][1],
                         "python readme-replay-preview.pyz inspect --repo . --line 3 --python-transcript"
                         " --base HEAD~1 --save-review replay-review.json")
        self.assertEqual(results[0][2], ["transcript", "moved"])
        self.assertEqual(results[1][2], ["transcript", "missing"])
        self.assertEqual(results[2][2], ["transcript", "ambiguous"])
        self.assertEqual(results[3][1], "")
        self.assertNotIn("42", json.dumps(results))

    def test_review_command_never_uses_document_arguments(self):
        text = block("sh", "echo example_data")
        source = """
            const f = require(process.argv[1]);
            const b = f.scan(require("node:fs").readFileSync(0, "utf8")).blocks[0];
            process.stdout.write(f.reviewCommand(b));
        """
        value = subprocess.check_output(
            ["node", "-e", source, str(JS)], input=text.encode(), timeout=20).decode()
        self.assertEqual(value, "python readme-replay.pyz inspect --repo . --line 2 --save-review replay-review.json")

    def test_inventory_uses_known_programs_and_never_copies_arguments(self):
        cases = [("sh [pnpm]", "pnpm run private"), ("bash {1}", "$ node private.js"),
                 ("sh:line-numbers", "npm test"), ("bash {1}", "custom-tool private"),
                 ("sh {1}", "npm; private"), ("pwsh {1}", "npm test")]
        items = [r["blocks"][0]["inventory"] for r in preview([[block(*case)] for case in cases])]
        self.assertTrue(items[0].endswith("--command pnpm --inventory-only"))
        self.assertTrue(items[1].endswith("--command node --inventory-only"))
        self.assertNotIn("private", "".join(items))
        self.assertFalse(any(items[2:]))

    def test_bounded_text_and_invalid_earlier_source(self):
        rows = preview([[""], ["x"*524289], ["中"*180000], ["\n"*30000], ["\x00"],
                        ["ok", "bad\0buffer"], ["a\rb"], [block("bash", " "*150000+"x")]])
        self.assertEqual([row["error"] for row in rows],
                         ["", "size", "size", "lines", "binary", "binary", "cr", ""])

    def test_earlier_or_current_first_displaces_only_untouched_samples(self):
        script = """
          const f = require(process.argv[1]);
          const results = [];
          for (const first of [0, 1]) {
            const pair = ['practice A', 'practice B'], sample = [true, true];
            f.replaceVersion(pair, sample, first, 'my first document', true);
            results.push([pair[first], pair[1-first], ...sample]);
            f.replaceVersion(pair, sample, 1-first, 'my second document', true);
            results.push([pair[first], pair[1-first], ...sample]);
          }
          const doc = ['practice', ''], sample = [true, false];
          f.replaceVersion(doc, sample, 1, 'typed', false);
          results.push([...doc, ...sample]);
          process.stdout.write(JSON.stringify(results));
        """
        rows = json.loads(subprocess.check_output(["node", "-e", script, str(JS)], timeout=20))
        self.assertEqual(rows, [
            ["my first document", "", False, False],
            ["my first document", "my second document", False, False],
        ] * 2 + [["", "typed", False, False]])

    def test_multiline_input_only_invalidates_the_preview_when_the_text_or_origin_changes(self):
        script = """
          const { replaceVersion } = require(process.argv[1]);
          const high = '# Demo\\n'.repeat(1600);
          const pair = ['', ''], practice = [false, false];
          let changes = 0;
          for (let i = 0; i < 295; i++) {
            if (replaceVersion(pair, practice, 0, high, false)) changes++;
          }
          const results = [changes,
            replaceVersion(pair, practice, 0, high + 'x', false),
            replaceVersion(pair, practice, 0, high, false),
            replaceVersion(pair, practice, 1, high, true),
            replaceVersion(pair, practice, 1, high, true)];
          practice[1] = true;
          results.push(replaceVersion(pair, practice, 0, high, true), pair[1]);
          practice[0] = true;
          results.push(replaceVersion(pair, practice, 0, high, false), ...practice);
          process.stdout.write(JSON.stringify(results));
        """
        actual = json.loads(subprocess.check_output(["node", "-e", script, str(JS)], timeout=20))
        self.assertEqual(actual, [1, True, True, True, False, True, "", True, False, False])

    def test_bulk_multiline_edit_checks_the_whole_document_before_insertion(self):
        script = r"""
          const f = require(process.argv[1]);
          const large = 'item\r\n'.repeat(1200);
          const original = 'a'.repeat(f.MAX_BYTES);
          const info = [
            f.bulkEdit('', 0, 0, 'small\npaste'),
            f.bulkEdit('', 0, 0, 'x'.repeat(4096)),
            f.bulkEdit('', 0, 0, null),
            f.bulkEdit(original, 0, original.length, large).inserted === 'item\n'.repeat(1200),
            f.bulkEdit(original, 0, 4096, large).error,
            f.bulkEdit('x'.repeat(f.MAX_BYTES - 5000), 0, 0, '中\n'.repeat(2400)).error,
            f.bulkEdit('x\n'.repeat(29000), 0, 0, large).error,
            f.bulkEdit('', 0, 0, large + '\u0000').error,
            f.bulkEdit('', 0, 0, large + '\r').error,
            f.bulkEdit('ok', 1, 1, large + '\ud800').error
          ];
          process.stdout.write(JSON.stringify(info));
        """
        result = json.loads(subprocess.check_output(["node", "-e", script, str(JS)], timeout=20))
        self.assertEqual(result, [None, None, None, True, "size", "size", "lines", "binary", "cr", "binary"])

    def test_feedback_uses_categories_only(self):
        sample = block("sh", "echo private-example")
        shifted = "\n" * 81 + sample
        cases = [[sample], [sample, shifted], [sample, sample], [sample, sample + "\n" + sample],
                 [sample, block("sh", "echo other")], [block("sh [personal-label]", "npm run private")],
                 [block("unknown-not-for-sharing")], [block("python", "print('private')")]]
        self.assertEqual([x["blocks"][0]["note"] for x in preview(cases)], [
            ["ready", ""], ["ready", "moved"], ["ready", "same"], ["ready", "ambiguous"],
            ["ready", "missing"], ["metadata", ""], ["other", ""], ["python", ""],
        ])


if __name__ == "__main__":
    unittest.main()
