"""The packet TowerWitch broadcasts says whose position it holds.

SITREP stands where TowerWitch says the unit is (field operations), and
ELMER takes TowerWitch's fix. Both read the packet TowerWitch sends on
UDP port 12345. Proves:

- A position from the receiver here, or one set by hand, goes out with
  its source, and a hand-set one with the name it was given.
- A position that is only borrowed (ELMER's word, a guess from the
  internet connection) and the starting place do not go out: the packet
  holds no place, and says which of those it is, so a listener can tell a
  unit with no position at all from one whose receiver lost its fix.
- A name is sent only with a hand-set place: one left over from earlier
  is not put on the receiver's fix.
- The packet goes to this machine as well as the network, so a listener
  beside TowerWitch hears it with no network at all.
- It is not sent again inside the interval, and is once a place is set
  (the interval is started over).

The place is Ames, Iowa, which is nobody's. Nothing is sent: the socket
is a stand-in. Run it directly: python test_position_packet.py
"""
import contextlib
import importlib.util
import io
import json
import os
import sys
import time
import types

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


class Socket:
    def __init__(self):
        self.sent = []

    def sendto(self, message, where):
        self.sent.append((json.loads(message.decode()), where))


AMES = (42.0308, -93.6319)
tw.hallpass_link.broadcast_targets = lambda: ["192.168.7.255"]


def unit(source, name=None):
    u = types.SimpleNamespace(udp_enabled=True, udp_socket=Socket(), last_udp_send=0, udp_send_interval=25,
                              udp_broadcast_ip="255.255.255.255", udp_port=12345, udp_startup_logged=True,
                              udp_error_count=0, last_lat=AMES[0], last_lon=AMES[1], position_source=source)
    if name is not None:
        u.manual_location_name = name
    return u


def sent(u):
    with contextlib.redirect_stdout(io.StringIO()):
        tw.EnhancedGPSWindow.send_udp_armer_data(u)
    return u.udp_socket.sent


def said(source, name=None):
    p = sent(unit(source, name))[0][0]
    return (p["source"], p["gps_lat"], p["gps_lon"], p["position_source"], p["position_name"])


check("a fix from the receiver here goes out as gps", said("gps"), ("TowerWitch", AMES[0], AMES[1], "gps", ""))
check("a place set by hand goes out as manual, with its name", said("manual", "Ames"),
      ("TowerWitch", AMES[0], AMES[1], "manual", "Ames"))
check("a name left from an earlier hand-set place is not put on the receiver's fix", said("gps", "Ames")[4], "")
check("a position borrowed from ELMER does not go out, and the packet says it is borrowed",
      said("elmer"), ("TowerWitch", None, None, "elmer", ""))
check("nor a guess from the internet connection", said("internet", "IP Location: Ames")[1:], (None, None, "internet", ""))
check("nor the starting place: no position at all", said("none"), ("TowerWitch", None, None, "none", ""))

u = unit("manual", "Ames")
check("it goes to the network and to this machine", [where for _, where in sent(u)],
      [("192.168.7.255", 12345), ("127.0.0.1", 12345)])
check("not again inside the interval", len(sent(u)), 2)
u.last_udp_send = 0
check("and again once the interval is started over, as setting a place does", len(sent(u)), 4)
check("the interval is kept from the last sending", time.time() - u.last_udp_send < 5, True)

print("all passed" if not failed else "%d failed" % failed)
sys.exit(1 if failed else 0)
