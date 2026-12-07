"""Generate every result number, table and example shown in README.md, the Pages site data and the summary visuals.

Local purpose: read the committed derived statistics (reports/results/scifact_analysis.json, correction_analysis.json,
ai_errors_analysis.json, exp08_posthoc.json) and the committed per-item records, then
  1. rewrite each README block between `<!-- BEGIN generated:NAME -->` and `<!-- END generated:NAME -->`;
  2. write site/data.json, the only data source of the interactive page site/index.html and of the Typst visuals;
  3. draw docs/images/architecture.png and docs/images/evaluation_design.png (matplotlib);
  4. compile docs/visuals/x_post.typ and docs/visuals/poster.typ to docs/images/ (Typst reads site/data.json).
Global context: the statistics come from the analysis scripts (analyze_scifact.py, analyze_correction.py,
analyze_ai_errors.py, exp08_posthoc.py; reports/scripts/rebuild_all.py runs them all, then this script). This script
formats their output and adds no new hypothesis test, so no README number is typed by hand. The only quantities it
computes itself are two reference controls (constant and seeded random scores on the same 200 SciFact items, scored
with the same bench/metrics.py functions), the A′ retest row's metrics (same functions as analyze_scifact.py), counts
read from per-item records, and word counts. tests/test_docs.py fails when README.md or site/data.json is stale; the
Pages workflow runs `--check`. Example rows follow fixed selection rules stated next to them (first item in file order
for each outcome), so they illustrate outcomes and are not a sample of typical behaviour.
Usage: uv run --locked --group paper python reports/scripts/build_readme_assets.py [--check] [--no-figures] [--site DIR]
Sources: decimal ROUND_HALF_UP https://docs.python.org/3/library/decimal.html#decimal.ROUND_HALF_UP ; GFM HTML blocks
and tables https://github.github.com/gfm/#html-blocks , https://github.github.com/gfm/#tables-extension- ; matplotlib
FancyBboxPatch https://matplotlib.org/stable/api/_as_gen/matplotlib.patches.FancyBboxPatch.html and annotations
https://matplotlib.org/stable/users/explain/text/annotations.html ; typst-py compile(format=, ppi=, root=)
https://github.com/messense/typst-py ; Typst json() https://typst.app/docs/reference/data-loading/json/
"""

import argparse
import html
import json
import math
import random
import re
import shutil
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # sibling analysis modules, as analyze_ai_errors.py does
import analyze_scifact as sf  # noqa: E402  (SYSTEMS paths, load(), recalls(), COLORS: one definition of each)

from auto_fact_checker.bench import metrics  # noqa: E402
from auto_fact_checker.render_html import word_diff_html  # noqa: E402  (escaped <del>/<ins> diff, as in the UI)

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "reports" / "results"
README = ROOT / "README.md"
SITE = ROOT / "site"
SITE_DATA = SITE / "data.json"
IMAGES = ROOT / "docs" / "images"
VISUALS = ROOT / "docs" / "visuals"
MINUS = "\u2212"  # the reports and paper print negative numbers with U+2212
SUPERSCRIPT = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
MAIN = ("A_baseline", "B_full", "C_baseline_search", "D_full_no_search")  # the 200-item 2×2 prompt × search design
ARMS = ("naive", "rigorous")
# Agent arms ran with AGENT_AUTH=subscription: their cost_usd is the CLI's notional usage, $0 billed
# (reports/all_experiments.md "Systems").
NOTIONAL = {"E_codex_agent", "F_claude_agent"}
# Role of each SciFact system in the design (docs/benchmark.md; reports/all_experiments.md "Systems").
ROLES = {
    "A_baseline": ("A", "baseline", "minimal prompt, no search, 1 API call", "pre-registered (Exp01)"),
    "B_full": ("B", "**main method**", "full rigorous prompt + web search, 1 API call", "pre-registered (Exp01)"),
    "C_baseline_search": ("C", "ablation: B without the rigorous prompt", "minimal prompt + web search, 1 API call",
                          "pre-registered (Exp02)"),
    "D_full_no_search": ("D", "ablation: B without search", "full rigorous prompt, no search, 1 API call",
                         "post hoc (Exp03)"),
    "E_codex_agent": ("E", "variant: agent backend", "Codex CLI agent, full prompt + search", "post hoc (Exp04)"),
    "F_claude_agent": ("F", "variant: agent backend and model", "Claude Code agent (claude-haiku-5-5), full prompt "
                       "+ search", "post hoc (Exp05)"),
}
# Paired comparisons shown side by side: (key in scifact_analysis.json "comparisons", label, what changes).
# The design label follows docs/benchmark.md: H1 (B vs A) is primary; H2 (C vs A, B vs C) is secondary, "not corrected
# for multiplicity and labelled exploratory"; D and E/F were added after the data (post hoc).
COMPARISONS = (("B_full_minus_A_baseline", "B − A", "main method vs baseline (prompt and search added)",
                "pre-registered primary"),
               ("C_baseline_search_minus_A_baseline", "C − A", "search added, minimal prompt",
                "pre-registered secondary"),
               ("B_full_minus_C_baseline_search", "B − C", "rigorous prompt added, with search",
                "pre-registered secondary"),
               ("D_full_no_search_minus_A_baseline", "D − A", "rigorous prompt added, no search", "post hoc"),
               ("B_full_minus_D_full_no_search", "B − D", "search added, rigorous prompt", "post hoc"))


# ---------------------------------------------------------------- number formatting (one rule for every output)

def fmt(x: float, nd: int = 3, sign: bool = False, scale: int = 1) -> str:
    """Round half up from the decimal repr, as the reports do (binary floats would print 90.35 as 90.3).
    `scale=100` turns a share into percent exactly; negatives use U+2212; `sign` adds + to positive values."""
    d = (Decimal(repr(x)) * scale).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)
    text = f"{abs(d):f}"
    return MINUS + text if d < 0 else ("+" if sign and d > 0 else "") + text


def ci(lo: float, hi: float, nd: int = 3, sign: bool = False, scale: int = 1) -> str:
    return f"[{fmt(lo, nd, sign, scale)}, {fmt(hi, nd, sign, scale)}]"


def pct(x: float, nd: int = 0) -> str:
    return fmt(x, nd, scale=100) + "%"


def pval(p: float) -> str:
    """Two significant digits; below 0.001 in scientific form with superscripts (2.7 × 10⁻⁵), as in the paper."""
    d = Decimal(repr(p))
    if p >= 0.001:
        return f"{d.quantize(Decimal(1).scaleb(d.adjusted() - 1), rounding=ROUND_HALF_UP):f}"
    exp = d.adjusted()
    mant = d.scaleb(-exp).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    if mant >= 10:  # 9.96 rounds up to 10.0: carry into the exponent
        mant, exp = mant / 10, exp + 1
    return f"{mant} × 10{str(exp).translate(SUPERSCRIPT)}"


def cell(text) -> str:
    """Text inside a GFM table cell: escape HTML, keep one line, and escape the column separator."""
    return html.escape(" ".join(str(text).split()), quote=False).replace("|", "\\|")


def sign_test_p(better: int, worse: int) -> float:
    """Exact two-sided sign test on the non-tied pairs (binomial with p = 0.5). It checks the normal-approximation
    Wilcoxon p-values of analyze_ai_errors.py (zero_method="pratt"), which are approximate when few pairs differ."""
    n, k = better + worse, min(better, worse)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return "\n".join(lines + ["| " + " | ".join(r) + " |" for r in rows])


# ---------------------------------------------------------------- loading the committed results

