"""Independent reference implementations ("test oracles").

Written directly from the published specifications, WITHOUT looking at or
reusing python-stdnum code, so that they can serve as an independent oracle
in differential testing and as an explainable checker in the CLI.

Every ``check_*`` function returns a :class:`Verdict` that records which
rule failed and the intermediate values of the check-digit computation.
The ``*_is_valid`` helpers return plain booleans for the test suite.

The checkers accept the canonical form only (ASCII, no separators, upper
case); :func:`normalise` converts typical user input to that form.

Specifications
--------------
* T.C. Kimlik No - algorithm published by NVI:
    d1 != 0
    d10 = ((d1 + d3 + d5 + d7 + d9) * 7 - (d2 + d4 + d6 + d8)) mod 10
    d11 = (d1 + d2 + ... + d10) mod 10
* VKN - algorithm used by GIB:
    for k = 1..9 (left to right), p = 10 - k:
        t = (d_k + p) mod 10
        u = (t * 2^p) mod 9;  if t != 0 and u == 0 then u = 9
        S += u
    d10 = (10 - S mod 10) mod 10
* IBAN - ISO 13616-1:2020 and ISO 7064 MOD 97-10: two-letter country code,
  two check digits in range 02..98, a BBAN whose length and character classes
  come from the SWIFT IBAN registry; moving the first four characters to the
  end and replacing letters by 10..35 must give N with N mod 97 == 1.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

ASCII_DIGITS = frozenset('0123456789')
ASCII_UPPER = frozenset('ABCDEFGHIJKLMNOPQRSTUVWXYZ')


@dataclass(frozen=True)
class Verdict:
    """Outcome of an oracle check.

    ``rule`` names the first rule that failed (``None`` when valid) and
    ``steps`` is a human-readable trace of the computation.
    """

    kind: str
    number: str
    valid: bool
    rule: str | None = None
    steps: tuple[str, ...] = field(default_factory=tuple)

    def __bool__(self) -> bool:
        return self.valid


class _Trace:
    """Small helper that collects steps and builds the final Verdict."""

    def __init__(self, kind: str, number: str) -> None:
        self.kind, self.number = kind, number
        self.steps: list[str] = []

    def add(self, text: str) -> None:
        self.steps.append(text)

    def fail(self, rule: str) -> Verdict:
        self.add(f'FAIL: {rule}')
        return Verdict(self.kind, self.number, False, rule, tuple(self.steps))

    def ok(self) -> Verdict:
        self.add('OK: all rules satisfied')
        return Verdict(self.kind, self.number, True, None, tuple(self.steps))


def _is_ascii_digits(text: object) -> bool:
    return isinstance(text, str) and len(text) > 0 and set(text) <= ASCII_DIGITS


def normalise(text: str) -> str:
    """Strip spaces, dashes and dots and upper-case the input."""
    return re.sub(r'[\s.\-]', '', text).upper()


# ---------------------------------------------------------------- TC Kimlik
def tckn_check_digits(first9: str) -> str:
    d = [int(c) for c in first9[:9]]
    d10 = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    d11 = (sum(d) + d10) % 10
    return f'{d10}{d11}'


def check_tckn(number: str) -> Verdict:
    t = _Trace('TCKN', number)
    if not _is_ascii_digits(number):
        return t.fail('only ASCII digits are allowed')
    if len(number) != 11:
        return t.fail(f'length must be 11, got {len(number)}')
    if number[0] == '0':
        return t.fail('first digit must not be 0')
    d = [int(c) for c in number]
    odd, even = d[0] + d[2] + d[4] + d[6] + d[8], d[1] + d[3] + d[5] + d[7]
    d10 = (odd * 7 - even) % 10
    t.add(f'odd positions 1,3,5,7,9: sum = {odd}; even positions 2,4,6,8: sum = {even}')
    t.add(f'd10 = (7*{odd} - {even}) mod 10 = {d10}   (number has {d[9]})')
    if d10 != d[9]:
        return t.fail('10th digit (first check digit) is wrong')
    d11 = sum(d[:10]) % 10
    t.add(f'd11 = (sum of first 10 digits = {sum(d[:10])}) mod 10 = {d11}   (number has {d[10]})')
    if d11 != d[10]:
        return t.fail('11th digit (second check digit) is wrong')
    return t.ok()


def tckn_is_valid(number: str) -> bool:
    return check_tckn(number).valid


# ---------------------------------------------------------------------- VKN
def _vkn_terms(first9: str) -> list[tuple[int, int, int, int]]:
    """(digit, p, t, u) for each of the first nine digits."""
    terms = []
    for k, char in enumerate(first9[:9], start=1):
        p = 10 - k
        t = (int(char) + p) % 10
        u = (t * 2 ** p) % 9
        if t != 0 and u == 0:
            u = 9
        terms.append((int(char), p, t, u))
    return terms


def vkn_check_digit(first9: str) -> str:
    total = sum(u for *_, u in _vkn_terms(first9))
    return str((10 - total % 10) % 10)


def check_vkn(number: str) -> Verdict:
    t = _Trace('VKN', number)
    if not _is_ascii_digits(number):
        return t.fail('only ASCII digits are allowed')
    if len(number) != 10:
        return t.fail(f'length must be 10, got {len(number)}')
    terms = _vkn_terms(number)
    t.add('u values: ' + ' '.join(str(u) for *_, u in terms)
          + f'   (S = {sum(u for *_, u in terms)})')
    expected = vkn_check_digit(number)
    t.add(f'check digit = (10 - S mod 10) mod 10 = {expected}   (number has {number[9]})')
    if expected != number[9]:
        return t.fail('check digit is wrong')
    return t.ok()


def vkn_is_valid(number: str) -> bool:
    return check_vkn(number).valid


# --------------------------------------------------------------------- IBAN
# Hand-copied subset of the SWIFT IBAN registry: country -> BBAN structure.
# n = digits, a = upper-case letters, c = upper-case alphanumerics.
IBAN_REGISTRY = {
    'TR': '5n1n16c',    # Turkiye, total length 26
    'DE': '8n10n',      # Germany, 22
    'GB': '4a6n8n',     # United Kingdom, 22
    'FR': '5n5n11c2n',  # France, 27
    'NL': '4a10n',      # Netherlands, 18
    'BE': '3n7n2n',     # Belgium, 16
    'GR': '3n4n16c',    # Greece, 27
}
_CLASS = {'n': '[0-9]', 'a': '[A-Z]', 'c': '[A-Z0-9]'}


def _bban_regex(structure: str) -> re.Pattern[str]:
    parts = re.findall(r'(\d+)([nac])', structure)
    return re.compile(''.join(f'{_CLASS[k]}{{{n}}}' for n, k in parts) + r'\Z')


def _letters_to_digits(text: str) -> str:
    out = []
    for char in text:
        if char in ASCII_DIGITS:
            out.append(char)
        elif char in ASCII_UPPER:
            out.append(str(ord(char) - ord('A') + 10))
        else:
            raise ValueError(char)
    return ''.join(out)


def mod97_is_valid(text: str) -> bool:
    """ISO 7064 MOD 97-10 over ASCII alphanumerics only."""
    try:
        return len(text) > 0 and int(_letters_to_digits(text)) % 97 == 1
    except ValueError:
        return False


def iban_check_digits(country: str, bban: str) -> str:
    rearranged = _letters_to_digits(bban + country + '00')
    return f'{98 - int(rearranged) % 97:02d}'


def check_iban(number: str, *, iso_check_digit_range: bool = True,
               tr_reserved_digit: bool = False) -> Verdict:
    """Generic ISO 13616 check against the registry subset above.

    The Turkish reserved-digit rule (6th BBAN digit must be '0') is not part
    of the generic registry structure, so it is off by default and must be
    requested with ``tr_reserved_digit=True`` (it is tested as INC-05).
    """
    t = _Trace('IBAN', number)
    if not isinstance(number, str) or len(number) < 5:
        return t.fail('too short to be an IBAN')
    country, check, bban = number[:2], number[2:4], number[4:]
    t.add(f'country = {country}, check digits = {check}, BBAN = {bban}')
    if country not in IBAN_REGISTRY:
        return t.fail(f'country {country!r} not in the oracle registry')
    if not _is_ascii_digits(check):
        return t.fail('check digits must be two decimal digits')
    if iso_check_digit_range and not 2 <= int(check) <= 98:
        return t.fail('check digits must be in the range 02..98 (ISO 13616)')
    structure = IBAN_REGISTRY[country]
    if not _bban_regex(structure).match(bban):
        return t.fail(f'BBAN does not match registry structure {structure}')
    if tr_reserved_digit and country == 'TR' and bban[5] != '0':
        return t.fail('Turkish reserved digit (6th BBAN digit) must be 0')
    try:
        rearranged = _letters_to_digits(bban + country + check)
    except ValueError:
        return t.fail('only ASCII letters and digits are allowed')
    remainder = int(rearranged) % 97
    shown = rearranged if len(rearranged) <= 40 else rearranged[:18] + '...' + rearranged[-18:]
    t.add(f'BBAN + country + check, letters -> 10..35: {shown}')
    t.add(f'N mod 97 = {remainder}   (must be 1)')
    if remainder != 1:
        return t.fail('ISO 7064 MOD 97-10 checksum is wrong')
    return t.ok()


def iban_is_valid(number: str, *, iso_check_digit_range: bool = True,
                  tr_reserved_digit: bool = False) -> bool:
    return check_iban(number, iso_check_digit_range=iso_check_digit_range,
                      tr_reserved_digit=tr_reserved_digit).valid


# ------------------------------------------------------------ type detection
def detect_kind(number: str) -> str | None:
    """Guess the identifier type from the canonical form."""
    if number.isascii() and number.isdigit():
        return {11: 'TCKN', 10: 'VKN'}.get(len(number))
    if len(number) >= 5 and number[:2].isalpha():
        return 'IBAN'
    return None


CHECKERS = {'TCKN': check_tckn, 'VKN': check_vkn, 'IBAN': check_iban}
