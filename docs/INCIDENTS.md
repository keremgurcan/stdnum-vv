# Test Incident Reports

System under test: **python-stdnum 2.2** (tag `2.2`, commit `52d3162`), Python 3.13.2, Windows 11.
Every incident has an executable reproduction in `tests/test_known_defects.py`
(marked `xfail(strict=True)`).

Severity scale: **High** = accepts clearly malformed data, **Medium** = accepts
data forbidden by the standard, **Low** = latent / masked defect,
**Observation** = documentation or design issue.

| ID | Title | Module | Severity | Found by | Status |
|---|---|---|---|---|---|
| INC-01 | Letters accepted in the IBAN check-digit field | `stdnum.iban` | High | Exploratory / code review | Open (unresolved) |
| INC-02 | IBAN check digits 00, 01, 99 accepted | `stdnum.iban` | Medium | Differential testing vs. oracle | Open (unresolved) |
| INC-03 | MOD 97-10 accepts non-ASCII Unicode digits | `stdnum.iso7064.mod_97_10` | Low (masked) | Exploratory testing | Open (unresolved) |
| INC-04 | `isdigits()` accepts a trailing newline | `stdnum.util` | Low (masked) | Code review (regex) | Open (unresolved) |
| INC-05 | Turkish IBAN reserved digit not validated | `stdnum.iban` (no `tr.iban`) | Low / enhancement | Specification review | Open (unresolved) |
| INC-06 | `compact()` docstring promises separator removal | `stdnum.tr.tckimlik`, `stdnum.tr.vkn` | Observation | Functional testing (EP) | Open (unresolved) |
| R-01 | Own test oracle: wrong transposition hypothesis (positions 1-9) | test suite | - | Error-detection analysis | Resolved |
| R-02 | Own property P3 too strong for letters (MOD 97-10 letter -> digit) | test suite | - | Hypothesis counter-example | Resolved |
| R-03 | Own test data: unknown-country IBAN without valid checksum | test suite | - | Functional test run | Resolved |
| R-04 | Own mutation runner: mutant index misaligned, docstrings mutated | mutation/mutate.py | - | Implausible survivors | Resolved |
| R-05 | Own fix for INC-01/02 broke upstream test for #84 (`'0001'` -> InvalidComponent) | proposed patch | - | Regression suite (upstream doctests) | Resolved |

---

## INC-01 - Letters accepted in the IBAN check-digit field

* **Input:** `TRLY0006100519786457841326`
* **Expected (ISO 13616-1):** positions 3-4 of an IBAN are two numeric check digits -> `InvalidFormat`.
* **Actual:** `iban.validate()` returns the number as **valid**. For this BBAN 19 different
  two-character alphanumeric check fields (`C7`, `LY`, `MV`, ...) pass.
* **Root cause:** `iban.validate()` checks the country code (`number[:2]`) and the BBAN
  structure (`number[4:]`) but never checks that `number[2:4]` is numeric. MOD 97-10 maps
  letters to 10..35, so ~1/97 of random letter pairs satisfy the checksum.
* **Impact:** an application that trusts `is_valid()` stores IBANs that every bank will reject.
* **Recommended fix:**
  ```python
  if not isdigits(number[2:4]):
      raise InvalidFormat()
  ```
* **Verified patch:** `docs/upstream_iban_fix.patch` fixes INC-01 and INC-02 together. Our 7
  incident tests then pass. Upstream's full suite also passes with it: 405 passed, 100 % branch
  coverage. The patch applies to 2.2 and to master 7ddf2ed. Issue draft: `docs/UPSTREAM_ISSUE.md`.

## INC-02 - IBAN check digits 00, 01 and 99 accepted

* **Input:** `TR002092209500438690125807` (correct check digits are `97`)
* **Expected:** ISO 13616-1 check digits lie in **02..98** (they are computed as
  `98 - (N mod 97)`, see docs/FORMAL_VERIFICATION.md, Theorem 4) -> reject.
* **Actual:** accepted. Because 97 = 0, 98 = 1 and 99 = 2 (mod 97), the aliases 00, 01 and 99
  give the same remainder as 97, 98 and 02.
* **How found:** the Hypothesis differential test comparing stdnum with the independent
  oracle (`tests/oracles.py`) over the full check-digit range.
* **Recommended fix:** `if not 2 <= int(number[2:4]) <= 98: raise InvalidChecksum()`
  (after the INC-01 check).