def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load() -> dict:
    """Everything the outputs need, read once; nothing here calls a model or writes a file."""
    read = lambda rel: json.loads((ROOT / rel).read_text(encoding="utf-8"))  # noqa: E731
    return {"scifact": read("reports/results/scifact_analysis.json"),
            "exp07": read("reports/results/correction_analysis.json"),
            "exp08": read("reports/results/ai_errors_analysis.json"),
            "posthoc": read("reports/results/exp08_posthoc.json"),
            "items": {i["id"]: i for i in read("reports/results/exp01/items.json")},  # file order is preserved
            "preds": {k: sf.load(v) for k, v in sf.SYSTEMS.items()},
            "loop": jsonl(R / "exp07_correction_codex" / "loop_codex_search.jsonl"),
            "loop_config": read("configs/bench/loop_codex_search.json"),
            "arm_config": read("configs/bench/ai_rigorous_codex.json"),
            "passages": jsonl(ROOT / "benchmarks" / "ai_errors_v1" / "dataset.jsonl"),
            "arms": {a: {r["id"]: r for r in jsonl(R / "exp08_ai_errors" / f"ai_{a}_codex.jsonl")} for a in ARMS},
            "options": read("prompts/options.json"),
            "n_sections": len(list((ROOT / "prompts" / "sections").glob("*.md"))),
            "answer_key": read("examples/answer_key.json"),
            "glossary": (ROOT / "docs" / "glossary.md").read_text(encoding="utf-8")}


def judged(rec: dict, state: int, judge: str = "haiku") -> dict:
    """Exp08: the judge's verdict on the text after `state` passes (0 = corrupted input)."""
    return rec["judged"][rec["state_text"][state]][judge]


def text_at(rec: dict, state: int) -> str:
    return rec["texts"][rec["state_text"][state]]


def loop_judge(rec: dict, text: str) -> dict:
    """Exp07: the primary (Haiku) judgment of one text of the loop, judged against the gold evidence."""
    return next(j["judges"]["haiku"] for j in rec["judged"] if j["text"] == text)


def gold(label: bool) -> str:
    return "SUPPORT" if label else "CONTRADICT"


# ---------------------------------------------------------------- SciFact (Exp01-05)

def system_rows(d: dict) -> list[dict]:
    """Systems A-F, the A′ retest noise control and two computed reference controls, with their roles."""
    rows = []
    for key, (sid, role, setup, design) in ROLES.items():
        m, recs = d["scifact"]["systems"][key], d["preds"][key]
        labels = [r["label"] for r in recs.values()]
        rows.append({"key": key, "id": sid, "role": role, "setup": setup, "design": design, "metrics": m,
                     "balanced": labels.count(True) == labels.count(False), "cost": m["cost_usd"]})
    base = d["preds"]["A_baseline"]
    y = [base[i]["label"] for i in sorted(base)]
    retest = d["preds"]["A_retest"]
    yr, pr = [retest[i]["label"] for i in sorted(retest)], [retest[i]["p_true"] for i in sorted(retest)]
    rng = random.Random(0)  # fixed seed: the random control is reproducible
    controls = (("A_retest", "A′", "noise control: A run again", "same as A, second run", "pre-registered (Exp01)",
                 yr, pr, sum(r["cost_usd"] for r in retest.values())),
                ("random", "R", "random control", "uniform random score per claim (seed 0), no model",
                 "reference, computed here", y, [rng.random() for _ in y], 0.0),
                ("constant", "S", "constant control", "always SUPPORT (score 100), no model",
                 "reference, computed here", y, [1.0] * len(y), 0.0))
    for key, sid, role, setup, design, yy, pp, cost in controls:
        m = metrics.binary_metrics(yy, pp) | sf.recalls(yy, pp)
        rows.append({"key": key, "id": sid, "role": role, "setup": setup, "design": design, "metrics": m,
                     "balanced": yy.count(True) == yy.count(False) and key != "constant", "cost": cost})
    for r in rows:  # one wording for the README table and the site
        r["cost_text"] = (f"$0 billed (${fmt(r['cost'], 2)} notional)" if r["key"] in NOTIONAL
                          else f"${fmt(r['cost'], 2)}" if r["cost"] else "$0 (no model call)")
        # Wilson CI of accuracy equals the balanced-accuracy CI only on the exactly balanced 100/100 sample.
        r["ci_text"] = (ci(*r["metrics"]["accuracy_ci"]) if r["balanced"] else
                        "(exact by design)" if r["key"] == "constant" else "(n = 40, unbalanced: see Fig. 1)")
    return rows


def scifact_table(d: dict) -> str:
    rows = []
    for r in system_rows(d):
        m = r["metrics"]
        auroc = fmt(m["auroc"]) if m["auroc"] is not None else "–"
        rows.append([r["id"], r["role"], cell(r["setup"]), r["design"], str(m["n"]),
                     f"{fmt(m['balanced_accuracy'])} {r['ci_text']}", auroc,
                     f"{fmt(m['SUPPORT_recall'], 2)} / {fmt(m['CONTRADICT_recall'], 2)}", r["cost_text"]])
    return table(["id", "role", "setup", "design", "n", "balanced accuracy [95% Wilson CI]", "AUROC",
                  "recall SUPPORT / CONTRADICT", "cost"], rows) + "\n\n" + subset_note(d)


def subset_note(d: dict) -> str:
    """Post hoc: every system's AUROC on the claims E and F share, so the agent arms compare on equal items."""
    P, sy = d["preds"], d["scifact"]["systems"]
    ids = sorted(set(P["E_codex_agent"]) & set(P["F_claude_agent"]))
    au = {k: metrics.auroc([P[k][i]["label"] for i in ids], [P[k][i]["p_true"] for i in ids]) for k in ROLES}
    f = au.pop("F_claude_agent")
    above = [f"{ROLES[k][0]} ({fmt(v)})" for k, v in au.items() if v < f]
    below = [f"{ROLES[k][0]} ({fmt(v)})" for k, v in au.items() if v >= f]
    return (f"On the {len(ids)} claims that E and F share (post hoc), E reached balanced accuracy "
            f"{fmt(sy['E_codex_agent']['balanced_accuracy'])} and F {fmt(sy['F_claude_agent']['balanced_accuracy'])}. "
            f"F's AUROC of {fmt(f)} is above {', '.join(above)} and below {', '.join(below)} on the same claims."
            + "".join(f" {ROLES[k][0]} had {v['parse_fail']} unparsed answer(s), scored wrong, and {v['leak_items']} "
                      f"leak-flagged item(s)." for k, v in sy.items() if v.get("parse_fail") or v.get("leak_items")))


def arrow_of(lo: float, hi: float) -> str:
    """▲ / ▼ only when the 95% interval excludes zero; ≈ means no difference was detected (not equivalence)."""
    return "▲ better" if lo > 0 else "▼ worse" if hi < 0 else "≈ no detected difference"


def comparison_rows(d: dict) -> list[dict]:
    comps = d["scifact"]["comparisons"]
    out = []
    for key, label, change, kind in COMPARISONS:
        assert comps[key]["kind"].split()[0] == kind.split()[0], key  # pre-registered vs post hoc agrees with the JSON
        out.append({"label": label, "change": change, **comps[key], "kind": kind})
    retest = d["scifact"]["test_retest"]["retest_minus_original"]
    out.append({"label": "A′ − A", "change": "same system run twice (noise control)", **retest,
                "kind": "pre-registered noise control"})
    return out


def comparisons_table(d: dict) -> str:
    rows = [[c["label"], c["change"], str(c["n"]),
             f"{fmt(c['delta_balanced_accuracy'], 3, True)} {ci(*c['ci95'], 3, True)}",
             f"{c['mcnemar']['b']} / {c['mcnemar']['c']}, p = {pval(c['mcnemar']['pvalue'])}",
             f"{fmt(c['delta_auroc'], 3, True)} {ci(*c['auroc_ci95'], 3, True)}", c["kind"],
             arrow_of(*c["ci95"])] for c in comparison_rows(d)]
    return table(["comparison", "what changes", "n", "Δ balanced accuracy [95% paired bootstrap CI]",
                  "McNemar b / c, exact p", "Δ AUROC [95% CI]¹", "design", "reading"], rows)


