"""Functional (black-box) tests for stdnum.iban and stdnum.iso7064.mod_97_10.

Partitions for iban.validate():
    EC1 valid IBAN (TR and foreign)               -> compact form returned
    EC2 valid IBAN in user notation (spaces, dashes, dots, lower case)
                                                  -> normalised and accepted
    EC3 wrong check digits                        -> InvalidChecksum
    EC4 non-alphanumeric characters               -> InvalidFormat
    EC5 unknown country code                      -> InvalidComponent
    EC6 BBAN with wrong length / character class  -> InvalidFormat
    EC7 country with extra national rules (BE)    -> national check applied
                                                     unless check_country=False
"""

import pytest
from stdnum import iban
from stdnum.exceptions import InvalidChecksum, InvalidComponent, InvalidFormat, ValidationError
from stdnum.iso7064 import mod_97_10

pytestmark = pytest.mark.functional

TR_IBAN = 'TR330006100519786457841326'


def _with_check(country, bban):
    return country + iban.calc_check_digits(country + 'xx' + bban) + bban


@pytest.mark.parametrize('number', [
    pytest.param(TR_IBAN, id='IBAN-EP-01 Turkiye'),
    pytest.param('TR79000610ABCD19786457841X', id='IBAN-EP-02 TR alphanumeric account'),
    pytest.param('DE89370400440532013000', id='IBAN-EP-03 Germany'),
    pytest.param('GB29NWBK60161331926819', id='IBAN-EP-04 United Kingdom'),
    pytest.param('NL91ABNA0417164300', id='IBAN-EP-05 Netherlands'),
    pytest.param('FR1420041010050500013M02606', id='IBAN-EP-06 France'),
    pytest.param('GR1601101250000000012300695', id='IBAN-EP-07 Greece'),
    pytest.param('BE31435411161155', id='IBAN-EP-08 Belgium (national rules)'),
])
def test_valid_ibans_are_accepted(number):
    assert iban.validate(number) == number


@pytest.mark.parametrize('raw', [
    pytest.param('TR33 0006 1005 1978 6457 8413 26', id='IBAN-EP-09 print format'),
    pytest.param('tr330006100519786457841326', id='IBAN-EP-10 lower case'),
    pytest.param('TR33-0006-1005-1978-6457-8413-26', id='IBAN-EP-11 dashes'),
    pytest.param('TR33.0006.1005.1978.6457.8413.26', id='IBAN-EP-12 dots'),
    pytest.param('  TR330006100519786457841326 ', id='IBAN-EP-13 outer spaces'),
])
def test_user_notation_is_normalised(raw):
    assert iban.validate(raw) == TR_IBAN


@pytest.mark.parametrize('number, expected', [
    pytest.param('TR340006100519786457841326', InvalidChecksum, id='IBAN-EP-14 wrong check digits'),
    pytest.param('TR330006100519786457841327', InvalidChecksum, id='IBAN-EP-15 BBAN digit changed'),
    pytest.param('TR33000610051978645784132/', InvalidFormat, id='IBAN-EP-16 slash character'),
    pytest.param(_with_check('XX', '1234'), InvalidComponent,
                 id='IBAN-EP-17 unknown country (mod97 ok)'),
    pytest.param('', InvalidFormat, id='IBAN-EP-18 empty string'),
])
def test_invalid_ibans_raise_specific_error(number, expected):
    with pytest.raises(expected):
        iban.validate(number)


@pytest.mark.parametrize('number', [
    pytest.param(_with_check('TR', '0006100519786457841'), id='IBAN-EP-19 TR too short (mod97 ok)'),
    pytest.param(_with_check('TR', '00061005197864578413261'), id='IBAN-EP-20 TR too long (mod97 ok)'),
    pytest.param(_with_check('TR', '0006A00519786457841326'), id='IBAN-EP-21 letter in TR bank code'),
    pytest.param(_with_check('DE', '3704004405320130AB'), id='IBAN-EP-22 letters in DE account'),
])
def test_bban_structure_is_enforced_even_with_correct_checksum(number):
    with pytest.raises(InvalidFormat):
        iban.validate(number)


def test_country_specific_rules_can_be_disabled():
    """IBAN-EP-23: BE IBAN with correct ISO checksum but wrong national check."""
    number = _with_check('BE', '539007547035')
    with pytest.raises(ValidationError):
        iban.validate(number)
    assert iban.validate(number, check_country=False) == number


def test_format_groups_by_four():
    """IBAN-F-24"""
    assert iban.format(TR_IBAN) == 'TR33 0006 1005 1978 6457 8413 26'
    assert iban.format(TR_IBAN, separator='-') == 'TR33-0006-1005-1978-6457-8413-26'


def test_calc_check_digits_ignores_supplied_check_digits():
    """IBAN-F-25"""
    assert iban.calc_check_digits('TRxx0006100519786457841326') == '33'
    assert iban.calc_check_digits('TR990006100519786457841326') == '33'


@pytest.mark.parametrize('number, valid', [
    pytest.param('9999123456789012141490', True, id='MOD97-F-01 documented example'),
    pytest.param('9999123456789012141491', False, id='MOD97-F-02 last digit +1'),
    pytest.param('', False, id='MOD97-F-03 empty'),
    pytest.param('12AB', False, id='MOD97-F-04 letters, wrong checksum'),
    pytest.param('12#4', False, id='MOD97-F-05 illegal character'),
])
def test_mod97_10(number, valid):
    assert mod_97_10.is_valid(number) is valid


def test_mod97_calc_check_digits_documented_example():
    """MOD97-F-06"""
    assert mod_97_10.calc_check_digits('99991234567890121414') == '90'
