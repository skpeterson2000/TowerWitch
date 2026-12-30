"""A place, typed any way an operator has it written down.

Set Location used to ask first which format was coming, then show boxes
for that one: three for a latitude in degrees, minutes and seconds, four
for UTM. A grid square read off a QSL card, an MGRS string off a map
sheet and a pair of numbers copied from a phone each needed the right
choice made before a key was pressed. Now there is one line, and this
says what was typed into it (the examples are one place, in Ames, Iowa):

    42.0308, -93.6319                  decimal degrees
    42.0308 N 93.6319 W                the same, by hemisphere
    42 01.848 N, 93 37.914 W           degrees and decimal minutes
    42°01'50.9"N 93°37'54.8"W          degrees, minutes and seconds
    EN32ea   EN32   EN32ea78           a Maidenhead grid square
    15T 447693 4653389                 UTM: zone, band, easting, northing
    15TVG4769253389   15T VG 476 533   MGRS, which is also USNG

Longitude first is understood when the hemispheres say so (93 W 42 N).
Without hemispheres the first number is the latitude, and a longitude
west of Greenwich is negative. A grid square or an MGRS square is an
area; its center is the place.

parse() returns (lat, lon, what it was read as) or raises ValueError with
a sentence fit to show the operator. describe() gives one position back
in every format, for the line under the box that shows what was
understood. The grid libraries (utm, mgrs) are the ones TowerWitch
already uses to display these, loaded only when such a string arrives.
"""
import re

KINDS = ("decimal degrees", "degrees and decimal minutes", "degrees, minutes and seconds",
         "Maidenhead grid square", "UTM", "MGRS")

EXAMPLES = ("42.0308, -93.6319", "42 01.848 N, 93 37.914 W", "42°01'50.9\"N 93°37'54.8\"W",
            "EN32ea", "15T 447693 4653389", "15TVG4769253389")

_GRID = re.compile(r"^[A-R]{2}[0-9]{2}(?:[A-X]{2}(?:[0-9]{2}(?:[A-X]{2})?)?)?$")
_MGRS = re.compile(r"^(\d{1,2})([C-HJ-NP-X])\s*([A-HJ-NP-Z]{2})\s*(?:(\d{1,5})\s+(\d{1,5})|(\d*))$")
_UTM = re.compile(r"^(\d{1,2})\s*([C-HJ-NP-X])\s+(\d{5,7}(?:\.\d+)?)\s*(?:M?E)?[\s,]+(\d{1,8}(?:\.\d+)?)\s*(?:M?N)?$")
_WORDS = (("LATITUDE", " "), ("LONGITUDE", " "), ("NORTH", " N "), ("SOUTH", " S "), ("EAST", " E "),
          ("WEST", " W "), ("DEGREES", " "), ("DEGREE", " "), ("MINUTES", " "), ("MINUTE", " "),
          ("SECONDS", " "), ("SECOND", " "), ("DEG", " "), ("MIN", " "), ("SEC", " "),
          ("LAT", " "), ("LONG", " "), ("LON", " "))
_TOKEN = re.compile(r"[NSEW]|[-+]?\d+(?:\.\d+)?")


def _check(lat, lon):
    if not -90 <= lat <= 90:
        raise ValueError("A latitude is between 90 south and 90 north; this one is %.4f." % lat)
    if not -180 <= lon <= 180:
        raise ValueError("A longitude is between 180 west and 180 east; this one is %.4f." % lon)
    return lat, lon