# ---------------------------------------------------------------- Exp07 (correction loop) and Exp08 (passes)

def exp07_table(d: dict) -> str:
    c = d["exp07"]["codex"]
    h1, h2, h3 = c["H1_original_to_output"], c["H2_self_label_precision"], c["H3_first_correction_to_output"]
    final_self = [r["passes"][-1]["self_accuracy"] for r in d["loop"]]  # the rating the loop stopped on
    thr = d["loop_config"]["accuracy_threshold"]
    # The H2 interval covers the final outputs only because the loop labelled every one of them accurate.
    assert c["self_labelled_share"] == 1.0 and h2["n_judged"] == h1["n"], "final-row CI would need its own Wilson CI"
    rows = [["original claims (control: no correction)", f"{h1['first_correct']}%", "–"],
            ["first proposed correction (comparison point of the secondary H3)", f"{h3['first_correct']}%", "–"],
            ["final loop output (method)", f"**{h1['second_correct']}%** {ci(*h2['ci95'], 0, scale=100)}",
             f"**{pct(c['self_labelled_share'])}** rated ≥ {thr}% accurate ({sum(s == thr for s in final_self)} "
             f"of {len(final_self)} exactly {thr}%)"]]
    t = table([f"Exp07, n = {c['n_items']} SciFact claims", "judged correct against gold evidence "
               "(Haiku judge) [95% Wilson CI]", "loop's own label"], rows)
    return t + "\n\n" + table(["comparison", "Δ judged correct, percentage points [95% CI]",
                               "McNemar b / c, exact p"], [
        ["original → final output (pre-registered H1)", f"{fmt(h1['delta'], 0, True, 100)} {ci(*h1['ci95'], 0, True, 100)}",
         f"{h1['mcnemar']['b']} / {h1['mcnemar']['c']}, p = {pval(h1['mcnemar']['pvalue'])}"],
        ["first proposed correction → final output (later passes; secondary H3, exploratory)",
         f"{fmt(h3['delta'], 0, True, 100)} {ci(*h3['ci95'], 0, True, 100)}",
         f"{h3['mcnemar']['b']} / {h3['mcnemar']['c']}, p = {pval(h3['mcnemar']['pvalue'])}"]]) + (
        f"\n\nRepair rate (final output judged correct) among claims whose gold label is CONTRADICT: "
        f"{pct(c['repair_rate_false_originals']['rate'])} (n = {c['repair_rate_false_originals']['n']}); harm rate "
        f"(final output judged wrong) among originals the judge rated correct: "
        f"{pct(c['harm_rate_correct_originals']['rate'])} (n = {c['harm_rate_correct_originals']['n']}). The Haiku "
        f"judge rated {pct(c['validity_haiku']['accuracy'])} of the unedited originals consistently with their gold "
        f"labels (n = {c['validity_haiku']['n']}); Haiku–Luna judge agreement {pct(c['judge_agreement']['agreement'])}"
        f", Cohen's κ = {fmt(c['judge_agreement']['kappa'], 2)} over {c['judge_agreement']['n_texts']} texts.")


def exp08_words(d: dict) -> dict:
    """Mean words per pass (exp08_posthoc.json) and of the original passages, split on whitespace as there."""
    orig = sum(len(p["original"].split()) for p in d["passages"]) / len(d["passages"])
    return {"original": orig, **{a: d["posthoc"]["drift"][a]["words_by_pass"] for a in ARMS}}


def exp08_table(d: dict) -> str:
    e, words = d["exp08"], exp08_words(d)
    rows = []
    for arm, name in (("naive", "naive prompt (baseline: \"Fact-check the following text.\")"),
                      ("rigorous", "full rigorous prompt (method)")):
        a, cur = e["arms"][arm], e["arms"][arm]["curve"]
        fr = a["fix_rate_pass4_vs_pass1"]
        rows.append([name, f"{fmt(cur[0]['score_mean'], 1)} → **{fmt(cur[1]['score_mean'], 1)}** → "
                           f"{fmt(cur[4]['score_mean'], 1)}",
                     f"{fmt(a['H1_pass4_vs_pass1']['delta'], 2, True)} {ci(*a['H1_pass4_vs_pass1']['ci95'], 2, True)}",
                     f"{fmt(cur[1]['fix']['mean'], 3)} → {fmt(cur[4]['fix']['mean'], 3)}",
                     f"{cur[1]['fix']['fully_corrected']}/{cur[1]['fix']['n_errors']} → "
                     f"{cur[4]['fix']['fully_corrected']}/{cur[4]['fix']['n_errors']}",
                     f"{fmt(fr['mean_first'], 3)} → {fmt(fr['mean_second'], 3)} (Δ {fmt(fr['delta'], 3, True)} "
                     f"{ci(*fr['ci95'], 3, True)}; {fr['worse']} of {fr['n']} passages worse, {fr['better']} better; "
                     f"Wilcoxon p = {pval(fr['wilcoxon_p'])}, exact sign test p = "
                     f"{pval(sign_test_p(fr['better'], fr['worse']))})",
                     f"{fmt(words[arm][4], 0)} ({fmt(words[arm][4] / words['original'] - 1, 0, True, 100)}%)"])
    n = e["arms"]["rigorous"]["n"]
    main = table([f"Exp08, {n} passages, {e['arms']['rigorous']['curve'][0]['fix']['n_errors']} annotated edits",
                  "reference-judge score 0–100: corrupted → pass 1 → pass 4",
                  "pass 4 − pass 1 [95% bootstrap CI]", "weighted edit-fix score, pass 1 → 4¹",
                  "edits fully corrected, pass 1 → 4", "per-passage fix rate, pass 1 → 4²",
                  f"words at pass 4 (original {fmt(words['original'], 0)})"], rows)
    k0 = {a: e["arms"][a]["controls_k0"] for a in ARMS}
    v = e["validity"]["haiku"]
    refs = table(["reference / control", "naive prompt", "full rigorous prompt"], [
        [f"original passage (ground truth; judge sanity check, n = {n})",
         f"judge score {fmt(v['original_mean_score'], 1)} (same reference for both arms)", "same"],
        [f"clean controls (no injected edit, n = {k0['naive']['n']}): score before → pass 1 → pass 4",
         *(f"{fmt(k0[a]['score_by_pass'][0], 2)} → {fmt(k0[a]['score_by_pass'][1], 2)} → "
           f"{fmt(k0[a]['score_by_pass'][4], 2)}; unchanged after pass 4: {k0[a]['unchanged_after_pass4']}/"
           f"{k0[a]['n']}" for a in ARMS)],
        *[[f"rigorous − naive score at pass {k} (pre-registered H2{' at pass 1' if k == 1 else ', also reported'})",
           f"{fmt(h['delta'], 2, True)} {ci(*h['ci95'], 2, True)}; rigorous lower on {h['worse']} of {h['n']} "
           f"passages, higher on {h['better']}; Wilcoxon p = {pval(h['wilcoxon_p'])}", "(same comparison)"]
          for k, h in ((1, e["H2_rigorous_vs_naive_pass1"]), (4, e["H2_rigorous_vs_naive_pass4"]))],
        ["weighted edit-fix score with the secondary judge (Luna), pass 1 → 4",
         *(f"{fmt(e['arms'][a]['curve_secondary'][1]['fix']['mean'], 3)} → "
           f"{fmt(e['arms'][a]['curve_secondary'][4]['fix']['mean'], 3)}" for a in ARMS)],
        ["passages where the corrector found the original source (lookups were allowed)",
         *(f"{e['arms'][a]['found_original_source']}/{e['arms'][a]['n']}" for a in ARMS)]])
    return main + "\n\n" + refs


# ---------------------------------------------------------------- highlights (README, site, X image, poster)

