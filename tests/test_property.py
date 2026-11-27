"""Property-based and differential tests (Hypothesis).

Differential testing: python-stdnum is compared with the independent oracles
in oracles.py on thousands of generated inputs; any disagreement is a
potential defect in one of the two implementations.

Properties (invariants) checked:
  P1  differential agreement with the oracle
  P2  generation soundness: prefix + calc_check_digits() is always valid
  P3  single-digit substitution is always detected
  P4  normalisation: validate() is idempotent and ignores outer whitespace
  P5  TCKN: the 11th digit is always even (proved in the report, sec. 3.1)
  P6  IBAN: compact(format(x)) == compact(x)
"""

import string

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st
from stdnum import iban
from stdnum.iso7064 import mod_97_10
from stdnum.tr import tckimlik, vkn

from stdnum_vv import oracles

pytestmark = pytest.mark.property

digits = st.text(alphabet='0123456789', min_size=0, max_size=14)
tckn_prefix = st.text(alphabet='0123456789', min_size=9, max_size=9).filter(
    lambda s: s[0] != '0')
vkn_prefix = st.text(alphabet='0123456789', min_size=9, max_size=9)
tr_bban = st.tuples(
    st.text(alphabet='0123456789', min_size=6, max_size=6),
    st.text(alphabet=string.digits + string.ascii_uppercase, min_size=16, max_size=16),
).map(''.join)


def _valid_tckn(prefix):
    return prefix + tckimlik.calc_check_digits(prefix)


def _valid_vkn(prefix):
    return prefix + vkn.calc_check_digit(prefix)


# ----------------------------------------------------------------- P1
# Random strings are valid only ~1 % of the time, so the differential tests
# also use "near-valid" inputs: a number made valid with the ORACLE's check
# digits, then optionally hit by one random substitution (about half of the
# generated cases are valid, half are one typo away).
def _near_valid(build):
    return st.tuples(build, st.integers(0, 30), st.sampled_from('0123456789')).map(
        lambda t: t[0] if t[1] >= len(t[0]) else t[0][:t[1]] + t[2] + t[0][t[1] + 1:])


near_valid_tckn = _near_valid(tckn_prefix.map(lambda p: p + oracles.tckn_check_digits(p)))
near_valid_vkn = _near_valid(vkn_prefix.map(lambda p: p + oracles.vkn_check_digit(p)))
near_valid_tr_iban = _near_valid(tr_bban.map(
    lambda b: 'TR' + oracles.iban_check_digits('TR', b) + b))


@given(near_valid_tckn)
def test_p1_tckn_agrees_with_oracle_on_near_valid_numbers(number):
    assert tckimlik.is_valid(number) == oracles.tckn_is_valid(number)


@given(near_valid_vkn)
def test_p1_vkn_agrees_with_oracle_on_near_valid_numbers(number):
    assert vkn.is_valid(number) == oracles.vkn_is_valid(number)


@given(near_valid_tr_iban)
def test_p1_tr_iban_agrees_with_oracle_on_near_valid_numbers(number):
    assert iban.is_valid(number) == oracles.iban_is_valid(number)


@given(digits)
def test_p1_tckn_agrees_with_oracle_on_random_digit_strings(number):
    assert tckimlik.is_valid(number) == oracles.tckn_is_valid(number)


@given(tckn_prefix)
def test_p1_tckn_check_digits_agree_with_oracle(prefix):
    assert tckimlik.calc_check_digits(prefix) == oracles.tckn_check_digits(prefix)


@given(digits)
def test_p1_vkn_agrees_with_oracle_on_random_digit_strings(number):
    assert vkn.is_valid(number) == oracles.vkn_is_valid(number)


@given(vkn_prefix)
def test_p1_vkn_check_digit_agrees_with_oracle(prefix):
    assert vkn.calc_check_digit(prefix) == oracles.vkn_check_digit(prefix)


@given(tr_bban, st.integers(min_value=2, max_value=98))
def test_p1_tr_iban_agrees_with_oracle_within_iso_range(bban, check):
    """Check digits restricted to the ISO range 02..98; outside it the two
    implementations disagree - see INC-01 in test_known_defects.py."""
    number = f'TR{check:02d}{bban}'
    assert iban.is_valid(number) == oracles.iban_is_valid(number)


@given(st.text(alphabet=string.digits + string.ascii_uppercase, min_size=1, max_size=40))
def test_p1_mod97_agrees_with_oracle(text):
    assert mod_97_10.is_valid(text) == oracles.mod97_is_valid(text)


