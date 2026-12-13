"""Diagrams for the networking basics deck (Swiss profile, slide scale)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dd import *
OUT = pathlib.Path(__file__).parent.parent / "net" / "dia"
OUT.mkdir(exist_ok=True)
only = sys.argv[1:]
def want(k): return not only or k in only

# 1. Map: machines and their addresses
if want("map"):
    d = Diagram("map", 1664, 560, "An AGV system as a network",
                "Office network 10.1.0.0/16 holds the WMS and a display PC. A router with a firewall joins it to the AGV network 192.168.10.0/24, which holds the FMS PC, a Wi-Fi access point and three AGVs, and to the equipment network 192.168.20.0/24, which holds a PLC and an I/O module.")
    d.zone(0, 0, 380, 560, "Office · 10.1.0.0/16")
    d.zone(880, 0, 784, 340, "AGV network · 192.168.10.0/24")
    d.zone(880, 380, 784, 180, "Equipment · 192.168.20.0/24")
    d.line([(356, 130), (430, 130), (430, 290), (520, 290)])
    d.line([(356, 450), (430, 450), (430, 290)])
    d.line([(760, 270), (820, 270), (820, 125), (904, 125)])
    d.line([(760, 310), (820, 310), (820, 480), (904, 480)])
    d.line([(1054, 180), (1054, 230)])
    for y in (85, 175, 265):
        d.line([(1204, 270), (1270, 270), (1270, y), (1344, y)], color=SOFT, dash="10,8")
    d.line([(1204, 480), (1344, 480)])
    d.node(24, 70, 332, 120, "WMS", "10.1.0.20", mono_sub=True, kind="external")
    d.node(24, 390, 332, 120, "Display PC", "10.1.0.35", mono_sub=True, kind="external")
    d.node(520, 220, 240, 140, "Router", "and firewall")
    d.node(904, 70, 300, 110, "FMS PC", "192.168.10.5", mono_sub=True, kind="focal")
    d.node(904, 230, 300, 90, "Wi-Fi access point", name_size=26)
    d.node(1344, 40, 296, 90, "AGV 1", ".11", mono_sub=True)
    d.node(1344, 130, 296, 90, "AGV 2", ".12", mono_sub=True)
    d.node(1344, 220, 296, 90, "AGV 3", ".13", mono_sub=True)
    d.node(904, 430, 300, 100, "PLC", "192.168.20.10", mono_sub=True)
    d.node(1344, 430, 296, 100, "I/O module", ".20", mono_sub=True)
    d.save(OUT / "map.svg")

# 2. Layers: encapsulation of one UDP command
if want("layers"):
    d = Diagram("layers", 1664, 560, "Each layer wraps the one above",
                "The data GOTO N42 gets a UDP header with the ports, then an IP header with the IP addresses, then a Wi-Fi or Ethernet header with the MAC addresses and a check value at the end.")
    X = {"mac": (330, 250), "ip": (590, 270), "udp": (870, 250), "data": (1130, 360), "fcs": (1500, 140)}
    rows = [("Application", "your message", ["data"]),
            ("Transport", "UDP or TCP", ["udp", "data"]),
            ("Network", "IP", ["ip", "udp", "data"]),
            ("Link", "Ethernet, Wi-Fi", ["mac", "ip", "udp", "data", "fcs"])]
    info = {"mac": ("MAC header", "MAC to MAC", "backend"), "ip": ("IP header", ".5 to .12", "focal"),
            "udp": ("UDP header", "5000 to 5000", "backend"), "data": ("Data", "GOTO N42", "store"),
            "fcs": ("FCS", "check", "backend")}
    for r, (name, sub, parts) in enumerate(rows):
        y = 10 + r * 118
        d.text(0, y + 46, name, 30, INK, 600)
        d.text(0, y + 82, sub, 24, SOFT)
        for p in parts:
            x, w = X[p]; n, s, k = info[p]
            if p == "udp" and r == 1: k = "focal"
            if p == "ip" and r != 2: k = "backend"
            d.node(x, y, w - 10, 96, n, s, kind=k, mono_sub=(p in ("ip", "udp", "data")))
    d.text(0, 540, "The sender adds headers going down; the receiver removes them going up.", 26, INK, 600)
    d.save(OUT / "layers.svg")

# 3. Subnet and gateway
if want("subnet"):
    d = Diagram("subnet", 1664, 520, "Direct or through the gateway",
                "The FMS PC 192.168.10.5 sends straight to AGV 1 at 192.168.10.11 because both are in 192.168.10.0/24. To reach the PLC at 192.168.20.10 it sends to its gateway, the router at 192.168.10.1, which forwards to the other network.")
    d.zone(0, 0, 620, 450, "AGV network · 192.168.10.0/24")
    d.zone(1044, 0, 620, 450, "Equipment · 192.168.20.0/24")
    a1 = [(174, 190), (174, 300)]
    d.arrow(a1, kind="accent"); d.on(a1, "same network: direct", color=ACC)
    a2 = [(324, 120), (830, 120), (830, 160)]
    d.arrow(a2); d.on(a2, "other network: to gateway", seg=0)
    a3 = [(960, 235), (1340, 235)]
    d.arrow(a3); d.on(a3, "forwards")
    d.node(24, 70, 300, 120, "FMS PC", "192.168.10.5", mono_sub=True, kind="focal")
    d.node(24, 300, 300, 120, "AGV 1", "192.168.10.11", mono_sub=True)
    d.node(700, 160, 260, 150, "Router", subs=["192.168.10.1", "192.168.20.1"], mono_sub=True)
    d.node(1340, 175, 300, 120, "PLC", "192.168.20.10", mono_sub=True)
    d.text(0, 500, "Mask /24 = 255.255.255.0: the first three numbers name the network, the last one the machine.", 24, INK, 600)
    d.save(OUT / "subnet.svg")

# 4. ARP
if want("arp"):
    d = Diagram("arp", 1664, 500, "ARP finds the MAC address",
                "The FMS PC broadcasts: who has 192.168.10.12? AGV 1 ignores it. AGV 2 answers with its MAC address. The FMS then sends the UDP datagram in a frame addressed to that MAC.")
    for x in (200, 830, 1460):
        d.line([(x, 90), (x, 430)], color=SOFT, sw=3, dash="8,8")
    m1 = [(200, 170), (1456, 170)]; d.arrow(m1); d.on(m1, "ARP: who has 192.168.10.12?", at=515)
    m2 = [(1460, 280), (204, 280)]; d.arrow(m2); d.on(m2, "AGV 2: it's me, MAC 3c:71:bf:0a:12:7a", at=1145, size=22)
    m3 = [(200, 390), (1456, 390)]; d.arrow(m3, kind="accent"); d.on(m3, "UDP datagram, sent to that MAC", at=515, color=ACC)
    d.text(848, 222, "not me: ignores it", 22, SOFT)
    d.node(50, 0, 300, 90, "FMS PC", ".5", mono_sub=True, align="center")
    d.node(680, 0, 300, 90, "AGV 1", ".11", mono_sub=True, align="center")
    d.node(1310, 0, 300, 90, "AGV 2", ".12", mono_sub=True, align="center", kind="focal")
    d.text(0, 484, "The answer is cached for a while (arp -a shows the cache), so this happens rarely.", 24, INK, 600)
    d.save(OUT / "arp.svg")

# 5. Ports inside one PC
if want("ports"):
    d = Diagram("ports", 1664, 560, "The port number picks the program",
                "Packets for 192.168.10.5 reach the Windows network stack, which reads the port number and hands each one to the program that owns that port: TCP 443 to the order web API, UDP 5000 to the AGV link, TCP 1801 to MSMQ, TCP 1433 to SQL Server.")
    d.zone(380, 0, 1284, 480, "FMS PC · 192.168.10.5")
    a0 = [(260, 240), (440, 240)]; d.arrow(a0)
    rows = [(70, "TCP 443", "Order web API", "ASP.NET Core"), (190, "UDP 5000", "AGV link", "UdpClient"),
            (310, "TCP 1801", "Message queue", "MSMQ service"), (430, "TCP 1433", "Database", "SQL Server")]
    rows[3] = (420,) + rows[3][1:]
    for yc, lab, n, s in rows:
        p = [(740, 240), (840, 240), (840, yc), (1100, yc)]
        d.arrow(p)
        d.on(p, lab, seg=2)
    d.node(0, 170, 260, 140, "Network", "packets for .5", kind="external")
    d.node(440, 130, 300, 220, "Windows TCP/IP", subs=["reads the", "port number"])
    for yc, lab, n, s in rows:
        d.node(1100, yc - 46, 540, 92, n, s, kind="focal" if n == "AGV link" else "backend", name_size=28)
    d.text(0, 540, "IP address + port = one endpoint. One program owns a port; others get \"address already in use\".", 24, INK, 600)
    d.save(OUT / "ports.svg")

# 6. Many AGVs, one socket
if want("multi"):
    d = Diagram("multi", 1664, 540, "One socket, many AGVs",
                "The FMS keeps a table from AGV number to IP address and port. Its one UdpClient on port 5000 sends to 192.168.10.12 to reach AGV 2 and to .11 for AGV 1. A status from AGV 3 arrives with sender address .13, which tells the FMS who sent it.")
    d.zone(0, 0, 900, 470, "FMS PC · 192.168.10.5")
    t = [(464, 210), (620, 210)]; d.arrow(t); d.on(t, "lookup")
    a1 = [(876, 170), (1000, 170), (1000, 75), (1344, 75)]; d.arrow(a1); d.on(a1, "to .11 : 5000", seg=2)
    a2 = [(876, 230), (1344, 230)]; d.arrow(a2, kind="accent"); d.on(a2, "to .12 : 5000", at=1172, color=ACC)
    a3 = [(1344, 385), (1000, 385), (1000, 260), (876, 260)]; d.arrow(a3, kind="soft", dashed=True)
    d.on(a3, "status from .13", seg=0, side="below", color=SOFT)
    d.node(24, 110, 440, 200, "AGV table", subs=["1  192.168.10.11:5000", "2  192.168.10.12:5000", "3  192.168.10.13:5000"],
           kind="store", mono_sub=True)
    d.node(620, 140, 256, 140, "UdpClient", "port 5000", kind="focal")
    d.node(1344, 20, 320, 110, "AGV 1", "192.168.10.11", mono_sub=True)
    d.node(1344, 175, 320, 110, "AGV 2", "192.168.10.12", mono_sub=True)
    d.node(1344, 330, 320, 110, "AGV 3", "192.168.10.13", mono_sub=True)
    d.text(0, 524, "Different IP address per AGV, same port on all of them. The reply's sender address says who it is.", 24, INK, 600)
    d.save(OUT / "multi.svg")

# 7. TCP vs UDP
if want("tcpudp"):
    d = Diagram("tcpudp", 1664, 560, "TCP and UDP side by side",
                "TCP: SYN, SYN-ACK and ACK open a connection, then data is sent and acknowledged. UDP: a datagram is sent with no setup and no acknowledgement.")
    d.zone(0, 0, 800, 560, "TCP · connection")
    d.zone(864, 0, 800, 560, "UDP · no connection")
    for x in (150, 650, 1014, 1514):
        d.line([(x, 140), (x, 530)], color=SOFT, sw=3, dash="8,8")
    msgs = [(190, "SYN", 1), (250, "SYN-ACK", -1), (310, "ACK", 1), (400, "data: GOTO N42", 1), (470, "ACK", -1)]
    for y, t, dirn in msgs:
        p = [(150, y), (646, y)] if dirn > 0 else [(650, y), (154, y)]
        k = "accent" if t.startswith("data") else "default"
        d.arrow(p, kind=k); d.on(p, t, color=ACC if k == "accent" else MUTED)
    u1 = [(1014, 190), (1510, 190)]; d.arrow(u1, kind="accent"); d.on(u1, "datagram: GOTO N42", color=ACC)
    u2 = [(1014, 280), (1510, 280)]; d.arrow(u2); d.on(u2, "next datagram")
    d.text(1040, 400, "no setup, no ack,", 24, SOFT)
    d.text(1040, 436, "no resend", 24, SOFT)
    d.node(40, 56, 220, 84, "Client", align="center"); d.node(540, 56, 220, 84, "Server", align="center")
    d.node(904, 56, 220, 84, "Sender", align="center"); d.node(1404, 56, 220, 84, "Receiver", align="center")
    d.save(OUT / "tcpudp.svg")

# 8. Unicast, broadcast, multicast
if want("casts"):
    d = Diagram("casts", 1664, 480, "Unicast, broadcast, multicast",
                "Unicast: the FMS sends to one AGV. Broadcast: one packet reaches every machine on the network. Multicast: one packet reaches only the machines that joined the group.")
    kinds = [("Unicast", "to 192.168.10.12", [1]), ("Broadcast", "to 192.168.10.255", [0, 1, 2]),
             ("Multicast", "to group 239.1.1.1", [0, 2])]
    for i, (name, cap, gets) in enumerate(kinds):
        x = i * 568
        d.zone(x, 0, 528, 480, name)
        sx = x + 264
        for j in range(3):
            rx = x + 24 + j * 165 + 75
            if j in gets:
                p = [(sx, 150), (sx, 220), (rx, 220), (rx, 300)] if rx != sx else [(sx, 150), (sx, 300)]
                d.arrow(p, kind="accent" if i == 0 else "default")
        d.node(x + 144, 60, 240, 90, "FMS", align="center")
        for j in range(3):
            d.node(x + 24 + j * 165, 300, 150, 90, f"AGV {j+1}", align="center",
                   kind="backend" if j in gets else "optional")
        d.text(x + 24, 446, cap, 24, INK, 500, family=MONO)
    d.save(OUT / "casts.svg")

# 9. MQTT broker (VDA 5050)
if want("broker"):
    d = Diagram("broker", 1664, 520, "Publish and subscribe through a broker",
                "The FMS and every AGV open a TCP connection to an MQTT broker on port 1883. The FMS publishes an order on the topic of one AGV; the broker passes it to that AGV. AGVs publish their state the same way.")
    a1 = [(320, 200), (682, 200)]; d.arrow(a1, kind="accent"); d.on(a1, "publish order", color=ACC)
    a2 = [(682, 270), (320, 270)]; d.arrow(a2); d.on(a2, "state", side="below")
    for pts in ([(982, 180), (1160, 180), (1160, 75), (1344, 75)], [(982, 235), (1344, 235)],
                [(982, 290), (1160, 290), (1160, 385), (1344, 385)]):
        d.line(pts)
    d.on([(982, 235), (1344, 235)], "TCP 1883 each", at=1163, color=SOFT, size=22)
    d.node(0, 160, 320, 150, "FMS", subs=["master control", "connects out"])
    d.node(682, 140, 300, 190, "MQTT broker", subs=["routes by", "topic name"], kind="focal")
    d.node(1344, 20, 320, 110, "AGV 1", "connects out")
    d.node(1344, 180, 320, 110, "AGV 2", "connects out")
    d.node(1344, 330, 320, 110, "AGV 3", "connects out")
    d.text(0, 490, "Topic, e.g. uagv/v2/Maker/0002/order", 26, INK, 500, family=MONO)
    d.save(OUT / "broker.svg")
print("ok")

# ---- Packet journeys (added 2026-12-13) ----
def steps(d, y, lines):
    for i, t in enumerate(lines):
        d.text(0, y + i * 38, t, 24, INK if i == 0 else MUTED, 600 if i == 0 else 400)

if want("trip1"):
    d = Diagram("trip1", 1664, 560, "Journey 1: inside one machine",
                "The FMS program sends a UDP datagram to 127.0.0.1 port 5011. Windows sees the loopback address and hands it straight to the AGV simulator on port 5011 on the same PC. The network card is not used.")
    d.zone(0, 0, 1664, 420, "FMS PC · loopback 127.0.0.1")
    a1 = [(324, 190), (640, 190)]; d.arrow(a1)
    d.on(a1, "to 127.0.0.1 : 5011", color=INK); d.on(a1, "no MAC needed", side="below", color=SOFT)
    a2 = [(940, 190), (1316, 190)]; d.arrow(a2)
    d.on(a2, "to port 5011", color=INK); d.on(a2, "same PC", side="below", color=SOFT)
    d.node(24, 120, 300, 140, "FMS", "program", sub2="UDP port 5000")
    d.node(640, 110, 300, 160, "Windows TCP/IP", subs=["loopback:", "turns it around"], kind="focal")
    d.node(1316, 120, 324, 140, "AGV simulator", "program", sub2="UDP port 5011")
    d.node(640, 310, 300, 84, "Network card", "not used", kind="optional", name_size=26)
    steps(d, 470, ["1. The FMS sends to 127.0.0.1, which always means \"this PC\".",
                   "2. Windows hands it straight to whichever program owns port 5011.",
                   "3. No cable, no MAC address, no ARP, no router: it takes microseconds."])
    d.save(OUT / "trip1.svg")

if want("trip2"):
    d = Diagram("trip2", 1664, 480, "Journey 2: to another machine on the same network",
                "The FMS PC 192.168.10.5 sends to AGV 2 at 192.168.10.12. Both are in 192.168.10.0/24, so it sends directly. ARP gives AGV 2's MAC address. The switch or access point reads the MAC and passes the frame on unchanged.")
    d.zone(0, 0, 1664, 330, "AGV network · 192.168.10.0/24")
    a1 = [(300, 190), (640, 190)]; d.arrow(a1)
    d.on(a1, "IP .5 to .12", color=INK); d.on(a1, "MAC: FMS to AGV 2", side="below", color=SOFT)
    a2 = [(940, 190), (1316, 190)]; d.arrow(a2)
    d.on(a2, "IP .5 to .12", color=INK); d.on(a2, "MAC: FMS to AGV 2", side="below", color=SOFT)
    d.node(24, 120, 276, 140, "FMS PC", "192.168.10.5", mono_sub=True)
    d.node(640, 120, 300, 140, "Switch or AP", "reads the MAC", sub2="changes nothing")
    d.node(1316, 120, 324, 140, "AGV 2", "192.168.10.12", mono_sub=True, kind="focal")
    steps(d, 392, ["1. 192.168.10.12 is inside my network (mask /24), so send it directly.",
                   "2. ARP finds AGV 2's MAC address, once; after that it is cached.",
                   "3. The switch or access point passes the frame on as it is: same IP, same MAC."])
    d.save(OUT / "trip2.svg")

if want("trip3"):
    d = Diagram("trip3", 1664, 480, "Journey 3: to a machine on another network",
                "The FMS PC 192.168.10.5 sends to the PLC at 192.168.20.10, which is on another network, so the frame goes to the router at 192.168.10.1. The router writes a new MAC header and forwards it to the PLC. The IP addresses stay the same on both hops.")
    d.zone(0, 0, 820, 330, "192.168.10.0/24")
    d.zone(844, 0, 820, 330, "192.168.20.0/24")
    a1 = [(300, 190), (682, 190)]; d.arrow(a1)
    d.on(a1, "IP .10.5 to .20.10", color=INK); d.on(a1, "MAC: FMS to router", side="below", color=SOFT)
    a2 = [(982, 190), (1340, 190)]; d.arrow(a2)
    d.on(a2, "IP .10.5 to .20.10", color=INK); d.on(a2, "MAC: router to PLC", side="below", color=SOFT)
    d.node(24, 120, 276, 140, "FMS PC", "192.168.10.5", mono_sub=True)
    d.node(682, 105, 300, 170, "Router", subs=["192.168.10.1", "192.168.20.1"], mono_sub=True, kind="focal")
    d.node(1340, 120, 300, 140, "PLC", "192.168.20.10", mono_sub=True)
    steps(d, 392, ["1. 192.168.20.10 is outside my network, so send to the gateway 192.168.10.1.",
                   "2. ARP finds the router's MAC address, not the PLC's. The IP header still says .20.10.",
                   "3. The router writes a new MAC header for the next network and forwards: IP kept, MAC new."])
    d.save(OUT / "trip3.svg")