def highlights(d: dict) -> list[dict]:
    """Positive and negative headline results with effect, interval, test, n and design; shared by every output.
    Design labels follow the pre-registration texts (docs/benchmark.md, correction_eval.md, ai_error_bench.md)."""
    s, c, x = d["scifact"], d["exp07"]["codex"], d["exp08"]
    sy, cm = s["systems"], s["comparisons"]
    ba, ca, bc, da = (cm[k] for k in ("B_full_minus_A_baseline", "C_baseline_search_minus_A_baseline",
                                      "B_full_minus_C_baseline_search", "D_full_no_search_minus_A_baseline"))
    e = x["arms"]
    h1, h2, h3 = c["H1_original_to_output"], c["H2_self_label_precision"], c["H3_first_correction_to_output"]
    nv, rg = e["naive"], e["rigorous"]
    nf, rf = nv["fix_rate_pass4_vs_pass1"], rg["fix_rate_pass4_vs_pass1"]
    p1, p4 = x["H2_rigorous_vs_naive_pass1"], x["H2_rigorous_vs_naive_pass4"]
    def pp(v: float) -> str:  # a share difference in percentage points
        t = fmt(v, 0, True, 100)
        return f"{t} percentage point{'' if t in ('+1', MINUS + '1') else 's'}"
    sec = lambda arm, k: fmt(e[arm]["curve_secondary"][k]["fix"]["mean"], 3)
    return [
        {"worked": True, "title": "Web search improved verdicts.",
         "detail": f"On {sy['C_baseline_search']['n']} balanced SciFact claims, adding web search to the minimal prompt "
                   f"(C − A) raised balanced accuracy from {fmt(sy['A_baseline']['balanced_accuracy'])} to "
                   f"{fmt(sy['C_baseline_search']['balanced_accuracy'])}, Δ {fmt(ca['delta_balanced_accuracy'], 3, True)} "
                   f"{ci(*ca['ci95'], 3, True)} (pre-registered secondary). The pre-registered primary comparison, "
                   f"the full prompt with search vs the simple no-search call (B − A, which changes both), gave Δ "
                   f"{fmt(ba['delta_balanced_accuracy'], 3, True)} {ci(*ba['ci95'], 3, True)}, exact McNemar p = "
                   f"{pval(ba['mcnemar']['pvalue'])}."},
        {"worked": True, "title": "Correcting with web search fixed many errors.",
         "detail": f"Exp07: the correction loop raised gold-judged correctness from {h1['first_correct']}% to "
                   f"{h1['second_correct']}% ({pp(h1['delta'])} {ci(*h1['ci95'], 0, True, 100)}, "
                   f"p = {pval(h1['mcnemar']['pvalue'])}, n = {h1['n']}, pre-registered); its first proposed "
                   f"correction already scored {h3['first_correct']}%. Exp08: one pass raised reference-judge scores "
                   f"from {fmt(nv['curve'][0]['score_mean'], 1)} to {fmt(nv['curve'][1]['score_mean'], 1)} (naive "
                   f"prompt) and from {fmt(rg['curve'][0]['score_mean'], 1)} to "
                   f"{fmt(rg['curve'][1]['score_mean'], 1)} (rigorous; Wilcoxon p = "
                   f"{pval(nv['H3_pass1_vs_perturbed']['wilcoxon_p'])} and "
                   f"{pval(rg['H3_pass1_vs_perturbed']['wilcoxon_p'])}, n = {rg['n']} passages, pre-registered H3), "
                   f"fully correcting {nv['curve'][1]['fix']['fully_corrected']}/{nv['curve'][1]['fix']['n_errors']} "
                   f"and {rg['curve'][1]['fix']['fully_corrected']}/{rg['curve'][1]['fix']['n_errors']} annotated "
                   f"edits. Looking up sources was allowed, and the corrector found the original source in "
                   + (f"{rg['found_original_source']} of {rg['n']} passages in each arm"
                      if nv["found_original_source"] == rg["found_original_source"] else
                      f"{nv['found_original_source']} (naive) and {rg['found_original_source']} (rigorous) of "
                      f"{rg['n']} passages")
                   + ", so some fixes may come from retrieving the reference text."},
        {"worked": False, "title": "No verdict gain from the long rigorous prompt was detected.",
         "detail": f"With search, B − C = {fmt(bc['delta_balanced_accuracy'], 3, True)} {ci(*bc['ci95'], 3, True)} "
                   f"(pre-registered secondary); without search, D − A = "
                   f"{fmt(da['delta_balanced_accuracy'], 3, True)} {ci(*da['ci95'], 3, True)} (post hoc). The "
                   f"intervals include zero; this is not evidence of equivalence, and the prompt's extra outputs (label "
                   f"and condition scores) were not evaluated."},
        {"worked": False, "title": "The rigorous prompt corrected no better than the naive one.",
         "detail": f"Exp08 H2 (pre-registered): at pass 1 the rigorous prompt scored lower than the naive one on "
                   f"{p1['worse']} of {p1['n']} passages and higher on {p1['better']} (Wilcoxon p = "
                   f"{pval(p1['wilcoxon_p'])}); the mean difference, {fmt(p1['delta'], 2, True)} "
                   f"{ci(*p1['ci95'], 2, True)}, has an interval that includes zero. At pass 4: "
                   f"{fmt(p4['delta'], 2, True)} {ci(*p4['ci95'], 2, True)}, p = {pval(p4['wilcoxon_p'])}."},
        {"worked": False, "title": "The loop's \"accurate\" label is not verification.",
         "detail": f"Exp07: {pct(c['self_labelled_share'])} of final answers were self-rated at least "
                   f"{d['loop_config']['accuracy_threshold']}% accurate, while the gold-evidence judge rated "
                   f"{pct(h2['precision'])} {ci(*h2['ci95'], 0, scale=100)} of them correct (pre-registered H2)."},
        {"worked": False, "title": "Extra passes added no detectable gain.",
         "detail": f"Exp07, first proposed correction → final output: {pp(h3['delta'])} "
                   f"{ci(*h3['ci95'], 0, True, 100)} (secondary H3, exploratory). Exp08, pass 4 − pass 1 score: naive "
                   f"{fmt(nv['H1_pass4_vs_pass1']['delta'], 2, True)} {ci(*nv['H1_pass4_vs_pass1']['ci95'], 2, True)}"
                   f", rigorous {fmt(rg['H1_pass4_vs_pass1']['delta'], 2, True)} "
                   f"{ci(*rg['H1_pass4_vs_pass1']['ci95'], 2, True)} (pre-registered H1)."},
        {"worked": False, "title": "Extra passes eroded some fixes, most clearly under the rigorous prompt.",
         "detail": f"Exp08, primary judge: the rigorous arm's per-passage fix rate fell {fmt(rf['mean_first'], 3)} → "
                   f"{fmt(rf['mean_second'], 3)} (Δ {fmt(rf['delta'], 3, True)} {ci(*rf['ci95'], 3, True)}; "
                   f"{rf['worse']} of {rf['n']} passages worse, {rf['better']} better; Wilcoxon p = "
                   f"{pval(rf['wilcoxon_p'])} by normal approximation, exact sign test p = "
                   f"{pval(sign_test_p(rf['better'], rf['worse']))}), while the naive arm went "
                   f"{fmt(nf['mean_first'], 3)} → {fmt(nf['mean_second'], 3)}. The two arms were not compared "
                   f"directly, and this per-passage test is specified in the analysis script committed with the "
                   f"pre-registration rather than in its text. With the secondary judge the weighted edit-fix score "
                   f"fell in both arms (naive {sec('naive', 1)} → {sec('naive', 4)}, rigorous {sec('rigorous', 1)} → "
                   f"{sec('rigorous', 4)}). Post hoc inspection associated the loss with hedged or dropped facts. "
                   f"Clean control passages were rewritten in every case ("
                   + ", ".join(f"{a} {e[a]['controls_k0']['unchanged_after_pass4']}/{e[a]['controls_k0']['n']}"
                               for a in ARMS) + " unchanged)."},
    ]


