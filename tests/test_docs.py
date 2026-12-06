"""Tests for the documentation: README images exist, and every generated README number matches the results files.

Global context: the README screenshots and GIF are produced by docs/scripts/take_screenshots.py; a renamed or missing
file would show up on GitHub as a broken image, so this guards the link targets. The result tables, highlights and
examples in README.md, and the Pages site data, are written by reports/scripts/build_readme_assets.py from the
committed reports/results/*.json and per-item records; these tests fail when someone hand-edits a generated number
or changes a results file without regenerating. Markdown image syntax `![alt](path)`:
https://github.github.com/gfm/#images ; HTML <img src>: https://github.github.com/gfm/#raw-html
"""

import json
import re

from auto_fact_checker.config import ROOT
from tests.test_evidence import report_module

GENERATED = ("highlights", "scifact-table", "comparisons", "exp07-table", "exp08-table", "examples", "run-matrix")


def test_readme_images_exist():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    images = re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", readme)  # the (path) part of every ![alt](path)
    images += re.findall(r"<img[^>]*\ssrc=\"([^\"]+)\"", readme)  # HTML images (used for sized thumbnails)
    local = [p for p in images if not p.startswith("http")]  # remote badges/images are not checked offline
    assert local, "README.md should embed the UI screenshots"
    assert [p for p in local if not (ROOT / p).is_file()] == []


def test_readme_generated_blocks_match_results():
    gen = report_module("build_readme_assets")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    blocks = gen.readme_blocks(gen.load())
    assert set(GENERATED) <= set(blocks)
    assert gen.apply_blocks(readme, blocks) == readme, "run: uv run python reports/scripts/build_readme_assets.py"


def test_site_data_matches_results():
    gen = report_module("build_readme_assets")
    stored = json.loads((ROOT / "site" / "data.json").read_text(encoding="utf-8"))
    assert stored == json.loads(json.dumps(gen.site_data(gen.load())))  # JSON round trip: tuples become lists


def test_half_up_rounding_matches_the_reports():
    gen = report_module("build_readme_assets")
    assert gen.fmt(90.35, 1) == "90.4"  # binary floats would round 90.35 down to 90.3
    assert gen.fmt(0.0671875, 3) == "0.067"
    assert gen.fmt(-0.025000000000000022, 3, sign=True) == "−0.025"  # U+2212 minus, as in the reports
