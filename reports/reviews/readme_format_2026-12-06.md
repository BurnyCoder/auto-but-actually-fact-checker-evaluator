# Review: README restructure, generated result blocks, results page and summary visuals (2026-12-06)

Scope: the change on branch `docs/readme-format` that restructures [README.md](../../README.md) into the project's
research-README format and adds generated assets. It covers
[`build_readme_assets.py`](../scripts/build_readme_assets.py) (README blocks, `site/data.json`, diagrams, Typst
visuals), [`rebuild_all.py`](../scripts/rebuild_all.py), [`site/index.html`](../../site/index.html),
[`.github/workflows/pages.yml`](../../.github/workflows/pages.yml), [`docs/glossary.md`](../../docs/glossary.md),
[`docs/visuals/`](../../docs/visuals), `docs/images/demo.gif` and the docs updated with them. No experiment was
re-run and no model was called; the change formats existing results.

## Method

1. **Nothing removed.** Every line of the previous README (`git show 473f8db:README.md`) longer than 25 characters
   was searched for verbatim in the new README. The 40 lines not found verbatim are tables and paragraphs that are now
   generated or reworded; each of their facts was then searched for individually (Wilson-interval note, F's AUROC
   comparison on the shared 40 claims, "9 of 100 exactly 90%", the 0.958/0.969 edit-fix scores, 44/48 and 45/48, the
   0.972 → 0.978 naive fix rate, the 61% length increase, the historical-example disclaimer, the screenshot script and
   technologies). All were present.
2. **Numbers.** README result blocks, `site/data.json` and the Typst visuals are produced by one script from
   `reports/results/*.json` and committed per-item records; `tests/test_docs.py::test_readme_generated_blocks_match_results`
   and `test_site_data_matches_results` fail if either is stale, and the Pages workflow runs `--check`. Rounding is
   half-up from the decimal representation, as in the reports (`test_half_up_rounding_matches_the_reports`). Numbers
   that exist only in private artifacts (ledger totals, Exp00 scores) are quoted from their dated records and labelled
   as such.
3. **Independent fact-check.** A separate agent, given the documents and the sources but not this author's
   conclusions, audited README.md, the glossary, the page text, the visuals and the command lines against the result
   JSON, per-item records, pre-registrations, reports, paper and code. Findings and their resolution are below.
4. **Links.** All 76 distinct external URLs in the changed files (local addresses and the not-yet-deployed Pages URL
   excluded) were requested (HEAD, then GET). 71 returned 200 (one only on GET), the two PubMed pages returned 203 with
   content, and two Taylor & Francis DOIs and one Stack Overflow page refused automated requests (403). The Taylor &
   Francis DOIs (and the Efron & Tibshirani DOI) were confirmed registered through the DOI handle API
   (`https://doi.org/api/handles/<doi>`); the Stack Overflow link predates this change. The twelve arXiv IDs in
   "Builds on" were checked against the arXiv API: each ID's title and first author match the cited work.
5. **Visual checks.** Every generated PNG and the GIF frames were inspected for overlap, overflow and legibility; the
   results page was opened in a browser at 1280 × 900 in light and dark mode with no console errors, and its filters
   were cross-checked against the analysis JSON (the "harmed" Exp07 filter lists 10 claims, matching McNemar b = 10 for
   H1). The categorical chart palette passed a colour-vision-deficiency validator in both modes (worst adjacent
   protan ΔE 11.8 light, 11.1 dark); three light-mode slots are below 3:1 contrast, so every chart has a table view.

## Author's own findings

| # | finding | severity | resolution |
|---|---|---|---|
| 1 | `reports/all_experiments.md` shows "–" for A′'s AUROC and for Δ AUROC of A′ − A, while `scifact_analysis.json` (`test_retest.retest_minus_original`) reports Δ AUROC +0.015 [−0.007, +0.038]; the README now shows the JSON value. | nit (not reported vs reported; no contradiction in value) | left as is; the README cites the analysis output |
| 2 | The analysis scripts write their JSON with CRLF line endings on Windows; `rebuild_all.py` therefore shows modified files that git normalizes to no content change. | nit, pre-existing | documented: `rebuild_all.py` tells the user to review `git diff` and expect byte-only image/PDF changes |
| 3 | Fig. 1 uses 5,000 unpaired bootstrap resamples (`analyze_scifact.py`), not Wilson intervals; the old glossary said so, the first draft of the new one did not. | misleading by omission | added to the glossary's paired-bootstrap row; the README notes it under Fig. 1 |
| 4 | Byte-only churn of PDFs and screenshots after regeneration. | nit | reverted where the rendered content was unchanged |
| 5 | The X image's subtitle said "Pre-registered tests" and two card titles read as negative claims ("the long prompt does not", "no gain") although row D is post hoc and the results are non-significant differences. | misleading | subtitle now "Mostly pre-registered tests (post hoc: †)", D marked †, titles say "no gain detected" |

## Independent fact-check findings

The auditor found no wrong number: every value checked matched the analysis JSON or the per-item records. All its
findings were about labels, framing and scope. Each one was checked against the source before it was fixed. Fixes to
generated text went into `build_readme_assets.py`, so the README, `site/data.json`, the X image and the poster changed
together. Hand-written text was fixed where it appears.

