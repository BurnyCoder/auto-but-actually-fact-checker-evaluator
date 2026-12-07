// NeurIPS-style A0 portrait poster of the paper (PNG for the README, PDF for printing).
// Local: three columns: motivation, contributions and system; evaluation design and verdict results; correction
// results, headline findings, limitations and next steps. Global context: numbers come from /site/data.json
// (written by reports/scripts/build_readme_assets.py from reports/results/*.json) and the figures are the paper's
// reports/figures/*.png and the generated diagrams, so the poster cannot drift from the README and the paper.
// Sources: Typst page sizes https://typst.app/docs/reference/layout/page/#parameters-paper ; json()
// https://typst.app/docs/reference/data-loading/json/ ; table() https://typst.app/docs/reference/model/table/

#let d = json("/site/data.json")
#let blue = rgb("#2a78d6")
#let orange = rgb("#eb6834")
#let green = rgb("#1baf7a")
#let grey = rgb("#5f5f5f")
#let good = rgb("#1b8f5a")
#let bad = rgb("#c4362c")

#set page(paper: "a0", margin: (x: 1.6cm, y: 1.4cm), fill: white)
#set text(font: ("Segoe UI", "Arial", "Liberation Sans", "DejaVu Sans"), size: 27pt, fill: rgb("#1b1b1b"))
#set par(leading: 0.55em, justify: false)
#set list(indent: 0.4em, body-indent: 0.5em, spacing: 0.7em)

#let section(title, color, body) = block(width: 100%, inset: 22pt, radius: 14pt, stroke: 3pt + color,
  fill: color.lighten(94%), below: 24pt)[#text(size: 36pt, weight: "bold", fill: color.darken(15%))[#title] #v(8pt) #body]

#block(width: 100%, inset: (x: 30pt, y: 26pt), radius: 16pt, fill: blue.darken(25%), below: 26pt)[
  #set text(fill: white)
  #text(size: 66pt, weight: "bold")[Search and prompt length in LLM fact-checking: SciFact and correction experiments] \
  #v(6pt)
  #text(size: 32pt)[Libor "Burny" Burian · Hypercurious Lab · December 2026 · github.com/BurnyCoder/auto-but-actually-fact-checker-evaluator]
]