def highlights_md(d: dict) -> str:
    out = []
    for worked, heading in ((True, "**What worked**"), (False, "**What did not work (negative results)**")):
        out += [heading, ""] + [f"- **{h['title']}** {h['detail']}" for h in highlights(d) if h["worked"] == worked]
        out.append("")
    return "\n".join(out).rstrip()


# ---------------------------------------------------------------- concrete examples (input → output → ground truth)

def scifact_examples(d: dict) -> list[dict]:
    """First claim in exp01/items.json order for each outcome of A-D; scores are model-reported accuracy_pct."""
    P = d["preds"]
    rules = (("all four correct", lambda ok: all(ok.values())),
             ("only the search systems B and C correct", lambda ok: ok["B_full"] and ok["C_baseline_search"]
              and not ok["A_baseline"] and not ok["D_full_no_search"]),
             ("all four wrong", lambda ok: not any(ok.values())))
    out = []
    for name, rule in rules:
        for i, item in d["items"].items():
            if not all(i in P[k] for k in MAIN):
                continue
            ok = {k: metrics.predictions([item["label"]], [P[k][i]["p_true"]])[0] == item["label"] for k in MAIN}
            if rule(ok):
                out.append({"outcome": name, "id": i, "claim": item["text"], "gold": gold(item["label"]),
                            "scores": {k: P[k][i]["p_true"] for k in MAIN}, "correct": ok})
                break
    return out


def loop_examples(d: dict) -> list[dict]:
    """First Exp07 record (file order) whose false original was repaired, and the first whose correct original was
    harmed, according to the primary judge."""
    rules = (("repaired: original judged wrong, final output judged correct", False, True),
             ("harmed: original judged correct, final output judged wrong", True, False))
    out = []
    for name, before, after in rules:
        for r in d["loop"]:
            first, final = r["passes"][0]["input_text"], r["output_text"]
            if loop_judge(r, first)["correct"] == before and loop_judge(r, final)["correct"] == after:
                out.append({"outcome": name, "id": r["id"], "gold": gold(r["label"]), "original": first,
                            "output": final, "self_rating": r["passes"][-1]["self_accuracy"],
                            "passes": len(r["passes"]), "judge": loop_judge(r, final)})
                break
    return out


def exp08_example(d: dict) -> dict:
    """First annotated edit (dataset order) that the rigorous arm fully fixed at pass 1 but not at pass 4."""
    for p in d["passages"]:
        for err in p["errors"]:
            fix = {a: [judged(d["arms"][a][p["id"]], s)["fix"].get(str(err["id"])) for s in range(1, 5)] for a in ARMS}
            if fix["rigorous"][0] == 1.0 and fix["rigorous"][3] != 1.0:
                return {"passage": p, "error": err, "fix": fix,
                        "pass4": {a: {"text": text_at(d["arms"][a][p["id"]], 4),
                                      "score": judged(d["arms"][a][p["id"]], 4)["overall"]} for a in ARMS}}
    raise ValueError("no rigorous-arm regression in the Exp08 records")


def clean_control(d: dict) -> dict:
    """First passage without injected edits (dataset order): did the correctors leave correct text alone?"""
    p = next(p for p in d["passages"] if int(p["k"]) == 0)
    return {"passage": p, **{a: {"scores": [judged(d["arms"][a][p["id"]], s)["overall"] for s in range(5)],
                                 "words": [len(text_at(d["arms"][a][p["id"]], s).split()) for s in range(5)],
                                 "pass1": text_at(d["arms"][a][p["id"]], 1)} for a in ARMS}}


def diff_block(old: str, new: str) -> str:
    """Escaped word diff for README <details>; paragraph breaks become <br> so the HTML block stays unbroken."""
    return word_diff_html(old, new).replace("\n", "<br>")


def examples_md(d: dict) -> str:
    out = ["#### SciFact verdicts (Exp01–03): one claim in, one 0–100 accuracy score out",
           "",
           "Rule: the first claim in [`exp01/items.json`](reports/results/exp01/items.json) order for each outcome. "
           "A score ≥ 50 counts as SUPPORT; ✓/✗ compares that verdict with the gold label.",
           ""]
    rows = []
    for ex in scifact_examples(d):
        marks = [f"{fmt(ex['scores'][k], 0, scale=100)} {'✓' if ex['correct'][k] else '✗'}"
                 if ex["scores"][k] is not None else "no score ✗" for k in MAIN]
        rows.append([ex["outcome"], f"\"{cell(ex['claim'])}\" (`{ex['id']}`)", ex["gold"], *marks])
    out += [table(["outcome (selection rule)", "input claim", "gold label (ground truth)", "A baseline",
                   "B main method", "C −prompt", "D −search"], rows), ""]
    out += ["#### Correction loop (Exp07): claim in, text the loop calls accurate out", "",
            "Rule: the first record in [`loop_codex_search.jsonl`](reports/results/exp07_correction_codex/"
            "loop_codex_search.jsonl) for each outcome. The judge sees the gold evidence abstract; the loop does not.",
            ""]
    for ex in loop_examples(d):
        out += [table([f"{ex['outcome']} (`{ex['id']}`, gold: {ex['gold']})", "text"], [
            ["input claim", cell(ex["original"])],
            [f"loop output after {ex['passes']} pass{'es' if ex['passes'] > 1 else ''} (self-rated "
             f"{fmt(ex['self_rating'], 0)}% accurate)", cell(ex["output"])],
            ["judge (Haiku, gold evidence)", f"{'correct' if ex['judge']['correct'] else 'wrong'}: "
                                             f"{cell(ex['judge']['explanation'])}"]]), ""]
    ex, cc = exp08_example(d), clean_control(d)
    p, err = ex["passage"], ex["error"]
    out += ["#### Error injection (Exp08): corrupted passage in, corrected passage out", "",
            "Rule: the first annotated edit in [`dataset.jsonl`](benchmarks/ai_errors_v1/dataset.jsonl) order that "
            "the rigorous arm fully fixed at pass 1 but not at pass 4 (it illustrates the negative result), and the "
            "first clean control passage.", "",
            table(["", f"[{cell(p['title'])}]({p['url']}) ({p['source']}, {p['license']}), edit "
                       f"{err['id']}: {cell(err['error_type'])}"], [
                ["ground truth (original sentence)", cell(err["original_sentence"])],
                ["input (corrupted sentence)", cell(err["perturbed_sentence"])],
                ["injected false fact → true fact", f"{cell(err['false_fact'])} → {cell(err['true_fact'])}"],
                *[[f"judge fix score, {a} prompt, pass 1 → 2 → 3 → 4",
                   " → ".join("missing" if v is None else fmt(v, 1) for v in ex["fix"][a])] for a in ARMS]]),
            "", "<details><summary>Pass-4 passages compared with the original passage (word diff: "
                "<del>removed</del>, <ins>added</ins>)</summary>", ""]
    for a in ARMS:
        out += [f"<p><b>{a.capitalize()} prompt, pass 4</b> (judge score {fmt(ex['pass4'][a]['score'], 0)}/100):</p>",
                f"<blockquote>{diff_block(p['original'], ex['pass4'][a]['text'])}</blockquote>", ""]
    out += ["</details>", "",
            f"Clean control [{cell(cc['passage']['title'])}]({cc['passage']['url']}) (no injected edit): judge score "
            + "; ".join(f"{a} prompt {' → '.join(fmt(v, 0) for v in cc[a]['scores'])}, words "
                        f"{' → '.join(str(w) for w in cc[a]['words'])}" for a in ARMS)
            + " (before → pass 1 … pass 4).", "",
            "<details><summary>Clean control, pass 1 of the rigorous prompt compared with the original "
            "(word diff)</summary>", "",
            f"<blockquote>{diff_block(cc['passage']['original'], cc['rigorous']['pass1'])}</blockquote>", "",
            "</details>"]
    return "\n".join(out)


