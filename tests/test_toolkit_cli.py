"""Tests of the command-line interface, incident registry and detection module."""

import io
import json
import random

import pytest
from stdnum import iban
from stdnum.tr import tckimlik, vkn

from stdnum_vv import cli, detection
from stdnum_vv.incidents import INCIDENTS, by_id
from stdnum_vv.mutation import ModuleResult, MutationRun

pytestmark = pytest.mark.tooling


def run(*argv):
    out = io.StringIO()
    code = cli.main(list(argv), out=out)
    return code, out.getvalue()


# ------------------------------------------------------------------ check
def test_check_valid_numbers_agree():
    code, text = run('check', '17291716060', '4540536920', 'TR33 0006 1005 1978 6457 8413 26')
    assert code == 0
    assert text.count('python-stdnum : VALID') == 3
    assert 'DISAGREEMENT' not in text


def test_check_shows_the_failing_rule():
    code, text = run('check', '17291716061')
    assert code == 0  # both sides agree that it is invalid
    assert 'InvalidChecksum' in text and '11th digit' in text


@pytest.mark.parametrize(('number', 'incident'), [
    ('TRLY0006100519786457841326', 'INC-01'),
    ('TR002092209500438690125807', 'INC-02'),
])
def test_check_flags_known_incidents(number, incident):
    code, text = run('check', number)
    assert code == 2
    assert 'DISAGREEMENT' in text and incident in text


def test_check_type_override_and_unknown_type():
    _, text = run('check', '12AB')
    assert 'cannot detect the type' in text
    _, text = run('check', '--type', 'vkn', '4540536920')
    assert '[VKN]' in text


# -------------------------------------------------------------- incidents
def test_incidents_command_reports_all_open_in_stdnum_2_2():
    code, text = run('incidents')
    assert code == 0
    assert f'{len(INCIDENTS)} of {len(INCIDENTS)} incidents are still open' in text


def test_incident_registry():
    assert all(inc.is_open() for inc in INCIDENTS)
    assert by_id('inc-02').expected == 'InvalidChecksum'
    with pytest.raises(KeyError):
        by_id('INC-99')


# --------------------------------------------------------------- generate
@pytest.mark.parametrize(('kind', 'validator'), [
    ('tckn', tckimlik.is_valid), ('vkn', vkn.is_valid), ('iban', iban.is_valid)])
def test_generated_numbers_are_valid_and_reproducible(kind, validator):
    _, first = run('generate', kind, '-n', '20', '--seed', '3')
    _, second = run('generate', kind, '-n', '20', '--seed', '3')
    numbers = first.split()
    assert first == second and len(numbers) == 20
    assert all(validator(n) for n in numbers)


# ---------------------------------------------------------------- analyze
def test_analyze_writes_json(tmp_path):
    target = tmp_path / 'ed.json'
    code, text = run('analyze', '--sample', '20', '--json', str(target))
    data = json.loads(target.read_text(encoding='utf-8'))
    assert code == 0 and set(data) == {'tckimlik', 'vkn', 'iban_tr'}
    assert data['iban_tr']['substitution']['rate_percent'] == 100.0
    assert 'tckimlik' in text


def test_detection_helpers():
    assert detection.Rate(0, 0).percent == 100.0
    assert len(list(detection.substitutions('123'))) == 27
    assert [i for i, _ in detection.transpositions('1123')] == [1, 2]   # 1-1 skipped
    rng = random.Random(0)
    assert detection.sample_tckn(rng)[0] != '0'


# ----------------------------------------------------------------- mutate
def test_mutate_command_writes_report(tmp_path, monkeypatch):
    from stdnum_vv.mutation import runner

    fake = MutationRun('functional', [ModuleResult('stdnum.tr.vkn', ())])
    monkeypatch.setattr(runner, 'run', lambda *a, **k: fake)
    report = tmp_path / 'm.md'
    code, text = run('mutate', '--module', 'stdnum.tr.vkn', '--report', str(report))
    assert code == 0 and report.exists()
    assert 'mutation score' in text


# ------------------------------------------------------ end-to-end checks
def test_module_entry_point():
    import subprocess
    import sys

    proc = subprocess.run([sys.executable, '-m', 'stdnum_vv', 'check', '4540536920'],
                          capture_output=True, text=True, check=False)
    assert proc.returncode == 0 and 'VALID' in proc.stdout


def test_known_incident_only_for_iban_check_field():
    assert cli.known_incident('TCKN', '17291716060') is None
    assert cli.known_incident('IBAN', 'TR33' + '0' * 22) is None


@pytest.mark.analysis  # slow: really runs pytest once per mutant
def test_real_mutation_run_on_vkn(tmp_path):
    from stdnum_vv.mutation import Outcome, runner

    lines = []
    result = runner.run(['stdnum.tr.vkn'], selection='functional', workers=4,
                        work_dir=tmp_path, progress=lines.append)
    module = result.results[0]
    assert len(module.rows) == 36
    assert module.counts[Outcome.ERROR] == 0
    assert module.score == 100.0          # functional tests kill every VKN mutant
    assert any('36 mutants' in line for line in lines)
