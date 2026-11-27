"""Regression tests.

1. Upstream doctests of the modules under test (the project's own tests,
   including hundreds of real-world numbers collected by the maintainer).
2. Behaviour snapshot: every input in tests/data/regression_snapshot.json
   must produce exactly the recorded outcome (valid / exception type).
   Re-run these after upgrading python-stdnum to detect behaviour changes.
"""

import doctest
import json
from pathlib import Path

import pytest
from stdnum import iban
from stdnum.iso7064 import mod_97_10
from stdnum.tr import tckimlik, vkn

pytestmark = pytest.mark.regression

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = json.loads((Path(__file__).parent / 'data' / 'regression_snapshot.json')
                      .read_text(encoding='utf-8'))
MODULES = {'tckimlik': tckimlik, 'vkn': vkn, 'iban': iban}
FLAGS = doctest.NORMALIZE_WHITESPACE | doctest.IGNORE_EXCEPTION_DETAIL


@pytest.mark.parametrize('filename', [
    'test_tr_tckimlik.doctest', 'test_tr_vkn.doctest', 'test_iban.doctest'])
def test_upstream_doctest_files(filename, monkeypatch):
    monkeypatch.chdir(ROOT / 'upstream')
    result = doctest.testfile(str(ROOT / 'upstream' / 'tests' / filename),
                              module_relative=False, optionflags=FLAGS)
    assert result.failed == 0 and result.attempted > 0


@pytest.mark.parametrize('module', [tckimlik, vkn, iban, mod_97_10],
                         ids=lambda m: m.__name__)
def test_module_docstring_examples(module):
    result = doctest.testmod(module, optionflags=FLAGS)
    assert result.failed == 0 and result.attempted > 0


@pytest.mark.parametrize('name', sorted(SNAPSHOT))
def test_behaviour_matches_snapshot(name):
    module = MODULES[name]
    changed = {}
    for number, expected in SNAPSHOT[name].items():
        try:
            actual = 'OK:' + module.validate(number)
        except Exception as exc:  # noqa: BLE001
            actual = type(exc).__name__
        if actual != expected:
            changed[number] = (expected, actual)
    assert not changed, f'{len(changed)} behaviour changes: {list(changed.items())[:5]}'