# ---------------------------------------------------------------- run matrix

def run_matrix(d: dict) -> str:
    s, c, e = d["scifact"]["systems"], d["exp07"], d["exp08"]
    edits = e["arms"]["rigorous"]["curve"][0]["fix"]["n_errors"]
    k0 = e["arms"]["rigorous"]["controls_k0"]["n"]
    lc, ac = d["loop_config"], d["arm_config"]
    rows = [
        ["[Exp00](reports/experiments/exp00_ai_texts.md)", "Do the presets run end to end and agree with an answer key?",
         "presets L0–L5, iteration, agents, subagents", "gpt-6-luna, claude-haiku-5-5", "AI-themed texts with planted "
         "errors ([answer key](docs/examples.md))", f"{sum(not k.startswith('_') for k in d['answer_key'])} keyed texts", "agreement with key (qualitative)",
         "functional check"],
        ["[Exp01](reports/experiments/exp01_scifact_baseline_vs_full.md)", "Does the full prompt + search beat a "
         "simple call?", "A vs B; A′ retest", "gpt-6-luna", "SciFact SUPPORT/CONTRADICT", str(s["B_full"]["n"]),
         "balanced accuracy", "pre-registered"],
        ["[Exp02](reports/experiments/exp02_search_ablation.md)", "Is the gain from search or from the prompt?",
         "C (minimal + search)", "gpt-6-luna", "same items", str(s["C_baseline_search"]["n"]), "balanced accuracy",
         "pre-registered"],
        ["[Exp03](reports/experiments/exp03_full_no_search.md)", "Does the prompt help without search?",
         "D (full, no search)", "gpt-6-luna", "same items", str(s["D_full_no_search"]["n"]), "balanced accuracy",
         "post hoc"],
        ["[Exp04](reports/experiments/exp04_codex_agent.md)", "Does an agent backend change verdicts?",
         "E (Codex agent)", "gpt-6-luna", "first items of the same set", str(s["E_codex_agent"]["n"]),
         "balanced accuracy", "post hoc"],
        ["[Exp05](reports/experiments/exp05_claude_agent.md)", "Same with Claude Code?", "F (Claude Code agent)",
         "claude-haiku-5-5", "same subset", str(s["F_claude_agent"]["n"]), "balanced accuracy, AUROC", "post hoc"],
        ["[Exp07](reports/experiments/exp07_correction_loop.md)", "Is text the loop calls accurate actually correct?",
         f"Codex loop, ≤ {lc['max_iterations']} passes, stop at ≥ {lc['accuracy_threshold']}%; Claude subagent loop "
         f"(exploratory, n = {c['claude']['n_items']})", "gpt-6-luna; judges Haiku, Luna", "SciFact claims + gold "
         "evidence abstracts", str(c["codex"]["n_items"]), "judge-correct share; self-label precision",
         "pre-registered"],
        ["[Exp08](reports/experiments/exp08_ai_error_bench.md)", "Do more correction passes help, and does the "
         "rigorous prompt help?", f"naive vs rigorous prompt, {ac['max_iterations']} forced passes",
         "gpt-6-luna; judges Haiku, Luna", f"Wikipedia/arXiv AI passages, {edits} injected edits, {k0} clean "
         f"controls", str(e["arms"]["rigorous"]["n"]), "reference-judge score 0–100; edit-fix score",
         "pre-registered"],
    ]
    return (table(["experiment", "question", "systems / arms", "models", "data", "n", "primary metric", "design"], rows)
            # the numbering skips 06: no experiment, record or report in the repository or its history carries it
            + "\n\nThere is no Exp06: the number was never assigned to an experiment.")


def readme_blocks(d: dict) -> dict[str, str]:
    return {"highlights": highlights_md(d), "scifact-table": scifact_table(d), "comparisons": comparisons_table(d),
            "exp07-table": exp07_table(d), "exp08-table": exp08_table(d), "examples": examples_md(d),
            "run-matrix": run_matrix(d)}


def apply_blocks(readme: str, blocks: dict[str, str]) -> str:
    """Replace the body of each named block; a missing marker is an error, so no block is silently dropped."""
    for name, body in blocks.items():
        pattern = re.compile(rf"(<!-- BEGIN generated:{re.escape(name)} -->).*?(<!-- END generated:"
                             rf"{re.escape(name)} -->)", re.S)
        if not pattern.search(readme):
            raise KeyError(f"README.md has no generated block {name!r}")
        # Blank lines around the body: GFM ends an HTML comment block at its line, so tables after it still render.
        readme = pattern.sub(lambda m: m.group(1) + "\n\n" + body + "\n\n" + m.group(2), readme)
    return readme


# ---------------------------------------------------------------- site/data.json (Pages site and Typst visuals)

def glossary_rows(md: str) -> list[dict]:
    """Rows of the `| term | in plain words | technical definition |` table in docs/glossary.md (single source)."""
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in md.splitlines()
            if line.startswith("|") and not line.startswith("|---")]
    return [{"term": t, "plain": p, "technical": x} for t, p, x in rows[1:]]


