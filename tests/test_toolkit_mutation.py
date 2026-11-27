"""Unit tests of the mutation-testing engine (stdnum_vv.mutation)."""

import ast

import pytest

from stdnum_vv.mutation import (
    ModuleResult,
    MutationRun,
    Operator,
    Outcome,
    classify,
    enumerate_mutants,
    render,
)

pytestmark = pytest.mark.tooling

SOURCE = '''
"""Module docstring - must never be mutated."""


def f(a, b):
    """Function docstring - must never be mutated."""
    if a == b and not a:
        raise ValueError('x')
    return a % 10 + 2 ** b


def check_kps():
    return 1 + 1
'''
SKIP = frozenset({'check_kps'})


def _ops(mutants):
    return sorted(m.operator for m in mutants)


def test_every_operator_is_found_and_docstrings_are_skipped():
    mutants = enumerate_mutants(SOURCE, 'm', SKIP)
    ops = _ops(mutants)
    # ROR(==), LCR(and), UOD(not), CRP('x'), SDL(raise), AOR(%, +, **), CRP(10 +-1, 2 +-1)
    assert ops.count(Operator.AOR) == 3
    assert ops.count(Operator.ROR) == 1
    assert ops.count(Operator.LCR) == 1
    assert ops.count(Operator.UOD) == 1
    assert ops.count(Operator.SDL) == 1
    assert ops.count(Operator.CRP) == 5          # 'x' -> '', 10 +-1, 2 +-1
    assert not any('docstring' in m.description for m in mutants)


def test_skipped_function_is_not_mutated():
    with_skip = enumerate_mutants(SOURCE, 'm', SKIP)
    without = enumerate_mutants(SOURCE, 'm')
    assert len(without) == len(with_skip) + 5   # 1 + 1 -> AOR + 2 x CRP per constant
    assert all(m.line < 12 for m in with_skip)


def test_each_mutant_changes_exactly_the_source_and_still_compiles():
    baseline = render(SOURCE, None, SKIP)
    rendered = set()
    for mutant in enumerate_mutants(SOURCE, 'm', SKIP):
        mutated = render(SOURCE, mutant, SKIP)
        assert mutated != baseline, mutant
        compile(mutated, '<mutant>', 'exec')
        rendered.add(mutated)
    assert len(rendered) == len(enumerate_mutants(SOURCE, 'm', SKIP))  # all distinct


def test_enumeration_is_stable_between_calls():
    assert enumerate_mutants(SOURCE, 'm', SKIP) == enumerate_mutants(SOURCE, 'm', SKIP)


def test_ror_mutant_really_negates_the_comparison():
    ror = next(m for m in enumerate_mutants(SOURCE, 'm', SKIP) if m.operator is Operator.ROR)
    tree = ast.parse(render(SOURCE, ror, SKIP))
    compare = next(n for n in ast.walk(tree) if isinstance(n, ast.Compare))
    assert isinstance(compare.ops[0], ast.NotEq)


def test_mutant_behaves_differently():
    sdl = next(m for m in enumerate_mutants(SOURCE, 'm', SKIP) if m.operator is Operator.SDL)
    namespace: dict = {}
    exec(render(SOURCE, sdl, SKIP), namespace)  # noqa: S102 - our own test source
    assert namespace['f'](0, 0) == 0 % 10 + 2 ** 0   # raise was deleted


@pytest.mark.parametrize(('code', 'outcome'), [
    (0, Outcome.SURVIVED), (1, Outcome.KILLED), (None, Outcome.TIMEOUT),
    (2, Outcome.ERROR), (4, Outcome.ERROR), (5, Outcome.ERROR),
])
def test_classify_pytest_exit_codes(code, outcome):
    assert classify(code) is outcome


def _rows(*outcomes):
    mutants = enumerate_mutants(SOURCE, 'm', SKIP)
    return tuple(zip(mutants, outcomes, strict=False))


def test_score_excludes_incompetent_mutants_and_counts_timeouts():
    result = ModuleResult('m', _rows(Outcome.KILLED, Outcome.KILLED, Outcome.TIMEOUT,
                                     Outcome.SURVIVED, Outcome.ERROR))
    assert result.competent == 4
    assert result.detected == 3
    assert result.score == pytest.approx(75.0)
    assert [m.index for m in result.survivors()] == [3]


def test_run_report_lists_survivors_with_their_source_line():
    run = MutationRun('functional', [ModuleResult('m', _rows(Outcome.KILLED, Outcome.SURVIVED))])
    text = run.to_markdown({'m': SOURCE})
    assert '**50.0 %**' in text
    assert '| `m` | 1 |' in text and '`if a == b and not a:`' in text
