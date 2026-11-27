"""Open test incidents (see docs/INCIDENTS.md).

Each test asserts the behaviour REQUIRED by the specification. They currently
fail against python-stdnum 2.2, so they are marked xfail(strict=True):
  * the suite stays green while the incident is open, and
  * if a future upstream release fixes the defect, the test "unexpectedly
    passes", strict mode turns that into a failure, and we know to move the
    test into the regression suite.
"""

import string

import pytest
from hypothesis import example, given
from hypothesis import strategies as st
from stdnum import iban
from stdnum.iso7064 import mod_97_10
from stdnum.tr import tckimlik, vkn
from stdnum.util import isdigits

from stdnum_vv import oracles

pytestmark = pytest.mark.known_defect

TR_BBAN = '0006100519786457841326'   # BBAN of the documented TR33... example
ALNUM = string.ascii_uppercase + string.digits


# ------------------------------------------------------------------ INC-01
@pytest.mark.xfail(reason='INC-01: letters accepted as IBAN check digits', strict=True, raises=AssertionError)
@pytest.mark.parametrize('number', [
    'TRLY' + TR_BBAN,
    'TRC7' + TR_BBAN,
], ids=['INC-01a TRLY', 'INC-01b TRC7'])
def test_inc01_iban_check_digits_must_be_numeric(number):
    assert not iban.is_valid(number)


@pytest.mark.xfail(reason='INC-01: found by differential testing', strict=True, raises=AssertionError)
@given(st.text(alphabet=ALNUM, min_size=2, max_size=2))
@example(check='LY')
def test_inc01_differential_alphanumeric_check_field(check):
    number = 'TR' + check + TR_BBAN
    assert iban.is_valid(number) == oracles.iban_is_valid(number)


# ------------------------------------------------------------------ INC-02
# TR IBANs whose correct check digits are 97, 98 and 02 respectively.
# 97 = 0, 98 = 1, 99 = 2 (mod 97), so the aliases 00, 01 and 99 pass the
# MOD 97-10 test although ISO 13616 only allows 02..98.
ALIASES = [
    ('TR972092209500438690125807', 'TR002092209500438690125807'),
    ('TR981010603120854943508514', 'TR011010603120854943508514'),
    ('TR023891206410450301290596', 'TR993891206410450301290596'),
]


@pytest.mark.parametrize('correct', [c for c, _ in ALIASES])
def test_inc02_precondition_correct_ibans_are_valid(correct):
    """Sanity check for INC-02 (not a defect, must pass)."""
    assert iban.is_valid(correct)


@pytest.mark.xfail(reason='INC-02: check digits 00/01/99 accepted', strict=True, raises=AssertionError)
@pytest.mark.parametrize('alias', [a for _, a in ALIASES],
                         ids=['INC-02a cd=00', 'INC-02b cd=01', 'INC-02c cd=99'])
def test_inc02_iban_check_digits_outside_02_98_rejected(alias):
    assert not iban.is_valid(alias)


@pytest.mark.xfail(reason='INC-02: found by differential testing', strict=True, raises=AssertionError)
@given(st.text(alphabet='0123456789', min_size=22, max_size=22),
       st.sampled_from(['00', '01', '99']))
@example(bban='2092209500438690125807', check='00')
def test_inc02_differential_full_check_digit_range(bban, check):
    number = f'TR{check}{bban}'
    assert iban.is_valid(number) == oracles.iban_is_valid(number)


# ------------------------------------------------------------------ INC-03
def _arabic_indic(ascii_digits):
    return ''.join(chr(0x0660 + int(c)) for c in ascii_digits)


@pytest.mark.xfail(reason='INC-03: non-ASCII digits accepted by mod_97_10', strict=True, raises=AssertionError)
def test_inc03_mod97_rejects_non_ascii_digits():
    assert not mod_97_10.is_valid(_arabic_indic('9999123456789012141490'))


def test_inc03_masked_at_iban_level():
    """INC-03 does not reach iban.validate(): the BBAN regex uses [0-9]."""
    assert not iban.is_valid('TR33' + _arabic_indic(TR_BBAN))


# ------------------------------------------------------------------ INC-04
@pytest.mark.xfail(reason="INC-04: isdigits() regex uses '$' instead of '\\Z'", strict=True, raises=AssertionError)
def test_inc04_isdigits_rejects_trailing_newline():
    assert isdigits('123\n') is False


def test_inc04_masked_by_compact():
    """INC-04 is masked in tckimlik / vkn because compact() strips whitespace."""
    assert tckimlik.validate('17291716060\n') == '17291716060'


# ------------------------------------------------------------------ INC-05
@pytest.mark.xfail(reason='INC-05: TR reserved BBAN digit not checked', strict=True, raises=AssertionError)
def test_inc05_tr_reserved_digit_must_be_zero():
    bban = '00061' + '7' + '0519786457841326'
    number = 'TR' + iban.calc_check_digits('TRxx' + bban) + bban
    assert not iban.is_valid(number)


# ------------------------------------------------------------------ INC-06
@pytest.mark.xfail(reason='INC-06: docstring promises separator removal', strict=True, raises=AssertionError)
@pytest.mark.parametrize('module, number', [
    (tckimlik, '172 917 160 60'),
    (vkn, '454 053 6920'),
], ids=['INC-06a tckimlik', 'INC-06b vkn'])
def test_inc06_compact_removes_common_separators(module, number):
    assert module.is_valid(number)
