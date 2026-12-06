"""Screenshots of the Gradio UI for README.md using offline fixtures or an explicitly selected live run.

Local: starts the real app in this process (`ui.launch(block=False)`), drives it with headless Playwright like a
user would (pick an example text, pick a preset, Load preset, Run fact-check) in a fullscreen 1920x1080 window and
waits for the run to finish. It then saves PNGs to docs/images/: app.png is the whole page with the Overview tab open
and its empty border trimmed; the example_*.png files show only the text-and-results column with another tab open.
demo.gif strings together the visible window at each of those user steps (scaled to 1200 px wide), so the README shows
the same run as an animation.
Global context: the run goes through pipeline.run_fact_check and RunContext.call like any UI run, so its prompt and
output are logged in full. --offline substitutes marked synthetic responses in an isolated .cache directory;
without it the run can incur variable API charges subject to soft budget checks.
Usage: uv run --group docs python docs/scripts/take_screenshots.py --offline [--channel msedge]
(without --channel, run `uv run --group docs playwright install chromium` once).
Sources: Playwright screenshots https://playwright.dev/python/docs/screenshots ; locators
https://playwright.dev/python/docs/locators ; installed Edge/Chrome via `channel`
https://playwright.dev/python/docs/browsers#google-chrome--microsoft-edge ; Gradio launch(prevent_thread_lock)
https://www.gradio.app/docs/gradio/blocks#blocks-launch ; elem_id
https://www.gradio.app/guides/custom-CSS-and-JS ("The elem_id and elem_classes Arguments") ; Pillow GIF writing
(save_all, append_images, per-frame duration, loop=0)
https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html#saving
"""

import argparse
import io
import logging
import re

from offline_ui import configure_offline

from PIL import Image, ImageChops  # Pillow, installed with gradio
from playwright.sync_api import expect, sync_playwright

from auto_fact_checker import spend
from auto_fact_checker.config import ROOT, get_settings
from auto_fact_checker.logs import setup_logging
from auto_fact_checker.ui import launch

log = logging.getLogger("afc.screenshots")
FINISHED = re.compile(r"^(done|stopped|error) run ")  # render_html.status_html text: "done run <id> iteration 1 …"


def pick(page, combobox: str, option: str) -> None:
    """Choose a Gradio Dropdown option by clicking, so its `.input` event fires as for a user."""
    page.get_by_role("combobox", name=combobox).click()
    page.get_by_role("option", name=option, exact=True).click()


def trim(path, margin: int = 16) -> None:
    """Cut the empty page background (the top-left pixel's colour) around the content, keeping `margin` px.
    Pillow recipe: https://stackoverflow.com/questions/10615901/trim-whitespace-using-pil ;
    https://pillow.readthedocs.io/en/stable/reference/ImageChops.html#PIL.ImageChops.difference"""
    im = Image.open(path).convert("RGB")
    left, top, right, bottom = ImageChops.difference(im, Image.new("RGB", im.size, im.getpixel((0, 0)))).getbbox()
    im.crop((max(left - margin, 0), max(top - margin, 0), min(right + margin, im.width),
             min(bottom + margin, im.height))).save(path)


def save(page, path, tab: str, whole_page: bool = False, max_height: int | None = None) -> None:
    """Open `tab`, then save the whole page with its empty border trimmed, or only the text-and-results column
    `#afc-io` cut to max_height px."""
    page.get_by_role("tab", name=tab, exact=True).click()
    page.wait_for_timeout(1000)  # a tab's content renders on first open; measuring earlier gives an empty column
    page.evaluate("window.scrollTo(0, 0)")  # bounding_box() is viewport-relative; at scroll 0 it is page-relative
    if whole_page:
        page.screenshot(path=path, full_page=True)
        trim(path)
    else:
        box = page.locator("#afc-io").bounding_box()
        box["height"] = min(box["height"], max_height or box["height"])
        page.screenshot(path=path, full_page=True, clip=box)  # full_page so the clip may extend below the viewport
    log.info("Saved %s", path)


def frame(page, frames: list, seconds: float, width: int = 1200) -> None:
    """Append the visible window, scaled to `width` px, to `frames`; demo.gif shows it for `seconds`."""
    im = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
    frames.append((im.resize((width, round(im.height * width / im.width)), Image.Resampling.LANCZOS),
                   round(seconds * 1000)))


def save_gif(frames: list, path) -> None:
    """Write an endlessly looping GIF; Pillow builds one adaptive palette per frame from the RGB images."""
    images = [im for im, _ in frames]
    images[0].save(path, save_all=True, append_images=images[1:], duration=[ms for _, ms in frames], loop=0,
                   optimize=True)
    log.info("Saved %s (%d frames)", path, len(images))


