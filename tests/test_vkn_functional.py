"""Functional (black-box) tests for stdnum.tr.vkn (Vergi Kimlik Numarasi).

Partitions (after compaction):
    EC1 valid 10-digit number (may start with 0)   -> returned
    EC2 non-digit character                        -> InvalidFormat
    EC3 digits, length != 10                       -> InvalidLength
    EC4 10 digits, wrong check digit               -> InvalidChecksum
    EC5 non-string input                           -> is_valid False
"""

import pytest
from stdnum.exceptions import InvalidChecksum, InvalidFormat, InvalidLength
from stdnum.tr import vkn

pytestmark = pytest.mark.functional


@pytest.mark.parametrize('number', [
    pytest.param('4540536920', id='VKN-EP-01 documented example'),
    pytest.param('0000000001', id='VKN-EP-02 leading zeros allowed'),
    pytest.param('1234567890', id='VKN-EP-03 ascending digits'),
])
def test_valid_numbers_are_accepted(number):
    assert vkn.validate(number) == number
    assert vkn.is_valid(number) is True


@pytest.mark.parametrize('number, expected', [
    pytest.param('454053692O', InvalidFormat, id='VKN-EP-04 letter O instead of 0'),
    pytest.param('454 053 6920', InvalidFormat, id='VKN-EP-05 inner spaces'),
    pytest.param('454053692', InvalidLength, id='VKN-EP-06 9 digits'),
    pytest.param('45405369200', InvalidLength, id='VKN-EP-07 11 digits (TCKN length)'),
    pytest.param('4540536921', InvalidChecksum, id='VKN-EP-08 wrong check digit'),
])
def test_invalid_numbers_raise_specific_error(number, expected):
    with pytest.raises(expected):
        vkn.validate(number)
    assert vkn.is_valid(number) is False


@pytest.mark.parametrize('value', [
    pytest.param(None, id='VKN-EP-09 None'),
    pytest.param(4540536920, id='VKN-EP-10 int'),
])
def test_non_string_input_is_rejected(value):
    assert vkn.is_valid(value) is False


@pytest.mark.parametrize('number, is_valid', [
    pytest.param('0000000001', True, id='VKN-BVA-01 smallest valid number'),
    pytest.param('9999999994', True, id='VKN-BVA-02 largest prefix 999999999'),
    pytest.param('0000000000', False, id='VKN-BVA-03 check digit off by -1'),
    pytest.param('0000000002', False, id='VKN-BVA-04 check digit off by +1'),
    pytest.param('', False, id='VKN-BVA-05 empty string'),
])
def test_boundary_values(number, is_valid):
    assert vkn.is_valid(number) is is_valid


@pytest.mark.parametrize('prefix, check', [
    pytest.param('454053692', '0', id='VKN-F-11 documented prefix'),
    pytest.param('111111111', '4', id='VKN-F-12 repeated digits'),
    pytest.param('000000009', '3', id='VKN-F-13 prefix with (d+p) mod 10 == 0'),
])
def test_calc_check_digit(prefix, check):
    assert vkn.calc_check_digit(prefix) == check


def test_surrounding_whitespace_is_removed():
    """VKN-F-14"""
    assert vkn.validate(' 4540536920\t') == '4540536920'
