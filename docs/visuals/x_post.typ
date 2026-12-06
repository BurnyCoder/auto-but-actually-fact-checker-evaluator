// One-image summary of the project for an X/Twitter post (1600 × 900 px at 100 ppi).
// Local: lays out the method diagram, the verdict result with its intervals, the two correction results and the
// headline findings. Global context: every number is read from /site/data.json, which
// reports/scripts/build_readme_assets.py writes from reports/results/*.json, so this image, the README and the
// results page always agree; the same script compiles this file to docs/images/x_post.png.
// Sources: Typst json() https://typst.app/docs/reference/data-loading/json/ ; place() and line()
// https://typst.app/docs/reference/layout/place/ , https://typst.app/docs/reference/visualize/line/

#let d = json("/site/data.json")
#let blue = rgb("#2a78d6")
#let orange = rgb("#eb6834")
#let green = rgb("#1baf7a")
#let yellow = rgb("#eda100")
#let grey = rgb("#6b6b6b")
#let good = rgb("#1b8f5a")
#let bad = rgb("#c4362c")
#let colors = (A: blue, B: orange, C: green, D: yellow, R: grey)

#set page(width: 16in, height: 9in, margin: (x: 0.45in, y: 0.38in), fill: white)
#set text(font: ("Segoe UI", "Arial", "Liberation Sans", "DejaVu Sans"), size: 15pt, fill: rgb("#1b1b1b"))
#set par(leading: 0.5em)

#let card(title, color, body) = block(width: 100%, inset: 12pt, radius: 8pt, stroke: 1.5pt + color,
  fill: color.lighten(92%))[#text(weight: "bold", size: 17pt, fill: color.darken(15%))[#title] #v(4pt) #body]

// Dot-and-whisker chart of balanced accuracy with 95% Wilson intervals; the axis starts at 0.4, so dots, not bars.
#let short = (A: "baseline", B: "main method", C: "B − prompt", D: "B − search †", R: "random control")
#let verdicts() = {
  let rows = d.scifact.systems.filter(s => s.id in short.keys())
  let (lo, hi, w, label-w, row-h) = (0.4, 1.0, 150pt, 105pt, 24pt)
  let x(v) = label-w + (v - lo) / (hi - lo) * w
  block(width: 100%, height: rows.len() * row-h + 26pt, {
    place(dx: x(0.5), dy: 0pt, line(start: (0pt, 0pt), end: (0pt, rows.len() * row-h), stroke: (paint: grey, dash: "dashed")))
    for (i, s) in rows.enumerate() {
      let y = i * row-h + row-h / 2
      let c = colors.at(s.id)
      place(dx: 0pt, dy: y - 8pt, text(size: 12pt)[*#s.id* #text(fill: grey)[#short.at(s.id)]])
      place(dx: x(s.ci.at(0)), dy: y, line(start: (0pt, 0pt), end: ((s.ci.at(1) - s.ci.at(0)) / (hi - lo) * w, 0pt), stroke: 3pt + c))
      place(dx: x(s.balanced_accuracy) - 6pt, dy: y - 6pt, circle(radius: 6pt, fill: c))
      place(dx: label-w + w + 8pt, dy: y - 8pt, text(size: 11pt, fill: grey)[#s.text])
    }
    for t in (0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0) {
      place(dx: x(t) - 8pt, dy: rows.len() * row-h + 6pt, text(size: 10pt, fill: grey)[#str(t)])
    }
  })
}

#text(size: 28pt, weight: "bold")[Does a long "rigorous" prompt make an LLM a better fact-checker?] #text(size: 15pt, fill: grey)[And can a loop that stops when the model says "accurate" be trusted? Mostly pre-registered tests (post hoc: †) with gpt-6-luna · Auto Fact-Checker · Libor "Burny" Burian, Hypercurious Lab]
#v(6pt)

#grid(columns: (1fr, 1.3fr, 0.95fr), gutter: 14pt,
  card([Method: the prompt as switches], blue)[
    #image("/docs/images/architecture.png", width: 100%)
    #text(size: 13pt)[#d.prompt.sections prompt sections, #d.prompt.labels verdict labels, #d.prompt.conditions scored conditions and #d.prompt.scientists scientists are toggles; each pipeline step runs as one API call or a Codex / Claude Code agent with subagents, with or without web search.]
  ],
  card([Verdicts: search helps; no prompt gain seen], orange)[
    #text(size: 13pt)[Balanced accuracy on #d.scifact.systems.at(0).n balanced SciFact claims, 95% Wilson CI; † post hoc]
    #verdicts()
    #for c in d.scifact.comparisons.slice(0, 3) [
      #text(size: 13pt)[*#c.label* (#c.change): #c.text #h(4pt) #text(fill: if c.reading.starts-with("▲") { good } else { grey })[#c.reading]] \
    ]
  ],
  stack(spacing: 14pt,
    card([The loop's "accurate" is not verification], bad)[
      #grid(columns: (1fr, 1fr), gutter: 8pt,
        align(center)[#text(size: 40pt, weight: "bold", fill: bad)[#d.exp07.text.self] \ #text(size: 12pt)[of final answers self-rated ≥ #d.exp07.threshold% accurate]],
        align(center)[#text(size: 40pt, weight: "bold", fill: good)[#d.exp07.text.judge] \ #text(size: 12pt)[judged correct against gold evidence #d.exp07.text.judge_ci]])
      #text(size: 12pt)[Exp07, #d.exp07.summary.n_items claims; correct before correction: #d.exp07.text.before.]
    ],
    card([More passes: no gain detected; rigorous passes erode fixes], green)[
      #text(size: 13pt)[Exp08 judge score, corrupted → pass 1 → pass 4:] \
      #text(size: 14pt)[naive prompt #d.exp08.text.naive.score] \
      #text(size: 14pt)[rigorous prompt #d.exp08.text.rigorous.score] \
      #text(size: 13pt)[edit-fix score pass 1 → 4: naive #d.exp08.text.naive.fix, rigorous #text(fill: bad)[#d.exp08.text.rigorous.fix]]
    ]))

#v(6pt)
#grid(columns: (1fr, 1fr, 1fr), column-gutter: 14pt, row-gutter: 4pt,
  ..d.highlights.map(h => text(size: 13pt)[#text(fill: if h.worked { good } else { bad }, weight: "bold")[#if h.worked [✓] else [✗]] #h.title]))
#v(4pt)
#text(size: 11.5pt, fill: grey)[Limits: mostly one model (gpt-6-luna) at low effort; short SciFact claims and #d.exp08.passages.len() AI-research passages; LLM judges; post hoc arms are exploratory. Code, data and paper: github.com/BurnyCoder/auto-but-actually-fact-checker-evaluator]
