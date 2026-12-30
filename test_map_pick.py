"""The map in Set Location marks the place tapped, and only on a tap.

The map is drawn by TowerWitch itself from OpenStreetMap's tiles, because
the web view it was first built on cannot start on a Raspberry Pi 5.
That puts the arithmetic of the map here, where a mistake would put the
operator's mark somewhere other than under the finger. Proves:

- A position turned into a point on the world's map and back is the same
  position, at every zoom, in every quarter of the world.
- The middle of the map is the place it is centered on; a place drawn at
  a point is the place read back from that point.
- The tiles asked for cover the whole window, are the ones the standard
  numbering says hold the place, and wrap round the date line.
- A tap marks the place under it and says so; a drag moves the map and
  marks nothing; a small wobble of the finger is still a tap.
- Zooming stops at the ends of what the tiles offer.
- Use this place cannot be pressed until the map has been tapped.
- With tiles that cannot be fetched, the dialog says so once.

The places are Iowa towns that are nobody's. Nothing is fetched: the
widget is told not to, and the test fails if it tries.
Run it directly: python test_map_pick.py
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import map_pick as mp

failed = 0


def check(label, got, want):
    global failed
    ok = got == want
    failed += 0 if ok else 1
    print("%s  %s" % ("ok  " if ok else "FAIL", label))
    if not ok:
        print("      got  %r\n      want %r" % (got, want))


def close(a, b, within=1e-6):
    return all(abs(x - y) <= within for x, y in zip(a, b))


AMES = (42.0308, -93.6319)

worst = 0.0
for lat, lon in (AMES, (-33.8688, 151.2093), (64.1466, -21.9426), (-54.8019, -68.3030), (0.0, 0.0), (10.0, 179.9)):
    for zoom in (3, 10, 18):
        back = mp.place(*mp.world(lat, lon, zoom), zoom)
        worst = max(worst, abs(back[0] - lat), abs(back[1] - lon))
check("a position to the map and back is the same position", worst < 1e-9, True)
check("the whole world is one tile wide at zoom 0", close(mp.world(0.0, 180.0, 0), (256.0, 128.0)), True)
check("the middle of the map is the place it is centered on",
      close(mp.at_point(*AMES, 12, 800, 600, 400, 300), AMES), True)
there = mp.at_point(*AMES, 12, 800, 600, 130, 455)
check("a place read from a point is drawn back at that point",
      close(mp.point_of(*AMES, 12, 800, 600, *there), (130, 455), 1e-6), True)
check("up the screen is north, right is east", (there[0] < AMES[0], there[1] < AMES[1]), (True, True))

got = mp.tiles(*AMES, 10, 800, 600)
# The standard numbering: Ames at zoom 10 is in tile x 245, y 380.
check("the tile that holds the place is asked for", (10, 245, 380) in [t[:3] for t in got], True)
xs, ys = [t[3] for t in got], [t[4] for t in got]
check("the tiles cover the whole window",
      (min(xs) <= 0, min(ys) <= 0, max(xs) + 256 >= 800, max(ys) + 256 >= 600), (True, True, True, True))
check("no tile is asked for twice", len(set(t[:3] for t in got)), len(got))
wrap = mp.tiles(0.0, 179.9, 3, 800, 600)
check("across the date line the tiles wrap round", sorted(set(t[1] for t in wrap)), [0, 1, 6, 7])
check("no rows are asked for past the top of the world", all(0 <= t[2] < 8 for t in mp.tiles(84.0, 0.0, 3, 800, 900)), True)

from PyQt5.QtCore import QEvent, QPoint, QPointF, Qt  # noqa: E402
from PyQt5.QtGui import QMouseEvent  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

app = QApplication.instance() or QApplication(sys.argv[:1])
fetched = []


class Quiet(mp.MapWidget):
    def want(self, key):
        if self.fetch:
            fetched.append(key)


def mouse(widget, kind, x, y):
    button = Qt.NoButton if kind == QEvent.MouseMove else Qt.LeftButton
    held = Qt.NoButton if kind == QEvent.MouseButtonRelease else Qt.LeftButton
    event = QMouseEvent(kind, QPointF(x, y), button, held, Qt.NoModifier)
    {QEvent.MouseButtonPress: widget.mousePressEvent, QEvent.MouseMove: widget.mouseMoveEvent,
     QEvent.MouseButtonRelease: widget.mouseReleaseEvent}[kind](event)


w = Quiet(None, *AMES, 12, fetch=False)
w.resize(800, 600)
picks = []
w.picked.connect(lambda lat, lon: picks.append((lat, lon)))

mouse(w, QEvent.MouseButtonPress, 400, 300)
mouse(w, QEvent.MouseButtonRelease, 400, 300)
check("a tap in the middle marks the place the map is centered on", (len(picks), close(picks[-1], AMES)), (1, True))
check("and the mark is kept to be drawn", close(w.mark, AMES), True)

mouse(w, QEvent.MouseButtonPress, 130, 455)
mouse(w, QEvent.MouseMove, 134, 452)
mouse(w, QEvent.MouseButtonRelease, 134, 452)
check("a finger that wobbles a little still taps", (len(picks), close(picks[-1], mp.at_point(*AMES, 12, 800, 600, 134, 452))),
      (2, True))

mouse(w, QEvent.MouseButtonPress, 400, 300)
mouse(w, QEvent.MouseMove, 300, 300)
mouse(w, QEvent.MouseButtonRelease, 300, 300)
check("a drag marks nothing", len(picks), 2)
check("and moves the map: dragged left, it looks farther east, no farther north",
      (w.lon > AMES[1], abs(w.lat - AMES[0]) < 1e-9), (True, True))
check("by what was dragged", close(mp.point_of(w.lat, w.lon, 12, 800, 600, *AMES), (300, 300), 1e-6), True)

w.zoom = mp.MAX_ZOOM
w.zoom_by(1)
top = w.zoom
w.zoom = mp.MIN_ZOOM
w.zoom_by(-1)
check("zooming stops at both ends", (top, w.zoom), (mp.MAX_ZOOM, mp.MIN_ZOOM))
w.zoom_by(2)
check("and steps between them", w.zoom, mp.MIN_ZOOM + 2)

d = mp.MapPickDialog(None, AMES, describe=lambda lat, lon: "grid EN32ea", fetch=False)
check("Use this place waits for a tap", (d.use_button.isEnabled(), d.picked), (False, None))
check("the dialog says where the map comes from", "openstreetmap.org" in d.told.text(), True)
d.map.resize(800, 500)
mouse(d.map, QEvent.MouseButtonPress, 400, 250)
mouse(d.map, QEvent.MouseButtonRelease, 400, 250)
check("after a tap it can be pressed, and the place is the dialog's",
      (d.use_button.isEnabled(), close(d.picked, AMES)), (True, True))
check("and the line above says the place and its grid", d.told.text(),
      "Picked 42.03080, -93.63190 (grid EN32ea). Tap again to move it.")


class Reply:
    def __init__(self, error):
        self._error = error

    def error(self):
        return self._error

    def errorString(self):
        return "Host tile.openstreetmap.org not found"

    def readAll(self):
        return b""

    def deleteLater(self):
        pass


told = []
d.map.trouble.connect(told.append)
d.map.got((10, 245, 380), Reply(3))
d.map.got((10, 246, 380), Reply(3))
check("tiles that cannot be fetched are said once, with a way on",
      told, ["The map cannot be fetched (Host tile.openstreetmap.org not found). A place can still be typed."])
check("and the dialog shows it", d.told.text(), told[0] if told else None)
d.map.grab()
w.grab()
check("drawing the map with fetching off asks for nothing", fetched, [])

print("all passed" if not failed else "%d failed" % failed)
sys.exit(1 if failed else 0)
