# Presentation (SEN4015, 10 minutes, two speakers)

| File | What it is |
|---|---|
| `SEN4015_sunum_akis_kagidi.pdf` | **Start here on the day.** Step by step: setup, clock marks per slide, the demo, what to do if it breaks. In Turkish. |
| `SEN4015_presentation_script.pdf` | What to say, line by line, split between the two speakers. |
| `SEN4015_bolum_kerem.pdf` | Kerem's lines only (slides 1–5), with the demo steps. |
| `SEN4015_bolum_abdullabek.pdf` | Abdullabek's lines only (slides 6–10). |
| `SEN4015_stdnum-vv_slides.pdf` | The ten slides as an offline file, in case the room has no internet. |
| `demo.ps1` | The live demo, one step at a time. Press Enter between steps. |
| `build_part.py` | Rebuilds the two per-speaker sheets from the slide notes: `python presentation/build_part.py Kerem`. |
| `slides/` | Slide sources. Rebuild the slide PDF with `python presentation/build_slides_pdf.py`. |
| `runsheet.html`, `script.html` | Sources of the two documents above (`pdf_runsheet.py`, `pdf.py`). |

**Slide deck:** https://claude.ai/artifact/VeRb58XZkuRmP8Xtev18Mc
Ten slides. The same script is in the speaker notes of every slide, so it is also
visible in presenter view. Download it as PowerPoint or PDF from the share menu and
keep a copy on the laptop in case there is no internet in the room.

**Running order** — Kerem: slides 1–5 (the problem, what we built, the live demo).
Abdullabek: slides 6–10 (how we tested, the results, the defects).

## The live demo

From the project root. The script uses `.venv` itself, so the virtual environment
does not have to be active:

Double-click **`start-demo.bat`** in the project root (or the *stdnum-vv DEMO*
shortcut on the Desktop) and the demo opens ready to go, whatever folder you
are in. From a terminal, `cd` into the project first:

```powershell
.\presentation\demo.ps1            # all five steps, Enter between each
.\presentation\demo.ps1 -Only 3    # one step only
.\presentation\demo.ps1 -NoPause   # rehearse without the pauses
```

| # | Step | Runs in | Use it |
|---|---|---|---|
| 1 | `check` — the bug in one command | 0.3 s | **During the talk, slide 5.** This is the whole story in one screen. |
| 2 | `incidents` — all six defects, reproduced live | 0.3 s | If asked “are the other bugs real too?” |
| 3 | `pytest -m "not analysis"` — 233 pass, 12 xfail | 8 s | If asked to see the tests run. |
| 4 | `mutate` — 36 mutants of the VKN module | 19 s | If asked how the mutation engine works. |
| 5 | `analyze` — error-detection rates | 2 s | If asked why the T.C. Kimlik No misses some swaps. |

Only **step 1** belongs in the ten minutes. Keep steps 2–5 for the question round.
The full suite (`python -m pytest`, 249 cases) takes 29 s and the full mutation run
(`python -m stdnum_vv mutate`) takes about 90 s — too slow to run live, so quote the
numbers from the report instead.

**If anything goes wrong**, do not debug in front of the room: the same output is on
slide 5 and in `report/report.html`. Say what the command would print and move on.

## Checklist before you present

- [ ] `.\presentation\demo.ps1 -NoPause` runs end to end on the laptop you will use.
- [ ] Terminal font size raised so the back row can read it (Ctrl + Shift + `+`).
- [ ] Deck downloaded as PDF or PowerPoint onto the laptop.
- [ ] Script PDF printed, or open on a phone.
- [ ] Rehearsed once out loud with a timer; aim for 9 minutes.
