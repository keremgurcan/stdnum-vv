"""Checksum error-detection analysis.

A check-digit scheme exists to catch typing errors. For a sample of valid
numbers, this module applies EVERY single-digit substitution and EVERY
adjacent transposition, then measures how many of the corrupted numbers the
validator rejects.

Valid sample numbers are generated with the independent oracles, so the
measurement does not trust the validator under test to produce its own
test data.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from stdnum import iban
from stdnum.tr import tckimlik, vkn

from . import oracles

Validator = Callable[[str], bool]
DIGITS = '0123456789'


@dataclass(frozen=True)
class Rate:
    detected: int
    total: int

    @property
    def percent(self) -> float:
        return 100.0 * self.detected / self.total if self.total else 100.0


@dataclass(frozen=True)
class DetectionResult:
    name: str
    sample_size: int
    substitution: Rate
    transposition: Rate
    # (valid number, index i) for every undetected swap of positions i, i+1
    undetected_transpositions: tuple[tuple[str, int], ...]

    def as_dict(self) -> dict[str, object]:
        return {
            'sample_size': self.sample_size,
            'substitution': {'detected': self.substitution.detected,
                             'total': self.substitution.total,
                             'rate_percent': round(self.substitution.percent, 3)},
            'transposition': {'detected': self.transposition.detected,
                              'total': self.transposition.total,
                              'rate_percent': round(self.transposition.percent, 3)},
            'undetected_transposition_examples': [
                f'{s} (positions {i + 1}/{i + 2})'
                for s, i in self.undetected_transpositions[:5]],
        }


@dataclass(frozen=True)
class Scheme:
    """How to sample, corrupt and validate one identifier type."""

    name: str
    sampler: Callable[[random.Random], str]
    validator: Validator
    first: int = 0  # first position that may be corrupted
    admissible: Callable[[str], bool] = lambda _m: True


def _digits(rng: random.Random, n: int) -> str:
    return ''.join(rng.choice(DIGITS) for _ in range(n))


def sample_tckn(rng: random.Random) -> str:
    prefix = str(rng.randint(1, 9)) + _digits(rng, 8)
    return prefix + oracles.tckn_check_digits(prefix)


def sample_vkn(rng: random.Random) -> str:
    prefix = _digits(rng, 9)
    return prefix + oracles.vkn_check_digit(prefix)


def sample_tr_iban(rng: random.Random) -> str:
    bban = _digits(rng, 22)
    return 'TR' + oracles.iban_check_digits('TR', bban) + bban


SCHEMES: dict[str, Scheme] = {
    # a corrupted TCKN starting with 0 is rejected for format, not checksum
    'tckimlik': Scheme('tckimlik', sample_tckn, tckimlik.is_valid,
                       admissible=lambda m: m[0] != '0'),
    'vkn': Scheme('vkn', sample_vkn, vkn.is_valid),
    # the country code is not protected by digits; corrupt from position 2
    'iban_tr': Scheme('iban_tr', sample_tr_iban, iban.is_valid, first=2),
}


def substitutions(number: str, first: int = 0) -> Iterable[str]:
    for i in range(first, len(number)):
        for d in DIGITS:
            if d != number[i]:
                yield number[:i] + d + number[i + 1:]


def transpositions(number: str, first: int = 0) -> Iterable[tuple[int, str]]:
    for i in range(first, len(number) - 1):
        if number[i] != number[i + 1]:
            yield i, number[:i] + number[i + 1] + number[i] + number[i + 2:]


def measure(scheme: Scheme, numbers: Sequence[str]) -> DetectionResult:
    sub_hit = sub_total = tr_hit = tr_total = 0
    undetected: list[tuple[str, int]] = []
    for s in numbers:
        for m in substitutions(s, scheme.first):
            if scheme.admissible(m):
                sub_total += 1
                sub_hit += not scheme.validator(m)
        for i, m in transpositions(s, scheme.first):
            if scheme.admissible(m):
                tr_total += 1
                if scheme.validator(m):
                    undetected.append((s, i))
                else:
                    tr_hit += 1
    return DetectionResult(scheme.name, len(numbers), Rate(sub_hit, sub_total),
                           Rate(tr_hit, tr_total), tuple(undetected))


def analyse(name: str, sample_size: int, seed: int = 0) -> tuple[DetectionResult, list[str]]:
    """Measure one scheme on a reproducible random sample."""
    scheme = SCHEMES[name]
    rng = random.Random(seed)
    numbers = [scheme.sampler(rng) for _ in range(sample_size)]
    return measure(scheme, numbers), numbers


def predicted_tckn_undetected(numbers: Iterable[str]) -> set[tuple[str, int]]:
    """Theorem 3: a swap within digits 1..10 is undetected iff |a - b| == 5."""
    return {
        (s, i) for s in numbers for i in range(9)
        if abs(int(s[i]) - int(s[i + 1])) == 5
        and (s[:i] + s[i + 1] + s[i] + s[i + 2:])[0] != '0'}
