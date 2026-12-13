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
