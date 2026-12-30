"""With no internet, tables kept from a nearby place are used, for every kind.

TowerWitch keeps what it fetched for a place in radio_cache, and with no
internet and nothing kept for the exact place it looks for what was kept
within 50 miles. That worked for repeaters only. The Skywarn and NOAA
tables are kept under a key that begins with the kind's own name, and the
search read that name as a latitude: it stopped with "could not convert
string to float: 'skywarn'" in the log and found nothing. Proves:

- Skywarn, NOAA and repeater tables kept for a place are found from a
  place a few miles away, and the nearest kept one is the one used.
- What was kept more than 50 miles away is not used.
- A file in the folder that is not a kept table does not stop the search.
- Nothing is printed about an error.

The places are Iowa towns that are nobody's. No network; the folder is a
temporary one. Run it directly: python test_nearby_cache.py
"""
import contextlib
import importlib.util
import io
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("towerwitch_p", os.path.join(HERE, "TowerWitch-P.py"))
tw = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(tw)

failed = 0


def check(label, got, want):
    global failed
    ok = got == want
    failed += 0 if ok else 1
    print("%s  %s" % ("ok  " if ok else "FAIL", label))
    if not ok:
        print("      got  %r\n      want %r" % (got, want))


AMES, NEVADA, BOONE, DAVENPORT = (42.031, -93.632), (42.023, -93.452), (42.060, -93.880), (41.524, -90.578)
KEYS = {"repeaters": "%.3f_%.3f_25", "skywarn": "skywarn_%.3f_%.3f_100", "noaa": "noaa_%.3f_%.3f_100"}

with tempfile.TemporaryDirectory() as folder:
    api = object.__new__(tw.RadioReferenceAPI)
    api.cache_dir = folder
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        for kind, key in KEYS.items():
            api.save_to_cache(kind, key % BOONE, [{"from": "Boone"}])
            api.save_to_cache(kind, key % NEVADA, [{"from": "Nevada"}])
            api.save_to_cache(kind, key % DAVENPORT, [{"from": "Davenport"}])
        with open(os.path.join(folder, "skywarn_notes.json"), "w") as f:
            f.write("not a table")
        found = {kind: api.load_last_known_good(kind, key % AMES) for kind, key in KEYS.items()}
        for name in os.listdir(folder):
            if "Davenport" not in open(os.path.join(folder, name)).read():
                os.remove(os.path.join(folder, name))
        far = {kind: api.load_last_known_good(kind, key % AMES) for kind, key in KEYS.items()}
    for kind in KEYS:
        check("%s kept nearby are used, the nearest of them" % kind, found[kind], [{"from": "Nevada"}])
        check("%s kept more than 50 miles away are not" % kind, far[kind], [])
    check("nothing is said about an error", "Error" in said.getvalue(), False)

print("all passed" if not failed else "%d failed" % failed)
sys.exit(1 if failed else 0)
