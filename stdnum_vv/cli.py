"""Command-line interface: ``python -m stdnum_vv <command>``.

Commands
  check      validate numbers with python-stdnum AND the independent oracle,
             show the check-digit computation step by step and flag disagreements
  incidents  reproduce every defect found in python-stdnum and show if it is still open
  generate   generate valid test numbers (TCKN, VKN, TR IBAN) from the specifications
  analyze    measure how many typing errors each checksum scheme detects
  mutate     run mutation testing of python-stdnum against our test suite
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import TextIO

from stdnum import iban
from stdnum.tr import tckimlik, vkn

from . import detection, oracles
from .incidents import INCIDENTS

STDNUM_VALIDATORS = {'TCKN': tckimlik.validate, 'VKN': vkn.validate, 'IBAN': iban.validate}


# ------------------------------------------------------------------ check
def stdnum_outcome(kind: str, raw: str) -> tuple[bool, str]:
    """(valid, description) as reported by python-stdnum."""
    try:
        STDNUM_VALIDATORS[kind](raw)
    except Exception as exc:  # noqa: BLE001 - any ValidationError subclass
        return False, type(exc).__name__
    return True, 'valid'


def known_incident(kind: str, number: str) -> str | None:
    """Name the known incident that explains a stdnum/oracle disagreement."""
    if kind != 'IBAN' or len(number) < 4:
        return None
    check = number[2:4]
    if not (check.isascii() and check.isdigit()):
        return 'INC-01 (letters in the check-digit field)'
    if int(check) in (0, 1, 99):
        return 'INC-02 (check digits outside 02..98)'
    return None


def check_number(raw: str, kind: str | None, out: TextIO) -> bool:
    """Print the analysis of one number; return True if both sides agree."""
    number = oracles.normalise(raw)
    kind = kind or oracles.detect_kind(number)
    if kind is None:
        out.write(f'{raw}\n  cannot detect the type; use --type TCKN|VKN|IBAN\n\n')
        return True
    verdict = oracles.CHECKERS[kind](number)
    lib_ok, lib_text = stdnum_outcome(kind, raw)
    out.write(f'{number}  [{kind}]\n')
    out.write(f'  python-stdnum : {"VALID" if lib_ok else "INVALID"} ({lib_text})\n')
    oracle_text = 'VALID' if verdict.valid else f'INVALID - {verdict.rule}'
    out.write(f'  specification : {oracle_text}\n')
    for step in verdict.steps:
        out.write(f'      {step}\n')
    agree = lib_ok == verdict.valid
    if not agree:
        reason = known_incident(kind, number)
        out.write('  >>> DISAGREEMENT: python-stdnum deviates from the specification'
                  + (f' - known incident {reason}' if reason else '') + '\n')
    out.write('\n')
    return agree


def cmd_check(args: argparse.Namespace, out: TextIO) -> int:
    agreements = [check_number(n, args.type, out) for n in args.numbers]
    return 0 if all(agreements) else 2


# -------------------------------------------------------------- incidents
def cmd_incidents(_args: argparse.Namespace, out: TextIO) -> int:
    open_count = 0
    for inc in INCIDENTS:
        actual = inc.reproduce()
        status = 'OPEN' if inc.is_open() else 'fixed'
        open_count += status == 'OPEN'
        out.write(f'{inc.id}  [{inc.severity}]  {inc.title}\n')
        out.write(f'    {inc.call}\n')
        out.write(f'    expected: {inc.expected:<16} actual: {actual:<16} -> {status}\n\n')
    out.write(f'{open_count} of {len(INCIDENTS)} incidents are still open '
              'in the installed python-stdnum.\n')
    return 0


# --------------------------------------------------------------- generate
GENERATORS = {
    'TCKN': detection.sample_tckn,
    'VKN': detection.sample_vkn,
    'IBAN': detection.sample_tr_iban,
}


def cmd_generate(args: argparse.Namespace, out: TextIO) -> int:
    rng = random.Random(args.seed)
    for _ in range(args.count):
        out.write(GENERATORS[args.kind](rng) + '\n')
    return 0


# ---------------------------------------------------------------- analyze
def cmd_analyze(args: argparse.Namespace, out: TextIO) -> int:
    report: dict[str, object] = {}
    out.write(f'{"scheme":<10}{"substitutions":>24}{"transpositions":>26}\n')
    for name in detection.SCHEMES:
        size = args.sample if name != 'iban_tr' else max(1, args.sample // 4)
        result, _ = detection.analyse(name, size, seed=args.seed)
        report[name] = result.as_dict()
        s, t = result.substitution, result.transposition
        out.write(f'{name:<10}{s.detected:>9}/{s.total:<7} {s.percent:6.2f} %'
                  f'{t.detected:>9}/{t.total:<7} {t.percent:6.2f} %\n')
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=2), encoding='utf-8')
        out.write(f'written to {args.json}\n')
    return 0


# ----------------------------------------------------------------- mutate
def cmd_mutate(args: argparse.Namespace, out: TextIO) -> int:
    from .mutation import runner

    def progress(line: str) -> None:
        out.write(line + '\n')

    result = runner.run(args.module, selection=args.select, workers=args.workers,
                        progress=progress)
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(result.to_markdown(runner.sources()), encoding='utf-8')
    out.write(f'mutation score {result.score:.1f} % - report written to {args.report}\n')
    return 0


# ----------------------------------------------------------------- parser
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='python -m stdnum_vv',
        description='Verification and validation toolkit for python-stdnum '
                    '(T.C. Kimlik No, VKN, IBAN).')
    sub = parser.add_subparsers(dest='command', required=True)

    p = sub.add_parser('check', help='validate numbers and explain the result')
    p.add_argument('numbers', nargs='+')
    p.add_argument('--type', choices=sorted(oracles.CHECKERS), type=str.upper)
    p.set_defaults(func=cmd_check)

    p = sub.add_parser('incidents', help='reproduce the defects found in python-stdnum')
    p.set_defaults(func=cmd_incidents)

    p = sub.add_parser('generate', help='generate valid test numbers')
    p.add_argument('kind', choices=sorted(GENERATORS), type=str.upper)
    p.add_argument('-n', '--count', type=int, default=5)
    p.add_argument('--seed', type=int, default=None)
    p.set_defaults(func=cmd_generate)

    p = sub.add_parser('analyze', help='checksum error-detection analysis')
    p.add_argument('--sample', type=int, default=500)
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--json', help='also write the results to this JSON file')
    p.set_defaults(func=cmd_analyze)

    p = sub.add_parser('mutate', help='mutation testing (takes 1-2 minutes)')
    p.add_argument('--module', action='append',
                   help='module to mutate (repeatable); default: all four')
    p.add_argument('--select', default='not analysis and not known_defect and not tooling',
                   help='pytest -m expression, e.g. "functional" to score one technique')
    p.add_argument('--workers', type=int)
    p.add_argument('--report', default='reports/mutation_all.md')
    p.set_defaults(func=cmd_mutate)
    return parser


def main(argv: Sequence[str] | None = None, out: TextIO | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args, out or sys.stdout))
