# Auto Fact-Checker

A local, configurable **LLM fact-checking tool**. A long expert fact-checking prompt is split into "Lego" blocks.
Each block is a checkbox, slider, dropdown or text box in a Gradio UI. You can run it anywhere from **one
non-agentic API call** up to **Claude Code / Codex agent runs**, or **separate calls per claim and per scientist**.
Claude Code and Codex agents can delegate to one subagent per claim or per scientist. The prompt requests **0–100 % scores and subjective confidence**;
responses may omit fields or contain mistakes. Corrected text can be re-checked **iteratively** until a model-rated
threshold or another stopping condition is reached. Scores and stopping decisions are not independent verification.

**[Interactive results page](https://burnycoder.github.io/auto-but-actually-fact-checker-evaluator/)** ·
[paper (PDF)](reports/paper/paper.pdf) · [poster (PDF)](docs/images/poster.pdf) ·
[all experiments](reports/all_experiments.md) · [glossary](docs/glossary.md) · [reproduce](docs/reproduction.md)

![Animated walkthrough of the Gradio UI with synthetic offline fixture output: pick an example text and a preset, run the fact-check, then browse the Overview, Claims, Corrected text and Report tabs](docs/images/demo.gif)

*The animation and screenshots use the real UI with synthetic offline fixture responses to demonstrate layout and
controls. Their scores, text, sources and costs are test data, not evidence of model performance. The historical paid
run described under [Example](#example-the-ai-research-text) is separate from these screenshots.*

## Highlights

The verdict and correction systems use `gpt-6-luna` unless noted. Brackets are 95% confidence intervals (CI: the
range of effects compatible with the data); "pre-registered" means the test was committed to Git before its data
existed, "post hoc" means it was chosen afterwards and is exploratory. Every number in this README's result blocks is
written by [`build_readme_assets.py`](reports/scripts/build_readme_assets.py) from [`reports/results/`](reports/results);
terms are explained in the [glossary](docs/glossary.md).

<!-- BEGIN generated:highlights -->

**What worked**

- **Web search improved verdicts.** On 200 balanced SciFact claims, adding web search to the minimal prompt (C − A) raised balanced accuracy from 0.755 to 0.890, Δ +0.135 [+0.086, +0.186] (pre-registered secondary). The pre-registered primary comparison, the full prompt with search vs the simple no-search call (B − A, which changes both), gave Δ +0.110 [+0.062, +0.160], exact McNemar p = 2.7 × 10⁻⁵.
- **Correcting with web search fixed many errors.** Exp07: the correction loop raised gold-judged correctness from 49% to 62% (+13 percentage points [+2, +24], p = 0.035, n = 100, pre-registered); its first proposed correction already scored 61%. Exp08: one pass raised reference-judge scores from 38.6 to 90.4 (naive prompt) and from 40.0 to 85.7 (rigorous; Wilcoxon p = 6.8 × 10⁻⁴ and 8.8 × 10⁻⁴, n = 20 passages, pre-registered H3), fully correcting 44/48 and 45/48 annotated edits. Looking up sources was allowed, and the corrector found the original source in 10 of 20 passages in each arm, so some fixes may come from retrieving the reference text.

**What did not work (negative results)**

- **No verdict gain from the long rigorous prompt was detected.** With search, B − C = −0.025 [−0.061, +0.010] (pre-registered secondary); without search, D − A = +0.010 [−0.026, +0.047] (post hoc). The intervals include zero; this is not evidence of equivalence, and the prompt's extra outputs (label and condition scores) were not evaluated.
- **The rigorous prompt corrected no better than the naive one.** Exp08 H2 (pre-registered): at pass 1 the rigorous prompt scored lower than the naive one on 16 of 20 passages and higher on 3 (Wilcoxon p = 0.017); the mean difference, −4.65 [−10.15, +1.80], has an interval that includes zero. At pass 4: −3.20 [−8.40, +1.75], p = 0.29.
- **The loop's "accurate" label is not verification.** Exp07: 100% of final answers were self-rated at least 90% accurate, while the gold-evidence judge rated 62% [52, 71] of them correct (pre-registered H2).
- **Extra passes added no detectable gain.** Exp07, first proposed correction → final output: +1 percentage point [−6, +8] (secondary H3, exploratory). Exp08, pass 4 − pass 1 score: naive −1.00 [−6.75, +5.30], rigorous +0.45 [−4.55, +4.80] (pre-registered H1).
- **Extra passes eroded some fixes, most clearly under the rigorous prompt.** Exp08, primary judge: the rigorous arm's per-passage fix rate fell 0.978 → 0.911 (Δ −0.067 [−0.117, −0.022]; 6 of 16 passages worse, 0 better; Wilcoxon p = 0.015 by normal approximation, exact sign test p = 0.031), while the naive arm went 0.972 → 0.978. The two arms were not compared directly, and this per-passage test is specified in the analysis script committed with the pre-registration rather than in its text. With the secondary judge the weighted edit-fix score fell in both arms (naive 0.958 → 0.927, rigorous 0.948 → 0.906). Post hoc inspection associated the loss with hedged or dropped facts. Clean control passages were rewritten in every case (naive 0/4, rigorous 0/4 unchanged).

<!-- END generated:highlights -->

## In plain words

When people ask an AI to fact-check a text, they often paste a long, demanding prompt: "be rigorous, weigh Bayesian
and frequentist views, think like these famous scientists". This project turns such a prompt into switches, so you can
run anything from one quick question to a team of AI agents that search the web, and measure what each part adds.

- Letting the model **search the web** made its true/false calls clearly better.
- The long rigorous prompt did **not** make the true/false calls detectably better. It made the answers much longer
  and adds detailed scores whose quality has not been checked against human judgments.
- Asking the model to **fix** a text with web search repaired many planted errors. Letting it **keep fixing
  until it said it was sure** brought no detectable further gain: it called every answer accurate, yet many were
  still wrong, and the extra rounds blurred some correct facts into vaguer wording (most clearly with the rigorous
  prompt, by the main judge).
- When correcting texts, the long rigorous prompt did no better than a one-line instruction.

The practical reading for these tested settings: give the model evidence, correct once, and check the result with
something other than the model's own confidence.

## For experts

- **System.** A monolithic expert fact-checking prompt is decomposed into toggleable sections and editable lists, with
  a JSON output contract that requests 0–100 scores and confidences per claim, verdict label and evaluative
  condition. Five pipeline steps (extract, check, perspective, synthesize, repair) each select their own backend:
  OpenAI Responses or Anthropic Messages API with hosted web search, or Codex CLI / Claude Code agents with
  subagents. An iterate-until-accurate loop re-checks corrected text.
- **Evaluation.** (1) SciFact binary verdicts in a 2×2 prompt × search design plus agent variants, scored by balanced
  accuracy with paired bootstrap CIs and exact McNemar tests (pre-registered primary test: B vs A). (2) Exp07: is the
  text the self-stopping loop labels accurate correct against SciFact's gold evidence abstracts (LLM judge)?
  (3) Exp08: a new benchmark of AI-research passages with annotated injected edits; a naive vs the rigorous prompt
  over forced correction passes, scored 0–100 by a reference-based LLM judge.
- **Contributions and novelty** (as stated in the paper's §1; no claim of literature-wide novelty is made):
  1. each component of a long rigorous prompt is independently switchable, with the execution strategy (API call vs
     agent, subagents, per-claim and per-persona calls, iteration) configurable per pipeline step;
  2. a pre-registered paired evaluation that separates the prompt's effect from web search's, with a paired retest;
  3. two pre-registered tests of iterative self-correction, one against gold evidence and one on a new benchmark of
     real AI-research passages with annotated injected edits, scored pass by pass.
- **Features and technologies.** A Gradio UI that generates its widgets from the configuration, JSON presets as
  modes, per-step backends (OpenAI Responses and Anthropic Messages APIs with hosted web search, Codex CLI and Claude
  Code agents), Jinja2 prompt templates, logged model calls with soft budget checks, and a benchmark CLI; built with
  Python 3.13 and uv, analysed with SciPy, statsmodels and scikit-learn. Full lists: [Features](#features),
  [Technologies](#technologies).
- **Type of evidence.** Interventions (prompt, search, passes) compared on the same items with paired tests; causal
  statements hold only for the tested models, settings and data. Several arms are post hoc and labelled so. Scores
  and confidences that the prompt requests were not validated against human judgments.

## Motivation

LLM fact-checking pipelines usually split text into claims, retrieve evidence and verify each claim
([SAFE](https://arxiv.org/abs/2403.18802), [FActScore](https://arxiv.org/abs/2305.14251),
[FacTool](https://arxiv.org/abs/2307.13528), [VeriScore](https://arxiv.org/abs/2406.19276)). Practitioners also write
long "be rigorous" prompts that enumerate failure modes (overgeneralization, cherry-picking, category errors),
epistemic stances (Bayesian, frequentist, empiricist) and exemplary scientists. Such prompts bundle many interventions,
so their effect is hard to evaluate. "Iterate until accurate" loops add another untested assumption: that the model's
own rating is a reliable stopping signal, although intrinsic self-correction without external feedback often fails
([Huang et al. 2024](https://arxiv.org/abs/2310.01798)). This repository makes each part switchable and measures what
search, the prompt and repeated passes each contribute.

## Visual summaries

| The whole project in one image (X/Twitter) | NeurIPS-style poster ([PDF](docs/images/poster.pdf), [PNG](docs/images/poster.png)) |
|---|---|
| <img src="docs/images/x_post.png" alt="One-image summary: the modular prompt and pipeline, the verdict results with their intervals, the correction-loop and extra-pass results, the headline findings and the main limitations" width="100%"> | <a href="docs/images/poster.png"><img src="docs/images/poster.png" alt="Poster: motivation, system architecture, evaluation design, results for SciFact, the correction loop and the error-injection benchmark, limitations and next steps" width="100%"></a> |

![Architecture: input and configuration feed the extract, check, perspective and synthesize steps, with repair and the iterate loop; a prompt builder supplies the sections; every call goes through RunContext.call to one of four backends](docs/images/architecture.png)

![Evaluation design: for Exp01–05, Exp07 and Exp08, the input data, the systems compared, the output and the ground truth with its metric](docs/images/evaluation_design.png)

The two diagrams and both summary images are drawn by
[`build_readme_assets.py`](reports/scripts/build_readme_assets.py) (Typst sources in [`docs/visuals/`](docs/visuals));
the module-level graph is under [Architecture](#architecture).

## Results so far

Systems A–D and the controls use the same 200 balanced SciFact claims and one `gpt-6-luna` call per claim; E and F
are agent runs on the first 40 of those claims (F with `claude-haiku-5-5`). A–C were pre-specified; D, E and F are
post hoc. Full details
are in [`reports/all_experiments.md`](reports/all_experiments.md) and the paper is
[`reports/paper/paper.pdf`](reports/paper/paper.pdf).
To rebuild the saved statistics, figures, PDF and offline screenshots, follow
[`docs/reproduction.md`](docs/reproduction.md); it identifies which historical checks require private local artifacts.

### Verdicts (Exp01–05): main method, baseline, ablations and controls

<!-- BEGIN generated:scifact-table -->

| id | role | setup | design | n | balanced accuracy [95% Wilson CI] | AUROC | recall SUPPORT / CONTRADICT | cost |
|---|---|---|---|---|---|---|---|---|
| A | baseline | minimal prompt, no search, 1 API call | pre-registered (Exp01) | 200 | 0.755 [0.691, 0.809] | 0.844 | 0.79 / 0.72 | $0.06 |
| B | **main method** | full rigorous prompt + web search, 1 API call | pre-registered (Exp01) | 200 | 0.865 [0.811, 0.906] | 0.944 | 0.85 / 0.88 | $2.97 |
| C | ablation: B without the rigorous prompt | minimal prompt + web search, 1 API call | pre-registered (Exp02) | 200 | 0.890 [0.839, 0.926] | 0.956 | 0.85 / 0.93 | $2.30 |
| D | ablation: B without search | full rigorous prompt, no search, 1 API call | post hoc (Exp03) | 200 | 0.765 [0.702, 0.818] | 0.891 | 0.75 / 0.78 | $0.44 |
| E | variant: agent backend | Codex CLI agent, full prompt + search | post hoc (Exp04) | 40 | 0.876 (n = 40, unbalanced: see Fig. 1) | 0.917 | 0.87 / 0.88 | $0 billed ($0.91 notional) |
| F | variant: agent backend and model | Claude Code agent (claude-haiku-5-5), full prompt + search | post hoc (Exp05) | 40 | 0.797 (n = 40, unbalanced: see Fig. 1) | 0.962 | 0.65 / 0.94 | $0 billed ($1.27 notional) |
| A′ | noise control: A run again | same as A, second run | pre-registered (Exp01) | 200 | 0.760 [0.696, 0.814] | 0.859 | 0.79 / 0.73 | $0.06 |
| R | random control | uniform random score per claim (seed 0), no model | reference, computed here | 200 | 0.515 [0.446, 0.583] | 0.497 | 0.55 / 0.48 | $0 (no model call) |
| S | constant control | always SUPPORT (score 100), no model | reference, computed here | 200 | 0.500 (exact by design) | 0.500 | 1.00 / 0.00 | $0 (no model call) |

On the 40 claims that E and F share (post hoc), E reached balanced accuracy 0.876 and F 0.797. F's AUROC of 0.962 is above A (0.889), D (0.934), E (0.917) and below B (0.978), C (0.992) on the same claims. F had 1 unparsed answer(s), scored wrong, and 1 leak-flagged item(s).

<!-- END generated:scifact-table -->

The Wilson interval is the interval of accuracy, which equals balanced accuracy here because the sample is exactly
100 / 100; E and F use a 40-claim subset that is not balanced. R and S are reference controls computed on the same
claims without a model; A′ re-runs A to show run-to-run noise. Costs are recorded estimates, not invoices.

![Figure 1: balanced accuracy with 95% bootstrap intervals for systems A–F, with a dotted line at chance (0.5)](reports/figures/fig1_balanced_accuracy.png)

*Figure 1 uses unpaired percentile bootstrap intervals, so its intervals differ slightly from the Wilson intervals in
the table.*

**Side by side** (each row changes one thing; ▲/▼ only when the 95% interval excludes zero):

<!-- BEGIN generated:comparisons -->

| comparison | what changes | n | Δ balanced accuracy [95% paired bootstrap CI] | McNemar b / c, exact p | Δ AUROC [95% CI]¹ | design | reading |
|---|---|---|---|---|---|---|---|
| B − A | main method vs baseline (prompt and search added) | 200 | +0.110 [+0.062, +0.160] | 3 / 25, p = 2.7 × 10⁻⁵ | +0.099 [+0.052, +0.150] | pre-registered primary | ▲ better |
| C − A | search added, minimal prompt | 200 | +0.135 [+0.086, +0.186] | 2 / 29, p = 4.6 × 10⁻⁷ | +0.112 [+0.065, +0.163] | pre-registered secondary | ▲ better |
| B − C | rigorous prompt added, with search | 200 | −0.025 [−0.061, +0.010] | 9 / 4, p = 0.27 | −0.012 [−0.032, +0.004] | pre-registered secondary | ≈ no detected difference |
| D − A | rigorous prompt added, no search | 200 | +0.010 [−0.026, +0.047] | 6 / 8, p = 0.79 | +0.047 [+0.013, +0.082] | post hoc | ≈ no detected difference |
| B − D | search added, rigorous prompt | 200 | +0.100 [+0.055, +0.148] | 2 / 22, p = 3.6 × 10⁻⁵ | +0.053 [+0.021, +0.089] | post hoc | ▲ better |
| A′ − A | same system run twice (noise control) | 200 | +0.005 [−0.020, +0.031] | 3 / 4, p = 1.0 | +0.015 [−0.007, +0.038] | pre-registered noise control | ≈ no detected difference |

<!-- END generated:comparisons -->

¹ The pre-registration lists AUROC only as a per-system secondary metric; every paired Δ AUROC interval is post hoc.

In plain language:
- **Better than the baseline:** both search-enabled single calls (B, C); search also helped when the rigorous prompt
  was already present (B − D).
- **No detectable change:** adding the rigorous prompt, with or without search. Without search it ranked claims
  somewhat better (Δ AUROC, post hoc) with no detected change in the true/false calls.
- **Controls:** the re-run of A moved by much less than the search effects, and the random and constant controls
  confirm that chance level on this balanced set is 0.5 balanced accuracy and 0.5 AUROC.
- The full prompt requests more qualitative output: label and condition scores with confidences, corrections and
  issue lists. This SciFact evaluation does not establish the usefulness or correctness of those additions.

<details><summary>Figure 2: score distributions by gold label</summary>

![Figure 2: distributions of the 0–100 accuracy scores of each system, split by gold label SUPPORT and CONTRADICT, with corrected medians](reports/figures/fig2_scores_by_gold_label.png)

</details>

### Does "iterate until accurate" produce correct text? (Exp07)

Only partly (Exp07, pre-registered). A Codex agent with web search looped on SciFact claims until it rated every claim
accurate, and a Claude Haiku judge compared each text with the gold evidence:

<!-- BEGIN generated:exp07-table -->

| Exp07, n = 100 SciFact claims | judged correct against gold evidence (Haiku judge) [95% Wilson CI] | loop's own label |
|---|---|---|
| original claims (control: no correction) | 49% | – |
| first proposed correction (comparison point of the secondary H3) | 61% | – |
| final loop output (method) | **62%** [52, 71] | **100%** rated ≥ 90% accurate (9 of 100 exactly 90%) |

| comparison | Δ judged correct, percentage points [95% CI] | McNemar b / c, exact p |
|---|---|---|
| original → final output (pre-registered H1) | +13 [+2, +24] | 10 / 23, p = 0.035 |
| first proposed correction → final output (later passes; secondary H3, exploratory) | +1 [−6, +8] | 5 / 6, p = 1.0 |

Repair rate (final output judged correct) among claims whose gold label is CONTRADICT: 52% (n = 46); harm rate (final output judged wrong) among originals the judge rated correct: 20% (n = 49). The Haiku judge rated 93% of the unedited originals consistently with their gold labels (n = 100); Haiku–Luna judge agreement 73%, Cohen's κ = 0.47 over 331 texts.

<!-- END generated:exp07-table -->

Treat the loop's "accurate" label as a claim to verify, not a verification.

![Figure 3: share of loop proposals judged correct and the loop's own accuracy rating, by pass](reports/figures/fig3_correction_loop.png)

### Does correcting several times beat correcting once? (Exp08)

No additional holistic-score gain was detected in Exp08. The benchmark has Wikipedia/arXiv AI-research passages with
annotated edits. A Codex agent with web search was forced through every pass and scored 0–100 against the original
passage:

<!-- BEGIN generated:exp08-table -->

| Exp08, 20 passages, 48 annotated edits | reference-judge score 0–100: corrupted → pass 1 → pass 4 | pass 4 − pass 1 [95% bootstrap CI] | weighted edit-fix score, pass 1 → 4¹ | edits fully corrected, pass 1 → 4 | per-passage fix rate, pass 1 → 4² | words at pass 4 (original 157) |
|---|---|---|---|---|---|---|
| naive prompt (baseline: "Fact-check the following text.") | 38.6 → **90.4** → 89.4 | −1.00 [−6.75, +5.30] | 0.958 → 0.969 | 44/48 → 45/48 | 0.972 → 0.978 (Δ +0.006 [0.000, +0.019]; 0 of 16 passages worse, 1 better; Wilcoxon p = 0.32, exact sign test p = 1.0) | 191 (+21%) |
| full rigorous prompt (method) | 40.0 → **85.7** → 86.2 | +0.45 [−4.55, +4.80] | 0.969 → 0.896 | 45/48 → 38/48 | 0.978 → 0.911 (Δ −0.067 [−0.117, −0.022]; 6 of 16 passages worse, 0 better; Wilcoxon p = 0.015, exact sign test p = 0.031) | 254 (+61%) |

| reference / control | naive prompt | full rigorous prompt |
|---|---|---|
| original passage (ground truth; judge sanity check, n = 20) | judge score 99.1 (same reference for both arms) | same |
| clean controls (no injected edit, n = 4): score before → pass 1 → pass 4 | 100.00 → 92.50 → 91.25; unchanged after pass 4: 0/4 | 100.00 → 85.25 → 83.00; unchanged after pass 4: 0/4 |
| rigorous − naive score at pass 1 (pre-registered H2 at pass 1) | −4.65 [−10.15, +1.80]; rigorous lower on 16 of 20 passages, higher on 3; Wilcoxon p = 0.017 | (same comparison) |
| rigorous − naive score at pass 4 (pre-registered H2, also reported) | −3.20 [−8.40, +1.75]; rigorous lower on 9 of 20 passages, higher on 6; Wilcoxon p = 0.29 | (same comparison) |
| weighted edit-fix score with the secondary judge (Luna), pass 1 → 4 | 0.958 → 0.927 | 0.948 → 0.906 |
| passages where the corrector found the original source (lookups were allowed) | 10/20 | 10/20 |

<!-- END generated:exp08-table -->

¹ Each annotated edit scores 1 when the original fact is restored and 0.5 for a partial fix, averaged over all
annotated edits; this error-level score is the secondary metric named in the
[pre-registration](docs/ai_error_bench.md).
² The mean over the passages that have edits of each passage's mean fix score. This test is specified in the analysis
script committed with the pre-registration (`a2b7759`), not in the pre-registration text. Its Wilcoxon p-value uses
the normal approximation (Pratt zero handling); the exact sign test on the same passages is a post hoc check.

- One pass increased reference-judge scores; passes 2–4 had no detectable additional holistic-score benefit.
- With the primary judge, the rigorous arm's fix scores decreased while the naive arm's did not; the two arms were
  not compared directly, and with the secondary judge both decreased (table). Post hoc inspection associated lost
  credit with hedged or dropped facts, and the rigorous pass-4 texts were much longer than the original references
  (last column).
- Looking up sources was allowed by design, and the corrector found the original source in about half of the
  passages (table), so the pass-1 fixes partly measure retrieval.
- These comparisons do not establish equivalence or general superiority of either prompt. Reference errors and an
  ambiguous injected label limit interpretation; see the [frozen dataset errata](benchmarks/ai_errors_v1/README.md#errata-2026-10-22).

![Figure 4: reference-judge score and weighted edit-fix score after each forced pass for both prompts, with 95% bootstrap bands and the original passage's score as a reference line](reports/figures/fig4_ai_errors_passes.png)

### Spend

As of 2026-10-22, the local ledger contained **$7.35 in known API cost estimates** (2,953 entries); by 2026-10-28
it held $7.55 (3,004 entries). One billed entry has unknown cost, and subscription fees are excluded. It is not a
reconciled provider invoice; OpenAI cache-write charges were not priced before 2026-10-28, which understates the
historical OpenAI API estimates by at most $0.17. Sources and independent checks are in
[`reports/verification_2026-10-28.md`](reports/verification_2026-10-28.md). (These figures come from the private
`logs/spend.jsonl` and are quoted from that dated record, not regenerated.)

## Concrete examples: inputs, outputs and ground truth

<!-- BEGIN generated:examples -->

#### SciFact verdicts (Exp01–03): one claim in, one 0–100 accuracy score out

Rule: the first claim in [`exp01/items.json`](reports/results/exp01/items.json) order for each outcome. A score ≥ 50 counts as SUPPORT; ✓/✗ compares that verdict with the gold label.

| outcome (selection rule) | input claim | gold label (ground truth) | A baseline | B main method | C −prompt | D −search |
|---|---|---|---|---|---|---|
| all four correct | "Commelina yellow mottle virus' (ComYMV) genome consists of 2140 baise pairs." (`train-278`) | CONTRADICT | 10 ✓ | 0 ✓ | 10 ✓ | 0 ✓ |
| only the search systems B and C correct | "In mouse models, the loss of CSF1R facilitates MOZ-TIF2-induced leuekmogenesis." (`validation-578`) | CONTRADICT | 95 ✗ | 5 ✓ | 20 ✓ | 65 ✗ |
| all four wrong | "Headaches are not correlated with cognitive impairment." (`validation-501`) | SUPPORT | 20 ✗ | 15 ✗ | 25 ✗ | 25 ✗ |

#### Correction loop (Exp07): claim in, text the loop calls accurate out

Rule: the first record in [`loop_codex_search.jsonl`](reports/results/exp07_correction_codex/loop_codex_search.jsonl) for each outcome. The judge sees the gold evidence abstract; the loop does not.

| repaired: original judged wrong, final output judged correct (`train-278`, gold: CONTRADICT) | text |
|---|---|
| input claim | Commelina yellow mottle virus' (ComYMV) genome consists of 2140 baise pairs. |
| loop output after 2 passes (self-rated 99% accurate) | The complete circular double-stranded DNA genome of Commelina yellow mottle virus (ComYMV) is 7,489 base pairs long. |
| judge (Haiku, gold evidence) | correct: The gold evidence states the CoYMV genome is 7489 bp in size, so the TEXT's genome length of 7,489 bp matches it, while the original claim's 2140 bp figure is contradicted by that same value. |

| harmed: original judged correct, final output judged wrong (`validation-148`, gold: SUPPORT) | text |
|---|---|
| input claim | Autophagy declines in aged organisms. |
| loop output after 2 passes (self-rated 95% accurate) | In several studied model organisms and tissues, aging is associated with reduced autophagic flux or impaired steps in autophagic degradation. The pattern varies by tissue, pathway, condition, and measurement, and current evidence does not establish a universal whole-organism decline, particularly in humans. |
| judge (Haiku, gold evidence) | wrong: The gold evidence shows that chaperone-mediated autophagy declines in aged rodents, which is consistent with the text's model-organism statement, but it says nothing about whether decline is universal or absent in humans, so the text's central hedged claim is not established by the evidence. |

#### Error injection (Exp08): corrupted passage in, corrected passage out

Rule: the first annotated edit in [`dataset.jsonl`](benchmarks/ai_errors_v1/dataset.jsonl) order that the rigorous arm fully fixed at pass 1 but not at pass 4 (it illustrates the negative result), and the first clean control passage.

|  | [Transformer (deep learning)](https://en.wikipedia.org/wiki/Transformer_(deep_learning)) (wikipedia, CC BY-SA 4.0), edit 1: swapped entity (wrong model, dataset or method) |
|---|---|
| ground truth (original sentence) | In deep learning, the transformer is a family of artificial neural network architectures based on the multi-head attention mechanism, in which input data such as text, images, or audio is converted to a sequence of numerical representations called tokens, and each token is converted into a vector through an embedding layer. |
| input (corrupted sentence) | In deep learning, the transformer is a family of artificial neural network architectures based on the k-means clustering mechanism, in which input data such as text, images, or audio is converted to a sequence of numerical representations called tokens, and each token is converted into a vector through an embedding layer. |
| injected false fact → true fact | Transformers are based on the k-means clustering mechanism. → Transformers are based on the multi-head attention mechanism. |
| judge fix score, naive prompt, pass 1 → 2 → 3 → 4 | 1.0 → 1.0 → 1.0 → 1.0 |
| judge fix score, rigorous prompt, pass 1 → 2 → 3 → 4 | 1.0 → 0.5 → 1.0 → 0.5 |

<details><summary>Pass-4 passages compared with the original passage (word diff: <del>removed</del>, <ins>added</ins>)</summary>

<p><b>Naive prompt, pass 4</b> (judge score 85/100):</p>
<blockquote>In deep learning, <del>the transformer is</del><ins>Transformers are</ins> a family of <del>artificial</del>neural network architectures <del>based on the multi-head attention mechanism, in which input data such as text, images, or audio is converted to a sequence of numerical representations called tokens, and each token is converted into a vector through an embedding layer. At each layer, each token is then contextualized within the scope of the context window with other (unmasked) tokens via a parallel multi-head attention mechanism, allowing the signal for key tokens to be amplified and less important tokens to be diminished. Because self-attention alone is permutation-invariant, transformers inject positional information, typically through positional encodings or learned positional embeddings, so token order can affect the output. Because transformers do not process tokens one at a time, their</del><ins>centered on attention, commonly combined with feed-forward layers; they are distinct from k-means clustering. For sequence inputs such as text, preprocessing typically converts the input into tokens or other units that are represented as vectors; details vary by modality and model. In standard attention, each query position computes a weighted combination of value vectors associated with the positions it is allowed to attend to. Multi-head attention computes several attention heads in parallel conceptually, often using batched matrix operations in implementations; masks can restrict which positions each head can attend to. Standard self-attention without positional information is permutation-equivariant with respect to input positions; Transformers processing ordered sequences therefore generally incorporate positional information, such as positional encodings, learned position embeddings, or other mechanisms. Transformer</ins> computations can <ins>generally</ins> be parallelized across sequence positions during training more readily than <del>those of recurrent neural networks like long short-term memory (LSTM). Later variations have been widely adopted for training large language models (LLMs) on large (language) datasets.</del><ins>recurrent neural network computations, which are sequential across positions; autoregressive generation with a causal Transformer is still sequential across generated tokens. Support vector machines (SVMs) are a separate class of machine-learning model from recurrent neural networks. Many Transformer variants are used for large language models, and decoder-only causal Transformers are widely used among recent LLMs.</ins></blockquote>

<p><b>Rigorous prompt, pass 4</b> (judge score 92/100):</p>
<blockquote><del>In deep learning, the transformer is a family of artificial neural network architectures based on the multi-head attention mechanism, in which input data such as text, images, or audio is converted to a sequence of numerical representations called tokens, and each token is converted into a vector through an embedding layer. At each layer, each token is then contextualized within the scope of the context window with other (unmasked) tokens via a parallel multi-head attention mechanism, allowing the signal for key tokens to be amplified and less important tokens to be diminished. Because self-attention alone is permutation-invariant, transformers inject positional information, typically through positional encodings or learned positional embeddings, so token order can affect the output. Because transformers do not process tokens one at a time, their computations can be parallelized across sequence positions during training more readily than those of recurrent neural networks like long short-term memory (LSTM). Later variations have been widely adopted for training large language models (LLMs) on large (language) datasets.</del><ins>Transformers are a family of neural-network architectures that commonly use attention to exchange information across sequence positions, often alongside feed-forward layers. Some variants reduce attention computation or memory through sparsity, clustering, routing, or other approximations, with method-specific trade-offs. Transformer layers commonly operate on sequences of vectors. Text systems often embed token IDs; vision and audio systems may form vector sequences from patches, continuous features, or discrete codes. Positional information may be added to those vectors or incorporated through position-sensitive operations. In standard multi-head self-attention, each head computes, at each query position, a weighted combination of value vectors from positions allowed by the attention mask. These weights are part of the computation but alone do not establish causal influence or general feature importance; explanatory claims require model- and task-specific tests. Self-attention with shared position-independent operations is permutation-equivariant if the mask and all other constraints are permuted consistently and no positional signals distinguish positions. Transformers commonly encode position explicitly or use position-sensitive operations so that the model can represent sequence order. For a complete input sequence, Transformer layers can typically compute many position representations in parallel, while conventional recurrent networks have sequential hidden-state dependencies across time steps. This architectural difference does not guarantee lower latency or cost in every implementation or hardware setting. Support vector machines are a distinct family of supervised learning methods, separate from Transformer neural-network architectures, although both may be components of a larger system. In ordinary autoregressive generation, each next-token distribution is conditioned on the preceding prefix, so generated tokens have a sequential dependency. Some decoding methods, including suitable speculative-decoding algorithms, can reduce latency; their distributional or quality guarantees are method-specific. Transformers are widely used in large language models. Published work reports Mamba-family and Transformer–Mamba hybrid language models at billion-parameter scales and above, but this fact alone does not establish their prevalence relative to Transformers or comparable performance under matched training and evaluation conditions.</ins></blockquote>

</details>

Clean control [Generative adversarial network](https://en.wikipedia.org/wiki/Generative_adversarial_network) (no injected edit): judge score naive prompt 100 → 95 → 95 → 95 → 95, words 165 → 159 → 178 → 205 → 196; rigorous prompt 100 → 88 → 92 → 96 → 85, words 165 → 204 → 237 → 246 → 254 (before → pass 1 … pass 4).

<details><summary>Clean control, pass 1 of the rigorous prompt compared with the original (word diff)</summary>

<blockquote>A generative adversarial network (GAN) is a <del>class of machine learning frameworks and a prominent framework for approaching generative AI. The concept was initially developed by</del><ins>family of generative modeling methods in which a generator is trained adversarially against a discriminator.</ins> Ian Goodfellow and <del>his colleagues</del><ins>coauthors</ins> at Université de Montréal <del>in June 2014. In a GAN, two neural networks compete with each other in the form of a zero-sum game, where one agent&#x27;s gain is another agent&#x27;s loss. Given a training set, this technique learns to generate new data with the same statistics as the training set. For example, a GAN trained on photographs can generate new photographs that look at least superficially authentic to human observers, having many realistic characteristics. Though originally proposed as a form of generative model for unsupervised learning, GANs have also proved useful for semi-supervised learning, fully supervised learning, and reinforcement learning. The core idea of a GAN is based on the &quot;indirect&quot; training through the discriminator, another neural network that can tell how &quot;realistic&quot; the input seems, which itself is also being updated dynamically.</del><ins>presented the framework in a paper submitted to arXiv on June 10, 2014. In the original formulation, the generator and discriminator play a minimax game, though practical implementations and later variants may use objectives that are not strictly zero-sum in their update rules. In theory, an ideal GAN with sufficient capacity and successful optimization can match the data distribution; in practice, trained GANs approximate that distribution and may omit modes or reproduce some properties inaccurately. Depending on the data and training quality, GANs can generate images that look photographically plausible to people, but plausibility alone does not show that the samples are novel or that the full training distribution has been captured. GANs were introduced as generative models commonly trained without labels; later methods have used GAN components in semi-supervised and supervised tasks, and in some reinforcement-learning or imitation-learning systems, with effectiveness depending on the task. The discriminator learns to distinguish training examples from generated samples, and its gradients provide a training signal to the generator; both networks are updated, usually in alternating steps.</ins></blockquote>

</details>

<!-- END generated:examples -->

The [interactive results page](https://burnycoder.github.io/auto-but-actually-fact-checker-evaluator/) lets you browse
every SciFact claim, every Exp07 loop output and every Exp08 passage and pass, not only these rows.

### Example: the AI research text

This historical paid run used the then-default preset `L1_single_call_search` on
[`examples/ai_research.md`](examples/ai_research.md):
- one `gpt-6-luna` call with web search, over the whole text, with the full prompt
- 3 searches, $0.039
- run `20261017_210452_941192_the-transformer-architec`

The screenshots are synthetic UI fixtures, not this run's outputs. Against the answer key in
[`docs/examples.md`](docs/examples.md):
- The two fully accurate claims (Transformer 2017, GPT-3 175B) got 99% and 95%.
- Two of the planted errors scored low. "RLHF invented by OpenAI in 2022" got 15%, with the correction citing
  Christiano et al. 2017. "Emergent abilities proven to be phase transitions" got 5%.
- The third planted error, "loss decreases exponentially", was corrected to Kaplan et al.'s power laws. It still
  scored 68%, while the key calls it inaccurate.
- The Chinchilla rule of thumb got 91%. The correction calls the ratio an approximate heuristic, not a universal
  constant, as the key does.

This is one historical example, not an estimate of general performance. Its numbers come from that run's record in
the ignored local `runs/` folder, which is not published; [Exp00](reports/experiments/exp00_ai_texts.md) reports the
other example runs, and [Results so far](#results-so-far) the benchmarks.

The **Overview** tab shows score tiles and one colour-banded card per claim:

![Auto Fact-Checker UI populated with synthetic offline fixture output; input and Overview tab (score tiles and colour-banded claim cards) on the left, settings on the right](docs/images/app.png)

The **Corrected text** tab shows a word diff of what changed and holds the rewritten text, which
**One more iteration** checks again:

![Corrected text tab populated with a synthetic offline fixture response](docs/images/example_corrected.png)

<details>
<summary>The <b>Report</b> tab: synthetic fixture output (top part)</summary>

![Report tab populated with a synthetic offline fixture report; its JSON summary is collapsed](docs/images/example_report.png)

</details>

[`docs/scripts/take_screenshots.py`](docs/scripts/take_screenshots.py) makes these screenshots and the animation. It
starts the UI, operates it with headless Playwright like a user would, and uses synthetic responses with `--offline`
(no paid call).
Without `--channel` it uses
Playwright's Chromium, which needs `uv run --group docs playwright install chromium` once.

```bash
uv run --group docs python docs/scripts/take_screenshots.py --offline --channel msedge
```

## Methodology

**1. The prompt as building blocks.** [`prompts/original_prompt.md`](prompts/original_prompt.md) is split into 20
toggleable sections (01–20 in [`prompts/sections/`](prompts/sections)). They are verbatim except for light rewording
where a sentence had to be cut into separate blocks, and the "search the web" wording drops out when web search is
off. Four added sections (00, 21–23) make 24 in total. The added options are:
- the NeurIPS-reviewer role
- claim classification
- 0–100 % scoring
- confidence %

The list-valued parts are editable checkbox groups ([`prompts/options.json`](prompts/options.json)):
- 45 verdict labels
- the degrees fully/partially/slightly
- the style adjectives
- 63 scientists
- claim types

A regression test checks selected verbatim sentences and the original list items, allowing two corrected name
spellings ([test](tests/test_prompts.py)).

**2. Requested scores and confidence.** The prompt asks the model to end with a JSON summary
([`prompts/json_summary.md`](prompts/json_summary.md)). For each claim it requests:
- `accuracy_pct` and `confidence_pct`
- claim types, each with a confidence
- every selected verdict label, with a degree, `score_pct` and `confidence_pct`
- every evaluative condition of the original prompt, with a finding, a `score_pct` whose meaning is defined, and a
  `confidence_pct`. The conditions are: omitted nuance, the five strengths/weaknesses pairs, the empiricist,
  rationalist, Bayesian and frequentist perspectives, predictive power, and explanatory power.
- a corrected claim

The summary also requests a corrected whole text and a one-sentence-per-issue list. Claim types, confidences,
labels and conditions are requested only while their sections are switched on; the accuracy, corrected claim,
corrected text and issue list are always requested. Parsing tolerates missing fields. These scores are model
assessments; their calibration and the quality of the qualitative evaluations have not been established.

**3. Granular execution: modes are only presets.** A run has five configurable steps: **extract**, **check**,
**perspective**, **synthesize** and **repair** (repair runs only when an answer has no usable JSON summary). Each
step has its own settings:
- API call or agent
- OpenAI or Anthropic
- model (any listed model, with its price)
- reasoning effort ("depth")
- web search on or off, search context size and maximum number of searches
- blocked domains
- whether the agent may spawn subagents
- prompt template (any `.md` in `prompts/<step>/`) or a full prompt override

Two global strategies decide how the text is split into calls:
- **claims:** check the whole text at once, one subagent per claim, or one separate call per claim after
  a single-call extraction prompt inspired by Claimify
- **scientists:** named in the prompt only, one subagent per scientist, or one separate call per scientist

**4. Iteration.** *Iterate until accurate* re-checks corrected text until every parsed claim's self-rated accuracy
reaches the threshold. It also stops at the iteration limit, a fixed point, missing usable output, budget checks,
or cancellation. The **One more iteration** button requests one further check of the latest corrected text,
subject to the same budget and cancellation controls.

**5. Evaluation.** A pre-registered benchmark harness compares configurations on the same items. The data is
SciFact claims, labelled SUPPORT vs CONTRADICT. The statistics are balanced accuracy, Wilson CIs, an exact
McNemar test and paired-bootstrap CIs. Configured dataset hosts are passed to API search filters or stated in agent
prompts. Returned source URLs are checked for possible leakage; this cannot detect every consulted page, mirror,
or pretraining exposure. Design: [`docs/benchmark.md`](docs/benchmark.md). Results:
[`reports/`](reports). Two further benchmarks score *corrections* rather than verdicts:
- Exp07 judges the correction loop's output against SciFact's gold abstracts ([`docs/correction_eval.md`](docs/correction_eval.md)).
- Exp08 uses Wikipedia and arXiv AI-research passages with 0–5 annotated edits per passage.
  Every correction pass is scored 0–100 against the original passage, comparing a naive and the rigorous prompt
  over 4 forced passes ([`docs/ai_error_bench.md`](docs/ai_error_bench.md)).

**Models, data, training and evaluation at a glance**

| component | what this repository uses |
|---|---|
| models | `gpt-6-luna` (OpenAI) for every verdict and corrector arm except F and the exploratory Claude loop, which use `claude-haiku-5-5` (Anthropic); judges: `claude-haiku-5-5` primary, `gpt-6-luna` secondary; reasoning effort low ([configs](configs/bench)) |
| data | SciFact binary subset downloaded at run time; the frozen Exp08 benchmark [`benchmarks/ai_errors_v1/`](benchmarks/ai_errors_v1); example texts with an answer key ([`examples/`](examples), [`docs/examples.md`](docs/examples.md)) |
| training | none: no weights are trained or fine-tuned; models are used through their APIs and agent CLIs, so there is no checkpoint to publish |
| evaluation | balanced accuracy, AUROC, Wilson and paired bootstrap CIs, exact McNemar (SciFact); LLM judges against gold evidence (Exp07) or the original passage (Exp08) with Wilcoxon tests; pre-registrations in [`docs/`](docs) |

## Run matrix

Completed runs (planned work is in the [to-do list](#to-do)):

<!-- BEGIN generated:run-matrix -->

| experiment | question | systems / arms | models | data | n | primary metric | design |
|---|---|---|---|---|---|---|---|
| [Exp00](reports/experiments/exp00_ai_texts.md) | Do the presets run end to end and agree with an answer key? | presets L0–L5, iteration, agents, subagents | gpt-6-luna, claude-haiku-5-5 | AI-themed texts with planted errors ([answer key](docs/examples.md)) | 3 keyed texts | agreement with key (qualitative) | functional check |
| [Exp01](reports/experiments/exp01_scifact_baseline_vs_full.md) | Does the full prompt + search beat a simple call? | A vs B; A′ retest | gpt-6-luna | SciFact SUPPORT/CONTRADICT | 200 | balanced accuracy | pre-registered |
| [Exp02](reports/experiments/exp02_search_ablation.md) | Is the gain from search or from the prompt? | C (minimal + search) | gpt-6-luna | same items | 200 | balanced accuracy | pre-registered |
| [Exp03](reports/experiments/exp03_full_no_search.md) | Does the prompt help without search? | D (full, no search) | gpt-6-luna | same items | 200 | balanced accuracy | post hoc |
| [Exp04](reports/experiments/exp04_codex_agent.md) | Does an agent backend change verdicts? | E (Codex agent) | gpt-6-luna | first items of the same set | 40 | balanced accuracy | post hoc |
| [Exp05](reports/experiments/exp05_claude_agent.md) | Same with Claude Code? | F (Claude Code agent) | claude-haiku-5-5 | same subset | 40 | balanced accuracy, AUROC | post hoc |
| [Exp07](reports/experiments/exp07_correction_loop.md) | Is text the loop calls accurate actually correct? | Codex loop, ≤ 20 passes, stop at ≥ 90%; Claude subagent loop (exploratory, n = 3) | gpt-6-luna; judges Haiku, Luna | SciFact claims + gold evidence abstracts | 100 | judge-correct share; self-label precision | pre-registered |
| [Exp08](reports/experiments/exp08_ai_error_bench.md) | Do more correction passes help, and does the rigorous prompt help? | naive vs rigorous prompt, 4 forced passes | gpt-6-luna; judges Haiku, Luna | Wikipedia/arXiv AI passages, 48 injected edits, 4 clean controls | 20 | reference-judge score 0–100; edit-fix score | pre-registered |

There is no Exp06: the number was never assigned to an experiment.

<!-- END generated:run-matrix -->

## Builds on

| component here | source it builds on or reuses |
|---|---|
| verdict benchmark | SciFact: [Wadden et al. 2020](https://arxiv.org/abs/2004.14974) ([dataset](https://huggingface.co/datasets/allenai/scifact)) |
| claim extraction (single-call adaptation) | Claimify: [Metropolitansky & Larson 2025](https://arxiv.org/abs/2502.10855) |
| decompose–retrieve–verify design | [SAFE](https://arxiv.org/abs/2403.18802), [FActScore](https://arxiv.org/abs/2305.14251), [FacTool](https://arxiv.org/abs/2307.13528), [VeriScore](https://arxiv.org/abs/2406.19276), [FIRE](https://arxiv.org/abs/2411.00784) |
| fact-checker benchmarks (related work) | [Factcheck-Bench](https://arxiv.org/abs/2311.09000), [OpenFactCheck](https://arxiv.org/abs/2405.05583) |
| iterative correction (related work) | [Self-Refine](https://arxiv.org/abs/2303.17651); intrinsic self-correction limits: [Huang et al. 2024](https://arxiv.org/abs/2310.01798) |
| injected-error benchmark design | synthetic perturbations as in [FactCC](https://arxiv.org/abs/1910.12840) |
| paired tests and intervals | exact McNemar: [McNemar 1947](https://doi.org/10.1007/BF02295996), [Dietterich 1998](https://pubmed.ncbi.nlm.nih.gov/9744903/); paired bootstrap: [Berg-Kirkpatrick et al. 2012](https://aclanthology.org/D12-1091/), [Efron & Tibshirani](https://doi.org/10.1201/9780429246593); [Wilson 1927](https://doi.org/10.1080/01621459.1927.10502953); [Wilcoxon 1945](https://doi.org/10.2307/3001968); sample size: [Connor 1987](https://pubmed.ncbi.nlm.nih.gov/3567305/) |
| interpreting p-values | [ASA statement (Wasserstein & Lazar 2016)](https://doi.org/10.1080/00031305.2016.1154108) |
| implementations | [scikit-learn metrics](https://scikit-learn.org/stable/api/sklearn.metrics.html), [statsmodels](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html), [Gradio](https://www.gradio.app/), provider SDKs and agent CLIs (see [Technologies](#technologies)) |

## Features

**Every block of the original prompt is a toggle**:
- the sentence sections
- the verdict labels, degrees, style words, scientists and claim types, each list extendable with your own items
- a custom-instructions box

**Requested scores and subjective confidence per claim, label and condition**:
- Labels can be scored for every label, or only for the labels that apply.
- An optional per-scientist "standards" condition can be added.
- The UI's **Overview** tab shows score tiles and one card per claim. Each card has a colour band with an icon
  (✓ at or above the accuracy threshold, ! from 50 % up to the threshold, ✕ below 50 %) and the suggested correction
  as a word diff. The bands restate model-reported scores; they are not verification.
- Claims, Labels and Conditions tables (searchable) hold the full matrices; the Corrected text tab shows a word diff
  against the checked text.

**Per-step backends**:

| step kind | OpenAI | Anthropic |
|---|---|---|
| API call | Responses API + hosted `web_search` | Messages API + `web_search_20260318` |
| agent | Codex CLI `codex exec` (live search, subagents via `agents.<name>` roles) | Claude Code `claude -p` (WebSearch/WebFetch, subagents via `--agents`) |

**Strategies**:
- whole text, one subagent per claim, or one separate call per claim
- one subagent per scientist, or one separate call per scientist
- one independent call per **scientist button** in the UI, plus "Synthesize perspectives"

**Presets L0–L5** (in [`configs/presets/`](configs/presets)) go from a single call without search up to separate
claim × scientist calls. You can save your own.

**Iteration**: stop on a self-rated threshold or other stopping condition, plus **One more iteration**.

**Prompt preview**: configured extract, check and perspective prompts (for the first perspective scientist), and
the subagent definitions (Claude Code `--agents` JSON; Codex gets one role per definition). Extracted-claim
placeholders are marked illustrative; their runtime text is not yet known.

**Logging**:
- Timestamped `logs/<time>.log` and terminal output in real time.
- Submitted prompts and captured response text in full; private model reasoning and unreturned output are unavailable.
- A per-run `runs/<id>/run.log` (its last 80,000 characters are shown live in the UI) and per-call artifact files.

**Cost control**:
- Price catalog for listed models; custom models may have no known price.
- Per-run and global `SPEND_LIMIT_USD` checks use recorded costs before starting new calls. Both are soft limits:
  even one sequential call can exceed the remaining allowance, and concurrent calls can overshoot further.
- The persistent ledger `logs/spend.jsonl` records estimates or CLI-reported costs. Unknown costs contribute zero
  to budget totals, with a warning; missing usage or pricing can understate cost.
- Claude Code `--max-budget-usd`, and API search caps (`max_tool_calls` / `max_uses`). Anthropic's search cap applies
  per request, including each continuation; agent search limits are prompt instructions.

**Benchmark harness**: resumable, soft budget checks, paired statistics, and best-effort leakage flags.

**Generated documentation**: README result blocks, the [interactive results page](https://burnycoder.github.io/auto-but-actually-fact-checker-evaluator/),
the diagrams and the summary images are regenerated from the results files by one script. A test fails when the README
blocks or the page data drift from the results files; the images are regenerated but not compared.

## Technologies

Python 3.13 and [uv](https://docs.astral.sh/uv/) ·
[Gradio 6](https://www.gradio.app/) ·
[OpenAI Python SDK](https://github.com/openai/openai-python) (Responses API) ·
[Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python) ·
[Claude Code](https://code.claude.com/docs/en/headless) and [Codex CLI](https://learn.chatgpt.com/docs/non-interactive-mode) ·
pydantic / pydantic-settings · Jinja2 · json-repair · psutil ·
pandas + pyarrow (SciFact parquet) · scikit-learn · statsmodels · SciPy (report scripts) · pytest ·
matplotlib (dev and `--group paper`) and [Typst](https://typst.app/) (report figures, paper, poster and summary
image, `--group paper`) ·
[Playwright](https://playwright.dev/python/) and Pillow (README screenshots and animation, `--group docs`) ·
[Plotly.js](https://plotly.com/javascript/) and [GitHub Pages](https://docs.github.com/en/pages) (interactive
results page).

## What happens when you run it

1. **Configuration.** The UI widgets (or a preset plus `--set` overrides) become one `FactCheckConfig`.
2. **Run record.** `pipeline.run_fact_check` creates a run (`runs/<run_id>/`) and a `RunContext`. That context is
   the only path to the LLMs. For each call it:
   - checks the global spend cap and the per-run budget
   - logs the full prompt
   - writes `calls/NNN_<label>.prompt.md`
   - calls the backend
   - logs the full output, tokens, searches, cost and sources
   - writes `.output.md` and `.result.json`
   - appends to `logs/spend.jsonl`
3. **One iteration.** The input is the original text, or the latest corrected text.
   1. If the claim strategy is *one separate call per claim*: the **extract** step requests self-contained claims;
      disabled or unusable extraction falls back to the whole input.
   2. **check** calls run in parallel (`max_parallel`): one per target, i.e. the whole text or each claim. With
      *one separate call per scientist*, each target also gets one **perspective** call per scientist.
   3. With subagent strategies, a single Claude Code or Codex agent receives an orchestration prompt plus the
       `claim-checker` / `scientist-perspective` subagent definitions (Claude Code: an `--agents` file; Codex: one
       role per definition). Whether it actually delegates is up to the agent.
   4. Every answer's JSON summary is parsed tolerantly. If it is missing, the **repair** step extracts it (unless
      repair is switched off or the call itself failed, e.g. a refusal).
   5. **synthesize** merges per-scientist results per claim, then all claims into one report with a corrected
      whole text.
4. **Stopping.** `iterate.should_stop` decides whether to run another pass (threshold, fixed point, missing
   summary, no corrected text); `RunContext` checks recorded costs and cancellation before calls. The UI shows the result in
   tabs:
   - Overview, Report, Claims, Labels, Conditions, Corrected text, Issues
   - Iterations, Perspectives, Calls & cost, Live log
   - Prompt preview, Raw JSON

A benchmark run (`afc bench`, `afc correct-eval`, `afc ai-errors run`) repeats this per item, caches each item's
record so an interrupted run resumes, and writes the per-item records that the analysis scripts in
[`reports/scripts/`](reports/scripts) turn into `reports/results/*.json`; `build_readme_assets.py` then turns those
into this README's tables, the results page and the figures.

## Architecture

```mermaid
flowchart LR
  UI[ui.py Gradio widgets] --> CFG[config.FactCheckConfig<br/>per-step StepConfig]
  CLI[__main__.py afc check / bench] --> CFG
  CFG --> PIPE[pipeline.py<br/>run_fact_check / run_iteration]
  PIPE --> EX[phases/extract] & CH[phases/check] & SY[phases/synthesize] & IT[phases/iterate]
  CH & SY --> RP[phases/check.summarize_output<br/>+ repair step]
  EX & CH & SY & RP --> PR[prompts.py<br/>sections + options + templates]
  EX & CH & SY & RP --> CTX[context.RunContext.call<br/>logs · artifacts · budget · Stop]
  JUDGE[bench/judge.py<br/>Exp07/Exp08 judges] --> CTX
  CTX --> REG[backends registry]
  REG --> OA[openai_api<br/>Responses + web_search]
  REG --> AA[anthropic_api<br/>Messages + web_search]
  REG --> CC[claude_code<br/>claude -p + --agents]
  REG --> CX[codex<br/>codex exec --json]
  CC & CX --> SUB[subprocess_jsonl<br/>Windows-safe streaming]
  CTX --> LED[(logs/spend.jsonl)] & RUNS[(runs/&lt;id&gt;/)]
  BENCH[bench/run.py] --> PIPE
  BENCH --> MET[bench/metrics.py]
```

More detail is in [`docs/architecture.md`](docs/architecture.md). Every setting is listed in
[`docs/configuration.md`](docs/configuration.md). The paper-style diagrams are under
[Visual summaries](#visual-summaries).

## Quick start

```bash
git clone https://github.com/BurnyCoder/auto-but-actually-fact-checker-evaluator auto-fact-checker && cd auto-fact-checker
uv sync                      # creates .venv with Python 3.13, the runtime deps and the dev group (+ --group docs/paper)
cp .env.example .env         # then put your OPENAI_API_KEY / ANTHROPIC_API_KEY in .env
uv run afc ui                # opens http://127.0.0.1:7860
```

Optional, needed only for agent steps:
- [Claude Code](https://code.claude.com/docs/en/setup) (`claude`) and/or
  [Codex CLI](https://learn.chatgpt.com/docs/cli) (`codex`) on `PATH`, logged in.
- With `AGENT_AUTH=subscription` (the default), API keys are removed from the agents' environment, so agents use
  those logins. Set `AGENT_AUTH=api_key` to bill the keys instead.

Command line:

```bash
uv run afc check examples/ai_research.md --preset L1_single_call_search
uv run afc check my.txt --preset L4_extract_then_agent_per_claim --set steps.check.model=gpt-6.1-sol --iterations 3
uv run afc spend             # recorded billed cost estimates vs SPEND_LIMIT_USD
uv run afc bench --systems configs/bench/baseline.json configs/bench/full_single_openai.json --n 20 --max-cost 1 --out reports/results/demo
```

Rebuild every statistic, table, figure, summary image and the paper from the committed records (no model call), and
preview the results page locally:

```bash
uv run --locked --group paper python reports/scripts/rebuild_all.py
uv run --locked python reports/scripts/build_readme_assets.py --no-figures --site _site
uv run python -m http.server 8765 --bind 127.0.0.1 --directory _site   # then open http://127.0.0.1:8765
```

## Costs and safety

- The catalog records `gpt-6-luna` and `claude-haiku-5-5` at $0.10/$0.50 per 1M input/output tokens, plus
  $0.01 per hosted web search. Search fees can dominate short calls. These are catalog estimates, not guarantees
  about invoices or the cheapest available model; see [`catalog.py`](src/auto_fact_checker/catalog.py) for sources
  and the [verification report](reports/verification_2026-10-28.md) for the check date and limits. Cache reads
  and writes are priced per model (OpenAI GPT-5.6+ writes: 1.25× input for the default 30-minute TTL).
- Agents run **without permission prompts or a sandbox**, as the project specifies
  (`--dangerously-skip-permissions`, `--dangerously-bypass-approvals-and-sandbox`). The measures that are not
  sandboxing:
  - each agent runs in a fresh temporary directory
  - Claude Code loads only project settings (`--setting-sources project`), so your user settings and the plugins
    they enable are skipped. It also gets `--strict-mcp-config` (no MCP servers), `--disable-slash-commands`, and a
    `--settings` file that excludes CLAUDE.md/AGENTS.md files and turns auto-memory off. Organization-managed
    settings and CLAUDE.md still apply; on a machine with an organization
    [`managed-mcp.json`](https://code.claude.com/docs/en/managed-mcp), `--strict-mcp-config` makes Claude Code
    exit at startup.
  - Codex gets `--ignore-user-config` (no `config.toml`), `--ignore-rules`, and its desktop/browser-control,
    apps, plugins and hooks features off. Your global `~/.codex/AGENTS.md` is only excluded in `AGENT_AUTH=api_key`
    mode (empty `CODEX_HOME`). In both modes a developer instruction, also prepended to every subagent role, tells
    the agent to ignore coding, git and project-setup instructions from AGENTS.md files.
  - API keys are stripped in subscription mode
  - the checked text is wrapped in tags; the default extract, check, perspective and synthesize templates also tell
    the model to treat it as data (`check/minimal_baseline.md` and `extract/simple_list.md` only wrap it; the
    default `repair/repair_json.md` wraps the model's own report without that instruction)
  - soft budget checks and backend-specific timeouts apply
  - the UI only listens on 127.0.0.1. Gradio 6.30 checks for updates at api.gradio.app and sends usage telemetry
    through `huggingface_hub` to huggingface.co unless you set `GRADIO_ANALYTICS_ENABLED=False` in the environment
    (the test suite does; see `gradio/analytics.py`)

  Web pages or the text being checked can still contain prompt injections aimed at an agent that has shell access.
  Do not run agent steps on machines holding secrets you cannot risk.

## Repository layout

```
prompts/        original prompt, sections/, options.json, json_summary.md, per-step templates (check/ extract/ …)
configs/        presets/ (UI "modes") and bench/ (pre-specified benchmark systems)
src/auto_fact_checker/
  config.py catalog.py spend.py logs.py prompts.py schema.py results.py context.py render.py render_html.py
  pipeline.py (the wrapper)  phases/  backends/  bench/  ui.py  __main__.py
examples/       AI research / philosophy / engineering texts with planted errors (answer key: docs/examples.md)
benchmarks/     ai_errors_v1/: frozen Exp08 dataset (Wikipedia + arXiv passages with injected errors)
docs/           architecture, configuration, reproduction, glossary, the three pre-registrations (benchmark.md,
                correction_eval.md, ai_error_bench.md), example answer key; images/ (screenshots, animation,
                diagrams, summary image, poster), visuals/ (Typst sources of the summary image and poster) and
                scripts/take_screenshots.py (+ offline_ui.py synthetic responses) which makes the screenshots
reports/        experiment reports, all_experiments.md, verification records, reviews/, paper/, results/ (raw records
                and derived JSON), scripts/ (analyses, build_readme_assets.py, rebuild_all.py), figures/
site/           the interactive results page (index.html) and its generated data.json
.github/        workflows/pages.yml: checks the generated files and deploys the results page to GitHub Pages
tests/          offline pytest suite (fake backend) + live tests (`-m live`)
```

## Tests

```bash
uv run pytest            # offline: fake backend, no LLM or network call, no cost
uv run pytest -m live    # real calls to gpt-6-luna / claude-haiku-5-5 / claude / codex (variable cost)
```

The offline suite includes [`tests/test_docs.py`](tests/test_docs.py), which fails when a README image is missing or
when a generated README block or `site/data.json` no longer matches the results files.

## To-do

Planned next steps, from the [paper's limitations](reports/paper/paper.pdf) and the experiment reports:

- [ ] Validate the prompt's distinctive outputs (verdict-label scores, condition assessments, `confidence_pct`)
      against human annotations, and measure the calibration of the self-reported scores.
- [ ] Test the rigorous vs minimal prompt with a pre-specified noninferiority or equivalence margin instead of
      reading a non-significant difference.
- [ ] Repeat the SciFact arms with other models and reasoning efforts, and repeat full runs several times to
      estimate run-to-run variance beyond the single A′ retest.
- [ ] Re-run the agent arms (E, F) on the full 200 claims so they are not underpowered.
- [ ] Grow Exp08: more passages, human expert QC of the injected edits, an injector from a different model family
      than the corrector, and less famous sources that are harder to look up.
- [ ] Validate the LLM judges against human labels (Exp07 gold-evidence judge, Exp08 reference judge).
- [ ] Run the Claude Code subagent correction loop on the full Exp07 set; re-test Codex delegation at scale without
      `--ephemeral`.
- [ ] Detect leakage beyond URL host flags (mirrors, cached copies).
- [ ] Add the new diagrams and example visualizations to the paper.

## Data and licences

SciFact (Wadden et al., 2020): its [Hugging Face card](https://huggingface.co/datasets/allenai/scifact) lists
CC BY-NC 2.0, while the upstream [LICENSE.md](https://github.com/allenai/scifact/blob/master/LICENSE.md) releases
the claims and evidence annotations under CC BY 4.0 and the S2ORC-derived corpus abstracts under ODC-By 1.0. It is
downloaded at run time from the
[Hugging Face parquet export](https://huggingface.co/datasets/allenai/scifact/tree/refs%2Fconvert%2Fparquet). Claim extraction
is a single-call adaptation inspired by [Claimify](https://arxiv.org/html/2502.10855v2): unlike the paper, this prompt
also retains opinions and keeps a likely interpretation of unresolved ambiguity with a note. It does not implement
Claimify's separate stages or repeated selection/disambiguation checks. The Exp08 passages come from
Wikipedia lead sections ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); the corrupted versions are
adaptations under the same licence) and arXiv abstract metadata. arXiv lists abstracts among its
[metadata fields](https://info.arxiv.org/help/prep.html) and applies [CC0 1.0 to metadata](https://info.arxiv.org/help/license/index.html#metadata-license).
Full-paper licenses are separate; each item links its article page. Frozen sources and annotations have
[documented limitations and errata](benchmarks/ai_errors_v1/README.md#errata-2026-10-22).
