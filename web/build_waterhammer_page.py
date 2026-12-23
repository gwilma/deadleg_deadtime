"""Build web/waterhammer.html: the water hammer calculator as one self-contained page.

    python web/build_waterhammer_page.py

The page's model (web/waterhammer.js) is a port of waterhammer/model.py; this script
injects the property tables from waterhammer/properties.py so all three
versions (Python, Excel, web) use one data set. web/check_waterhammer_js.py compares the
JavaScript with the Python model.
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from waterhammer import screening  # noqa: E402
from waterhammer.model import VALVE_CLOSURE_TIMES  # noqa: E402
from waterhammer.properties import (  # noqa: E402
    _WATER_DENSITY,
    _WATER_SOUND_SPEED,
    _WATER_VAPOUR_PRESSURE,
    ALUMINIUM,
    MATERIALS,
    PRESETS,
)


def data() -> dict:
    mats = {k: {"name": m.name, "poisson": m.poisson, "roughness": m.roughness, "modulus": m.modulus}
            for k, m in MATERIALS.items()}
    presets = {}
    for key, p in PRESETS.items():
        mkey = next(k for k, m in MATERIALS.items() if m is p.material)
        presets[key] = {"name": p.name, "od": p.outer_diameter_mm, "wall": p.wall_mm, "material": mkey,
                        "al": p.aluminium_mm}
    return {
        "water": {"density": _WATER_DENSITY, "sound": _WATER_SOUND_SPEED, "vapour": _WATER_VAPOUR_PRESSURE},
        "materials": mats,
        "aluminium": {"modulus": ALUMINIUM.modulus},
        "presets": presets,
        "valves": VALVE_CLOSURE_TIMES,
    }


def model_js() -> str:
    src = (HERE / "waterhammer.js").read_text()
    return src.replace("/*DATA*/null", json.dumps(data(), separators=(",", ":")))


def screening_js() -> str:
    """web/waterhammer_screening.js with the devices, ratings and rule from waterhammer/screening.py."""
    d = {
        "devices": {k: asdict(v) for k, v in screening.DEVICES.items()},
        "ratings": screening._RATINGS,
        "pdi": screening.PDI_CLASSES,
        "rule": {"surgeLimit": screening.SURGE_LIMIT, "minVelocityFraction": screening.MIN_VELOCITY_FRACTION,
                 "practicalClosure": screening.PRACTICAL_CLOSURE, "longRun": screening.LONG_RUN,
                 "tallStatic": screening.TALL_STATIC, "pdiHighPressure": screening.PDI_HIGH_PRESSURE,
                 "pdiShortBranch": screening.PDI_SHORT_BRANCH},
    }
    src = (HERE / "waterhammer_screening.js").read_text()
    return src.replace("/*SCREENING*/null", json.dumps(d, separators=(",", ":"), ensure_ascii=False))


def build() -> Path:
    page = (HERE / "waterhammer_template.html").read_text().replace("/*MODEL*/", model_js())
    out = HERE / "waterhammer.html"
    out.write_text(page)
    return out


if __name__ == "__main__":
    print(build())
