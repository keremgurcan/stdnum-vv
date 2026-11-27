"""Runs the test suite against every mutant and scores the result.

For every mutant the mutated module is written to a work directory and the
test suite runs in a subprocess with STDNUM_MUTANT_MODULE / STDNUM_MUTANT_FILE
set; ``tests/conftest.py`` then injects the mutant into ``sys.modules`` before
any test imports it. ``./upstream`` is never modified.

Classification by pytest exit code:
    1        -> KILLED    (a test failed)
    0        -> SURVIVED
    timeout  -> TIMEOUT   (counted as detected, reported separately)
    other    -> ERROR     (mutant crashed at import / collection: an
                           "incompetent" mutant, excluded from the score)
Mutation score = (killed + timeout) / (total - error).
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from collections import Counter
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from .operators import Mutant, enumerate_mutants, render

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SUT = PROJECT_ROOT / 'upstream' / 'stdnum'

TARGETS: dict[str, Path] = {
    'stdnum.tr.tckimlik': SUT / 'tr' / 'tckimlik.py',
    'stdnum.tr.vkn': SUT / 'tr' / 'vkn.py',
    'stdnum.iso7064.mod_97_10': SUT / 'iso7064' / 'mod_97_10.py',
    'stdnum.iban': SUT / 'iban.py',
}
SKIP_FUNCTIONS = frozenset({'check_kps'})  # needs the online NVI service
DEFAULT_SELECTION = 'not analysis and not known_defect and not tooling'


class Outcome(StrEnum):
    KILLED = 'killed'
    SURVIVED = 'survived'
    TIMEOUT = 'timeout'
    ERROR = 'error'


def classify(returncode: int | None) -> Outcome:
    """Map a pytest exit code (None = timeout) to an outcome."""
    if returncode is None:
        return Outcome.TIMEOUT
    return {0: Outcome.SURVIVED, 1: Outcome.KILLED}.get(returncode, Outcome.ERROR)


@dataclass(frozen=True)
class ModuleResult:
    module: str
    rows: tuple[tuple[Mutant, Outcome], ...]

    @property
    def counts(self) -> Counter[Outcome]:
        return Counter(outcome for _, outcome in self.rows)

    @property
    def detected(self) -> int:
        return self.counts[Outcome.KILLED] + self.counts[Outcome.TIMEOUT]

    @property
    def competent(self) -> int:
        return len(self.rows) - self.counts[Outcome.ERROR]

    @property
    def score(self) -> float:
        return 100.0 * self.detected / self.competent if self.competent else 0.0

    def survivors(self) -> list[Mutant]:
        return [m for m, o in self.rows if o is Outcome.SURVIVED]


@dataclass
class MutationRun:
    selection: str
    results: list[ModuleResult] = field(default_factory=list)
    seconds: float = 0.0

    @property
    def score(self) -> float:
        competent = sum(r.competent for r in self.results)
        return 100.0 * sum(r.detected for r in self.results) / competent if competent else 0.0

    def to_markdown(self, sources: dict[str, str]) -> str:
        lines = ['# Mutation testing report', '',
                 f'System under test: python-stdnum 2.2. Runtime: {self.seconds:.0f} s.',
                 f'Tests used (pytest -m): `{self.selection}`', '',
                 '| Module | Mutants | Killed | Timeout | Error (excluded) | Survived | Score |',
                 '|---|---:|---:|---:|---:|---:|---:|']
        for r in self.results:
            c = r.counts
            lines.append(f'| `{r.module}` | {len(r.rows)} | {c[Outcome.KILLED]} | '
                         f'{c[Outcome.TIMEOUT]} | {c[Outcome.ERROR]} | '
                         f'{c[Outcome.SURVIVED]} | {r.score:.1f} % |')
        total = sum(len(r.rows) for r in self.results)
        errors = sum(r.counts[Outcome.ERROR] for r in self.results)
        survived = sum(r.counts[Outcome.SURVIVED] for r in self.results)
        lines.append(f'| **Total** | {total} | | | {errors} | {survived} | **{self.score:.1f} %** |')
        lines += ['', '## Surviving mutants', '',
                  'Each survivor is either an *equivalent mutant* (same behaviour as the',
                  'original for every input) or a gap in the test suite.', '',
                  '| Module | # | Line | Operator | Change | Source line |',
                  '|---|---:|---:|---|---|---|']
        for r in self.results:
            src = sources[r.module].splitlines()
            for m in r.survivors():
                code = src[m.line - 1].strip().replace('|', '\\|')
                lines.append(f'| `{r.module}` | {m.index} | {m.line} | {m.operator} '
                             f'| `{m.description}` | `{code}` |')
        return '\n'.join(lines) + '\n'


def run_tests(module: str, source_file: Path, selection: str,
              timeout_s: float = 180) -> Outcome:
    env = dict(os.environ, STDNUM_MUTANT_MODULE=module, STDNUM_MUTANT_FILE=str(source_file),
               HYPOTHESIS_PROFILE='mutation')
    cmd = [sys.executable, '-m', 'pytest', '-x', '-q', '-p', 'no:cacheprovider',
           '-m', selection, 'tests']
    try:
        proc = subprocess.run(cmd, cwd=PROJECT_ROOT, env=env, capture_output=True,
                              timeout=timeout_s, check=False)
    except subprocess.TimeoutExpired:
        return classify(None)
    return classify(proc.returncode)


def run(modules: Sequence[str] | None = None, *, selection: str = DEFAULT_SELECTION,
        workers: int | None = None, work_dir: Path | None = None,
        progress: Callable[[str], None] = print) -> MutationRun:
    """Mutate every target module and run the selected tests against each mutant."""
    work = work_dir or PROJECT_ROOT / 'mutation' / '_work'
    work.mkdir(parents=True, exist_ok=True)
    workers = workers or max(1, (os.cpu_count() or 2) // 2)
    run_result = MutationRun(selection)
    start = time.perf_counter()
    for module in modules or list(TARGETS):
        source = TARGETS[module].read_text(encoding='utf-8')
        baseline_source = render(source, None, SKIP_FUNCTIONS)
        baseline = work / f'{module.replace(".", "_")}_baseline.py'
        baseline.write_text(baseline_source, encoding='utf-8')
        if run_tests(module, baseline, selection) is not Outcome.SURVIVED:
            raise RuntimeError(f'baseline failed for {module}: the unmutated suite must pass')
        mutants = enumerate_mutants(source, module, SKIP_FUNCTIONS)
        progress(f'{module}: {len(mutants)} mutants')

        def one(mutant: Mutant, source: str = source,
                baseline_source: str = baseline_source) -> tuple[Mutant, Outcome]:
            mutated = render(source, mutant, SKIP_FUNCTIONS)
            if mutated == baseline_source:
                raise RuntimeError(f'mutation not applied: {mutant}')
            path = work / f'{mutant.module.replace(".", "_")}_{mutant.index:03d}.py'
            path.write_text(mutated, encoding='utf-8')
            return mutant, run_tests(mutant.module, path, selection)

        # threads are enough: every worker waits on its own pytest subprocess
        with ThreadPoolExecutor(max_workers=workers) as pool:
            rows = tuple(pool.map(one, mutants))
        result = ModuleResult(module, rows)
        run_result.results.append(result)
        progress(f'  {dict(result.counts)}  score {result.score:.1f} %')
    run_result.seconds = time.perf_counter() - start
    return run_result


def sources() -> dict[str, str]:
    return {m: p.read_text(encoding='utf-8') for m, p in TARGETS.items()}
