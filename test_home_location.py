"""This unit's own location, and the caution flag while it is away from it.

The place TowerWitch starts at with no fix was written into the program:
Minneapolis. A unit that sits somewhere else had to have the program
edited, and the edit showed as a change of its own that no update could
pass. Now the published program still says Minneapolis and nothing else,
and the unit's location is the operator's, kept in a file beside the
program that git ignores. Proves:

- With no location set, TowerWitch starts at the built-in place.
- The first location the operator sets by hand becomes the unit's, and
  TowerWitch starts there from then on. One set again nearby is the same
  place said more exactly, and replaces it.
- A location set by hand away from the unit's asks: field operations, or
  moved here? Field operations leaves the unit's location alone; moved
  makes the new place the unit's.
- While the position in use is away from the unit's location, a caution
  flag says how far and from where; within the limit, or with no location
  set, there is none. A guess from the internet connection never raises
  it, and neither does the starting place itself.
- The flag, pressed and answered "moved here", makes the present position
  the unit's location, and the flag comes down.
- A file that is damaged, or holds something that is not a place, is no
  location: TowerWitch starts at the built-in place and does not stop.
- The file is the owner's alone to read, where the system has such a
  thing, and is kept out of git.

The places are Iowa towns that are nobody's. No network, no gpsd, and
nothing written beside the program: the file is in a temporary folder.
Run it directly: python test_home_location.py
"""
import importlib.util
import os
import stat
import sys
import tempfile
import types

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import home_location  # noqa: E402

failed = 0


def check(label, got, want):
    global failed
    ok = got == want
    failed += not ok
    print(("ok   " if ok else "FAIL ") + label + ("" if ok else "  got %r want %r" % (got, want)))


AMES = (42.0308, -93.6319)
NEVADA = (42.0228, -93.4524)        # nine miles east of Ames
DES_MOINES = (41.5868, -93.6250)    # thirty miles south
folder = tempfile.mkdtemp(prefix="towerwitch-home-")
FILE = os.path.join(folder, home_location.FILE)

# --- the rules ---
check("no file: no location set", home_location.read(FILE), None)
check("so TowerWitch starts at the built-in place", home_location.start(None), (44.9778, -93.2650, "Minneapolis, MN", False))
check("the first location set by hand becomes the unit's", home_location.on_manual(None, *AMES), "first")
home = home_location.write(AMES[0], AMES[1], "Ames", FILE, today="2026-12-30")
check("it is written, and read back as written", home_location.read(FILE),
      {"lat": 42.0308, "lon": -93.6319, "name": "Ames", "set": "2026-12-30"})
check("TowerWitch starts there from then on", home_location.start(home_location.read(FILE)), (42.0308, -93.6319, "Ames", True))
if os.name != "nt":
    check("the file is its owner's alone to read", stat.S_IMODE(os.stat(FILE).st_mode), 0o600)
check("git ignores it", any(line.strip() == home_location.FILE for line in open(os.path.join(HERE, ".gitignore"))), True)

check("nine miles off is the same place, said more exactly", home_location.on_manual(home, *NEVADA), "same")
check("thirty miles off is a question for the operator", home_location.on_manual(home, *DES_MOINES), "ask")
check("how far: about thirty miles", round(home_location.away(home, *DES_MOINES)), 31)
check("within the limit is not away", home_location.away(home, *NEVADA), None)
check("with no location set, nowhere is away", home_location.away(None, *DES_MOINES), None)

said = home_location.flag(home, DES_MOINES[0], DES_MOINES[1], "gps")
check("a fix thirty miles off raises the flag, saying how far and from where",
      said and said["text"], "Field operations: 31 mi from Ames. Tap if this unit has moved here.")
check("so does a place typed by hand, or ELMER's word", (bool(home_location.flag(home, *DES_MOINES, "manual")),
                                                         bool(home_location.flag(home, *DES_MOINES, "elmer"))), (True, True))
check("a guess from the internet connection does not", home_location.flag(home, *DES_MOINES, "internet"), None)
check("nor the starting place, which nobody reported", home_location.flag(home, *DES_MOINES, "none"), None)
check("a fix near the unit's location raises none", home_location.flag(home, *NEVADA, "gps"), None)
check("no location set: no flag anywhere", home_location.flag(None, *DES_MOINES, "gps"), None)

check("coordinates that are not a place are not written", (home_location.write(95, 0, "x", FILE), home_location.write("a", 0, "x", FILE),
                                                         home_location.read(FILE)["name"]), (None, None, "Ames"))