# ----------------------------------------------------------------- P2
@given(tckn_prefix)
def test_p2_generated_tckn_is_valid(prefix):
    assert tckimlik.is_valid(_valid_tckn(prefix))


@given(vkn_prefix)
def test_p2_generated_vkn_is_valid(prefix):
    assert vkn.is_valid(_valid_vkn(prefix))


@given(tr_bban)
def test_p2_generated_tr_iban_is_valid(bban):
    number = 'TR' + iban.calc_check_digits('TRxx' + bban) + bban
    assert iban.is_valid(number)


# ----------------------------------------------------------------- P3
@given(tckn_prefix, st.integers(0, 10), st.sampled_from('0123456789'))
def test_p3_tckn_detects_any_single_substitution(prefix, pos, digit):
    number = _valid_tckn(prefix)
    assume(number[pos] != digit)
    mutated = number[:pos] + digit + number[pos + 1:]
    assert not tckimlik.is_valid(mutated)


@given(vkn_prefix, st.integers(0, 9), st.sampled_from('0123456789'))
def test_p3_vkn_detects_any_single_substitution(prefix, pos, digit):
    number = _valid_vkn(prefix)
    assume(number[pos] != digit)
    mutated = number[:pos] + digit + number[pos + 1:]
    assert not vkn.is_valid(mutated)


@given(tr_bban, st.integers(2, 25), st.sampled_from(string.digits))
def test_p3_iban_detects_any_single_digit_substitution(bban, pos, char):
    """Digit -> digit only. Our first version also substituted letters and
    Hypothesis refuted it - see test_p3_iban_letter_to_digit_counterexample."""
    number = 'TR' + iban.calc_check_digits('TRxx' + bban) + bban
    assume(number[pos].isdigit() and number[pos] != char)
    mutated = number[:pos] + char + number[pos + 1:]
    assert not iban.is_valid(mutated)


def test_p3_iban_letter_to_digit_counterexample():
    """OBS-01 (found by Hypothesis): MOD 97-10 expands a letter to TWO digits
    (R -> 27), so replacing a letter by a digit changes the length of the
    expanded number and is not covered by the single-error guarantee.
    This is a property of ISO 7064 itself, not a defect of python-stdnum."""
    original = 'TR44459687BS3R000000000000'
    typo = 'TR44459687BS36000000000000'  # 'R' mistyped as '6'
    assert iban.is_valid(original)
    assert iban.is_valid(typo)


# ----------------------------------------------------------------- P4
@given(tckn_prefix, st.sampled_from(['', ' ', '\t', '  ', '\n']),
       st.sampled_from(['', ' ', '\t', '\r\n']))
def test_p4_tckn_outer_whitespace_is_ignored(prefix, left, right):
    number = _valid_tckn(prefix)
    assert tckimlik.validate(left + number + right) == number


@given(tckn_prefix)
def test_p4_tckn_validate_is_idempotent(prefix):
    number = _valid_tckn(prefix)
    assert tckimlik.validate(tckimlik.validate(number)) == number


# ----------------------------------------------------------------- P5
@given(tckn_prefix)
def test_p5_tckn_last_digit_is_even(prefix):
    assert int(tckimlik.calc_check_digits(prefix)[1]) % 2 == 0


@given(st.text(alphabet='0123456789', min_size=11, max_size=11))
def test_p5_numbers_with_odd_last_digit_are_never_valid(number):
    assume(int(number[-1]) % 2 == 1)
    assert not tckimlik.is_valid(number)


# ----------------------------------------------------------------- P6
@given(tr_bban, st.sampled_from([' ', '-', '.']))
def test_p6_iban_format_compact_round_trip(bban, sep):
    number = 'TR' + iban.calc_check_digits('TRxx' + bban) + bban
    assert iban.compact(iban.format(number, separator=sep)) == number
    assert iban.validate(iban.format(number).lower()) == number


# ----------------------------------------------------------------- P7
any_input = st.one_of(
    st.text(), st.binary(), st.integers(), st.floats(), st.none(),
    st.lists(st.text(max_size=3), max_size=5))


@pytest.mark.parametrize('module', [tckimlik, vkn, iban, mod_97_10],
                         ids=lambda m: m.__name__)
@given(value=any_input)
def test_p7_is_valid_is_total_and_never_raises(module, value):
    """Robustness: is_valid() must return a bool for ANY input object."""
    assert isinstance(module.is_valid(value), bool)
