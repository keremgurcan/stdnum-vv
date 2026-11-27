# Part 3 report - proposed structure and where the evidence is

Title: **Verification and Validation of python-stdnum: Turkish Identity, Tax and IBAN Validators**

The course's sample TOC is extended with project-specific subsections. The right-hand
column shows which artefact provides the content. Write the text in your own words.
The course AI policy requires that the V&V approach, the test design and the analysis
reflect your own understanding, so check every number by re-running the commands in
README.md.

| Section | Content | Evidence / artefact |
|---|---|---|
| **1 Introduction** | | |
| 1.1 Purpose | Why identifier validation matters (KYC, e-invoice, banking); why this library (widely used, real logic) | - |
| 1.2 System under test | python-stdnum 2.2, commit 52d3162; 4 modules, 119 statements, 28 branches | README.md, `coverage report` |
| **2 Validation** | | |
| 2.1 Objectives and scope of the software | What each validator must accept/reject; out of scope: `check_kps` (online NVI service) | module docstrings |
| 2.2 Specifications used as the reference | NVI TCKN rule, GIB VKN rule, ISO 13616-1, ISO 7064, SWIFT registry | `tests/oracles.py` header |
| 2.3 Fitness for purpose: error-detection analysis | Substitution 100 % for all; transposition TCKN ≈ 90 %, VKN ≈ 96 %, IBAN 100 % | `reports/error_detection.json`, ED-01..03 |
| 2.4 Software life cycle | Upstream process: Git, doctests, 100 % coverage gate in setup.cfg, tox | upstream repo |
| **3 Verification** | | |
| 3.1 Formal verification | Theorems 1-6 (formula equivalence, even last digit, transposition iff \|a-b\|=5, 02..98 range) | `docs/FORMAL_VERIFICATION.md` |
| 3.2 Test strategy and justification | Why each technique fits a pure-function, checksum-heavy library | this table + `pytest.ini` markers |
| 3.3 Test environment | Windows 11, Python 3.13.2, pinned tool versions | `requirements.txt` |
| **4 Test cases and results** | | `docs/TEST_CASES.md` (186 cases) |
| 4.1 Functional: EP, BVA, decision table | 83 cases | `test_*_functional.py` |
| 4.2 Structural: branch, MC/DC, loops | 26 cases; 100 % statement + branch | `test_structural.py`, `reports/coverage/` |
| 4.3 Property-based and differential testing | 25 properties, incl. differential tests on near-valid inputs vs. independent oracle | `test_property.py` |
| 4.4 Combinatorial (pairwise) testing | 21 pairwise cases instead of 768 | `test_combinatorial.py` |
| 4.5 Regression testing | upstream doctests + 1150-input behaviour snapshot (detects *change*, not correctness: the snapshot was recorded from 2.2 and so contains INC-01..06 as baseline) | `test_regression.py` |
| 4.6 Test adequacy: mutation analysis | 148 mutants (1 incompetent: crashes at import), 146/147 = 99.3 % killed; per technique: functional 98.6 %, structural 91.8 %, property 91.8 % | `reports/mutation_*.md` |
| **5 Test incidents** | | `docs/INCIDENTS.md` |
| 5.1 Resolved incidents | R-01..R-05 (defects in our own tests, tools and proposed fix) | |
| 5.2 Unresolved incidents | INC-01..INC-06 | `tests/test_known_defects.py` |
| **6 Recommendations** | Fixes for INC-01/02 (2-line patch), `\Z` in isdigits, ASCII-only mod97, `tr.iban` module, docstring fix; process: add property tests upstream | INCIDENTS.md "Recommended fix", verified patch `docs/upstream_iban_fix.patch`, issue `docs/UPSTREAM_ISSUE.md` |
| Appendix | Student AI Declaration, test catalogue, how to reproduce | |

## Discussion points worth making

* **Coverage is not enough.** Functional tests alone already reached 97 % branch coverage,
  and 100 % branch coverage did not reveal INC-01/INC-02. The differential oracle and the
  reading of the specification did.
* **The tests and tools themselves needed V&V.** R-01, R-02 and R-04 were mistakes in our own
  artefacts, found by measurement, Hypothesis and a plausibility check.
* **Masked defects.** INC-03/INC-04 are real at unit level but unreachable through the public
  API of the modules tested, so they matter less. This is the difference between a fault
  and a failure.

## Part 1 (tools review, separate PDF) - topics that connect to this project

pytest / doctest, coverage.py (branch), Hypothesis (property-based), mutation tools
(mutmut, cosmic-ray, PIT, Stryker), combinatorial generators (PICT, ACTS, allpairspy),
static analysis (mypy, flake8, Pyright, SonarQube), symbolic execution / fuzzing
(KLEE, CrossHair, Atheris, AFL), model checkers (SPIN, TLA+), CI (GitHub Actions, tox).

## Part 4 (video, ≤ 5 min per member) - suggested split for up to 5 members

1. SUT, scope and specifications (2.1-2.2)
2. Functional + combinatorial testing (4.1, 4.4)
3. Structural testing + mutation analysis (4.2, 4.6)
4. Formal verification + property/differential testing (3.1, 4.3)
5. Incidents and recommendations, with a live demo of INC-01 (5, 6)
