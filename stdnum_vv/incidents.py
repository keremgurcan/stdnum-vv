"""Registry of the defects found in python-stdnum, as executable reproductions.

Each :class:`Incident` knows how to reproduce itself against the installed
python-stdnum: ``reproduce()`` returns what the library actually does, and
``is_open()`` tells whether the library still deviates from the expected
behaviour. The CLI command ``incidents`` prints the live status, so the same
list works as a demo and as a regression check after an upstream upgrade.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from stdnum import iban
from stdnum.iso7064 import mod_97_10
from stdnum.tr import tckimlik
from stdnum.util import isdigits


def _outcome(func: Callable[[str], object], value: str) -> str:
    """'valid' or the name of the exception the validator raises."""
    try:
        func(value)
    except Exception as exc:  # noqa: BLE001 - we report any exception type
        return type(exc).__name__
    return 'valid'


def _tr_iban(bban: str) -> str:
    return 'TR' + str(iban.calc_check_digits('TRxx' + bban)) + bban


@dataclass(frozen=True)
class Incident:
    id: str
    title: str
    severity: str
    call: str           # the call shown to the user
    expected: str       # required outcome; 'rejected' = any exception
    probe: Callable[[], str]

    def reproduce(self) -> str:
        return self.probe()

    def is_open(self) -> bool:
        actual = self.reproduce()
        if self.expected == 'rejected':  # any exception is acceptable
            return actual == 'valid'
        return actual != self.expected


INCIDENTS: tuple[Incident, ...] = (
    Incident(
        'INC-01', 'Letters accepted in the IBAN check-digit field', 'High',
        "iban.validate('TRLY0006100519786457841326')", 'InvalidFormat',
        lambda: _outcome(iban.validate, 'TRLY0006100519786457841326')),
    Incident(
        'INC-02', 'IBAN check digits 00 / 01 / 99 accepted', 'Medium',
        "iban.validate('TR002092209500438690125807')", 'InvalidChecksum',
        lambda: _outcome(iban.validate, 'TR002092209500438690125807')),
    Incident(
        'INC-03', 'MOD 97-10 accepts non-ASCII (Arabic-Indic) digits', 'Low (masked)',
        "mod_97_10.validate('\\u0669\\u0669...')  # 9999123456789012141490",
        'InvalidFormat',
        lambda: _outcome(mod_97_10.validate,
                         ''.join(chr(0x0660 + int(c)) for c in '9999123456789012141490'))),
    Incident(
        'INC-04', "util.isdigits() accepts a trailing newline ('$' instead of '\\Z')",
        'Low (masked)', "isdigits('123\\n')", 'False',
        lambda: str(isdigits('123\n'))),
    Incident(
        'INC-05', 'Turkish IBAN reserved digit (6th BBAN digit) not checked',
        'Low / enhancement', "iban.validate(<TR IBAN with reserved digit 7>)",
        'rejected',
        lambda: _outcome(iban.validate, _tr_iban('00061' + '7' + '0519786457841326'))),
    Incident(
        'INC-06', 'compact() docstring promises separator removal', 'Observation',
        "tckimlik.validate('172 917 160 60')", 'valid',
        lambda: _outcome(tckimlik.validate, '172 917 160 60')),
)


def by_id(incident_id: str) -> Incident:
    for incident in INCIDENTS:
        if incident.id == incident_id.upper():
            return incident
    raise KeyError(incident_id)
