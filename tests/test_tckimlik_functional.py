"""Functional (black-box) tests for stdnum.tr.tckimlik.

Techniques: equivalence partitioning (EP), boundary value analysis (BVA) and
a decision table (DT) for the exception raised by validate().

Input domain partitions (after compaction):
    EC1  valid number                         -> returned unchanged
    EC2  contains a non-digit character       -> InvalidFormat
    EC3  first digit is '0'                   -> InvalidFormat
    EC4  all digits, length != 11             -> InvalidLength
    EC5  11 digits, 10th digit wrong          -> InvalidChecksum
    EC6  11 digits, 11th digit wrong          -> InvalidChecksum
    EC7  not a string (None, int, list)       -> InvalidFormat / False
    EC8  valid number with surrounding blanks or Unicode look-alike digits
                                              -> normalised and accepted
"""

import pytest
from stdnum.exceptions import InvalidChecksum, InvalidFormat, InvalidLength
from stdnum.tr import tckimlik

pytestmark = pytest.mark.functional

VALID = '17291716060'  # example from the module documentation


@pytest.mark.parametrize('number', [
    pytest.param('17291716060', id='TCKN-EP-01 documented example'),
    pytest.param('10000000146', id='TCKN-EP-02 widely used test number'),
    pytest.param('10010405214', id='TCKN-EP-03 real-world number'),
])
def test_valid_numbers_are_accepted(number):
    assert tckimlik.validate(number) == number
    assert tckimlik.is_valid(number) is True


@pytest.mark.parametrize('number, expected', [
    pytest.param('1729171606A', InvalidFormat, id='TCKN-EP-04 letter'),
    pytest.param('1729-1716060', InvalidFormat, id='TCKN-EP-05 dash separator'),
    pytest.param('172 917 160 60', InvalidFormat, id='TCKN-EP-06 inner spaces'),
    pytest.param('07291716092', InvalidFormat, id='TCKN-EP-07 leading zero'),
    pytest.param('1729171606', InvalidLength, id='TCKN-EP-08 too short'),
    pytest.param('172917160600', InvalidLength, id='TCKN-EP-09 too long'),
    pytest.param('17291716050', InvalidChecksum, id='TCKN-EP-10 bad 10th digit'),
    pytest.param('17291716061', InvalidChecksum, id='TCKN-EP-11 bad 11th digit'),
])
def test_invalid_numbers_raise_specific_error(number, expected):
    with pytest.raises(expected):
        tckimlik.validate(number)
    assert tckimlik.is_valid(number) is False


@pytest.mark.parametrize('value', [
    pytest.param(None, id='TCKN-EP-12 None'),
    pytest.param(17291716060, id='TCKN-EP-13 int'),
    pytest.param(['1', '7'], id='TCKN-EP-14 list'),
])
def test_non_string_input_is_rejected_without_crashing(value):
    assert tckimlik.is_valid(value) is False


@pytest.mark.parametrize('raw', [
    pytest.param('  17291716060  ', id='TCKN-EP-15 surrounding spaces'),
    pytest.param('17291716060\n', id='TCKN-EP-16 trailing newline'),
    pytest.param('１７２９１７１６０６０',
                 id='TCKN-EP-17 full-width digits'),
])
def test_input_is_normalised_before_validation(raw):
    assert tckimlik.validate(raw) == VALID


# ------------------------------------------------------------------ BVA
@pytest.mark.parametrize('number, is_valid', [
    pytest.param('10000000078', True, id='TCKN-BVA-01 smallest valid number'),
    pytest.param('99999999990', True, id='TCKN-BVA-02 largest valid number'),
    pytest.param('09999999990', False, id='TCKN-BVA-03 first digit 0 (just below)'),
    pytest.param('1000000007', False, id='TCKN-BVA-04 length 10'),
    pytest.param('100000000780', False, id='TCKN-BVA-05 length 12'),
    pytest.param('', False, id='TCKN-BVA-06 empty string'),
    pytest.param('1', False, id='TCKN-BVA-07 length 1'),
    pytest.param('10000000077', False, id='TCKN-BVA-08 11th digit off by -1'),
    pytest.param('10000000079', False, id='TCKN-BVA-09 11th digit off by +1'),
])
def test_boundary_values(number, is_valid):
    assert tckimlik.is_valid(number) is is_valid


# ---------------------------------------------------------- decision table
# Conditions: C1 all ASCII digits, C2 first digit != '0', C3 length == 11,
#             C4 check digits correct.
# The rule order of validate() is C1/C2 -> C3 -> C4, so a malformed number
# with a wrong length reports InvalidFormat, not InvalidLength.
@pytest.mark.parametrize('number, expected', [
    pytest.param('1729171606X0', InvalidFormat, id='TCKN-DT-R1 C1=F (any length)'),
    pytest.param('0729171609', InvalidFormat, id='TCKN-DT-R2 C1=T C2=F, wrong length'),
    pytest.param('172917', InvalidLength, id='TCKN-DT-R3 C1=T C2=T C3=F'),
    pytest.param('17291716070', InvalidChecksum, id='TCKN-DT-R4 C1..C3=T C4=F'),
    pytest.param(VALID, None, id='TCKN-DT-R5 all conditions true'),
])
def test_decision_table(number, expected):
    if expected is None:
        assert tckimlik.validate(number) == number
    else:
        with pytest.raises(expected):
            tckimlik.validate(number)


def test_calc_check_digits_documented_example():
    """TCKN-F-18: calc_check_digits() on the first nine digits."""
    assert tckimlik.calc_check_digits('172917160') == '60'


def test_compact_strips_only_surrounding_whitespace():
    """TCKN-F-19: compact() keeps inner separators (see INC-05)."""
    assert tckimlik.compact(' 1729 1716060 ') == '1729 1716060'
