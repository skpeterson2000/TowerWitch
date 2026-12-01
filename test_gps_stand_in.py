"""With gpsd present and no fix, TowerWitch takes ELMER's word.

A Pi with gpsd and a receiver that never locks - indoors, unplugged, or no
receiver at all - used to sit on the Minneapolis default for good, and
looked repeaters up for Minneapolis while the operator's QTH was typed into
ELMER beside it. This drives the GPS worker's stand-in with a made-up ELMER
answer: after the grace period it moves to the typed QTH, follows a new one,
and steps aside the moment the receiver here has a fix. No network, no gpsd.
Run it directly: python test_gps_stand_in.py
"""
import importlib.util
import os
import sys
import threading
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import elmer_link  # noqa: E402
from PyQt5.QtCore import Qt  # noqa: E402

spec = importlib.util.spec_from_file_location("towerwitch_p", os.path.join(HERE, "TowerWitch-P.py"))
tw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tw)

failed = 0


def check(label, got, want):
    global failed
    ok = got == want
    failed += not ok
    print(("ok   " if ok else "FAIL ") + label + ("" if ok else "  got %r want %r" % (got, want)))


answer = {"located": False, "qth": {"lat": 46.6, "lon": -94.3, "short": "EN26uo"}, "sleuth": {}}
elmer_link.position = lambda timeout=2.0: answer


class Heard:
    error = None
    port = 0


elmer_link.listen = lambda port=0: Heard()
elmer_link.NO_FIX_GRACE = 0.5

worker = tw.GPSWorker()
moves, words = [], []
worker.gps_data_signal.connect(lambda *a: moves.append(a[:2]), Qt.DirectConnection)
worker.gps_source_signal.connect(lambda *a: words.append(a[0]), Qt.DirectConnection)
worker.last_fix_at = time.time()
threading.Thread(target=worker.stand_in_while_no_fix, daemon=True).start()


def wait(cond, limit=15.0):
    end = time.time() + limit
    while time.time() < end and not cond():
        time.sleep(0.1)
    return cond()


check("nothing is taken inside the grace period", moves, [])
check("after it, the QTH typed into ELMER is taken", wait(lambda: moves) and moves[0], (46.6, -94.3))
check("and said to be the QTH", "QTH on file" in words[-1], True)
check("the worker counts as borrowing", worker.borrowed, True)
answer = {"located": False, "qth": {"lat": 45.68, "lon": -111.04, "short": "DN45"}, "sleuth": {}}
check("a new QTH typed into ELMER is followed", wait(lambda: len(moves) > 1) and moves[1], (45.68, -111.04))
time.sleep(1.2)
check("the same QTH is not sent again and again", len(moves), 2)
# A fix of our own: what the gpspipe loop does on a TPV with mode >= 2.
worker.last_fix_at = time.time() + 3600
worker.borrowed = False
answer = {"located": False, "qth": {"lat": 40.0, "lon": -100.0, "short": "DM90"}, "sleuth": {}}
time.sleep(1.5)
check("with a fix here, ELMER's word is set aside", len(moves), 2)
worker.running = False

print("%d failed" % failed if failed else "all passed")
sys.exit(1 if failed else 0)