def grid_to_latlon(grid):
    """The center of a Maidenhead square of 4, 6, 8 or 10 characters."""
    g = grid.strip().upper()
    if not _GRID.match(g):
        raise ValueError("%s is not a grid square; one looks like EN32 or EN32ea." % grid.strip())
    lon = (ord(g[0]) - 65) * 20.0 - 180.0
    lat = (ord(g[1]) - 65) * 10.0 - 90.0
    lon += int(g[2]) * 2.0
    lat += int(g[3]) * 1.0
    w, h = 2.0, 1.0
    if len(g) >= 6:
        w, h = 2.0 / 24, 1.0 / 24
        lon += (ord(g[4]) - 65) * w
        lat += (ord(g[5]) - 65) * h
    if len(g) >= 8:
        w, h = w / 10, h / 10
        lon += int(g[6]) * w
        lat += int(g[7]) * h
    if len(g) == 10:
        w, h = w / 24, h / 24
        lon += (ord(g[8]) - 65) * w
        lat += (ord(g[9]) - 65) * h
    return lat + h / 2, lon + w / 2


def latlon_to_grid(lat, lon, length=6):
    lat, lon = min(max(lat, -90.0), 89.999999) + 90.0, min(max(lon, -180.0), 179.999999) + 180.0
    out = chr(65 + int(lon // 20)) + chr(65 + int(lat // 10))
    lon, lat = lon % 20, lat % 10
    out += str(int(lon // 2)) + str(int(lat // 1))
    if length >= 6:
        lon, lat = lon % 2, lat % 1
        out += chr(97 + int(lon * 12)) + chr(97 + int(lat * 24))
    return out


def _from_mgrs(m):
    zone, band, square, e, n, run = m.groups()
    if run is not None:
        if len(run) % 2 or len(run) > 10:
            raise ValueError("The digits of an MGRS reference come in two equal halves, easting then northing: "
                             "%d digits cannot be split." % len(run))
        e, n = run[:len(run) // 2], run[len(run) // 2:]
    elif len(e) != len(n):
        raise ValueError("An MGRS easting and northing have the same number of digits; these have %d and %d."
                         % (len(e), len(n)))
    text = "%d%s%s%s%s" % (int(zone), band, square, e, n)
    try:
        import mgrs
    except ImportError:
        raise ValueError("This machine has no mgrs library, so MGRS cannot be read here; "
                         "give the place another way.")
    try:
        lat, lon = mgrs.MGRS().toLatLon(text)
    except Exception as exc:
        raise ValueError("%s is not an MGRS reference that exists (%s)." % (text, exc))
    if e:
        # The library answers the square's south-west corner; the place is its middle.
        half = 10 ** (5 - len(e)) / 2.0
        try:
            import utm
            east, north, znum, zlet = utm.from_latlon(float(lat), float(lon), force_zone_number=int(zone))
            lat, lon = utm.to_latlon(east + half, north + half, znum, zlet, strict=False)
        except Exception:
            pass
    return float(lat), float(lon)


def _from_utm(m):
    zone, band, easting, northing = int(m.group(1)), m.group(2), float(m.group(3)), float(m.group(4))
    if not 1 <= zone <= 60:
        raise ValueError("UTM zones run from 1 to 60; this says %d." % zone)
    try:
        import utm
    except ImportError:
        raise ValueError("This machine has no utm library, so UTM cannot be read here; give the place another way.")
    try:
        lat, lon = utm.to_latlon(easting, northing, zone, band)
    except Exception as exc:
        raise ValueError("That is not a UTM position that exists: %s." % exc)
    return float(lat), float(lon)


def _one(numbers, hemi, which):
    """One coordinate from its 1, 2 or 3 numbers and its hemisphere letter."""
    deg = numbers[0]
    value = abs(float(deg))
    for i, part in enumerate(numbers[1:], 1):
        if part.startswith(("-", "+")):
            raise ValueError("Only the degrees of a %s take a sign." % which)
        p = float(part)
        if p >= 60:
            raise ValueError("Minutes and seconds stop short of 60; this %s has %s." % (which, part))
        if "." in numbers[i - 1]:
            raise ValueError("Only the last number of a %s can have a decimal point." % which)
        value += p / (60.0 if i == 1 else 3600.0)
    negative = deg.startswith("-")
    if hemi:
        negative = hemi in "SW"
    return -value if negative else value


def _from_latlon(text):
    s = text.upper()
    for ch in "°º˚'’′\"”″:;,":
        s = s.replace(ch, " ")
    for word, put in _WORDS:
        s = s.replace(word, put)
    left = _TOKEN.sub(" ", s).strip()
    if left:
        raise ValueError("\"%s\" is not a position TowerWitch knows how to read. It takes a latitude and "
                         "longitude, a grid square, UTM, or MGRS." % text.strip())
    tokens = _TOKEN.findall(s)
    numbers = [t for t in tokens if t not in ("N", "S", "E", "W")]
    hemis = [t for t in tokens if t in ("N", "S", "E", "W")]
    if len(numbers) not in (2, 4, 6):
        raise ValueError("A latitude and a longitude are two numbers, or two sets of degrees and minutes, or of "
                         "degrees, minutes and seconds; this has %d number%s."
                         % (len(numbers), "" if len(numbers) == 1 else "s"))
    if len(hemis) not in (0, 2):
        raise ValueError("Give both hemispheres (N or S, and E or W) or neither; this has only %s." % hemis[0]
                         if len(hemis) == 1 else "This has too many of N, S, E and W.")
    half = len(numbers) // 2
    first, second = numbers[:half], numbers[half:]
    h1, h2 = (hemis + [None, None])[:2]
    if h1 and h2:
        if (h1 in "NS") == (h2 in "NS"):
            raise ValueError("One of the two must be north or south and the other east or west; this says %s and %s."
                             % (h1, h2))
        if h1 in "EW":
            first, second, h1, h2 = second, first, h2, h1
    lat, lon = _one(first, h1, "latitude"), _one(second, h2, "longitude")
    kind = KINDS[0] if half == 1 else KINDS[1] if half == 2 else KINDS[2]
    return lat, lon, kind


def parse(text):
    """(lat, lon, kind) for what was typed, or ValueError with a sentence."""
    raw = (text or "").strip()
    if not raw:
        raise ValueError("Nothing is typed yet.")
    up = " ".join(raw.upper().split())
    packed = up.replace(" ", "")
    if _GRID.match(packed):
        lat, lon = grid_to_latlon(packed)
        return _check(lat, lon) + (KINDS[3],)
    m = _MGRS.match(up) or _MGRS.match(packed)
    if m:
        lat, lon = _from_mgrs(m)
        return _check(lat, lon) + (KINDS[5],)
    m = _UTM.match(up)
    if m:
        lat, lon = _from_utm(m)
        return _check(lat, lon) + (KINDS[4],)
    lat, lon, kind = _from_latlon(raw)
    return _check(lat, lon) + (kind,)


def dms(value, positive, negative):
    v = abs(value)
    d = int(v)
    m = int((v - d) * 60)
    s = (v - d - m / 60.0) * 3600
    if s >= 59.95:
        s, m = 0.0, m + 1
    if m >= 60:
        m, d = 0, d + 1
    return "%d°%02d'%04.1f\"%s" % (d, m, s, positive if value >= 0 else negative)


def describe(lat, lon):
    """One position in every format, as [(label, text)], leaving out a
    grid whose library is not on this machine or that does not cover the
    place (UTM and MGRS stop short of the poles)."""
    out = [("Latitude, longitude", "%.5f, %.5f" % (lat, lon)),
           ("Degrees, minutes, seconds", "%s %s" % (dms(lat, "N", "S"), dms(lon, "E", "W"))),
           ("Grid square", latlon_to_grid(lat, lon))]
    try:
        import utm
        e, n, zone, band = utm.from_latlon(lat, lon)
        out.append(("UTM", "%d%s %d %d" % (zone, band, round(e), round(n))))
    except Exception:
        pass
    try:
        import mgrs
        text = mgrs.MGRS().toMGRS(lat, lon, MGRSPrecision=4)
        text = text.decode() if isinstance(text, bytes) else text
        out.append(("MGRS", text))
    except Exception:
        pass
    return out