## INC-03 - MOD 97-10 accepts non-ASCII Unicode digits

* **Input:** `mod_97_10.validate('٩٩٩٩١٢٣٤٥٦٧٨٩٠١٢١٤١٤٩٠')` (Arabic-Indic digits)
* **Expected:** `InvalidFormat` - the library deliberately avoids `str.isdigit()` for this
  reason (comment in `util.isdigits`).
* **Actual:** returns the non-ASCII string as valid; `int(x, 36)` accepts any Unicode
  decimal digit.
* **Masking:** `iban.validate()` is protected by the `[0-9]` BBAN regex
  (`test_inc02_masked_at_iban_level`), but other callers of `mod_97_10` are not.
* **Recommended fix:** restrict `_to_base10` to `0-9A-Za-z` (e.g. a regex pre-check).

## INC-04 - `util.isdigits()` accepts a trailing newline

* **Input:** `isdigits('123\n')` -> `True`
* **Root cause:** `re.compile(r'^[0-9]+$')`; in Python `$` also matches before a final
  newline. `\Z` (or `re.fullmatch`) is required.
* **Masking:** `compact()` in tckimlik / vkn strips whitespace first, so it is not reachable
  through these modules (`test_inc03_masked_by_compact`). It is a latent defect for any
  module that calls `isdigits()` on unstripped input.
* **Recommended fix:** `_digits_re = re.compile(r'^[0-9]+\Z')`.

## INC-05 - Turkish IBAN reserved digit not validated

* **Input:** a TR IBAN whose 11th character (6th BBAN digit) is `7`, with a correct checksum.
* **Expected:** the Turkish IBAN layout is `TRkk BBBBB R AAAAAAAAAAAAAAAA` where `R` is a
  reserved digit currently always `0`.
* **Actual:** accepted; stdnum only applies the generic registry structure `5!n1!n16!c` and
  has no `stdnum/tr/iban.py` country module (BE, ES, ME, NO have one).
* **Recommendation:** add a `tr.iban` module (reserved digit, bank-code list from TCMB/BKM).
  *Verify the reserved-digit rule against the current SWIFT IBAN Registry before reporting
  upstream.*

## INC-06 - `compact()` docstring vs. behaviour (observation)

* **Input:** `tckimlik.validate('172 917 160 60')`, `vkn.validate('454 053 6920')`
* **Docstring:** "strips the number of any valid separators and removes surrounding whitespace".
* **Actual:** `InvalidFormat`; only outer whitespace is removed. Most other stdnum modules
  (e.g. `iban.compact`) remove `' -.'`.
* **Recommendation:** either strip spaces/dashes or correct the docstring.

---

## Resolved incidents (defects in our own test artefacts)

* **R-01** - The first version of `test_tckn_error_detection` assumed undetectable
  transpositions only inside digits 1-9. The measurement found undetected 9/10 swaps;
  the derivation was extended (Theorem 3) and the test now asserts the exact
  *if-and-only-if* condition.
* **R-02** - Property P3 originally substituted letters too; Hypothesis produced
  `TR44459687BS3R000000000000` -> `...BS36...` (R -> 6) which stays valid. This is a
  limitation of ISO 7064 (a letter expands to two digits), now documented as OBS-01 and the
  property restricted to digit -> digit.
* **R-03** - `IBAN-EP-17` used an unknown-country IBAN with an arbitrary checksum, so the
  checksum error was raised before the country lookup. Fixed by computing valid check digits.
* **R-04** - The first mutation run reported 85 % with implausible survivors such as
  `raise InvalidChecksum() -> pass` (explicitly checked by TCKN-EP-10). Root cause: the
  docstring skip-list was computed on a different copy of the AST than the one being
  counted, so mutant indices were shifted and the last mutants of every module were
  identical to the original. Fixed, and the runner now refuses any mutant whose source
  equals the original. Lesson: the test tooling itself must be verified.
* **R-05** - The first version of the INC-01/02 fix ran the new check before the country
  lookup. Upstream's regression doctest for issue #84 (`iban.validate('0001')` must raise
  `InvalidComponent`) then failed, because `InvalidChecksum` was raised first. Fix: the check
  was moved after the lookup. Lesson: a fix needs regression testing too. We checked the
  patch without modifying `./upstream`, by loading it through the mutant-injection hook
  (`STDNUM_MUTANT_MODULE=stdnum.iban`).
