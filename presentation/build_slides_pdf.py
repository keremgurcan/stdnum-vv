"""Build an offline 16:9 PDF of the slide deck.

    python presentation/build_slides_pdf.py

Why: the deck lives online, and a lecture room may have no internet. This
renders the same slide sources (presentation/slides/) into a PDF you can open
full screen from the laptop. Speaker notes are left out; they are in
SEN4015_presentation_script.pdf.

Requires: pip install playwright, and Chrome or Edge installed.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
SLIDES = HERE / "slides"
OUT = HERE / "SEN4015_stdnum-vv_slides.pdf"

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8">
{links}
<style>
  html, body {{ margin: 0; padding: 0; background: #fff; }}
  section {{
    width: 1920px; height: 1080px; box-sizing: border-box;
    overflow: hidden; page-break-after: always; break-after: page;
  }}
  section:last-of-type {{ page-break-after: auto; break-after: auto; }}
  aside {{ display: none; }}
{css}
</style></head><body>
{body}
</body></html>"""


def browser_path() -> str | None:
    for candidate in (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ):
        if Path(candidate).exists():
            return candidate
    return shutil.which("google-chrome") or shutil.which("chromium")


def build_html() -> str:
    deck = json.loads((SLIDES / "deck.json").read_text(encoding="utf-8"))
    links = "\n".join(
        f'<link rel="stylesheet" href="{face["href"]}">'
        for face in deck["faces"].values()
        if "href" in face
    )
    body = "\n".join(
        (SLIDES / f"{slide_id}.html").read_text(encoding="utf-8")
        for slide_id in deck["order"]
    )
    css = (SLIDES / "deck.css").read_text(encoding="utf-8")
    return PAGE.format(links=links, css=css, body=body)


def main() -> None:
    tmp = SLIDES / "_all.html"
    tmp.write_text(build_html(), encoding="utf-8")
    try:
        with sync_playwright() as play:
            browser = play.chromium.launch(executable_path=browser_path())
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            page.goto(tmp.as_uri(), wait_until="networkidle")
            page.wait_for_timeout(1200)  # let the web fonts settle
            page.pdf(
                path=str(OUT),
                width="1920px",
                height="1080px",
                print_background=True,
                margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
            )
            browser.close()
    finally:
        tmp.unlink(missing_ok=True)
    print(f"slides PDF written: {OUT}")


if __name__ == "__main__":
    main()
