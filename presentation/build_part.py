"""Build a one-page sheet with only one speaker's lines.

    python presentation/build_part.py Kerem
    python presentation/build_part.py Abdullabek

The lines are read from the speaker notes in presentation/slides/, so this
sheet can never drift from the deck or from the full script.

Requires: pip install playwright, and Chrome or Edge installed.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
SLIDES = HERE / "slides"

TITLES = {
    "cover": "Açılış", "problem": "Can we trust it?", "built": "What we built",
    "oracle": "We wrote the rules twice", "demo": "Live demo",
    "testing": "249 test cases", "mutation": "We broke it on purpose",
    "results": "Coverage is not enough", "defects": "Two defects, and a fix",
    "end": "What we learned",
}

CSS = """
@page { size: A4; margin: 12mm 12mm; }
body { font-family: "Segoe UI", Calibri, Arial, sans-serif; font-size: 9.6pt;
       line-height: 1.38; color: #1b1f24; }
h1 { font-size: 17pt; margin: 0 0 1pt; color: #1A365D; }
.sub { color: #4A5568; font-size: 9pt; margin-bottom: 9pt; }
.slide { margin: 0 0 8pt; padding-left: 9pt; border-left: 3px solid %(accent)s;
         page-break-inside: avoid; }
.head { font-weight: 700; color: #1A365D; font-size: 10pt; margin-bottom: 1pt; }
.clock { display: inline-block; background: %(accent)s; color: #fff; font-weight: 700;
         font-size: 8.5pt; border-radius: 8pt; padding: 0 6pt; margin-right: 6pt;
         font-variant-numeric: tabular-nums; }
.anchor { background: #FFF8E1; border: 1px solid #E8D48B; border-radius: 3pt;
          padding: 2pt 6pt; font-size: 8.8pt; margin: 2pt 0 3pt; }
p.l { margin: 0 0 2.5pt; }
.box { background: #F4F6F8; border: 1px solid #E2E8F0; border-radius: 5pt;
       padding: 6pt 9pt; margin: 6pt 0; page-break-inside: avoid; }
.warn { background: #FFF5F5; border-color: #FEB2B2; }
.small { font-size: 8.6pt; color: #4A5568; }
code { font-family: Consolas, monospace; font-size: 8.8pt; background: #EDF0F2; padding: 0 2px; }
"""

ANCHORS = {
    "cover": "We tested a library, and we found two real bugs.",
    "problem": "Nobody sees a wrong “valid” that day. The bank sees it three months later.",
    "built": "Five parts, about one thousand lines of our own code.",
    "oracle": "If they disagree, one of them is wrong.",
    "demo": "L and Y are letters. The standard says those two must be digits.",
    "testing": "Each technique finds a different kind of problem.",
    "mutation": "We break the library on purpose, and check if our tests notice.",
    "results": "Coverage says the line ran. It does not say the answer was checked.",
    "defects": "We did not only report them. We wrote the fix — two lines.",
    "end": "Coverage is necessary, but it is not enough.",
}

DEMO_BOX = """
<div class="box warn">
<p><b>Demo — 3:15, slayt 5.</b> Terminal zaten <code>[Enter] to run</code> ekranında bekliyor olacak.</p>
<p class="small">
<b>1.</b> Alt+Tab → PowerShell &nbsp;·&nbsp;
<b>2.</b> komutu göster &nbsp;·&nbsp;
<b>3.</b> ENTER &nbsp;·&nbsp;
<b>4.</b> üstteki <code>[TCKN]</code> bloğu &nbsp;·&nbsp;
<b>5.</b> alttaki <code>VALID</code> &nbsp;·&nbsp;
<b>6.</b> <code>DISAGREEMENT</code> satırı, 2 sn sus &nbsp;·&nbsp;
<b>7.</b> Alt+Tab → slayt<br>
Enter'a <b>bir daha basma</b> (sonraki demoya geçer). Hata çıkarsa slayt 5'teki görüntüden anlat.</p>
</div>
"""


def speaker_parts(who: str) -> list[dict]:
    deck = json.loads((SLIDES / "deck.json").read_text(encoding="utf-8"))
    out = []
    for number, sid in enumerate(deck["order"], 1):
        raw = (SLIDES / f"{sid}.html").read_text(encoding="utf-8")
        aside = re.search(r"<aside>(.*?)</aside>", raw, re.S).group(1).strip()
        lines = [x.strip() for x in aside.split("\n") if x.strip()]
        head = lines[0]
        if not head.upper().startswith(who.upper()):
            continue
        start = re.search(r"starts at (\d+:\d\d)", head)
        out.append({
            "n": number, "id": sid, "title": TITLES.get(sid, sid),
            "start": start.group(1) if start else "",
            "meta": head.split("—", 1)[1].strip() if "—" in head else "",
            "lines": lines[1:],
        })
    return out


def build_html(who: str, parts: list[dict]) -> str:
    accent = "#2B6CB0" if who.lower() == "kerem" else "#B7791F"
    first, last = parts[0], parts[-1]
    body = [
        f"<h1>{html.escape(who)} — senin bölümün</h1>",
        f'<p class="sub">stdnum-vv · SEN4015 · slayt {first["n"]}–{last["n"]} · '
        f'{first["start"]} → yaklaşık {"4:40" if who.lower() == "kerem" else "9:45"}'
        " &nbsp;·&nbsp; Her satır bir cümle. Sarı kutuyu ezberle, gerisi gelir.</p>",
    ]
    for part in parts:
        body.append('<div class="slide">')
        body.append(
            f'<p class="head"><span class="clock">{part["start"]}</span>'
            f'Slayt {part["n"]} — {html.escape(part["title"])} '
            f'<span class="small">({html.escape(part["meta"])})</span></p>'
        )
        if part["id"] in ANCHORS:
            body.append(f'<div class="anchor">⚑ {html.escape(ANCHORS[part["id"]])}</div>')
        for line in part["lines"]:
            body.append(f'<p class="l">{html.escape(line)}</p>')
        body.append("</div>")
        if part["id"] == "demo":
            body.append(DEMO_BOX)
    return (
        '<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">'
        f"<title>{html.escape(who)} — bölümü</title>"
        f"<style>{CSS % {'accent': accent}}</style></head><body>"
        + "\n".join(body)
        + "</body></html>"
    )


def browser_path() -> str | None:
    for candidate in (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ):
        if Path(candidate).exists():
            return candidate
    return shutil.which("google-chrome") or shutil.which("chromium")


def main() -> None:
    who = sys.argv[1] if len(sys.argv) > 1 else "Kerem"
    parts = speaker_parts(who)
    if not parts:
        raise SystemExit(f"no slides found for {who!r} (try Kerem or Abdullabek)")
    tmp = HERE / f"_part_{who.lower()}.html"
    tmp.write_text(build_html(who, parts), encoding="utf-8")
    out = HERE / f"SEN4015_bolum_{who.lower()}.pdf"
    footer = (
        '<div style="font-size:8px;width:100%;text-align:center;color:#718096;'
        f'font-family:Segoe UI">{who} · stdnum-vv · sayfa '
        '<span class="pageNumber"></span> / <span class="totalPages"></span></div>'
    )
    try:
        with sync_playwright() as play:
            browser = play.chromium.launch(executable_path=browser_path())
            page = browser.new_page()
            page.goto(tmp.as_uri(), wait_until="networkidle")
            page.pdf(path=str(out), format="A4", print_background=True,
                     display_header_footer=True, header_template="<span></span>",
                     footer_template=footer,
                     margin={"top": "12mm", "bottom": "12mm", "left": "12mm", "right": "12mm"})
            browser.close()
    finally:
        tmp.unlink(missing_ok=True)
    print(f"{who}: slides {[p['n'] for p in parts]} -> {out}")


if __name__ == "__main__":
    main()
