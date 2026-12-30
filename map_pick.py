"""A map to tap a place on, drawn by TowerWitch itself.

Set Location takes a place typed in any format; this is the other way to
give one, for a place known by where it is and not by its numbers. The
first try was a web page in a QtWebEngine view. On a Raspberry Pi 5 that
view's page process dies as it starts: Raspberry Pi OS runs the Pi 5 on
16 KB memory pages, and the Chromium inside Qt 5 cannot. So the map is
drawn here with nothing but Qt's own painter: the same on a Pi 5, a Pi 4,
a laptop and Windows, and a good deal lighter than a browser.

The map's pictures are OpenStreetMap's standard tiles, fetched as the map
is moved. That is a fetch the operator asks for by opening the map, and
openstreetmap.org sees which tiles are asked for, so which area is being
looked at; the dialog says so. Nothing about the unit goes with the
request beyond the tile's number and TowerWitch's name as the client,
which OpenStreetMap's tile policy asks every program to give. Tiles are
kept only while the map is open. With no internet the map stays gray, the
dialog says the map cannot be fetched, and a place can still be typed.

A tap marks the place; a drag moves the map and marks nothing; the wheel
or the + and - buttons zoom. The arithmetic (Web Mercator, as the tiles
are cut) is in plain functions at the top so it can be tested without a
screen.
"""
from math import atan, cos, exp, log, pi, radians, tan

TILE = 256
MIN_ZOOM, MAX_ZOOM = 3, 18
MAX_LAT = 85.0511
TILE_URL = "https://tile.openstreetmap.org/%d/%d/%d.png"
CLIENT = "TowerWitch (https://github.com/skpeterson2000/TowerWitch)"
CREDIT = "© OpenStreetMap contributors"
DRAG_PX = 10            # a finger wobbles; less than this is a tap
KEEP_TILES = 400


def world(lat, lon, zoom):
    """A position as pixels on the whole world's map at this zoom."""
    lat = max(-MAX_LAT, min(MAX_LAT, lat))
    size = TILE * (2 ** zoom)
    x = (lon + 180.0) / 360.0 * size
    y = (1.0 - log(tan(radians(lat)) + 1.0 / cos(radians(lat))) / pi) / 2.0 * size
    return x, y


def place(x, y, zoom):
    """The position at those pixels, longitude brought back within 180."""
    size = TILE * (2 ** zoom)
    lon = x / size * 360.0 - 180.0
    lon = (lon + 180.0) % 360.0 - 180.0
    y = max(0.0, min(float(size), y))
    lat = (2.0 * atan(exp(pi * (1.0 - 2.0 * y / size))) - pi / 2.0) * 180.0 / pi
    return lat, lon


def at_point(center_lat, center_lon, zoom, width, height, px, py):
    """The position under a point of a map that size centered there."""
    cx, cy = world(center_lat, center_lon, zoom)
    return place(cx - width / 2.0 + px, cy - height / 2.0 + py, zoom)


def point_of(center_lat, center_lon, zoom, width, height, lat, lon):
    """Where on such a map a position is drawn."""
    cx, cy = world(center_lat, center_lon, zoom)
    x, y = world(lat, lon, zoom)
    return x - cx + width / 2.0, y - cy + height / 2.0


