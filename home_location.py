"""This unit's own location: where it starts with no fix, and when it is away.

TowerWitch has to start somewhere before a receiver has a fix, and on a
machine with no receiver it stays there. The place built into the program
is Minneapolis, and it stays Minneapolis in the published program: where
a unit really sits is the operator's business and is never written into
the code.

The unit's own location is kept beside the program instead, in
towerwitch_location.json, which git ignores. It is set by the operator
setting a location (Set Manual Location) and by nothing else: not by a
fix, not by ELMER's word, not by a guess from the internet connection.
Once it is set, TowerWitch starts there instead of Minneapolis.

A unit travels. With a location set, a position some distance from it
means one of two things, and only the operator knows which: the unit is
out on field operations and will come back, or it has moved for good. So
TowerWitch raises a caution flag while it is away, saying how far, and
the operator can answer it: field operations change nothing; "moved
here" makes the present position the unit's location. Setting a manual
location that is away from the set one asks the same question at once,
since the operator is right there.

Pure where it can be: nothing here touches the screen, and every function
that reads or writes the file takes its path.
"""
import json
import os
import time
from math import atan2, cos, radians, sin, sqrt

# The place built into the program, for a unit with no location set.
BUILT_IN = {"lat": 44.9778, "lon": -93.2650, "name": "Minneapolis, MN"}
FILE = "towerwitch_location.json"
# Farther than this from the set location is away. Wider than a town and
# its GPS wander, narrower than a drive to the next county seat.
AWAY_MILES = 25.0


def path(folder=None):
    return os.path.join(folder or os.path.dirname(os.path.abspath(__file__)), FILE)


def valid(lat, lon):
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return False
    return -90 <= lat <= 90 and -180 <= lon <= 180 and lat == lat and lon == lon


def read(file=None):
    """The location set on this unit, {lat, lon, name, set}, or None when
    none is set or the file cannot be used."""
    try:
        with open(file or path(), encoding="utf-8") as f:
            got = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(got, dict) or not valid(got.get("lat"), got.get("lon")):
        return None
    return {"lat": float(got["lat"]), "lon": float(got["lon"]),
            "name": str(got.get("name") or "this unit's location")[:80], "set": str(got.get("set") or "")}


def write(lat, lon, name="", file=None, today=None):
    """Make this the unit's location. Returns it as read() would, or None
    with nothing written when the coordinates are not a place. The file is
    the operator's own and holds where the unit is: readable by its owner
    only, where the system has such a thing."""
    if not valid(lat, lon):
        return None
    home = {"lat": round(float(lat), 6), "lon": round(float(lon), 6),
            "name": str(name or "").strip()[:80] or "this unit's location",
            "set": today or time.strftime("%Y-%m-%d")}
    file = file or path()
    tmp = file + ".new"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(home, f, indent=2)
        f.write("\n")
    os.replace(tmp, file)
    return home


def start(home):
    """Where TowerWitch starts with no fix: (lat, lon, name, whether it is
    the unit's own). The set location, else the built-in place."""
    if home:
        return home["lat"], home["lon"], home["name"], True
    return BUILT_IN["lat"], BUILT_IN["lon"], BUILT_IN["name"], False


def miles(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(radians, (lat1, lon1, lat2, lon2))
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 3958.8 * 2 * atan2(sqrt(a), sqrt(1 - a))


def away(home, lat, lon, limit=AWAY_MILES):
    """How many miles this position is from the set location, when that is
    more than the limit; None when it is within it, when no location is
    set, or when the position is not a place."""
    if not home or not valid(lat, lon):
        return None
    d = miles(home["lat"], home["lon"], float(lat), float(lon))
    return d if d > limit else None


# Whose word a position is. Only a fix or a place the operator typed can
# put the unit somewhere; a guess from the connection's address cannot
# (a Starlink terminal in the north woods geolocates to a city), and
# neither can the place TowerWitch started at.
KNOWN = ("gps", "manual", "elmer")


def flag(home, lat, lon, source, limit=AWAY_MILES):
    """The caution flag for this position, or None for no flag:
    {miles, text}. Raised only for a position somebody or something
    knows, away from a location that is set."""
    if source not in KNOWN:
        return None
    d = away(home, lat, lon, limit)
    if d is None:
        return None
    return {"miles": d,
            "text": "Field operations: %d mi from %s. Tap if this unit has moved here." % (round(d), home["name"])}


def on_manual(home, lat, lon, limit=AWAY_MILES):
    """What setting a manual location means for the unit's location:
    "first" - none was set, so this becomes it;
    "same"  - within the limit of the set one, so it is that place, said
              more exactly, and replaces it;
    "ask"   - away from the set one: field operations, or a move? Only
              the operator knows."""
    if not home:
        return "first"
    return "ask" if away(home, lat, lon, limit) is not None else "same"
