"""A place typed in any format TowerWitch shows one in is read as that place.

Set Location used to want the format chosen first and the numbers typed
into the matching boxes. Now there is one line, and whatever is typed in
it is worked out. Proves:

- Decimal degrees, degrees and decimal minutes, and degrees, minutes and
  seconds are read, with signs or with N S E W, with or without the
  marks, and with the longitude given first when the letters say so.
- A Maidenhead grid square of 4 or 6 characters is read as its center,
  in either case.
- UTM and MGRS (and USNG, which is MGRS with spaces) are read, where
  this machine has the libraries for them; where it has not, the answer
  is a sentence that says so and not a crash.
- What cannot be a place is refused with a sentence the operator can act
  on: nothing typed, one number, a latitude past the pole, minutes of 60,
  one hemisphere letter, words that are not a position.
- A position is written back in every format, and the grid square
  written is the one that reads back to the same square.

The place is Ames, Iowa, which is nobody's. No network and no screen.
Run it directly: python test_location_formats.py
"""
import sys

import location_formats as lf

failed = 0


def check(label, got, want):
    global failed
    ok = got == want
    failed += 0 if ok else 1
    print("%s  %s" % ("ok  " if ok else "FAIL", label))
    if not ok:
        print("      got  %r\n      want %r" % (got, want))


def near(text, lat, lon, kind, within=0.0005):
    try:
        a, b, k = lf.parse(text)
    except ValueError as exc:
        return "refused: %s" % exc
    return (abs(a - lat) <= within and abs(b - lon) <= within, k)


def refused(text):
    try:
        lf.parse(text)
    except ValueError as exc:
        return str(exc)
    return None


AMES = (42.0308, -93.6319)
DD, DDM, DMS, GRID, UTM, MGRS = lf.KINDS

for text in ("42.0308, -93.6319", "42.0308 -93.6319", "42.0308N 93.6319W", "N 42.0308 W 93.6319",
             "93.6319 W, 42.0308 N", "lat 42.0308 lon -93.6319", "42.0308°, -93.6319°"):
    check("decimal degrees: %s" % text, near(text, *AMES, DD), (True, DD))
for text in ("42 01.848 N, 93 37.914 W", "42° 01.848' N 93° 37.914' W", "42 01.848, -93 37.914",
             "W 93 37.914 N 42 01.848"):
    check("degrees and minutes: %s" % text, near(text, *AMES, DDM), (True, DDM))
for text in ("42°01'50.9\"N 93°37'54.8\"W", "42 01 50.9 N 93 37 54.8 W", "42:01:50.9, -93:37:54.8",
             "42 degrees 1 minute 50.9 seconds north, 93 degrees 37 minutes 54.8 seconds west"):
    check("degrees, minutes, seconds: %s" % text, near(text, *AMES, DMS), (True, DMS))
check("a southern, eastern place by sign", near("-33.8688, 151.2093", -33.8688, 151.2093, DD), (True, DD))
check("the same by letters", near("33.8688 S 151.2093 E", -33.8688, 151.2093, DD), (True, DD))

check("a six-character grid square is its center", near("EN32ea", 42.0208, -93.6250, GRID), (True, GRID))
check("in small letters, with spaces round it", near("  en32EA ", 42.0208, -93.6250, GRID), (True, GRID))
check("a four-character square is its center", near("EN32", 42.5, -93.0, GRID), (True, GRID))
check("the square written for a position reads back to itself",
      lf.latlon_to_grid(*lf.grid_to_latlon("EN32ea")), "EN32ea")
check("the square of Ames", lf.latlon_to_grid(*AMES), "EN32ea")

try:
    import utm  # noqa: F401
    have_utm = True
except ImportError:
    have_utm = False
try:
    import mgrs  # noqa: F401
    have_mgrs = True
except ImportError:
    have_mgrs = False

if have_utm:
    for text in ("15T 447693 4653389", "15 T 447693 4653389", "15t 447693E 4653389N", "15T 447693mE, 4653389mN"):
        check("UTM: %s" % text, near(text, *AMES, UTM), (True, UTM))
    check("a UTM zone past 60 is refused with a sentence", "1 to 60" in (refused("61T 447693 4653389") or ""), True)
else:
    check("with no utm library, UTM is refused with a sentence that says so",
          "no utm library" in (refused("15T 447693 4653389") or ""), True)
if have_mgrs:
    for text in ("15TVG4769253389", "15T VG 47692 53389", "15tvg4769253389", "15TVG47695338"):
        check("MGRS: %s" % text, near(text, *AMES, MGRS), (True, MGRS))
    check("a 1 km MGRS square is its middle, not its corner",
          near("15TVG4753", 42.0318, -93.6342, MGRS, 0.0005), (True, MGRS))
else:
    check("with no mgrs library, MGRS is refused with a sentence that says so",
          "no mgrs library" in (refused("15TVG4769253389") or ""), True)
check("MGRS digits that cannot be halved are refused", "two equal halves" in (refused("15TVG476925338") or ""), True)

check("nothing typed", refused("   "), "Nothing is typed yet.")
check("one number", "this has 1 number." in (refused("42.0308") or ""), True)
check("a latitude past the pole", "between 90 south and 90 north" in (refused("95, -93") or ""), True)
check("a longitude past the date line", "between 180 west and 180 east" in (refused("42, -193") or ""), True)
check("minutes of 60", "stop short of 60" in (refused("42 60 N 93 10 W") or ""), True)
check("one hemisphere letter", "both hemispheres" in (refused("42.03 N 93.63") or ""), True)
check("two norths", "north or south and the other east or west" in (refused("42.03 N 93.63 N") or ""), True)
check("words that are not a position", "not a position TowerWitch knows" in (refused("the water tower") or ""), True)

rows = dict(lf.describe(*AMES))
check("written back as latitude and longitude", rows["Latitude, longitude"], "42.03080, -93.63190")
check("written back as degrees, minutes, seconds", rows["Degrees, minutes, seconds"], "42°01'50.9\"N 93°37'54.8\"W")
check("written back as a grid square", rows["Grid square"], "EN32ea")
if have_utm:
    check("written back as UTM", rows.get("UTM"), "15T 447693 4653389")
if have_mgrs:
    check("written back as MGRS", rows.get("MGRS"), "15TVG47695338")
for text in lf.EXAMPLES:
    if (text[:3] == "15T" and " " in text and not have_utm) or (text == "15TVG4769253389" and not have_mgrs):
        continue
    check("the example shown in the dialog is read: %s" % text, near(text, *AMES, None, 0.02)[0], True)

print("all passed" if not failed else "%d failed" % failed)
sys.exit(1 if failed else 0)
