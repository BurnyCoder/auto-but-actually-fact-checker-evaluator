# Glossary

Every term used in the [README](../README.md), the [experiment reports](../reports/all_experiments.md) and the
[paper](../reports/paper/paper.pdf), in plain words and as a technical definition. This table is the single source:
the interactive results page reads it through `site/data.json` (written by
[`build_readme_assets.py`](../reports/scripts/build_readme_assets.py)), so keep it a three-column table without `|`
inside cells.

| term | in plain words | technical definition |
|---|---|---|
| claim | one checkable statement, e.g. "GPT-3 has 175 billion parameters" | an atomic, self-contained proposition that can be labelled true or false against evidence |
| SciFact | a dataset of about 1.4k scientific claims checked against research abstracts | [Wadden et al. 2020](https://aclanthology.org/2020.emnlp-main.609/); claims labelled SUPPORT, CONTRADICT or not enough information relative to evidence abstracts; this project selects the first two with one or more annotated evidence abstracts |
| gold label / ground truth | the answer the dataset says is right | the reference label or text a system's output is scored against (SciFact label, evidence abstract, or the original Exp08 passage); it can itself contain errors |
| baseline | the simplest reasonable system to beat | a reference configuration (here a minimal prompt in one API call, or the naive correction prompt) compared on the same items |
| ablation | the main system with one ingredient removed | a configuration that differs from the main method in exactly one factor (here prompt or search), to attribute an effect to that factor |
| control | a run that shows what happens without the ingredient, or by chance | a configuration whose expected result is known or that isolates noise: the A′ retest (same system twice), random and constant scores, clean passages without injected errors |
| balanced accuracy | the average of "share of true claims called true" and "share of false claims called false"; 0.5 = coin flip, 1.0 = perfect | mean of per-class recalls; invariant to class balance; equal to accuracy when classes are exactly balanced |
| recall (per class) | of all claims of one class, the share the system labelled correctly | TP / (TP + FN) for that class |
| AUROC | how often a random true claim gets a higher score than a random false claim | area under the ROC curve of the 0–100 accuracy score, ties counting half; measures ranking, not the 50% cut-off |
| Brier score | how far the scores are from the right answers (0 = perfect, 0.25 = always saying 50%) | mean squared error of accuracy_pct / 100 against the binary label; used as a probability proxy without established calibration |
| confidence interval (95% CI) | the range of values compatible with the data | an interval procedure that covers the true value in 95% of repeated samples under its assumptions; it does not give a 95% probability for one computed interval |
| Wilson CI | a 95% interval for a percentage that behaves well near 0% and 100% | score interval for a binomial proportion ([statsmodels](https://www.statsmodels.org/stable/generated/statsmodels.stats.proportion.proportion_confint.html)) |
| paired bootstrap CI | resample the same items for both systems many times and look at the spread of the differences | percentile interval of metric(B) − metric(A) over resamples of items with replacement, the same indices for both systems (10,000 resamples for Δ balanced accuracy, 2,000 for Δ AUROC; [Berg-Kirkpatrick et al. 2012](https://aclanthology.org/D12-1091/)); Fig. 1's per-system intervals instead use 5,000 unpaired resamples of one system's items |
| McNemar test | a test that looks only at the claims where two systems disagree | exact binomial test on the discordant pairs b (only the subtracted system right) and c (only the other right) ([McNemar 1947](https://doi.org/10.1007/BF02295996); [Dietterich 1998](https://pubmed.ncbi.nlm.nih.gov/9744903/)) |
| p-value | how surprising the data would be if there were no real difference | probability, under the null hypothesis, of a test statistic at least as extreme as observed; not the probability that the null is true ([ASA statement](https://doi.org/10.1080/00031305.2016.1154108)) |
| no detected difference | the test could not tell the systems apart; it does not show they are equal | a non-significant result or an interval containing zero; equivalence would need a pre-specified margin and an equivalence or noninferiority test |
| Wilcoxon signed-rank test | a paired test that uses the signs and sizes of per-item changes | nonparametric test that the paired differences are centred on zero; it does not assume normality but does assume a symmetric difference distribution; with ties or zeros the reported p-value uses the normal approximation (Pratt zero handling here) |
| Cohen's κ | agreement between two judges beyond what chance would give | (p_observed − p_chance) / (1 − p_chance) |
| pre-registered | the hypothesis, metric, test and decision rule were written down before the data | committed to Git before that experiment's model outputs were collected ([`docs/benchmark.md`](benchmark.md), [`correction_eval.md`](correction_eval.md), [`ai_error_bench.md`](ai_error_bench.md)) |
| post hoc | decided after seeing data; exploratory, weaker evidence | analyses or arms added after the pre-registered results; reported separately and not used to confirm hypotheses |
| test–retest | running the same system twice to see how much results move | a paired repeat of one configuration (A′); one pair does not characterize variance across many runs |
| leakage | the system finding the benchmark's answers online | retrieval of the dataset or its labels at test time; mitigated by blocking dataset hosts and flagging returned source URLs on them, which cannot detect every mirror |
| contamination | the benchmark being in the model's training data | pretraining exposure to test items; not measurable here |
| accuracy_pct / score_pct | the model's own 0–100 rating | a model-reported score requested by the JSON summary contract; its calibration is not established |
| confidence_pct | the model's self-reported confidence (0–100%) | a model-reported number; no calibration or general uncertainty identity is established |
| agent | an LLM that runs in a loop with tools (web search, shell) until it finishes | here the Codex CLI (`codex exec`) or Claude Code (`claude -p`) running headless |
| subagent | an agent started by another agent for a sub-task (e.g. one claim) | a delegated agent definition (Claude Code `--agents`; Codex named roles); whether delegation happens is up to the lead agent |
| preset | a saved bundle of every setting, shown as a mode in the UI | a JSON file in `configs/presets/` that fills `FactCheckConfig`; L0 (one call, no search) to L5 (claim × scientist calls) |
| iterate until accurate | re-check the corrected text until the model says every claim is accurate enough | loop that stops when every parsed claim's self-rated accuracy reaches the threshold, or at a fixed point, the pass limit, a budget check or Stop |
| self-label precision | of the answers the loop called accurate, the share that really were | judge-correct share among texts the loop labelled accurate (Exp07 H2) |
| injected edit | a deliberate change intended to introduce an error | an annotated perturbation of a source sentence (false fact vs true fact); the annotation still needs factual and logical validation |
| reference judge / LLM judge | an AI grader that compares an answer with the reference | an LLM (here claude-haiku-5-5 primary, gpt-6-luna secondary) prompted to score a text against gold evidence or the original passage; its own errors are not ruled out |
| fix score | per injected error: 1 = corrected, 0.5 = removed or hedged without restoring the true fact, 0 = still wrong | the reference judge's per-edit score; the weighted edit-fix score is its mean over all annotated edits |
| per-passage fix rate | the share of a passage's injected errors that were fixed, averaged over passages | mean over passages with at least one edit of each passage's mean fix score; its test is specified in the Exp08 analysis script committed with the pre-registration (the pre-registration text names only the error-level score) |
| clean control | a passage with no injected edits | measures how often a corrector changes correct text; a change is not by itself factual harm, and the source may contain errors |
| hedging drift | repeated rewriting that replaces specific facts with vaguer, qualified statements | post hoc observation in Exp08: more hedge words and longer texts across passes, with lost fix credit |
| power | the chance an experiment would detect an effect of a given size | probability of rejecting the null at the chosen α if the assumed effect is true; under a paired-t planning approximation, Exp08's 20 passages give 80% power only for large standardised effects (d_z ≳ 0.65); this was not an exact Wilcoxon power calculation |
