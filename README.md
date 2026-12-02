# stdnum-vv: Testing the T.C. Kimlik No, Tax Number and IBAN Validators of python-stdnum

[![tests](https://github.com/keremgurcan/stdnum-vv/actions/workflows/tests.yml/badge.svg)](https://github.com/keremgurcan/stdnum-vv/actions/workflows/tests.yml)

SEN4015 Advanced Programming with Python – term project of
Kerem Gürcan and Abdullabek Atajanov (instructor: Derya Bodur).

**System under test:** [python-stdnum](https://github.com/arthurdejong/python-stdnum)
**2.2** – the validators for Turkish and banking identifiers:

| Module | Identifier |
|---|---|
| `stdnum.tr.tckimlik` | T.C. Kimlik No (Turkish personal ID, 11 digits) |
| `stdnum.tr.vkn` | Vergi Kimlik Numarası (Turkish tax ID, 10 digits) |
| `stdnum.iban` | International Bank Account Number (ISO 13616) |
| `stdnum.iso7064.mod_97_10` | ISO 7064 MOD 97-10 checksum used by IBAN |

The project consists of two parts:

1. **`stdnum_vv`** – our own Python package and command-line tool:
   independent specification oracles with step-by-step explanations,
   checksum error-detection analysis, an AST-based mutation-testing engine,
   a registry of reproducible defects and a test-data generator.
2. **`tests/`** – a 249-case test suite that applies functional, structural,
   property-based, differential, combinatorial, regression and mutation
   testing to python-stdnum.

It found two real defects in python-stdnum (IBANs such as
`TRLY0006100519786457841326` and `TR00…` are accepted) and a verified
two-line fix (`docs/upstream_iban_fix.patch`).

## Quick start (Python 3.11+)

```powershell
git clone https://github.com/keremgurcan/stdnum-vv.git
cd stdnum-vv
python -m venv .venv
.venv\Scripts\activate            # Linux / macOS: source .venv/bin/activate
pip install -r requirements.txt   # installs python-stdnum 2.2, stdnum_vv and the test tools
python -m pytest                  # 249 test cases, about 1 minute
python -m stdnum_vv check TRLY0006100519786457841326
```

All commands below assume the virtual environment is **activated**. Without it,
`python -m stdnum_vv` fails with `No module named stdnum_vv`.

`upstream/` contains an unmodified copy of python-stdnum 2.2 (commit `52d3162`,
LGPL-2.1, © Arthur de Jong). It is the system under test, not our code; it is
included so that the project runs offline and the mutation engine can read its
source files.

## Command-line tool

```powershell
# validate numbers with python-stdnum AND the specification, step by step
python -m stdnum_vv check 17291716060 4540536920 "TR33 0006 1005 1978 6457 8413 26"
python -m stdnum_vv check TRLY0006100519786457841326      # -> DISAGREEMENT, INC-01

# reproduce every defect found in python-stdnum (live status)
python -m stdnum_vv incidents

# generate valid test numbers from the specifications
python -m stdnum_vv generate tckn -n 5 --seed 1

# how many typing errors does each checksum detect?
python -m stdnum_vv analyze --sample 1000 --json reports/error_detection.json

# mutation testing of python-stdnum against our test suite (~1.5 min)
python -m stdnum_vv mutate                       # all tests
python -m stdnum_vv mutate --select functional   # score one technique
```

## Tests

```powershell
python -m pytest                       # everything (~1 min)
python -m pytest -m functional         # or structural, property, combinatorial,
                                       # regression, analysis, known_defect, tooling
python -m pytest --cov=stdnum_vv --cov=stdnum.tr --cov=stdnum.iban `
    --cov=stdnum.iso7064.mod_97_10 --cov-branch --cov-report=term-missing
$env:HYPOTHESIS_PROFILE = "thorough"; python -m pytest -m property   # 5000 examples
python -m ruff check stdnum_vv tests tools; python -m mypy stdnum_vv --strict
python tools/export_test_cases.py      # test-case catalogue -> docs/TEST_CASES.md
python tools/make_snapshot.py          # regenerate the regression baseline
```

## Repository layout

```
stdnum_vv/                 our package (python -m stdnum_vv)
  oracles.py                 independent checkers -> Verdict(valid, rule, steps)
  detection.py               substitution / transposition error-detection analysis
  incidents.py               executable registry of the defects found
  cli.py, __main__.py        command-line interface
  mutation/
    operators.py             AST mutation operators (AOR, ROR, LCR, UOD, CRP, SDL)
    runner.py                runs the suite per mutant, scores, writes the report
tests/
  test_*_functional.py       black-box: equivalence partitioning, BVA, decision table
  test_structural.py         white-box: branch, MC/DC, loop coverage
  test_property.py           property-based + differential testing (Hypothesis)
  test_combinatorial.py      pairwise testing of IBAN notations (allpairspy)
  test_error_detection.py    exhaustive checksum error-detection analysis
  test_regression.py         upstream doctests + behaviour snapshot
  test_known_defects.py      open incidents, xfail(strict=True)
  test_toolkit_*.py          unit / end-to-end tests of stdnum_vv itself
tools/                     snapshot + test-case catalogue generators
docs/                      incidents, formal proofs, upstream issue + patch
reports/                   generated results (coverage, mutation, error detection)
report/                    final report (HTML source + PDF, pdf.py)
presentation/              10-minute talk: slide deck link + printable script
```

`./upstream` is never modified; mutants are injected at import time by
`tests/conftest.py`.
