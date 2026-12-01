"""The seed list is not a lookup.

TowerWitch-P.py hands out seven machines around Brainerd and St. Cloud when
it has nothing else, the same whatever position was asked, and it used to
write them into radio_cache under that position. ELMER and this service
both read radio_cache, so a station typed in at EN26 or in Montana got
Brainerd's repeaters as if they had been found there. This proves the
service passes such a file over and still reads a real one beside it.
Run it directly: python test_repeater_seed.py
"""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import repeater_service  # noqa: E402

failed = 0


def check(label, got, want):
    global failed
    ok = got == want
    failed += not ok
    print(("ok   " if ok else "FAIL ") + label + ("" if ok else "  got %r want %r" % (got, want)))


SEED_ROWS = [{"call": "W0BTO", "frequency": 146.760, "output": 146.760, "lat": 46.3583, "lon": -94.2003},
             {"call": "KC0TZF", "output": 147.300, "lat": 45.9763, "lon": -94.3625},
             {"call": "W0RTN", "output": 444.550, "lat": 45.5372, "lon": -94.1653}]
REAL_ROWS = [{"call": "W0BTO", "output": 146.760, "lat": 46.3583, "lon": -94.2003},
             {"call": "K7ABC", "output": 146.940, "lat": 45.68, "lon": -111.04}]

check("the seed list, or part of it, is the seed", repeater_service.is_seed(SEED_ROWS), True)
check("a list with one machine of its own is not", repeater_service.is_seed(REAL_ROWS), False)
check("an empty list is not the seed", repeater_service.is_seed([]), False)
check("output written as text still matches", repeater_service.is_seed([{"call": "w0aih", "output": "444.025"}]), True)

with tempfile.TemporaryDirectory() as tmp:
    seed = Path(tmp) / "repeaters_46.600_-94.300_50.json"
    seed.write_text(json.dumps({"timestamp": "2026-11-30T12:00:00", "data": SEED_ROWS}))
    real = Path(tmp) / "repeaters_45.680_-111.040_50.json"
    real.write_text(json.dumps({"timestamp": "2026-11-30T12:00:00", "data": REAL_ROWS}))
    check("a seed file is passed over", repeater_service._from_cache(seed), [])
    check("a real lookup beside it is read", sorted(r["call"] for r in repeater_service._from_cache(real)),
          ["K7ABC", "W0BTO"])

print("%d failed" % failed if failed else "all passed")
sys.exit(1 if failed else 0)
