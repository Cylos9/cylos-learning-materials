"""Diagrams for the AGV emulator deck (Swiss profile, slide scale)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dd import *
OUT = pathlib.Path(__file__).parent.parent / "emu" / "dia"
OUT.mkdir(exist_ok=True)
only = sys.argv[1:]
def want(k): return not only or k in only

def cross(d, x, y, s=14):
    d.raw(f'<path d="M{x-s} {y-s}L{x+s} {y+s}M{x+s} {y-s}L{x-s} {y+s}" stroke="{ACC}" stroke-width="5"/>')

# 1. Big picture
if want("bigpic"):
    d = Diagram("bigpic", 1664, 600, "Two programs, one shared library, UDP between them",
                "FMS.exe with one UDP socket on port 41000 talks over UDP on 127.0.0.1 to AgvEmu.exe, which holds one virtual AGV per port (41001, 41002, ...), a world model and a network impairment layer. Both programs reference only the Agv.Protocol library.")
    d.zone(900, 0, 764, 600, "AgvEmu.exe")
    for yc in (105, 215, 325):
        d.arrow([(440, yc), (924, yc)], start=True)
    d.on([(440, 105), (924, 105)], "UDP, same bytes as real AGVs")
    d.line([(220, 360), (220, 515), (480, 515)], color=SOFT, sw=3, dash="10,8")
    d.line([(820, 515), (900, 515)], color=SOFT, sw=3, dash="10,8")
    d.node(0, 60, 440, 300, "FMS.exe", subs=["Orders, assignment, traffic", "One UDP socket :41000", "AGV list from config", "Resends and timeouts"])
    d.node(924, 60, 300, 90, "AGV 1", ":41001", mono_sub=True)
    d.node(924, 170, 300, 90, "AGV 2", ":41002", mono_sub=True)
    d.node(924, 280, 300, 90, "AGV n", ":410nn", mono_sub=True)
    d.node(1264, 60, 376, 310, "World", subs=["Map, footprints", "Motion model", "Battery, loads", "Faults"])
    d.node(924, 410, 716, 140, "Network impairment", subs=["Drop, delay, duplicate, link down", "between each AGV and its socket"])
    d.node(480, 460, 340, 110, "Agv.Protocol", "the only contract", kind="focal")
    d.text(24, 560, "both reference it", 24, SOFT)
    d.save(OUT / "bigpic.svg")

# 2. Envelope
if want("envelope"):
    d = Diagram("envelope", 1664, 400, "Every datagram: a 16-byte header, then the payload",
                "Header fields in order: magic (2 bytes, 0x4147), version (1), type (1), agvId (2), seq (4), timeMs (4), length (2). Then the payload, up to 1,200 bytes.")
    fields = [("magic", "0x4147", 160, 0), ("ver", "v1", 110, 2), ("type", "kind", 150, 3), ("agvId", "1-65535", 180, 4),
              ("seq", "per sender", 240, 6), ("timeMs", "monotonic", 240, 10), ("length", "bytes", 170, 14)]
    x = 0
    for n, s, w, off in fields:
        d.node(x, 70, w, 130, n, s, align="center", mono_sub=True, kind="focal" if n == "seq" else "backend", name_size=28)
        d.text(x + 4, 50, str(off), 22, SOFT, family=MONO)
        x += w
    d.text(x + 4, 50, "16", 22, SOFT, family=MONO)
    d.node(x, 70, 1664 - x, 130, "payload", "up to 1,200 B", align="center", kind="store", name_size=28, mono_sub=True)
    d.line([(0, 236), (x - 4, 236)], color=INK, sw=3)
    d.line([(x + 4, 236), (1664, 236)], color=INK, sw=3)
    d.text(x / 2, 280, "16-byte header, the same for every message", 26, INK, 600, anchor="middle")
    d.text(x + (1664 - x) / 2, 280, "depends on type", 26, INK, 600, anchor="middle")
    d.text(0, 370, "Byte offsets on top. Little-endian. One message per datagram, so UDP keeps the boundaries for you.", 24, MUTED)
    d.save(OUT / "envelope.svg")

# 3. Rolling reservation with Move and Extend
if want("reserve"):
    d = Diagram("reserve", 1664, 560, "Move releases 3 nodes; each Extend releases more",
                "Row 1, after Move: the AGV is at N1, N2 to N4 are released, N5 onward are planned only. Row 2, after an Extend: the AGV has reached N3, N1 and N2 are freed, N4 to N6 are released.")
    def row(y, agv, rel_end):
        for i in range(10):
            x = 64 + i * 160; n = f"N{i+1}"
            if i + 1 < agv: k, s = "external", "freed"
            elif i + 1 == agv: k, s = "store", "AGV"
            elif i + 1 <= rel_end: k, s = "backend", "released"
            else: k, s = "optional", "planned"
            d.node(x, y, 130, 100, n, s, kind=k, align="center", name_size=28)
        xe = 64 + rel_end * 160 - 15
        d.line([(xe, y - 20), (xe, y + 120)], color=ACC, sw=5)
    d.text(0, 40, "After Move: released end = N4", 26, INK, 600)
    row(70, 1, 4)
    d.text(0, 290, "After Extend: AGV reached N3, released end = N6", 26, INK, 600)
    row(320, 3, 6)
    d.text(0, 530, "Red line = released end. The AGV may drive up to it and must be able to stop there.", 24, MUTED)
    d.save(OUT / "reserve.svg")

# 4. Resend ladder
if want("ladder"):
    d = Diagram("ladder", 1664, 560, "A lost command or lost ack is fixed by resending the same seq",
                "FMS sends Move seq 41, it is lost. After 200 ms it resends; the AGV executes and acks, but the ack is lost. After another 200 ms the FMS resends; the AGV sees a known seq, acks again with duplicate and does not execute twice.")
    for x in (420, 1240):
        d.line([(x, 90), (x, 545)], color=SOFT, sw=3, dash="8,8")
    m = [(420, 140), (816, 140)]; d.arrow(m, end=False); d.on(m, "Move, seq 41")
    cross(d, 830, 140)
    m = [(420, 230), (1236, 230)]; d.arrow(m); d.on(m, "Move, seq 41 (resend)")
    m = [(1240, 320), (844, 320)]; d.arrow(m, end=False); d.on(m, "Ack 41, accepted")
    cross(d, 830, 320)
    m = [(420, 410), (1236, 410)]; d.arrow(m); d.on(m, "Move, seq 41 (resend)")
    m = [(1240, 500), (424, 500)]; d.arrow(m, kind="accent"); d.on(m, "Ack 41, duplicate", color=ACC)
    d.text(400, 192, "no ack in 200 ms", 24, SOFT, anchor="end")
    d.text(400, 372, "no ack in 200 ms", 24, SOFT, anchor="end")
    d.text(400, 508, "done", 24, INK, 600, anchor="end")
    d.text(1264, 238, "new seq: execute", 24, INK)
    d.text(1264, 406, "seen seq: ack again,", 24, INK)
    d.text(1264, 436, "do not execute twice", 24, INK)
    d.text(860, 148, "lost", 24, SOFT)
    d.text(800, 328, "lost", 24, SOFT, anchor="end")
    d.node(270, 0, 300, 90, "FMS", align="center")
    d.node(1090, 0, 300, 90, "AGV 3", align="center")
    d.save(OUT / "ladder.svg")

# 5. Sim vs real addressing
if want("config"):
    d = Diagram("config", 1664, 560, "Same FMS.exe; only the address list changes",
                "Emulated fleet on one PC: FMS on 127.0.0.1 port 41000, AGVs on 127.0.0.1 ports 41001 to 41003. Real fleet: FMS on 192.168.10.5 port 41000, AGVs on 192.168.10.101 to .103, all on port 41001.")
    for x0, ttl, fsub, agv in ((0, "Emulated fleet · one PC", ["127.0.0.1", "port 41000"],
                                [["127.0.0.1", "port 41001"], ["127.0.0.1", "port 41002"], ["127.0.0.1", "port 41003"]]),
                               (864, "Real fleet · AGV network", ["192.168.10.5", "port 41000"],
                                [["192.168.10.101", "port 41001"], ["192.168.10.102", "port 41001"], ["192.168.10.103", "port 41001"]])):
        d.zone(x0, 0, 800, 480, ttl)
        for i, yc in enumerate((115, 255, 395)):
            d.arrow([(x0 + 344, 255), (x0 + 410, 255), (x0 + 410, yc), (x0 + 476, yc)])
        d.node(x0 + 24, 185, 320, 140, "FMS.exe", subs=fsub, mono_sub=True, kind="focal")
        for i, yc in enumerate((115, 255, 395)):
            d.node(x0 + 476, yc - 60, 300, 120, f"AGV {i+1}", subs=agv[i], mono_sub=True)
    d.text(0, 540, "Emulated: one IP, a port per AGV. Real: an IP per AGV, one port. The FMS code is identical.", 24, INK, 600)
    d.save(OUT / "config.svg")

# 6. Emulator structure
if want("structure"):
    d = Diagram("structure", 1664, 620, "Inside AgvEmu: vehicles, world, referee",
                "FMS.exe talks UDP through the network impairment layer to VirtualAgv 1 to n, each with its own socket, state machine, motion model and battery. On the right: the world (map, true poses), the physics loop that steps every AGV every 20 ms, the referee that checks footprint overlap, and a local control API.")
    d.zone(290, 0, 1374, 620, "AgvEmu.exe")
    a = [(220, 310), (320, 310)]; d.arrow(a, start=True); d.on(a, "UDP")
    for yc in (135, 305, 475):
        d.arrow([(580, yc), (650, yc)], start=True)
    a = [(1130, 305), (1074, 305)]; d.arrow(a)
    d.node(0, 250, 220, 120, "FMS.exe", kind="external")
    d.node(320, 60, 260, 500, "Impairment", subs=["drop", "delay", "duplicate", "link down"])
    d.node(650, 70, 420, 130, "VirtualAgv 1", subs=["socket :41001, states", "motion, battery"])
    d.node(650, 240, 420, 130, "VirtualAgv 2", subs=["socket :41002, states", "motion, battery"])
    d.node(650, 410, 420, 130, "VirtualAgv n", subs=["socket :410nn, states", "motion, battery"])
    d.node(1130, 60, 510, 140, "World", subs=["map, nodes, footprints", "true pose of every AGV"], kind="store")
    d.node(1130, 240, 510, 110, "Physics loop", "every 20 ms, steps all AGVs")
    d.node(1130, 370, 510, 100, "Referee", "footprint overlap = collision", kind="focal")
    d.node(1130, 490, 510, 100, "Control API", "HTTP :5090, faults, truth")
    d.save(OUT / "structure.svg")

# 7. Vehicle states
if want("states"):
    d = Diagram("states", 1664, 600, "Vehicle states inside each VirtualAgv",
                "Idle goes to Rotating on Move, Rotating to Driving when aligned, Driving to Waiting at the released end, Waiting back to Driving on Extend, Driving back to Rotating to turn at a node. Driving goes to Handling for an action, to Paused on Pause or watchdog, to Fault on a fault. Handling returns to Idle when done.")
    X = {"Idle": 0, "Rotating": 420, "Driving": 840, "Waiting": 1260}
    a = [(260, 110), (420, 110)]; d.arrow(a); d.on(a, "Move")
    a = [(680, 90), (840, 90)]; d.arrow(a); d.on(a, "aligned")
    a = [(840, 135), (680, 135)]; d.arrow(a); d.on(a, "turn", side="below")
    a = [(1100, 90), (1260, 90)]; d.arrow(a); d.on(a, "at end")
    a = [(1260, 135), (1100, 135)]; d.arrow(a); d.on(a, "Extend", side="below")
    a = [(970, 160), (970, 330)]; d.arrow(a); d.on(a, "action", at=288)
    a = [(880, 160), (880, 250), (550, 250), (550, 330)]; d.arrow(a); d.on(a, "Pause, watchdog", seg=1, side="below")
    a = [(1060, 160), (1060, 250), (1390, 250), (1390, 330)]; d.arrow(a); d.on(a, "fault", seg=1, side="below")
    a = [(970, 430), (970, 520), (130, 520), (130, 160)]; d.arrow(a); d.on(a, "action done", seg=1)
    d.node(0, 60, 260, 100, "Idle", align="center")
    d.node(420, 60, 260, 100, "Rotating", align="center")
    d.node(840, 60, 260, 100, "Driving", align="center", kind="focal")
    d.node(1260, 60, 260, 100, "Waiting", align="center")
    d.node(420, 330, 260, 100, "Paused", align="center")
    d.node(840, 330, 260, 100, "Handling", align="center")
    d.node(1260, 330, 260, 100, "Fault", align="center")
    d.text(1260, 470, "cleared by time or", 22, SOFT)
    d.text(1260, 498, "the control API", 22, SOFT)
    d.save(OUT / "states.svg")

# 8. Motion profile
if want("motion"):
    d = Diagram("motion", 1664, 560, "Speed plan: always able to stop at the released end",
                "Speed against distance along the route: accelerate from N1, cruise, brake to zero at the released end N6. If Extend arrives before the braking point, the AGV keeps cruising instead (dashed).")
    x0, y0, yb = 140, 120, 420
    d.line([(x0, 60), (x0, yb)], color=INK, sw=3)
    d.line([(x0, yb), (1640, yb)], color=INK, sw=3)
    d.text(x0 - 16, 130, "max", 22, SOFT, anchor="end")
    d.text(x0 - 16, 70, "speed", 22, SOFT, anchor="end")
    for i in range(7):
        x = x0 + i * 240
        d.line([(x, yb), (x, yb + 14)], color=INK, sw=3)
        d.text(x, yb + 46, f"N{i+1}", 22, SOFT, anchor="middle", family=MONO)
    d.line([(x0, yb), (x0 + 300, y0), (x0 + 900, y0), (x0 + 1200, yb)], color=INK, sw=5)
    d.line([(x0 + 900, y0), (1600, y0)], color=SOFT, sw=4, dash="12,8")
    d.line([(x0 + 1200, 60), (x0 + 1200, yb)], color=ACC, sw=5)
    d.text(x0 + 1216, 80, "released end", 24, ACC, 600)
    d.text(x0 + 150, y0 - 16, "accelerate", 24, INK, anchor="middle")
    d.text(x0 + 600, y0 - 16, "cruise", 24, INK, anchor="middle")
    d.text(x0 + 1050, y0 - 16, "brake", 24, INK, anchor="middle")
    d.text(x0 + 1216, y0 + 44, "Extend in time:", 22, SOFT)
    d.text(x0 + 1216, y0 + 72, "keep cruising", 22, SOFT)
    d.text(0, 540, "The braking point moves forward with every Extend. A late Extend costs time, never safety.", 24, INK, 600)
    d.save(OUT / "motion.svg")

# 9. Path for a new algorithm
if want("path"):
    d = Diagram("path", 1664, 300, "From idea to real vehicles in three steps",
                "Step 1, the tick-based bench: exact and fast. Step 2, FMS with the emulator: real time, UDP, faults and packet loss. Step 3, the same FMS with real AGVs: only the config changes.")
    a = [(420, 140), (622, 140)]; d.arrow(a); d.on(a, "port it")
    a = [(1042, 140), (1244, 140)]; d.arrow(a); d.on(a, "swap config")
    d.node(0, 40, 420, 200, "1  Bench", subs=["AgvSim, ticks", "exact, very fast", "compare algorithms"])
    d.node(622, 40, 420, 200, "2  FMS + emulator", subs=["real time, UDP", "faults, packet loss", "test the whole FMS"], kind="focal")
    d.node(1244, 40, 420, 200, "3  FMS + real AGVs", subs=["same build", "only config changes", "final checks"])
    d.save(OUT / "path.svg")
