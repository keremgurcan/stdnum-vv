"""Builds the printable presentation script from presentation/runsheet.html.

    python presentation/pdf_runsheet.py

Requires: pip install playwright, and Chrome or Edge installed. Alternative:
open report.html in Chrome, press Ctrl+P and choose "Save as PDF" with
background graphics on (the page-number footer is then missing).
"""

from __future__ import annotations

import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

KLASOR = Path(__file__).resolve().parent
GIRDI = KLASOR / "runsheet.html"
CIKTI = KLASOR / "SEN4015_sunum_akis_kagidi.pdf"
ALTBILGI = (
    '<div style="font-size:8px;width:100%;text-align:center;color:#718096;'
    'font-family:Segoe UI">SEN4015 · stdnum-vv sunum akış kağıdı · sayfa '
    '<span class="pageNumber"></span> / <span class="totalPages"></span></div>'
)


def browser_path() -> str | None:
    adaylar = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    for aday in adaylar:
        if Path(aday).exists():
            return aday
    return shutil.which("google-chrome") or shutil.which("chromium")


def main() -> None:
    with sync_playwright() as p:
        tarayici = p.chromium.launch(executable_path=browser_path())
        sayfa = tarayici.new_page()
        sayfa.goto(GIRDI.as_uri(), wait_until="networkidle")
        sayfa.pdf(
            path=str(CIKTI), format="A4", print_background=True,
            display_header_footer=True, header_template="<span></span>",
            footer_template=ALTBILGI,
            margin={"top": "18mm", "bottom": "18mm", "left": "18mm", "right": "18mm"},
        )
        tarayici.close()
    print(f"PDF written: {CIKTI}")


if __name__ == "__main__":
    main()