def tiles(center_lat, center_lon, zoom, width, height):
    """The tiles that cover such a map: [(zoom, x, y, left, top)], x
    wrapped round the world, rows off the top or bottom of it left out."""
    cx, cy = world(center_lat, center_lon, zoom)
    left, top = cx - width / 2.0, cy - height / 2.0
    n = 2 ** zoom
    out = []
    for ty in range(int(top // TILE), int((top + height) // TILE) + 1):
        if not 0 <= ty < n:
            continue
        for tx in range(int(left // TILE), int((left + width) // TILE) + 1):
            out.append((zoom, tx % n, ty, tx * TILE - left, ty * TILE - top))
    return out


# ------------------------------------------------------------- the screen
from PyQt5.QtCore import QPointF, QRectF, Qt, QUrl, pyqtSignal  # noqa: E402
from PyQt5.QtGui import QColor, QFont, QPainter, QPen, QPixmap  # noqa: E402
from PyQt5.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QPushButton,  # noqa: E402
                             QVBoxLayout, QWidget)


class MapWidget(QWidget):
    """The map. `picked` is sent with (lat, lon) at each tap; `trouble`
    with a sentence when tiles cannot be fetched."""

    picked = pyqtSignal(float, float)
    trouble = pyqtSignal(str)

    def __init__(self, parent=None, lat=44.9778, lon=-93.2650, zoom=10, fetch=True):
        super().__init__(parent)
        self.lat, self.lon, self.zoom = float(lat), float(lon), int(zoom)
        self.mark = None
        self.have = {}              # (z, x, y) -> QPixmap
        self.asked = {}             # (z, x, y) -> reply
        self.failed = set()
        self.press = None
        self.dragged = False
        self.net = None
        self.fetch = fetch
        self.setMinimumSize(320, 240)
        self.setCursor(Qt.CrossCursor)

    # --- tiles ---

    def want(self, key):
        """Ask for a tile once. Overridden in the tests, which fetch nothing."""
        if not self.fetch or key in self.asked or key in self.failed:
            return
        from PyQt5.QtNetwork import QNetworkAccessManager, QNetworkRequest
        if self.net is None:
            self.net = QNetworkAccessManager(self)
        req = QNetworkRequest(QUrl(TILE_URL % key))
        req.setRawHeader(b"User-Agent", CLIENT.encode("ascii"))
        reply = self.net.get(req)
        self.asked[key] = reply
        reply.finished.connect(lambda key=key, reply=reply: self.got(key, reply))

    def got(self, key, reply):
        self.asked.pop(key, None)
        failed = reply.error() != 0
        said = reply.errorString() if failed else ""
        data = b"" if failed else bytes(reply.readAll())
        reply.deleteLater()
        pix = QPixmap()
        if data and pix.loadFromData(data):
            if len(self.have) >= KEEP_TILES:
                gone = [k for k in self.have if k[0] != self.zoom] or list(self.have)
                for old in gone[:KEEP_TILES // 2]:
                    del self.have[old]
            self.have[key] = pix
            self.update()
            return
        first = not self.failed
        self.failed.add(key)
        if first:
            self.trouble.emit("The map cannot be fetched%s. A place can still be typed."
                              % (" (%s)" % said if said else ""))

    # --- drawing ---

    def paintEvent(self, event):
        p = QPainter(self)
        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor("#3b3b3b"))
        for z, x, y, left, top in tiles(self.lat, self.lon, self.zoom, w, h):
            pix = self.have.get((z, x, y))
            if pix is not None:
                p.drawPixmap(QRectF(left, top, TILE, TILE), pix, QRectF(pix.rect()))
            else:
                p.setPen(QPen(QColor("#555555"), 1))
                p.drawRect(QRectF(left, top, TILE, TILE))
                self.want((z, x, y))
        if self.mark is not None:
            mx, my = point_of(self.lat, self.lon, self.zoom, w, h, *self.mark)
            p.setRenderHint(QPainter.Antialiasing, True)
            p.setPen(QPen(QColor("#ffffff"), 5))
            p.drawEllipse(QPointF(mx, my), 11, 11)
            p.setPen(QPen(QColor("#d62828"), 3))
            p.drawEllipse(QPointF(mx, my), 11, 11)
            p.drawLine(QPointF(mx - 18, my), QPointF(mx + 18, my))
            p.drawLine(QPointF(mx, my - 18), QPointF(mx, my + 18))
        p.setFont(QFont("Arial", 8))
        box = p.fontMetrics().boundingRect(CREDIT).adjusted(-4, -2, 4, 2)
        box.moveBottomRight(self.rect().bottomRight())
        p.fillRect(box, QColor(255, 255, 255, 200))
        p.setPen(QColor("#222222"))
        p.drawText(box, Qt.AlignCenter, CREDIT)
        p.end()

    # --- the finger ---

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.press = (event.pos().x(), event.pos().y(), self.lat, self.lon)
            self.dragged = False

    def mouseMoveEvent(self, event):
        if self.press is None:
            return
        px, py, lat0, lon0 = self.press
        dx, dy = event.pos().x() - px, event.pos().y() - py
        if not self.dragged and abs(dx) < DRAG_PX and abs(dy) < DRAG_PX:
            return
        self.dragged = True
        cx, cy = world(lat0, lon0, self.zoom)
        self.lat, self.lon = place(cx - dx, cy - dy, self.zoom)
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.LeftButton or self.press is None:
            return
        was_drag, self.press = self.dragged, None
        if was_drag:
            return
        lat, lon = at_point(self.lat, self.lon, self.zoom, self.width(), self.height(),
                            event.pos().x(), event.pos().y())
        self.mark = (lat, lon)
        self.update()
        self.picked.emit(lat, lon)

    def wheelEvent(self, event):
        self.zoom_by(1 if event.angleDelta().y() > 0 else -1)

    def zoom_by(self, steps):
        z = max(MIN_ZOOM, min(MAX_ZOOM, self.zoom + steps))
        if z != self.zoom:
            self.zoom = z
            self.update()


class MapPickDialog(QDialog):
    """The map in a window, with Use this place. `picked` is (lat, lon)
    once the map has been tapped. `describe`, when given, turns a
    position into a few words for the line above the map."""

    def __init__(self, parent=None, at=None, describe=None, fetch=True):
        super().__init__(parent)
        self.picked = None
        self.describe = describe
        self.setWindowTitle("Pick the place on the map")
        self.resize(900, 560)
        lat, lon = at if at else (44.9778, -93.2650)
        layout = QVBoxLayout(self)
        self.told = QLabel("Tap the place; drag to move the map. The map is fetched from openstreetmap.org, "
                           "which sees the area you look at.")
        self.told.setWordWrap(True)
        layout.addWidget(self.told)
        self.map = MapWidget(self, lat, lon, 10, fetch=fetch)
        self.map.picked.connect(self.on_picked)
        self.map.trouble.connect(self.told.setText)
        layout.addWidget(self.map, 1)
        row = QHBoxLayout()
        self.zoom_out, self.zoom_in = QPushButton("−"), QPushButton("+")
        for button, steps in ((self.zoom_out, -1), (self.zoom_in, 1)):
            button.setMinimumWidth(70)
            button.clicked.connect(lambda _checked=False, steps=steps: self.map.zoom_by(steps))
            row.addWidget(button)
        row.addStretch(1)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.use_button = buttons.button(QDialogButtonBox.Ok)
        self.use_button.setText("Use this place")
        self.use_button.setEnabled(False)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        row.addWidget(buttons)
        layout.addLayout(row)

    def on_picked(self, lat, lon):
        self.picked = (lat, lon)
        words = self.describe(lat, lon) if self.describe else ""
        self.told.setText("Picked %.5f, %.5f%s. Tap again to move it." % (lat, lon, " (%s)" % words if words else ""))
        self.use_button.setEnabled(True)