| # | finding | source checked | severity | resolution |
|---|---|---|---|---|
| 1 | Exp07 called the 49% → 62% change the effect of "one pass", but H1 compares the original claim with the loop's final output; the first proposed correction (61%) is the comparison point of the secondary H3. | `docs/benchmark.md` Exp07 pre-registration; `correction_analysis.json` (`h1`, `h3`) | misleading | table row and highlight now say "original → final output (pre-registered H1)" and "first proposed correction (comparison point of the secondary H3)" |
| 2 | The highlight that the rigorous prompt erodes fixes read as a tested contrast between arms. The arms were never compared directly, and the Wilcoxon p uses the normal approximation. The test is specified in the analysis script, not the pre-registration text, and the drop holds for the primary judge only (the secondary judge's score fell in both arms). | `analyze_ai_errors.py` at `a2b7759` (`zero_method="pratt"`); `ai_errors_analysis.json`; `exp08_posthoc.json` (secondary judge) | overclaim | highlight retitled "most clearly under the rigorous prompt". It now gives worse/better counts, the exact two-sided sign test (0 better, 6 worse: p = 0.031), states that the arms were not compared and where the test is specified, and gives the secondary judge's numbers. README footnote ², the glossary row and the page note say the same |
| 3 | The Exp08 H2 result (rigorous vs naive at pass 1: −4.65 [−10.15, +1.80], worse on 16 of 20, p = 0.017) was missing from the highlights, though it is a pre-registered negative result. | `ai_errors_analysis.json` (`h2`) | omission of a negative result | new highlight "The rigorous prompt corrected no better than the naive one", and H2 rows at pass 1 and pass 4 in the Exp08 reference table |
| 4 | Every SciFact comparison was labelled "pre-registered"; C − A and B − C are pre-registered secondary (exploratory) comparisons, and D − A and B − D are post hoc. | `docs/benchmark.md:54-56`; `scifact_analysis.json` (`kind`) | misleading | comparisons carry explicit kinds (primary, secondary, post hoc, noise control), asserted against the JSON; the X image marks post hoc rows with † |
| 5 | The pass-1 fix rates were presented without noting that looking up sources was allowed, so some fixes may come from retrieving the reference text. | `docs/ai_error_bench.md:68`; `exp08_posthoc.json` (`found_original_source`: 10/20 in each arm) | missing caveat | highlight and README bullet state that lookups were allowed and the original source was found in 10 of 20 passages in each arm |
| 6 | The historical AI-research example cited Exp00 for its numbers, but Exp00 lists other example runs; the numbers come from an ignored local `runs/` record. | `reports/experiments/exp00_ai_texts.md` | wrong citation | README names the local run record as the source and says it is not published |
| 7 | "Random and constant controls sit at chance, so the gains are not artefacts of the scoring rule" is a non sequitur: chance-level controls show where chance is, not that the gains are real. | `scifact_analysis.json` (R, S) | invalid inference | now: the controls confirm that chance on this balanced set is 0.5 balanced accuracy and 0.5 AUROC |
| 8 | The SciFact scope sentence said all systems used 200 claims and `gpt-6-luna`; E and F are agent runs on 40 claims, F uses `claude-haiku-5-5`, and D, E and F are post hoc. The results page's intro said the same. | `reports/results/exp0*`; `scifact_analysis.json` (`n`, `model`) | factual error | README scope sentence and page intro corrected; table CI cells for E and F say "n = 40, unbalanced"; S's cell says "exact by design" |
| 9 | F's subset note omitted its one parse failure and one flagged leak item. | `scifact_analysis.json` (`parse_fail`, `leak_items`) | omission | `subset_note` appends both counts for any system that has them |
| 10 | Plain-words summary said extra passes "did not help" and that the long prompt "made no difference": negative claims from non-significant tests. | test results above | overclaim | "no detectable further gain", "no detected change"; erosion attributed to the main judge |
| 11 | The glossary called the per-passage fix rate "pre-registered secondary"; gave Exp08's power as a fact rather than a paired-t planning approximation; and omitted the Wilcoxon test's symmetry assumption. | `docs/ai_error_bench.md:155-157`; SciPy `wilcoxon` docs | imprecise | rows rewritten |
| 12 | README said a test fails when "the diagrams and the summary images" drift; `tests/test_docs.py` checks the README blocks and `site/data.json`, not image bytes. | `tests/test_docs.py` | overclaim | sentence now says which outputs are compared and that images are regenerated but not compared |
| 13 | Nits: "+1 percentage points", "10 and 10 of 20". | generated text | nit | `pp()` picks the singular; equal counts are stated once |

After the fixes: the README blocks and site data were regenerated, `build_readme_assets.py --check` passes, the
offline suite passes (183 tests), and the X image and poster were re-rendered and inspected; each fits on one page.

## Correction after merge (2026-12-07)

A first version of finding 13 also called the poster's "decision rules" inaccurate and changed it to "tests". That
was wrong: each pre-registration states falsification criteria ([`benchmark.md`](../../docs/benchmark.md) line 52,
[`correction_eval.md`](../../docs/correction_eval.md) line 78, [`ai_error_bench.md`](../../docs/ai_error_bench.md)
line 151), and `ai_error_bench.md` calls them decision rules. The poster now says "hypotheses, metrics, tests and
falsification criteria", and the glossary's definition of pre-registered, which mentions the decision rule, is
unchanged. The plan check of the same day also added glossary tooltips to the results page, which the plan listed
but the first version lacked; a note under the run matrix that no Exp06 exists; and a features-and-technologies
line near the top of the README.

## Not fixed here (outside this change)

- The paper's author line ("Libor Burian — independent researcher", `paper.typ:11`) differs from the poster and X
  image ("Libor "Burny" Burian, Hypercurious Lab").
- `reports/paper/paper.typ:52-53` says a test asserts that the all-on prompt keeps every sentence of the original
  verbatim; `tests/test_prompts.py` checks a curated list of sentences.
- `reports/all_experiments.md` still shows "–" for A′'s AUROC (finding 1 of the author's table).
- The new architecture and evaluation-design diagrams are not yet in the paper (listed in the README to-do).
