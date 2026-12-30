"""Check the published evidence against the patch without fetching another project."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "whyshelf-293"


def stored(name):
    return json.loads((EXAMPLE / name).read_text("utf-8"))


def added_file(patch, name):
    start = f"diff --git a/{name} b/{name}\n"
    chunks = patch.split(start)
    if len(chunks) != 2:
        raise ValueError(f"Expected one patch section for {name}")
    section = chunks[1].partition("\ndiff --git ")[0]
    if "--- /dev/null\n" not in section:
        raise ValueError(f"Expected an added file for {name}")
    hunk = section.split("@@\n", 1)[1]
    return "".join(row[1:] + "\n" for row in hunk.splitlines() if row.startswith("+"))


class WhyshelfProposalTests(unittest.TestCase):
    def test_patch_carries_the_scanner_license_and_matching_runner(self):
        patch = (EXAMPLE / "integration.patch").read_text("utf-8")
        evidence = stored("verification.json")
        self.assertEqual(hashlib.sha256(patch.encode()).hexdigest(), evidence["patchHash"])
        self.assertEqual(added_file(patch, "tools/readme-replay/LICENSE"),
                         (ROOT / "LICENSE").read_text("utf-8"))
        # The proposal vendors a specific revision. Keep checking those exact bytes offline.
        origin = added_file(patch, "tools/readme-replay/ORIGIN")
        self.assertIn("MIT", origin)
        self.assertIn("https://github.com/jsksjosk199-lang/readme-replay/blob/"
                      "ceef9e31899d0567068ff8131ca0b6ff8f7fed93/skills/readme-replay/scripts/audit.py",
                      origin)
        scanner = added_file(patch, "tools/readme-replay/audit.py")
        self.assertEqual(hashlib.sha256(scanner.encode()).hexdigest(),
                         "badbf70e22680a397b0485f67795d445cfc99d475dccfdd3ba7f39b82d489233")
        program = ast.parse((EXAMPLE / "verify.py").read_text("utf-8"))
        constants = {n.targets[0].id: n.value.value for n in program.body
                     if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant)}
        self.assertEqual(constants["BASE"], evidence["source"])
        self.assertEqual(constants["PATCH_HASH"], evidence["patchHash"])
        test = constants["TEST_NAME"].rsplit("::", 1)[-1]
        rust = added_file(patch, "crates/whyshelf/src/args/documented.rs")
        self.assertIn(f"fn {test}()", rust)
        self.assertIn("super::parse(&example.argv)", rust)
        self.assertNotIn("books::run(", rust)

    def test_inventory_and_local_results_identify_the_same_case(self):
        inventory, evidence = stored("inventory.json"), stored("verification.json")
        self.assertEqual(inventory["source_commit"], evidence["source"])
        self.assertEqual(len(inventory["documents"]), 11)
        self.assertTrue(inventory["inventory_complete"])
        self.assertEqual(inventory["diagnostics"], [])
        cases = inventory["cases"]
        self.assertEqual(len(cases), evidence["calls"])
        self.assertEqual(len(cases), inventory["case_count"])
        self.assertEqual(Counter(x["path"] for x in cases), inventory["cases_per_document"])
        self.assertEqual(sum(x["pipeline_tail_not_checked"] for x in cases),
                         inventory["pipeline_tails_not_checked"])
        self.assertEqual(sum(len(x["substitutions"]) for x in cases),
                         inventory["representative_substitutions"])
        self.assertTrue(all(x["argv"][0] == "whyshelf" for x in cases))
        self.assertEqual([evidence[k]["cargoExit"] for k in ("clean", "restored")], [0, 0])
        self.assertEqual(len(evidence["changes"]), 7)
        self.assertEqual(sum(change["cargoExit"] != 0 for change in evidence["changes"]), 5)
        self.assertTrue(all(c["tests"] == 1 and c["matched"] for c in evidence["changes"]))
        self.assertFalse(evidence["upstreamChanged"])
        self.assertFalse(evidence["githubActionsRun"])
        self.assertTrue(evidence["isolatedTarget"])


if __name__ == "__main__":
    unittest.main()
