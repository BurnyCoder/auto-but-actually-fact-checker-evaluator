"""Rebuild every derived statistic, README table, figure, summary image, site data file and the paper in one command.

Local purpose: run, in dependency order, the four analysis scripts (each rewrites its derived JSON and figures from the
committed per-item records), then build_readme_assets.py (README blocks, site/data.json, architecture and
evaluation-design diagrams, X image, poster), then compile reports/paper/paper.typ with Typst.
Global context: no step calls a model; the inputs are the frozen datasets, cached model responses and judge records in
reports/results/ and benchmarks/. Review `git diff` afterwards: the numbers must not change, while PDF and PNG bytes
can vary with the platform's fonts and library versions (docs/reproduction.md). exp08_posthoc.py marks per-pass
timing and cost unavailable when the referenced local runs/ artifacts are missing.
Usage: uv run --locked --group paper python reports/scripts/rebuild_all.py
Sources: subprocess.run(check=True) https://docs.python.org/3/library/subprocess.html#subprocess.run ; typst-py
compile(input, output=, root=) https://github.com/messense/typst-py
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "reports" / "scripts"
# Order matters: build_readme_assets.py reads the JSON the four analyses write.
STEPS = ("analyze_scifact.py", "analyze_correction.py", "analyze_ai_errors.py", "exp08_posthoc.py",
         "build_readme_assets.py")


def main() -> None:
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}  # the scripts print U+2212 and ×; Windows consoles default to cp1252
    for script in STEPS:
        print(f"== {script}", flush=True)
        subprocess.run([sys.executable, str(SCRIPTS / script)], cwd=ROOT, env=env, check=True)
    import typst  # paper dependency group

    print("== reports/paper/paper.typ", flush=True)
    typst.compile(str(ROOT / "reports" / "paper" / "paper.typ"), output=str(ROOT / "reports" / "paper" / "paper.pdf"),
                  root=str(ROOT))
    print("rebuilt; review `git diff` (numbers must not change; image and PDF bytes may)")


if __name__ == "__main__":
    main()
