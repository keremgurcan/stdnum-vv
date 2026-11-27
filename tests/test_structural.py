"""Structural (white-box) tests.

Derived from the source code of python-stdnum 2.2 to reach:
  * 100 % statement and branch coverage of the four modules under test,
  * MC/DC (modified condition / decision coverage) for compound decisions,
  * loop coverage (0, 1 and many iterations) for the checksum loops.

Line numbers refer to upstream/stdnum/... at tag 2.2.
"""

import pytest
from stdnum import iban
from stdnum.exceptions import InvalidChecksum, InvalidComponent, InvalidFormat, InvalidLength
from stdnum.iso7064 import mod_97_10
from stdnum.tr import tckimlik, vkn

pytestmark = pytest.mark.structural


# --------------------------------------------------------------- tckimlik
# Decision D1 (tckimlik.py:77):  not isdigits(number) or number[0] == '0'
#                                 \______ A _______/    \____ B ______/
# MC/DC needs each condition to independently change the outcome:
#   A=T, B=- -> T  (B is not evaluated: short-circuit protects number[0]
#                   from IndexError on the empty string)
#   A=F, B=T -> T
#   A=F, B=F -> F
@pytest.mark.parametrize('number, raises', [
    pytest.param('', InvalidFormat, id='ST-TCKN-01 A=T (empty, B not evaluated)'),
    pytest.param('1729171606a', InvalidFormat, id='ST-TCKN-02 A=T'),
    pytest.param('07291716092', InvalidFormat, id='ST-TCKN-03 A=F B=T'),
    pytest.param('17291716060', None, id='ST-TCKN-04 A=F B=F'),
])
def test_tckimlik_format_decision_mcdc(number, raises):
    if raises:
        with pytest.raises(raises):
            tckimlik.validate(number)
    else:
        assert tckimlik.validate(number) == number


def test_tckimlik_length_decision_both_outcomes():
    """ST-TCKN-05 (tckimlik.py:79) True and False outcome."""
    with pytest.raises(InvalidLength):
        tckimlik.validate('12345')
    assert tckimlik.validate('10000000146')


def test_tckimlik_checksum_loop_uses_exactly_nine_digits():
    """ST-TCKN-06: number[:9] slice - extra input digits must be ignored."""
    assert tckimlik.calc_check_digits('172917160') == tckimlik.calc_check_digits('17291716099999')


def test_tckimlik_checksum_loop_zero_iterations():
    """ST-TCKN-07: loop over an empty prefix (0 iterations) does not crash."""
    assert tckimlik.calc_check_digits('') == '00'


def test_tckimlik_is_valid_both_branches():
    """ST-TCKN-08: try-branch and except-branch of is_valid()."""
    assert tckimlik.is_valid('17291716060') is True
    assert tckimlik.is_valid('17291716061') is False


# -------------------------------------------------------------------- vkn
# vkn.calc_check_digit (vkn.py:58-62):
#   for i, n in enumerate(reversed(number[:9]), 1):
#       c1 = (int(n) + i) % 10
#       if c1:                         <- decision D2
#           c2 = (c1 * 2**i) % 9 or 9  <- decision D3 (short-circuit 'or')
def test_vkn_loop_zero_iterations():
    """ST-VKN-01"""
    assert vkn.calc_check_digit('') == '0'


def test_vkn_loop_one_iteration_c1_zero():
    """ST-VKN-02: D2 False - digit 9 at position i=1 gives c1 = 0."""
    assert vkn.calc_check_digit('9') == '0'


def test_vkn_loop_one_iteration_c1_nonzero():
    """ST-VKN-03: D2 True, D3 left operand non-zero (c1=1 -> c2=2)."""
    assert vkn.calc_check_digit('0') == '8'


def test_vkn_or_nine_branch():
    """ST-VKN-04: D3 left operand == 0, so 'or 9' is taken (c1 = 9)."""
    # digit 8 at i=1 -> c1 = 9 -> (9 * 2) % 9 == 0 -> c2 = 9
    assert vkn.calc_check_digit('8') == '1'


@pytest.mark.parametrize('number, raises', [
    pytest.param('45405369X0', InvalidFormat, id='ST-VKN-05 format branch'),
    pytest.param('45405369', InvalidLength, id='ST-VKN-06 length branch'),
    pytest.param('4540536929', InvalidChecksum, id='ST-VKN-07 checksum branch'),
])
def test_vkn_validate_every_raise_statement(number, raises):
    with pytest.raises(raises):
        vkn.validate(number)


# ------------------------------------------------------------ mod_97_10
@pytest.mark.parametrize('number', [
    pytest.param('12-4', id='ST-MOD97-01 ValueError inside checksum()'),
    pytest.param(None, id='ST-MOD97-02 TypeError inside checksum()'),
    pytest.param('', id='ST-MOD97-03 ValueError: int of empty string'),
])
def test_mod97_exception_handler_maps_to_invalid_format(number):
    with pytest.raises(InvalidFormat):
        mod_97_10.validate(number)


def test_mod97_calc_check_digits_range():
    """ST-MOD97-04: 98 - checksum is always within 01..98 -> two digits."""
    results = {mod_97_10.calc_check_digits(str(n)) for n in range(1000)}
    assert all(len(r) == 2 and r.isdigit() for r in results)
    assert '00' not in results and '99' not in results


# ------------------------------------------------------------------ iban
def test_iban_unknown_country_branch():
    """ST-IBAN-01 (iban.py:109): registry lookup returns no data."""
    number = 'QQ' + iban.calc_check_digits('QQxx1234') + '1234'
    with pytest.raises(InvalidComponent):
        iban.validate(number)


def test_iban_country_module_cache_miss_then_hit(monkeypatch):
    """ST-IBAN-02 (iban.py:96-98): _get_cc_module caches the lookup."""
    calls = []
    real = iban.get_cc_module

    def spy(cc, name):
        calls.append(cc)
        return real(cc, name)

    monkeypatch.setattr(iban, '_country_modules', {})
    monkeypatch.setattr(iban, 'get_cc_module', spy)
    iban.validate('BE31435411161155')
    iban.validate('BE31435411161155')
    assert calls == ['be']


def test_iban_country_without_module_branch():
    """ST-IBAN-03 (iban.py:118): module is None for TR -> skipped."""
    assert iban._get_cc_module('TR') is None
    assert iban.validate('TR330006100519786457841326')


def test_iban_check_country_false_branch():
    """ST-IBAN-04 (iban.py:116): check_country=False skips module lookup."""
    number = 'BE' + iban.calc_check_digits('BExx539007547035') + '539007547035'
    assert iban.is_valid(number) is False
    assert iban.is_valid(number, check_country=False) is True


def test_iban_is_valid_both_branches():
    """ST-IBAN-05 (iban.py:124-129)."""
    assert iban.is_valid('DE89370400440532013000') is True
    assert iban.is_valid('DE89370400440532013001') is False


def test_iban_struct_to_re_all_character_classes():
    """ST-IBAN-06: every entry of the n/a/c class table is exercised."""
    pattern = iban._struct_to_re('2!n3!a1!c')
    assert pattern.match('12ABCz')
    assert not pattern.match('12AB1z')
    assert not pattern.match('12ABCz9')


def test_iban_format_short_and_empty():
    """ST-IBAN-07: format() loop with 0 and 1 iterations."""
    assert iban.format('') == ''
    assert iban.format('tr33') == 'TR33'