def site_data(d: dict) -> dict:
    sy, e = system_rows(d), d["exp08"]
    items = []
    for i, item in d["items"].items():
        scores = {r["id"]: d["preds"][r["key"]][i]["p_true"] for r in sy
                  if r["key"] in d["preds"] and i in d["preds"][r["key"]]}
        items.append({"id": i, "claim": item["text"], "gold": gold(item["label"]), "scores": scores,
                      "score_text": {k: "no score" if v is None else fmt(v, 0, scale=100) for k, v in scores.items()},
                      "correct": {k: metrics.predictions([item["label"]], [v])[0] == item["label"]
                                  for k, v in scores.items()}})
    loop = []
    for r in d["loop"]:
        first, final = r["passes"][0]["input_text"], r["output_text"]
        loop.append({"id": r["id"], "gold": gold(r["label"]), "original": first, "output": final,
                     "passes": len(r["passes"]), "self_rating": r["passes"][-1]["self_accuracy"],
                     "original_correct": loop_judge(r, first)["correct"], "output_correct": loop_judge(r, final)["correct"],
                     "explanation": loop_judge(r, final)["explanation"]})
    passages = []
    for p in d["passages"]:
        recs = {a: d["arms"][a][p["id"]] for a in ARMS}
        passages.append({
            "id": p["id"], "title": p["title"], "url": p["url"], "source": p["source"], "license": p["license"],
            "k": int(p["k"]), "original": p["original"], "corrupted_diff": word_diff_html(p["original"], p["perturbed"]),
            "errors": [{"id": err["id"], "type": err["error_type"], "original": err["original_sentence"],
                        "corrupted": err["perturbed_sentence"], "false_fact": err["false_fact"],
                        "true_fact": err["true_fact"],
                        "fix": {a: [judged(recs[a], s)["fix"].get(str(err["id"])) for s in range(5)] for a in ARMS}}
                       for err in p["errors"]],
            "passes": {a: [{"pass": s, "score": judged(recs[a], s)["overall"],
                            "words": len(text_at(recs[a], s).split()),
                            "diff": word_diff_html(p["original"], text_at(recs[a], s))} for s in range(5)]
                       for a in ARMS}})
    words, ex8 = exp08_words(d), exp08_example(d)
    letter = {k: ROLES[k][0] for k in MAIN}
    examples = {  # the README's example rows (same selection rules), compact enough for the poster
        "scifact": [{"outcome": ex["outcome"], "id": ex["id"], "claim": ex["claim"], "gold": ex["gold"],
                     "systems": [{"id": letter[k], "correct": ex["correct"][k],
                                  "score": None if ex["scores"][k] is None else fmt(ex["scores"][k], 0, scale=100)}
                                 for k in MAIN]} for ex in scifact_examples(d)],
        "loop": loop_examples(d),
        "exp08": {"passage": ex8["passage"]["id"], "title": ex8["passage"]["title"], "url": ex8["passage"]["url"],
                  "error": ex8["error"], "fix": ex8["fix"],
                  "fix_text": {a: " → ".join("missing" if v is None else fmt(v, 1) for v in ex8["fix"][a])
                               for a in ARMS}}}
    return {
        "note": "Generated by reports/scripts/build_readme_assets.py from reports/results/*.json and committed "
                "per-item records; do not edit by hand.",
        "highlights": highlights(d),
        "examples": examples,
        "scifact": {
            "systems": [{"id": r["id"], "key": r["key"], "role": r["role"].strip("*"), "setup": r["setup"],
                         "design": r["design"], "n": r["metrics"]["n"],
                         "balanced_accuracy": r["metrics"]["balanced_accuracy"],
                         "ci": r["metrics"]["accuracy_ci"] if r["balanced"] else None,
                         "auroc": r["metrics"]["auroc"], "brier": r["metrics"]["brier"],
                         "support_recall": r["metrics"]["SUPPORT_recall"],
                         "contradict_recall": r["metrics"]["CONTRADICT_recall"], "cost": r["cost"],
                         "label": f"{r['id']}: {r['setup']}",
                         "fmt": {m: "–" if r["metrics"][k] is None else fmt(r["metrics"][k])
                                 for m, k in (("balanced_accuracy", "balanced_accuracy"), ("auroc", "auroc"),
                                              ("brier", "brier"), ("support_recall", "SUPPORT_recall"),
                                              ("contradict_recall", "CONTRADICT_recall"))},
                         "ci_text": r["ci_text"], "cost_text": r["cost_text"],
                         "text": fmt(r["metrics"]["balanced_accuracy"]) + (f" {ci(*r['metrics']['accuracy_ci'])}"
                                                                           if r["balanced"] else "")}
                        for r in sy],
            "comparisons": [{"label": c["label"], "change": c["change"], "kind": c["kind"], "n": c["n"],
                             "delta": c["delta_balanced_accuracy"], "ci": c["ci95"], "mcnemar": c["mcnemar"],
                             "delta_auroc": c["delta_auroc"], "auroc_ci": c["auroc_ci95"],
                             "reading": arrow_of(*c["ci95"]),
                             "p_text": pval(c["mcnemar"]["pvalue"]),
                             "auroc_text": "" if c["delta_auroc"] is None else
                             f"{fmt(c['delta_auroc'], 3, True)} {ci(*c['auroc_ci95'], 3, True)}",
                             "text": f"{fmt(c['delta_balanced_accuracy'], 3, True)} {ci(*c['ci95'], 3, True)}"}
                            for c in comparison_rows(d)],
            "items": items},
        "exp07": {"summary": {k: d["exp07"]["codex"][k] for k in ("n_items", "H1_original_to_output",
                                                                  "H2_self_label_precision",
                                                                  "H3_first_correction_to_output",
                                                                  "self_labelled_share")},
                  "threshold": d["loop_config"]["accuracy_threshold"],
                  "trajectory": d["exp07"]["codex"]["trajectory"], "items": loop,
                  "table": [[str(t["k"]), str(t["n"]), "–" if t["judge_correct"] is None else pct(t["judge_correct"], 1),
                             "–" if t["self_accuracy_of_input"] is None else fmt(t["self_accuracy_of_input"], 1, scale=100),
                             str(t["n_self"])] for t in d["exp07"]["codex"]["trajectory"]],
                  "text": {"self": pct(d["exp07"]["codex"]["self_labelled_share"]),
                           "judge": pct(d["exp07"]["codex"]["H2_self_label_precision"]["precision"]),
                           "judge_ci": ci(*d["exp07"]["codex"]["H2_self_label_precision"]["ci95"], 0, scale=100),
                           "before": f"{d['exp07']['codex']['H1_original_to_output']['first_correct']}%"}},
        "exp08": {"curves": {a: e["arms"][a]["curve"] for a in ARMS},
                  "controls_k0": {a: e["arms"][a]["controls_k0"] for a in ARMS},
                  "fix_rate": {a: e["arms"][a]["fix_rate_pass4_vs_pass1"] for a in ARMS},
                  "reference_score": e["validity"]["haiku"]["original_mean_score"],
                  "words": words, "hedges": {a: d["posthoc"]["drift"][a]["hedge_words_by_pass"] for a in ARMS},
                  "passages": passages,
                  "table": [[a, str(c["pass"]), f"{fmt(c['score_mean'], 1)} {ci(*c['score_ci95'], 1)}",
                             "– (input)" if c["pass"] == 0 else f"{fmt(c['fix']['mean'], 3)} {ci(*c['fix']['ci95'], 3)}",
                             fmt(words[a][c["pass"]], 1), str(d["posthoc"]["drift"][a]["hedge_words_by_pass"][c["pass"]])]
                            for a in ARMS for c in e["arms"][a]["curve"]],
                  "fix_rate_text": {a: f"{fmt(e['arms'][a]['fix_rate_pass4_vs_pass1']['mean_first'], 3)} → "
                                       f"{fmt(e['arms'][a]['fix_rate_pass4_vs_pass1']['mean_second'], 3)}" for a in ARMS},
                  "text": {a: {"score": " → ".join(fmt(e["arms"][a]["curve"][s]["score_mean"], 1) for s in (0, 1, 4)),
                               "fix": " → ".join(fmt(e["arms"][a]["curve"][s]["fix"]["mean"], 2) for s in (1, 4))}
                           for a in ARMS}},
        "prompt": {"sections": d["n_sections"], "labels": len(d["options"]["verdict_labels"]),
                   "conditions": len(d["options"]["conditions"]), "scientists": len(d["options"]["scientists"])},
        "glossary": glossary_rows(d["glossary"]),
    }


# ---------------------------------------------------------------- figures (matplotlib) and visuals (Typst)

def _box(ax, x, y, w, h, title, body, color):
    """A rounded, colour-coded box with a bold title and a smaller body, as in ML-paper architecture figures."""
    from matplotlib.colors import to_rgba
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=to_rgba(color, 0.13), ec=color, lw=1.6))
    ax.text(x + w / 2, y + h - 0.14, title, ha="center", va="top", fontsize=10.5, weight="bold", color="#1b1b1b")
    ax.text(x + w / 2, y + h - 0.5, body, ha="center", va="top", fontsize=8.6, color="#333333", linespacing=1.4)


def _arrow(ax, start, end, rad=0.0, color="#555555", label="", style="-|>"):
    ax.annotate("", xy=end, xytext=start, arrowprops={"arrowstyle": style, "color": color, "lw": 1.4,
                                                       "connectionstyle": f"arc3,rad={rad}", "shrinkA": 2,
                                                       "shrinkB": 2})
    if label:
        ax.text((start[0] + end[0]) / 2, (start[1] + end[1]) / 2, label, ha="center", va="center", fontsize=8,
                color=color, bbox={"fc": "white", "ec": "none", "pad": 1})


