"""Unit tests of the independent oracles (stdnum_vv.oracles).

The expected values come from the specifications and from published example
numbers, NOT from python-stdnum, so the oracle is checked independently of
the library it is used to test.
"""

import pytest

from stdnum_vv import oracles
from stdnum_vv.oracles import check_iban, check_tckn, check_vkn

pytestmark = pytest.mark.tooling


# ---------------------------------------------------------------- TCKN
def test_tckn_valid_example_with_trace():
    # 1+0+0+0+0 = 1 (odd), 0 (even): d10 = 7 mod 10 = 7 ... worked by hand:
    # 10000000146 -> odd = 1+0+0+0+1 = 2, even = 0, d10 = 14 mod 10 = 4,
    # d11 = (1+0+0+0+0+0+0+0+1+4) mod 10 = 6
    verdict = check_tckn('10000000146')
    assert verdict and verdict.rule is None
    assert any('d10 = (7*2 - 0) mod 10 = 4' in s for s in verdict.steps)
    assert verdict.steps[-1].startswith('OK')


@pytest.mark.parametrize(('number', 'rule_part'), [
    ('10000000147', '11th digit'),
    ('10000000136', '10th digit'),
    ('01000000146', 'first digit'),
    ('1000000014', 'length must be 11'),
    ('1000000014a', 'ASCII digits'),
    ('١٠٠٠٠٠٠٠١٤٦', 'ASCII digits'),   # Arabic-Indic digits are not accepted
    ('', 'ASCII digits'),
])
def test_tckn_invalid_numbers_name_the_failing_rule(number, rule_part):
    verdict = check_tckn(number)
    assert not verdict
    assert rule_part in verdict.rule
    assert verdict.steps[-1].startswith('FAIL')


def test_tckn_check_digits_by_hand():
    assert oracles.tckn_check_digits('100000001') == '46'
    assert oracles.tckn_check_digits('999999999') == '90'


# ----------------------------------------------------------------- VKN
@pytest.mark.parametrize('number', ['4540536920', '0000000001', '9999999994'])
def test_vkn_valid_examples(number):
    assert oracles.vkn_is_valid(number)


def test_vkn_invalid_check_digit_and_length():
    assert check_vkn('4540536921').rule == 'check digit is wrong'
    assert 'length' in check_vkn('454053692').rule


def test_vkn_zero_term_is_not_replaced_by_nine():
    # prefix 000000009: last digit 9 with p=1 gives t = 0 -> u = 0 (not 9)
    assert oracles.vkn_check_digit('000000009') == '3'


# ---------------------------------------------------------------- IBAN
@pytest.mark.parametrize('number', [
    'GB82WEST12345698765432',      # ISO 13616 / Wikipedia example
    'DE89370400440532013000',
    'NL91ABNA0417164300',
    'TR330006100519786457841326',
])
def test_iban_published_examples_are_valid(number):
    assert oracles.iban_is_valid(number)


@pytest.mark.parametrize(('number', 'rule_part'), [
    ('GB82WEST12345698765433', 'MOD 97-10'),
    ('TRLY0006100519786457841326', 'two decimal digits'),
    ('TR002092209500438690125807', '02..98'),
    ('XX331234', 'not in the oracle registry'),
    ('DE8937040044053201300', 'registry structure'),
    ('TR3', 'too short'),
])
def test_iban_invalid_numbers_name_the_failing_rule(number, rule_part):
    verdict = check_iban(number)
    assert not verdict and rule_part in verdict.rule


def test_iban_check_digit_range_rule_can_be_switched_off():
    assert not oracles.iban_is_valid('TR002092209500438690125807')
    assert oracles.iban_is_valid('TR002092209500438690125807', iso_check_digit_range=False)


def test_iban_turkish_reserved_digit_rule_is_optional():
    bban = '000617' + '0519786457841326'
    number = 'TR' + oracles.iban_check_digits('TR', bban) + bban
    assert oracles.iban_is_valid(number)
    assert 'reserved digit' in check_iban(number, tr_reserved_digit=True).rule


def test_iban_check_digits_of_published_example():
    assert oracles.iban_check_digits('GB', 'WEST12345698765432') == '82'


def test_mod97_rejects_non_ascii_and_empty():
    assert oracles.mod97_is_valid('9999123456789012141490')
    assert not oracles.mod97_is_valid('')
    assert not oracles.mod97_is_valid('٩٩٩٩١٢٣٤٥٦٧٨٩٠١٢١٤١٤٩٠')


# ------------------------------------------------------- input handling
@pytest.mark.parametrize(('raw', 'canonical', 'kind'), [
    (' 172 917 160 60 ', '17291716060', 'TCKN'),
    ('454-053-6920', '4540536920', 'VKN'),
    ('tr33 0006 1005 1978 6457 8413 26', 'TR330006100519786457841326', 'IBAN'),
    ('12.34', '1234', None),
])
def test_normalise_and_detect_kind(raw, canonical, kind):
    assert oracles.normalise(raw) == canonical
    assert oracles.detect_kind(canonical) == kind


def test_verdict_is_truthy_only_when_valid():
    assert bool(check_vkn('4540536920')) is True
    assert bool(check_vkn('4540536921')) is False
