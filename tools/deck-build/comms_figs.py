"""Diagrams for the comm protocols deck, layer by layer (Swiss profile, slide scale).
Follow-on to the networking basics deck: each protocol = a layer stack + how its messages flow."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dd import *
OUT = pathlib.Path(__file__).parent.parent / "comms" / "dia"
OUT.mkdir(exist_ok=True)
for f in OUT.glob("*.svg"):
    f.unlink()


def stack_seq(slug, title, desc, layers, heads, msgs, h=None):
    """layers: [(LAYER, name, sub, kind)] top to bottom; heads: [(name, sub)];
    msgs: [(from_idx, to_idx, label, style)] style in default|accent|soft|lost."""
    n = len(layers)
    h = h or (540 if n <= 4 else 600)
    d = Diagram(slug, 1664, h, title, desc)
    bh = 125 if n <= 4 else 112
    gap = 10
    for i, (tag, name, sub, kind) in enumerate(layers):
        y = i * (bh + gap)
        d.node(0, y, 540, bh, name, sub, kind=kind, tag=tag, name_size=28 if n <= 4 else 26)
    k = len(heads)
    xs = {2: [890, 1480], 3: [760, 1150, 1540]}[k]
    hw = 300 if k == 2 else 248
    for (nm, sb), cx in zip(heads, xs):
        d.node(cx - hw // 2, 0, hw, 90, nm, sb, align="center")
        d.line([(cx, 90), (cx, h - 6)], color=RULE, sw=3)
    step = (h - 150) / max(len(msgs), 1)
    for j, (a, b, lab, st) in enumerate(msgs):
        y = int(140 + j * step)
        xa, xb = xs[a], xs[b]
        pad = 4
        pts = [(xa + (pad if xb > xa else -pad), y), (xb - (pad if xb > xa else -pad), y)]
        kind = {"default": "default", "accent": "accent", "soft": "soft", "lost": "soft"}[st]
        d.arrow(pts, kind=kind, dashed=(st == "lost"))
        col = {"accent": ACC, "soft": SOFT, "lost": SOFT}.get(st, MUTED)
        d.on(pts, lab, color=col)
    d.save(OUT / f"{slug}.svg")


IPL = ("NETWORK", "IP", "192.168.x.x addresses", "backend")
ETH = ("LINK", "Ethernet", "MAC addresses, cable", "backend")

# ---------- 1. Recap: the four layers, filled with this FMS's protocols ----------
d = Diagram("layers", 1664, 520, "The four layers, filled with the FMS's protocols",
            "Application layer: AGV message format, Modbus, MC Protocol, HTTP, WebSocket, SOAP, MSMQ. Transport: TCP or UDP. Network: IP. Link: Ethernet or Wi-Fi. In-process communication uses none of these layers.")
rows = [("Application", "what the bytes mean", ["AGV format", "Modbus", "MC", "HTTP", "WebSocket", "SOAP", "MSMQ"]),
        ("Transport", "which program: ports", ["UDP", "TCP"]),
        ("Network", "which machine: IP", ["IP"]),
        ("Link", "which card: MAC", ["Ethernet", "Wi-Fi"])]
for r, (name, sub, items) in enumerate(rows):
    y = r * 122
    d.zone(0, y, 1664, 110)
    d.text(24, y + 48, name, 30, INK, 600)
    d.text(24, y + 84, sub, 22, SOFT)
    x = 330
    w = 176 if r == 0 else 300
    for t in items:
        kind = "focal" if t == "UDP" else "backend"
        d.node(x, y + 14, w, 82, t, kind=kind, align="center", name_size=26)
        x += w + 14
d.text(0, 512, "In-process (threads sharing memory) uses none of these layers: no packets at all.", 24, MUTED)
d.save(OUT / "layers.svg")

# ---------- 2. The map: which links are TCP, which UDP ----------
d = Diagram("map", 1664, 640, "What talks to what in the FMS, and over which transport",
            "Solid arrows are TCP connections: HTTPS from the WMS, WebSocket to the display, Modbus TCP to I/O, MC Protocol to PLCs and SQL from the logger. The dashed arrow is UDP to the AGVs. MSMQ links the services on one PC. Inside the dispatcher, threads share memory.")
d.zone(290, 0, 1074, 640, "FMS PC · C# Windows services")
w1 = [(220, 140), (360, 140)]
d.arrow(w1); d.on(w1, "HTTPS")
g1 = [(680, 140), (800, 140)]
d.arrow(g1); d.on(g1, "MSMQ")
u1 = [(220, 360), (800, 360)]
d.arrow(u1, start=True); d.on(u1, "WebSocket")
l1 = [(960, 460), (960, 555), (680, 555)]
d.arrow(l1); d.on(l1, "MSMQ, logs", seg=1)
s1 = [(360, 555), (220, 555)]
d.arrow(s1); d.on(s1, "SQL")
r1 = [(1120, 135), (1424, 135)]; r2 = [(1120, 270), (1424, 270)]; r3 = [(1120, 405), (1424, 405)]
d.arrow(r1, kind="accent", start=True, dashed=True); d.arrow(r2, start=True); d.arrow(r3, start=True)
d.on(r1, "UDP", color=ACC); d.on(r2, "Modbus TCP"); d.on(r3, "MC Protocol")
d.node(0, 80, 220, 120, "WMS", "sends orders", kind="external")
d.node(0, 300, 220, 120, "Display UI", "a browser", kind="external")
d.node(0, 500, 220, 110, "SQL DB", "log tables", kind="store")
d.node(360, 80, 320, 120, "Order gateway", "Windows service")
d.node(800, 80, 320, 380, "Dispatcher", kind="focal",
       subs=["Windows service", "", "threads inside,", "in-process:", "scheduler, traffic,", "AGV link, I/O"])
d.node(360, 500, 320, 110, "Logger", "Windows service")
d.node(1424, 80, 240, 110, "AGVs", "on Wi-Fi", kind="external")
d.node(1424, 215, 240, 110, "I/O devices", "doors, lamps", kind="external")
d.node(1424, 350, 240, 110, "PLCs", "Mitsubishi", kind="external")
d.text(1424, 560, "solid = TCP", 24, MUTED)
d.text(1424, 600, "dashed = UDP", 24, ACC, 600)
d.save(OUT / "map.svg")

# ---------- 3. One stack + sequence per protocol ----------
stack_seq("udp", "UDP to the AGVs: layers and messages",
          "Layers: our AGV message format on UDP port 5000, on IP, on Wi-Fi. Messages: the FMS sends a command with a sequence number, the AGV acks it, then streams status every 100 ms; one status is lost.",
          [("APPLICATION", "AGV message", "our format: seq, type, data", "focal"),
           ("TRANSPORT", "UDP", "port 5000, no connection", "focal"),
           IPL, ("LINK", "Wi-Fi", "AGV side; Ethernet at the FMS", "backend")],
          [("FMS", "UDP port 5000"), ("AGV 7", "UDP port 5000")],
          [(0, 1, "GOTO N42, seq 101", "default"), (1, 0, "ack 101", "default"),
           (1, 0, "status: at N40", "default"), (1, 0, "status: at N41", "default"),
           (1, 0, "status: lost on Wi-Fi", "lost")])

stack_seq("modbus", "Modbus TCP: layers and messages",
          "Layers: Modbus requests with an MBAP header on TCP port 502, on IP, on Ethernet. Messages: the FMS opens a TCP connection once, then sends read and write requests; each gets a reply with the same transaction ID.",
          [("APPLICATION", "Modbus", "MBAP header + function code", "focal"),
           ("TRANSPORT", "TCP", "port 502, one connection", "backend"), IPL, ETH],
          [("FMS", "Modbus client"), ("I/O module", "server, port 502")],
          [(0, 1, "TCP connect, once", "soft"),
           (0, 1, "read inputs 0-15, id 7", "default"), (1, 0, "reply id 7: 16 bits", "default"),
           (0, 1, "write coil 10 = on, id 8", "accent"), (1, 0, "reply id 8: done", "default")])

stack_seq("mc", "MC Protocol: layers and messages",
          "Layers: MC Protocol 3E frames on TCP or UDP at a port set in the PLC, on IP, on Ethernet. Messages: the FMS connects, sends a batch read of D100 to D109 and gets end code 0 and the words, then a batch write of M100.",
          [("APPLICATION", "MC Protocol", "3E frame: command, devices", "focal"),
           ("TRANSPORT", "TCP or UDP", "port set in the PLC", "backend"), IPL, ETH],
          [("FMS", "MC client"), ("MELSEC PLC", "port set in PLC")],
          [(0, 1, "TCP connect, once", "soft"),
           (0, 1, "0401 batch read D100, 10 words", "default"), (1, 0, "end code 0 + 10 words", "default"),
           (0, 1, "1401 batch write M100 = 1", "accent"), (1, 0, "end code 0", "default")])

stack_seq("https", "HTTPS: layers and messages",
          "Layers: HTTP requests, inside TLS encryption, on TCP port 443, on IP, on Ethernet. Messages: TCP handshake, TLS handshake, then POST /orders and a 201 Created answer; the next request reuses the connection.",
          [("APPLICATION", "HTTP", "POST /orders, JSON body", "focal"),
           ("BETWEEN APP AND TRANSPORT", "TLS", "encryption, certificate", "backend"),
           ("TRANSPORT", "TCP", "port 443", "backend"), IPL, ETH],
          [("WMS", "HTTPS client"), ("FMS", "server, port 443")],
          [(0, 1, "TCP connect: SYN, SYN-ACK, ACK", "soft"), (0, 1, "TLS handshake: keys, certificate", "soft"),
           (0, 1, "POST /orders  {json}", "accent"), (1, 0, "201 Created", "default"),
           (0, 1, "next POST, same connection", "default")])

stack_seq("ws", "WebSocket: layers and messages",
          "Layers: WebSocket frames, opened by an HTTP upgrade, inside TLS, on TCP port 443, on IP, on Ethernet. Messages: GET with Upgrade, 101 Switching Protocols, then the FMS pushes poses and the browser sends a command on the same connection.",
          [("APPLICATION", "WebSocket", "frames, after an HTTP upgrade", "focal"),
           ("BETWEEN APP AND TRANSPORT", "TLS", "encryption, certificate", "backend"),
           ("TRANSPORT", "TCP", "port 443, kept open", "backend"), IPL, ETH],
          [("Browser", "display UI"), ("FMS", "server, port 443")],
          [(0, 1, "GET /live, Upgrade: websocket", "default"), (1, 0, "101 Switching Protocols", "default"),
           (1, 0, "push: AGV 3 at N12", "accent"), (1, 0, "push: AGV 7 at N40", "default"),
           (0, 1, "command: pause AGV 7", "default")])

stack_seq("wcf", "WCF service proxy: layers and messages",
          "Layers: a SOAP message carrying the method call, framed by the binding (HTTP or net.tcp), on TCP, on IP, on Ethernet. Messages: connect, CreateOrder as a SOAP request, return value as a SOAP reply, then another call that ends in a fault.",
          [("APPLICATION", "SOAP message", "the method call as XML or binary", "focal"),
           ("APPLICATION, LOWER PART", "Binding framing", "HTTP, or net.tcp records", "backend"),
           ("TRANSPORT", "TCP", "port 808 (net.tcp) or 443", "backend"), IPL, ETH],
          [("Client", "proxy object"), ("Service host", "WCF or CoreWCF")],
          [(0, 1, "TCP connect, session opens", "soft"),
           (0, 1, "CreateOrder(order)", "default"), (1, 0, "return 17", "default"),
           (0, 1, "GetState(17)", "default"), (1, 0, "fault: timeout", "accent")])

stack_seq("msmq", "MSMQ: layers and messages",
          "Layers: an MSMQ message with label, body and properties, moved by the queue managers over TCP port 1801 between PCs, or with no network on one PC. Messages: the sender sends two orders and moves on; later the receiver takes them one by one.",
          [("APPLICATION", "MSMQ message", "label, body, properties", "focal"),
           ("TRANSPORT", "TCP", "port 1801, only between PCs", "backend"), IPL, ETH],
          [("Sender", "order gateway"), ("Queue", "kept by MSMQ"), ("Receiver", "dispatcher")],
          [(0, 1, "Send(order 17)", "default"), (0, 1, "Send(order 18)", "default"),
           (2, 1, "Receive()", "default"), (1, 2, "order 17", "accent"), (1, 2, "order 18", "default")])

stack_seq("intra", "In-process: no layers",
          "Only the application layer exists: objects handed over through Channel<T> or a ConcurrentDictionary in shared memory. Transport, network and link are not used. Messages: the intake thread writes orders 17 and 18; the scheduler reads them.",
          [("APPLICATION", "Channel<T>", "objects in shared memory", "focal"),
           ("TRANSPORT", "not used", "no ports", "optional"),
           ("NETWORK", "not used", "no IP addresses", "optional"),
           ("LINK", "not used", "no network card", "optional")],
          [("Intake thread", "producer"), ("Scheduler thread", "consumer")],
          [(0, 1, "WriteAsync(order 17)", "default"), (0, 1, "WriteAsync(order 18)", "default"),
           (0, 1, "poses[7] = new pose", "accent")])

# ---------- 4. All stacks side by side ----------
d = Diagram("stacks", 1664, 540, "All eight stacks side by side",
            "Columns: UDP to AGVs, Modbus, MC Protocol, HTTPS, WebSocket, WCF, MSMQ, in-process. Rows: application, transport, network, link. Only the top differs; below it, almost everything is TCP or UDP on IP on Ethernet or Wi-Fi. In-process has only the top.")
cols = [("AGVs", [("AGV format", None), ("UDP", "f"), ("IP", None), ("Wi-Fi", None)]),
        ("Modbus", [("Modbus", None), ("TCP", None), ("IP", None), ("Ethernet", None)]),
        ("MC", [("MC frame", None), ("TCP/UDP", None), ("IP", None), ("Ethernet", None)]),
        ("HTTPS", [("HTTP+TLS", None), ("TCP", None), ("IP", None), ("Ethernet", None)]),
        ("WebSocket", [("WS+TLS", None), ("TCP", None), ("IP", None), ("Ethernet", None)]),
        ("WCF", [("SOAP", None), ("TCP", None), ("IP", None), ("Ethernet", None)]),
        ("MSMQ", [("MSMQ", None), ("TCP*", None), ("IP*", None), ("Ethernet*", None)]),
        ("In-process", [("Channel<T>", "f"), ("none", "o"), ("none", "o"), ("none", "o")])]
labels = ["Application", "Transport", "Network", "Link"]
ys = [60, 172, 284, 396]
for r, (lab, y) in enumerate(zip(labels, ys)):
    d.text(0, y + 54, lab, 24, INK, 600)
for i, (head, cells) in enumerate(cols):
    x = 170 + i * 187
    d.text(x + 87, 34, head, 24, INK, 600, anchor="middle")
    for r, (t, k) in enumerate(cells):
        kind = {"f": "focal", "o": "optional", None: ("store" if r == 0 else "backend")}[k]
        d.node(x, ys[r], 175, 96, t, kind=kind, align="center", name_size=24)
d.text(0, 530, "* MSMQ uses the network only between PCs; on one PC the queue manager stores the message locally.", 22, SOFT)
d.save(OUT / "stacks.svg")
print("ok")
