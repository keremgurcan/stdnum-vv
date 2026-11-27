"""Shared pytest configuration.

1. Hypothesis profiles ("default" for normal runs, "mutation" for the fast,
   deterministic runs used by stdnum_vv.mutation, "thorough" for long runs).
2. Mutant injection: when STDNUM_MUTANT_MODULE / STDNUM_MUTANT_FILE are set,
   the named module is replaced in sys.modules by the mutated source file
   BEFORE any test module imports it. This is how the mutation runner swaps
   one module of the system under test without touching ./upstream.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import random
import sys
from pathlib import Path

from hypothesis import HealthCheck, settings

sys.path.insert(0, str(Path(__file__).parent))

settings.register_profile('default', max_examples=300, deadline=None)
settings.register_profile(
    'mutation', max_examples=60, deadline=None, derandomize=True, database=None,
    suppress_health_check=[HealthCheck.too_slow])
settings.register_profile('thorough', max_examples=5000, deadline=None)
settings.load_profile(os.environ.get('HYPOTHESIS_PROFILE', 'default'))


def _inject_mutant() -> None:
    name = os.environ.get('STDNUM_MUTANT_MODULE')
    path = os.environ.get('STDNUM_MUTANT_FILE')
    if not name and not path:
        return
    if not (name and path):
        raise RuntimeError('set both STDNUM_MUTANT_MODULE and STDNUM_MUTANT_FILE')
    parent_name, _, child = name.rpartition('.')
    parent = importlib.import_module(parent_name)
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f'cannot load mutant {path}')
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    setattr(parent, child, module)
    assert Path(sys.modules[name].__file__).resolve() == Path(path).resolve()


_inject_mutant()


def make_rng(seed: int = 4013) -> random.Random:
    """Deterministic RNG so sampled test data is reproducible."""
    return random.Random(seed)