for text in ("{not json", "[1, 2]", '{"lat": 200, "lon": 0}', '{"lat": "north"}'):
    with open(FILE, "w") as f:
        f.write(text)
    check("a file holding %r is no location, and stops nothing" % text[:18],
          home_location.start(home_location.read(FILE))[3], False)
os.remove(FILE)

# --- the screen ---
from PyQt5.QtWidgets import QApplication, QPushButton  # noqa: E402

app = QApplication.instance() or QApplication(sys.argv[:1])
spec = importlib.util.spec_from_file_location("towerwitch_p", os.path.join(HERE, "TowerWitch-P.py"))
tw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tw)
home_location.path = lambda folder=None: FILE        # nothing is written beside the program


class Window:
    """Enough of the window for its location methods: the flag, the
    position in use, and the operator's answer, given here."""

    def __init__(self, answer=None):
        self.away_flag = QPushButton("")
        self.away_flag.hide()
        self.position_source = "none"
        self.asked = []
        self.answer = answer
        self.last_lat, self.last_lon = self.start_position()

    def ask_field_or_moved(self, miles, name):
        self.asked.append((round(miles), name))
        return self.answer == "moved"

    def manual(self, place, name):
        """What set_manual_location does with a place typed by hand."""
        self.last_lat, self.last_lon = place
        self.position_source = "manual"
        self.manual_location_mode, self.manual_location_name = True, name
        self.settle_home(place[0], place[1], name)
        self.update_away_flag()

    def fix(self, place, source="gps"):
        self.last_lat, self.last_lon = place
        self.position_source = source
        self.update_away_flag()


for name in ("unit_home", "start_position", "keep_home", "settle_home", "update_away_flag", "answer_away_flag"):
    setattr(Window, name, getattr(tw.EnhancedGPSWindow, name))


def shown(w):
    return not w.away_flag.isHidden()


w = Window()
check("a new unit starts at Minneapolis, with no flag", ((w.last_lat, w.last_lon), shown(w)), ((44.9778, -93.2650), False))
w.manual(AMES, "Ames")
check("its first manual location becomes its own, unasked", (home_location.read(FILE)["name"], w.asked, shown(w)), ("Ames", [], False))
check("and the next start is there", Window().start_position(), AMES)

w = Window(answer="field")
w.manual(DES_MOINES, "Fairgrounds")
check("a manual location thirty miles off asks: field operations, or moved?", w.asked, [(31, "Ames")])
check("field operations: the unit's location stays, and the flag is up",
      (home_location.read(FILE)["name"], shown(w), w.away_flag.text()),
      ("Ames", True, "⚠ Field operations: 31 mi from Ames. Tap if this unit has moved here."))
check("the tables are for where the unit is now, not for home", (w.last_lat, w.last_lon), DES_MOINES)
w.fix(NEVADA)
check("a fix back near home takes the flag down", shown(w), False)
w.fix(DES_MOINES)
check("a fix thirty miles off puts it up, with nothing asked until it is pressed", (shown(w), len(w.asked)), (True, 1))
w.fix(DES_MOINES, source="internet")
check("a guess from the internet connection takes it down", shown(w), False)

w.fix(DES_MOINES)
w.manual_location_mode = False
w.nearest_town = "Des Moines, IA"
w.answer_away_flag()
check("the flag pressed and answered field operations: nothing changes", (home_location.read(FILE)["name"], shown(w)), ("Ames", True))
w.answer = "moved"
w.answer_away_flag()
got = home_location.read(FILE)
check("answered moved here: the present position is the unit's location, by the nearest town's name",
      ((got["lat"], got["lon"]), got["name"]), (DES_MOINES, "Des Moines, IA"))
check("and the flag comes down", shown(w), False)
check("the next start is there", Window().start_position(), DES_MOINES)

w = Window(answer="moved")
w.manual(AMES, "Ames")
check("a manual location away, answered moved: it is the unit's location at once, no flag",
      (w.asked, home_location.read(FILE)["name"], shown(w)), ([(31, "Des Moines, IA")], "Ames", False))
w.manual(NEVADA, "Nevada")
check("one set again nearby replaces it without a question", (len(w.asked), home_location.read(FILE)["name"]), (1, "Nevada"))

print("all passed" if not failed else "%d failed" % failed)
sys.exit(1 if failed else 0)
