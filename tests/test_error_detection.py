"""Checksum error-detection analysis (validation of fitness for purpose).

Uses stdnum_vv.detection: for a sample of valid numbers, EVERY single-digit
substitution and EVERY adjacent transposition is applied, and the test
measures how many corrupted numbers python-stdnum rejects. Results are
written to reports/error_detection.json for the report.

Analytical expectations (docs/FORMAL_VERIFICATION.md):
  * TCKN: an adjacent transposition of a, b anywhere in digits 1..10 is
    undetected IF AND ONLY IF |a - b| == 5 (Theorem 3). Our first hypothesis
    said "positions 1..9"; the measurement refuted it for the pair 9/10.
  * VKN and IBAN (MOD 97-10) detect all single digit substitutions.
"""

import json
from pathlib import Path

import pytest

from stdnum_vv import detection

pytestmark = pytest.mark.analysis

SAMPLE = 1000
REPORT = Path(__file__).resolve().parent.parent / 'reports' / 'error_detection.json'
_results: dict[str, object] = {}


def _record(result):
    _results[result.name] = result.as_dict()
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(_results, indent=2), encoding='utf-8')


def test_tckn_error_detection():
    """ED-01"""
    result, numbers = detection.analyse('tckimlik', SAMPLE, seed=1)
    _record(result)
    assert result.substitution.detected == result.substitution.total
    assert set(result.undetected_transpositions) == \
        detection.predicted_tckn_undetected(numbers)


def test_vkn_error_detection():
    """ED-02"""
    result, _ = detection.analyse('vkn', SAMPLE, seed=2)
    _record(result)
    assert result.substitution.detected == result.substitution.total
    assert result.transposition.percent > 90


def test_iban_error_detection():
    """ED-03: MOD 97-10 detects all single substitutions and transpositions."""
    result, _ = detection.analyse('iban_tr', SAMPLE // 4, seed=3)
    _record(result)
    assert result.substitution.detected == result.substitution.total
    assert not result.undetected_transpositions