def architecture(d: dict, data: dict) -> None:
    """docs/images/architecture.png: the fact-checking pipeline as run by pipeline.py (labels from the code)."""
    import matplotlib.pyplot as plt
    c = sf.COLORS  # the same fixed palette as the paper figures
    blue, orange, green, yellow, pink, dark = (c["A_baseline"], c["B_full"], c["C_baseline_search"],
                                               c["D_full_no_search"], c["E_codex_agent"], c["F_claude_agent"])
    fig, ax = plt.subplots(figsize=(16, 8.9))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 8.9)
    ax.axis("off")
    top, h = 4.9, 2.3
    steps = [(0.1, 1.7, "Input", "text to check\n(or the latest\ncorrected text)", dark),
             (2.05, 2.2, "Configuration", "preset L0–L5\n+ per-step settings\n(UI widgets or\nCLI --set)", dark),
             (4.6, 2.15, "① extract", "optional: one call lists\nself-contained claims\n(Claimify-inspired)", blue),
             (7.1, 2.35, "② check", "whole text · per claim ·\none subagent per claim\nAPI call or agent,\n"
                                    "± web search", orange),
             (9.8, 2.15, "③ perspective", "optional: one call or\nsubagent per scientist", green),
             (12.3, 1.85, "④ synthesize", "merge per claim,\nthen one report +\ncorrected text", yellow),
             (14.5, 1.45, "Output", "accuracy % and\nconfidence %\nlabels, conditions\ncorrected text\nissues", dark)]
    for x, w, title, body, color in steps:
        _box(ax, x, top, w, h, title, body, color)
    for (x1, w1, *_), (x2, *_) in zip(steps, steps[1:]):
        _arrow(ax, (x1 + w1, top + h / 2), (x2, top + h / 2))
    # The loop arc runs above the step row and its label above the arc, so neither covers a step title.
    _arrow(ax, (15.2, top + h), (8.3, top + h), rad=0.3, color=orange)
    ax.text(11.75, 8.5, "iterate: re-check the corrected text until every claim reaches the threshold, a fixed "
            "point, the pass limit, the budget check or Stop", ha="center", fontsize=8.8, color=orange)
    p = data["prompt"]
    _box(ax, 0.1, 3.0, 5.8, 1.5, "Prompt builder (prompts.py)",
         f"{p['sections']} toggleable sections · {p['labels']} verdict labels\n{p['conditions']} scored conditions"
         f" · {p['scientists']} scientists · JSON summary contract", blue)
    _arrow(ax, (5.6, 4.5), (5.6, top), color=blue)  # prompts feed every step; drawn into the first one
    _box(ax, 10.4, 3.3, 5.55, 1.2, "⑤ repair", "only when an answer has no usable JSON summary", pink)
    _arrow(ax, (13.2, top), (13.2, 4.5), color=pink)
    _box(ax, 0.1, 1.75, 15.85, 0.95, "context.RunContext.call: the only path to a model",
         "", dark)
    ax.text(8.0, 2.05, "logs the full prompt and output · writes runs/<id>/calls/ artifacts · appends the spend "
            "ledger and runs soft budget checks · honours Stop", ha="center", fontsize=8.6, color="#333333")
    _arrow(ax, (8.3, top), (8.3, 2.7), color="#777777")  # one arrow stands for every step's model call
    ax.text(8.45, 3.75, "every model call\nof every step", fontsize=8.6, color="#555555", va="center")
    backends = [("OpenAI Responses API", "+ hosted web_search"), ("Anthropic Messages API", "+ web_search tool"),
                ("Codex CLI agent", "codex exec --json, roles"), ("Claude Code agent", "claude -p, --agents")]
    for i, (title, body) in enumerate(backends):
        _box(ax, 0.1 + i * 4.0, 0.1, 3.85, 1.25, title, body, [blue, orange, green, yellow][i])
        _arrow(ax, (2.0 + i * 4.0, 1.75), (2.0 + i * 4.0, 1.35))
    fig.savefig(IMAGES / "architecture.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def evaluation_design(d: dict) -> None:
    """docs/images/evaluation_design.png: what goes in, what is compared and what the ground truth is, per experiment."""
    import matplotlib.pyplot as plt
    c, e, lc, ac = sf.COLORS, d["exp08"], d["loop_config"], d["arm_config"]
    n_sf, n_loop, n_pass = d["scifact"]["systems"]["B_full"]["n"], d["exp07"]["codex"]["n_items"], e["arms"]["rigorous"]["n"]
    lanes = [("Exp01–05 verdicts", c["A_baseline"],
              [f"{n_sf} balanced SciFact claims\n(SUPPORT / CONTRADICT)", "systems A–F:\nprompt × search × backend",
               "0–100 accuracy score;\n≥ 50 means SUPPORT", "vs gold label: balanced accuracy,\nAUROC, paired bootstrap,"
                                                              "\nexact McNemar"]),
             ("Exp07 correction loop", c["B_full"],
              [f"{n_loop} SciFact claims", f"Codex agent + search, re-check\nuntil ≥ {lc['accuracy_threshold']}% "
                                           f"(≤ {lc['max_iterations']} passes)",
               "text the loop\nrates accurate", "LLM judge with the gold\nevidence abstract: correct?\n"
                                                 "(vs the loop's own label)"]),
             ("Exp08 error injection", c["C_baseline_search"],
              [f"{n_pass} AI-research passages\n+ 0–5 injected edits each", f"naive vs rigorous prompt,\n"
                                                                             f"{ac['max_iterations']} forced passes",
               "text after\neach pass", "LLM judge vs the original\npassage: 0–100 score and\nfix 1 / 0.5 / 0 per edit"])]
    fig, ax = plt.subplots(figsize=(16, 5.3))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 5.3)
    ax.axis("off")
    for row, (name, color, boxes) in enumerate(lanes):
        y = 3.6 - row * 1.75
        ax.text(0.1, y + 0.65, name, fontsize=11, weight="bold", color=color, va="center")
        for i, body in enumerate(boxes):
            x = 2.6 + i * 3.4
            _box(ax, x, y, 3.0, 1.35, ["input", "systems compared", "output", "ground truth and metric"][i], body,
                 color)
            if i:
                _arrow(ax, (x - 0.4, y + 0.68), (x, y + 0.68))
    fig.savefig(IMAGES / "evaluation_design.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def visuals() -> None:
    """Compile the Typst visual summaries; they read site/data.json, so their numbers match the README."""
    import typst  # dependency group `paper`
    for name, formats in (("x_post", ("png",)), ("poster", ("png", "pdf"))):
        for f in formats:
            typst.compile(VISUALS / f"{name}.typ", output=IMAGES / f"{name}.{f}", root=ROOT, format=f, ppi=100)


def assemble_site(out: Path) -> None:
    """The deployable Pages folder: page, data, README images, paper figures and PDFs (no duplicate in git)."""
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(SITE, out)
    shutil.copytree(IMAGES, out / "images")
    shutil.copytree(ROOT / "reports" / "figures", out / "figures", ignore=shutil.ignore_patterns("*.pdf"))
    shutil.copy2(ROOT / "reports" / "paper" / "paper.pdf", out / "paper.pdf")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 if README.md or site/data.json is stale")
    ap.add_argument("--no-figures", action="store_true", help="skip the PNG/PDF figures and Typst visuals")
    ap.add_argument("--site", type=Path, help="also assemble the Pages site into this folder")
    args = ap.parse_args()
    d = load()
    data = site_data(d)
    old_readme = README.read_text(encoding="utf-8")
    new_readme = apply_blocks(old_readme, readme_blocks(d))
    new_data = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    old_data = SITE_DATA.read_text(encoding="utf-8") if SITE_DATA.exists() else ""
    if args.check:
        stale = [str(p.relative_to(ROOT)) for p, old, new in ((README, old_readme, new_readme),
                                                              (SITE_DATA, old_data, new_data)) if old != new]
        if stale:
            sys.exit(f"stale: {', '.join(stale)}; run reports/scripts/build_readme_assets.py")
        print("README.md and site/data.json match the results files")
    else:
        README.write_text(new_readme, encoding="utf-8", newline="\n")  # .gitattributes keeps text files LF
        SITE.mkdir(exist_ok=True)
        SITE_DATA.write_text(new_data, encoding="utf-8", newline="\n")
        if not args.no_figures:
            architecture(d, data)
            evaluation_design(d)
            visuals()
        print("wrote README.md blocks, site/data.json" + ("" if args.no_figures else ", docs/images figures"))
    if args.site:
        assemble_site(args.site)
        print(f"assembled the Pages site in {args.site}")


if __name__ == "__main__":
    main()
