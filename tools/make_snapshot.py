"""Record the current behaviour of the validators as a regression baseline.

Run once against the approved version (python-stdnum 2.2):
    python tools/make_snapshot.py
The snapshot is stored in tests/data/regression_snapshot.json and compared by
tests/test_regression.py on every later run.
"""

from __future__ import annotations

import json
import random
import re
from pathlib import Path

from stdnum import iban
from stdnum.tr import tckimlik, vkn

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM_TESTS = ROOT / 'upstream' / 'tests'
SNAPSHOT = ROOT / 'tests' / 'data' / 'regression_snapshot.json'

MODULES = {'tckimlik': tckimlik, 'vkn': vkn, 'iban': iban}
UPSTREAM_FILES = {
    'tckimlik': 'test_tr_tckimlik.doctest',
    'vkn': 'test_tr_vkn.doctest',
    'iban': 'test_iban.doctest',
}


def outcome(module, number: str) -> str:
    try:
        return 'OK:' + module.validate(number)
    except Exception as exc:  # noqa: BLE001 - record any exception type
        return type(exc).__name__


def upstream_numbers(name: str) -> list[str]:
    text = (UPSTREAM_TESTS / UPSTREAM_FILES[name]).read_text(encoding='utf-8')
    lines = [line[4:].strip() for line in text.splitlines() if line.startswith('... ')]
    return sorted({line for line in lines if line and not re.search(r"[()'=]", line)})


def mutated_corpus(numbers: list[str], rng: random.Random, count: int) -> list[str]:
    out = []
    for _ in range(count):
        s = rng.choice(numbers)
        i = rng.randrange(len(s))
        out.append(s[:i] + rng.choice('0123456789') + s[i + 1:])
    return out


def build() -> dict[str, dict[str, str]]:
    rng = random.Random(2026)
    snapshot = {}
    for name, module in MODULES.items():
        corpus = upstream_numbers(name)
        corpus += mutated_corpus(corpus, rng, 200)
        snapshot[name] = {n: outcome(module, n) for n in sorted(set(corpus))}
    return snapshot


if __name__ == '__main__':
    data = build()
    SNAPSHOT.parent.mkdir(parents=True, exist_ok=True)
    SNAPSHOT.write_text(json.dumps(data, indent=1, ensure_ascii=True), encoding='utf-8')
    for name, cases in data.items():
        valid = sum(v.startswith('OK:') for v in cases.values())
        print(f'{name}: {len(cases)} inputs, {valid} valid')
