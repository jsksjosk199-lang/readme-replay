"""Verify downloadable contents without starting a browser or running examples."""
from html.parser import HTMLParser
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
BUILD = runpy.run_path(str(ROOT / 'examples/build-inspector.py'))


class CheckResources(HTMLParser):
    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if "src" in fields or (tag == "link" and fields.get("rel") == "stylesheet"):
            raise AssertionError("Unexpected external resource")
        if tag == "a" and not fields["href"].startswith("https://"):
            raise AssertionError("A link in the offline copy needs a full URL")


class InspectorBundleTests(unittest.TestCase):
    def test_download_matches_source(self):
        files = BUILD["payload"]()
        BUILD["check_archive"](files)
        page = files["Readme-Replay.html"]
        CheckResources().feed(page)
        self.assertIn("connect-src 'none'", page)
        self.assertEqual(page.count("'sha256-"), 3)
        self.assertNotIn("unsafe-inline", page)
        self.assertNotIn("readme-replay-browser.zip", page)

    def test_sample_line_numbers(self):
        samples = BUILD["payload"]()
        for file, lines in (("current", [8]), ("before", [4]), ("duplicate", [4, 10])):
            body = samples[f"samples/{file}.md"]
            self.assertEqual([i for i, line in enumerate(body.splitlines(), 1)
                              if line == "npm test"], lines)
        self.assertEqual(samples['samples/annotated.md'].splitlines()[7], 'npm run docs')


if __name__ == '__main__':
    unittest.main()