#grid(columns: (1fr, 1fr, 1fr), gutter: 26pt,
  // ---------------------------------------------------------------- column 1
  [
    #section([Motivation], blue)[
      LLM fact-checkers split text into claims, retrieve evidence and verify each claim (SAFE, FActScore, FacTool, VeriScore). Practitioners add long "be rigorous" prompts listing failure modes, epistemic stances and exemplary scientists. Such prompts bundle many interventions, and "iterate until accurate" loops trust the model's own rating as a stopping signal, although intrinsic self-correction without external feedback often fails (Huang et al. 2024).

      *Questions.* Does the rigorous prompt improve verdicts beyond web search? Is text the loop labels accurate correct? Do more correction passes help?
    ]
    #section([Contributions], blue)[
      + Every component of a long rigorous prompt is a switch; the execution strategy (API call or agent, subagents, per-claim and per-persona calls, iteration) is configurable per pipeline step.
      + A pre-registered paired evaluation that separates the prompt's effect from web search's, with a paired retest.
      + Two pre-registered tests of iterative self-correction: against gold evidence, and on a new benchmark of AI-research passages with annotated injected edits, scored pass by pass.
      No claim of literature-wide novelty is made.
    ]
    #section([System], blue)[
      #image("/docs/images/architecture.png", width: 100%)
      #d.prompt.sections toggleable prompt sections, #d.prompt.labels verdict labels, #d.prompt.conditions evaluative conditions scored 0–100 with confidence, #d.prompt.scientists scientist personas. The JSON summary contract requests accuracy and confidence per claim, a corrected claim, a corrected text and an issue list. Every model call goes through one logged, budget-checked path.
    ]
    #section([Limitations and next steps], grey)[
      #set text(size: 23pt)
      - Mostly one model (gpt-6-luna) at low effort; agent arms E and F have n = #d.scifact.systems.at(4).n and are post hoc.
      - SciFact claims are short; label and condition scores and confidences were not validated against humans.
      - LLM judges; injected edits and judge flags were checked by an AI agent, not human experts.
      - Next: human validation and calibration, noninferiority margins, more models and repeated runs, a larger human-checked Exp08.
    ]
  ],
  // ---------------------------------------------------------------- column 2
  [
    #section([Evaluation design], orange)[
      #image("/docs/images/evaluation_design.png", width: 100%)
      Interventions are compared on the same items: paired bootstrap intervals and exact McNemar tests for verdicts, Wilcoxon tests for judge scores. Hypotheses, metrics, tests and falsification criteria were committed before each pre-registered experiment's data; post hoc arms are labelled.
    ]
    #section([Verdicts on SciFact (Exp01–05)], orange)[
      #image("/reports/figures/fig1_balanced_accuracy.png", width: 100%)
      #set text(size: 22pt)
      #table(columns: (auto, 1.3fr, 1.25fr, 0.9fr), inset: 8pt, stroke: 0.6pt + grey,
        table.header([*Δ*], [*what changes*], [*Δ balanced accuracy [95% CI]*], [*reading*]),
        ..d.scifact.comparisons.map(c => (c.label, c.change + " (" + c.kind + ")", c.text,
          text(fill: if c.reading.starts-with("▲") { good } else if c.reading.starts-with("▼") { bad } else { grey })[#c.reading])).flatten())
      #set text(size: 27pt)
      Search improved verdicts; the rigorous prompt added no detectable verdict gain with or without search. A non-significant difference is not evidence of equivalence.
    ]
    #section([Concrete examples: input → output → ground truth], orange)[
      #set text(size: 21pt)
      SciFact claims (first claim in file order per outcome); score = model's 0–100 accuracy rating, ≥ 50 means SUPPORT.
      #table(columns: (1fr, auto, auto, auto, auto, auto), inset: 7pt, stroke: 0.6pt + grey,
        table.header([*input claim*], [*gold*], [*A*], [*B*], [*C*], [*D*]),
        ..d.examples.scifact.map(ex => (["#ex.claim"], ex.gold, ..ex.systems.map(s =>
          text(fill: if s.correct { good } else { bad })[#if s.score == none [–] else [#s.score] #if s.correct [✓] else [✗]]))).flatten())
      #v(6pt)
      *Exp08 injected edit* (#d.examples.exp08.title, #d.examples.exp08.error.error_type) \
      #text(fill: good)[ground truth:] "#d.examples.exp08.error.original_sentence" \
      #text(fill: bad)[input:] "#d.examples.exp08.error.perturbed_sentence" \
      judge fix score, pass 1 → 2 → 3 → 4: naive #d.examples.exp08.fix_text.naive; rigorous #text(fill: bad)[#d.examples.exp08.fix_text.rigorous] (first edit the rigorous arm fixed at pass 1 but not at pass 4)
    ]
  ],
  // ---------------------------------------------------------------- column 3
  [
    #section([Correction loop (Exp07)], green)[
      #image("/reports/figures/fig3_correction_loop.png", width: 100%)
      #text(size: 46pt, weight: "bold", fill: bad)[#d.exp07.text.self] self-rated ≥ #d.exp07.threshold% accurate #h(14pt)
      #text(size: 46pt, weight: "bold", fill: good)[#d.exp07.text.judge] judged correct #d.exp07.text.judge_ci \
      Correct before any correction: #d.exp07.text.before (n = #d.exp07.summary.n_items SciFact claims, Haiku judge with the gold evidence abstract).
    ]
    #section([More passes (Exp08)], green)[
      #image("/reports/figures/fig4_ai_errors_passes.png", width: 100%)
      Judge score, corrupted → pass 1 → pass 4: naive #d.exp08.text.naive.score; rigorous #d.exp08.text.rigorous.score. Weighted edit-fix score pass 1 → 4: naive #d.exp08.text.naive.fix; rigorous #text(fill: bad)[#d.exp08.text.rigorous.fix] (#d.exp08.passages.len() passages).
    ]
    #section([Findings], grey)[
      #for h in d.highlights [
        #text(fill: if h.worked { good } else { bad }, weight: "bold")[#if h.worked [✓] else [✗] #h.title] #text(size: 20pt)[#h.detail] \
        #v(4pt)
      ]
    ]
  ],
)
