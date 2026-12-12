"""Independent re-derivations of every computed key in the Roller Coaster course and tests.

Each `oracles_*.py` defines `ORACLES = {kind: fn(inputs) -> answer}`. An oracle is written from the rule text or
from first principles by a DIFFERENT method than app/services/rc_course/derive.py (brute-force enumeration, exact
fractions, step-by-step simulation, energy search) and must not import the production derive module. The test
`tests/test_rc_course_2027.py` runs every checkpoint and worked example's recorded `spec` through the oracle of its
`kind` and compares with the recorded answer (numbers: relative tolerance 1e-6; everything else: equality).
"""
from __future__ import annotations

import importlib
import pkgutil

ORACLES: dict = {}


def load() -> dict:
    ORACLES.clear()
    for info in pkgutil.iter_modules(__path__):
        if info.name.startswith("oracles_"):
            mod = importlib.import_module(f"{__name__}.{info.name}")
            for kind, fn in mod.ORACLES.items():
                if kind in ORACLES:
                    raise ValueError(f"two oracles for {kind}")
                ORACLES[kind] = fn
    return ORACLES