def verify_offline_controls(page) -> None:
    """Exercise continuation, cooperative Stop and HTML escaping through real browser clicks with the offline
    backend."""
    page.get_by_role("button", name="One more iteration", exact=True).click()
    page.get_by_text(re.compile(r"^done run .*iteration 2 ")).wait_for(timeout=30_000)
    page.get_by_label("Text to fact-check").fill("OFFLINE_STOP_TEST: wait for the Stop button.")
    page.get_by_role("button", name="Run fact-check", exact=True).click()
    page.get_by_text(re.compile(r"^running run ")).wait_for(timeout=30_000)
    page.get_by_role("button", name="Stop", exact=True).click()
    page.get_by_text(re.compile(r"^stopped run ")).wait_for(timeout=30_000)
    # Model text with markup and template syntax must appear literally in the Overview (render_html.esc).
    page.get_by_label("Text to fact-check").fill("OFFLINE_HOSTILE_TEST: model markup must render as text.")
    page.get_by_role("button", name="Run fact-check", exact=True).click()
    page.get_by_text(FINISHED).first.wait_for(timeout=30_000)
    page.get_by_role("tab", name="Overview", exact=True).click()
    expect(page.locator(".afc-claim").first).to_contain_text("{{ text }} ${1+1} <b>not bold</b>")
    if page.locator(".afc-overview img, .afc-overview b").count() or page.title() == "injected":
        raise RuntimeError("Model-provided markup was rendered as HTML")
    log.info("Offline browser verification passed: One more iteration, final stopped status, escaped markup")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--example", default="ai_research", help="examples/<name>.md")
    p.add_argument("--preset", default="L1_single_call_search", help="configs/presets/<name>.json")
    p.add_argument("--channel", default=None, help="installed browser, e.g. msedge or chrome (default: bundled)")
    p.add_argument("--port", type=int, default=7861, help="7860 is left free for a running `afc ui`")
    p.add_argument("--timeout", type=int, default=900, help="seconds to wait for the run to finish")
    p.add_argument("--out", default=str(ROOT / "docs" / "images"))
    p.add_argument("--offline", action="store_true", help="use visibly marked synthetic responses; no paid calls")
    args = p.parse_args()
    s = configure_offline() if args.offline else get_settings()
    setup_logging(s.logs_dir)
    log.info("Billed spend before: $%.4f of $%.2f", spend.total_billed(s.ledger), s.spend_limit_usd)
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    demo = launch(port=args.port, inbrowser=False, block=False)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=args.channel)
            page = browser.new_page(viewport={"width": 1920, "height": 1080}, color_scheme="light")  # fullscreen 1080p
            page.goto(f"http://127.0.0.1:{args.port}/")
            frames: list = []  # (image, milliseconds) for demo.gif, one per user step
            page.get_by_label("Text to fact-check").wait_for()
            frame(page, frames, 1.5)
            pick(page, "Load an example text", args.example)
            # example.input filled the box; the first event after a cold start can take longer than the 5 s default
            expect(page.get_by_label("Text to fact-check")).not_to_have_value("", timeout=30_000)
            frame(page, frames, 2)
            pick(page, "Preset (fills every setting below)", args.preset)
            page.get_by_role("button", name="Load preset").click()
            page.wait_for_timeout(2000)  # Gradio keeps a stream open (no "networkidle"); the preset event takes <1 s
            frame(page, frames, 2)
            page.get_by_role("button", name="Run fact-check").click()
            page.wait_for_timeout(300)
            frame(page, frames, 1)  # running state (an offline run may already be done)
            status = page.get_by_text(FINISHED).first
            status.wait_for(timeout=args.timeout * 1000)
            log.info("Run finished: %s", status.inner_text())
            if not status.inner_text().startswith("done"):
                raise RuntimeError(f"Run did not finish cleanly: {status.inner_text()}")
            save(page, out / "app.png", tab="Overview", whole_page=True)  # README's first image: output + settings
            frame(page, frames, 3.5)
            for tab in ("Claims", "Labels"):
                page.get_by_role("tab", name=tab, exact=True).click()
                page.wait_for_timeout(1000)
                frame(page, frames, 2.5)
            save(page, out / "example_corrected.png", tab="Corrected text")
            frame(page, frames, 3)
            save(page, out / "example_report.png", tab="Report", max_height=1600)
            frame(page, frames, 3)
            save_gif(frames, out / "demo.gif")
            if args.offline:
                verify_offline_controls(page)  # Synthetic backend only: these extra checks never incur charges.
            browser.close()
    finally:
        demo.close()
    log.info("Billed spend after: $%.4f", spend.total_billed(s.ledger))


if __name__ == "__main__":
    main()
