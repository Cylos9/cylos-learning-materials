"""Diagrams for the FMS communication options deck (Swiss profile, slide scale)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dd import *
OUT = pathlib.Path(__file__).parent.parent / "comms" / "dia"
OUT.mkdir(exist_ok=True)

# 1. Big picture: the FMS as described
d = Diagram("bigpic", 1664, 640, "What talks to what in the FMS",
            "The WMS sends orders over HTTPS to the order gateway service. Services pass work and log records over MSMQ; a logger service writes logs to SQL. The dispatcher pushes live data to the display UI over WebSocket, talks to AGVs over UDP, to I/O over Modbus and to PLCs over MC Protocol. Inside the dispatcher, threads share memory.")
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
d.arrow(s1); d.on(s1, "writes")
r1 = [(1120, 135), (1424, 135)]; r2 = [(1120, 270), (1424, 270)]; r3 = [(1120, 405), (1424, 405)]
d.arrow(r1, start=True); d.arrow(r2, start=True); d.arrow(r3, start=True)
d.on(r1, "UDP"); d.on(r2, "Modbus TCP"); d.on(r3, "MC Protocol")
d.node(0, 80, 220, 120, "WMS", "sends orders", kind="external")
d.node(0, 300, 220, 120, "Display UI", "a browser", kind="external")
d.node(0, 500, 220, 110, "SQL DB", "log tables", kind="store")
d.node(360, 80, 320, 120, "Order gateway", "Windows service")
d.node(800, 80, 320, 380, "Dispatcher", "Windows service", kind="focal",
       subs=["Windows service", "", "threads inside:", "scheduler, traffic,", "AGV link, I/O"])
d.node(360, 500, 320, 110, "Logger", "Windows service")
d.node(1424, 80, 240, 110, "AGVs", "on Wi-Fi", kind="external")
d.node(1424, 215, 240, 110, "I/O devices", "doors, lamps", kind="external")
d.node(1424, 350, 240, 110, "PLCs", "Mitsubishi", kind="external")
d.save(OUT / "bigpic.svg")

# 2. UDP socket
d = Diagram("udp", 1664, 440, "UDP socket to the AGVs",
            "The scheduler hands a command to the AGV link class, which sends it through one UdpClient socket as a UDP datagram to the AGV over Wi-Fi. Status packets come back the same way and may be lost.")
d.zone(0, 0, 1208, 340, "FMS process · C#")
a1 = [(304, 175), (464, 175)]; a2 = [(744, 175), (904, 175)]
d.arrow(a1); d.arrow(a2)
d.on(a1, "command")
d.on(a2, "bytes")
c1 = [(1184, 145), (1384, 145)]; c2 = [(1384, 215), (1184, 215)]
d.arrow(c1, kind="accent"); d.arrow(c2, kind="soft", dashed=True)
d.on(c1, "datagram", color=ACC)
d.on(c2, "status", side="below", color=SOFT)
d.node(24, 110, 280, 130, "Scheduler", "decides routes")
d.node(464, 110, 280, 130, "AGV link class", "seq numbers,", sub2="acks, timeouts")
d.node(904, 110, 280, 130, "UdpClient", "one socket", sub2="port 5000")
d.node(1384, 110, 280, 130, "AGV", "its own UDP port", kind="external")
d.text(0, 390, "A datagram is one packet: no connection, no retry, no guaranteed order.", 24, INK, 600)
d.text(0, 428, "So the AGV link class adds its own sequence numbers, acks and timeouts.", 24, SOFT)
d.save(OUT / "udp.svg")

# 3. HTTPS
d = Diagram("https", 1664, 420, "HTTPS request and response",
            "A client sends an HTTP request, encrypted with TLS over TCP, to a web API. The API stores the order and answers with a status code.")
r1 = [(380, 150), (640, 150)]; r2 = [(640, 230), (380, 230)]
d.arrow(r1, kind="accent"); d.arrow(r2)
d.on(r1, "POST /orders", color=ACC)
d.on(r2, "201 Created", side="below")
s1 = [(1020, 190), (1284, 190)]
d.arrow(s1)
d.on(s1, "adds order")
d.node(0, 110, 380, 160, "Client", "e.g. the WMS", sub2="HttpClient")
d.node(640, 110, 380, 160, "FMS web API", "ASP.NET Core", sub2="Kestrel server")
d.node(1284, 110, 380, 160, "Order book", "inside the FMS", kind="store")
d.text(0, 340, "Each request gets an answer: success, an error code, or a timeout you can see.", 24, INK, 600)
d.text(0, 380, "Layers: HTTP (what) on TLS (encryption) on TCP (delivery in order) on IP.", 24, SOFT)
d.save(OUT / "https.svg")

# 4. Service proxy (WCF)
d = Diagram("proxy", 1664, 460, "A WCF service proxy",
            "Both sides share a service contract, an interface. The client calls a method on a proxy object; the proxy turns the call into a SOAP message, and the service host turns it back into a call on the service class.")
a1 = [(280, 305), (461, 305)]; a2 = [(741, 305), (922, 305)]; a3 = [(1202, 305), (1384, 305)]
d.arrow(a1); d.arrow(a2, kind="accent"); d.arrow(a3)
d.on(a1, "call")
d.on(a2, "SOAP", color=ACC)
d.on(a3, "invokes")
v1 = [(601, 140), (601, 240)]; v2 = [(1062, 140), (1062, 240)]
d.arrow(v1, kind="soft", dashed=True); d.arrow(v2, kind="soft", dashed=True)
d.on(v1, "generated from", color=SOFT)
d.on(v2, "implements", color=SOFT)
d.node(561, 20, 541, 120, "IOrderService", "[ServiceContract] interface", kind="store", mono_sub=True)
d.node(0, 240, 280, 130, "Your code", "calls a method")
d.node(461, 240, 280, 130, "Proxy", "client object", kind="focal")
d.node(922, 240, 280, 130, "Service host", "WCF or CoreWCF")
d.node(1384, 240, 280, 130, "Service class", "your code")
d.text(0, 440, "The call looks local, but it crosses a process or a network, so it can be slow or fail.", 24, INK, 600)
d.save(OUT / "proxy.svg")

# 5. MSMQ between services and for logging
d = Diagram("msmq", 1664, 500, "MSMQ for work and for logs",
            "The order gateway passes orders to the dispatcher through an MSMQ queue. Both services send log records to a log queue; a logger service takes them and writes them to SQL in batches.")
a1 = [(300, 115), (400, 115), (400, 190), (480, 190)]
a2 = [(300, 335), (400, 335), (400, 250), (480, 250)]
d.arrow(a1); d.arrow(a2)
o1 = [(150, 170), (150, 280)]
d.arrow(o1); d.on(o1, "orders queue")
q1 = [(820, 220), (1000, 220)]
d.arrow(q1, kind="accent"); d.on(q1, "Receive()", color=ACC)
q2 = [(1280, 220), (1424, 220)]
d.arrow(q2); d.on(q2, "writes")
d.node(0, 60, 300, 110, "Order gateway", "service")
d.node(0, 280, 300, 110, "Dispatcher", "service")
d.node(480, 150, 340, 140, "Log queue", ".\\private$\\fms.log", kind="focal", mono_sub=True)
d.node(1000, 150, 280, 140, "Logger", "service", sub2="batches rows")
d.node(1424, 150, 240, 140, "SQL DB", "log tables", kind="store")
d.text(0, 440, "Services never wait for the database. If SQL is slow or down, log records wait in the queue.", 24, INK, 600)
d.text(0, 480, "The same kind of queue carries orders from the gateway to the dispatcher.", 24, SOFT)
d.save(OUT / "msmq.svg")

# 6. Modbus
d = Diagram("modbus", 1664, 470, "Modbus between the FMS and an I/O module",
            "The FMS is the Modbus client. It writes coils and reads inputs and registers on a PLC over TCP port 502. The module is wired to doors, lamps and sensors.")
a1 = [(380, 165), (600, 165)]; a2 = [(600, 245), (380, 245)]
d.arrow(a1, kind="accent"); d.arrow(a2)
d.on(a1, "write coil", color=ACC)
d.on(a2, "read inputs", side="below")
for yc in (135, 255, 375):
    d.line([(940, 205), (1022, 205), (1022, yc), (1104, yc)] if yc != 205 else [(940, 205), (1104, 205)], color=SOFT, sw=3)
d.node(0, 120, 380, 170, "FMS", "Modbus client", sub2="polls every 100 ms")
d.node(600, 120, 340, 170, "I/O module", "Modbus server", sub2="TCP port 502", kind="focal")
d.node(1104, 85, 560, 100, "Door 3", "coil 10 = open, input 0 = is open")
d.node(1104, 205, 560, 100, "Signal lamp", "coil 12 = red on")
d.node(1104, 325, 560, 100, "Light curtain", "input 4 = beam broken")
d.text(0, 400, "The module never calls the FMS. The FMS asks, again and again (polling).", 24, INK, 600)
d.text(0, 440, "Same protocol over a serial line is Modbus RTU (RS-485 through a COM port).", 24, SOFT)
d.save(OUT / "modbus.svg")

# 6b. WebSocket
d = Diagram("ws", 1664, 470, "WebSocket between the FMS and the display UI",
            "The browser opens a normal HTTP request asking to upgrade. The server answers 101 Switching Protocols. From then on one connection stays open and either side can send messages at any time.")
h1 = [(360, 110), (1304, 110)]; h2 = [(1304, 190), (360, 190)]
d.arrow(h1); d.arrow(h2)
d.on(h1, "1  GET /live, Upgrade: websocket")
d.on(h2, "2  101 Switching Protocols", side="below")
m1 = [(360, 330), (1304, 330)]
d.arrow(m1, kind="accent", start=True)
d.on(m1, "3  one open connection: messages both ways, any time", color=ACC)
d.node(0, 60, 360, 320, "Display UI", "browser", sub2="new WebSocket(url)", kind="external")
d.node(1304, 60, 360, 320, "FMS web server", "ASP.NET Core", sub2="in the dispatcher", kind="focal")
d.text(0, 430, "After the handshake, the server can push each AGV position as it changes. No polling.", 24, INK, 600)
d.save(OUT / "ws.svg")

# 6c. MC Protocol
d = Diagram("mc", 1664, 470, "MC Protocol between the FMS and a Mitsubishi PLC",
            "The FMS sends an MC Protocol 3E frame over TCP to the PLC's Ethernet port, for example a batch read of data registers D100 to D109. The PLC answers with an end code and the data.")
a1 = [(340, 165), (680, 165)]; a2 = [(680, 245), (340, 245)]
d.arrow(a1, kind="accent"); d.arrow(a2)
d.on(a1, "batch read, 0401", color=ACC)
d.on(a2, "end code + data", side="below")
for yc in (135, 255, 375):
    d.line([(1020, 205), (1102, 205), (1102, yc), (1184, yc)], color=SOFT, sw=3)
d.node(0, 120, 340, 170, "FMS", "MC client", sub2="TCP or UDP")
d.node(680, 120, 340, 170, "MELSEC PLC", "Ethernet port", sub2="port set in the PLC", kind="focal")
d.node(1184, 85, 480, 100, "D100 to D109", "data registers, 16-bit words")
d.node(1184, 205, 480, 100, "M0 to M15", "internal relays, bits")
d.node(1184, 325, 480, 100, "X, Y", "inputs and outputs, bits")
d.text(0, 400, "Like Modbus: the FMS asks, the PLC answers.", 24, INK, 600)
d.text(0, 440, "Mitsubishi frames; the PLC program sets what D100 means.", 24, SOFT)
d.save(OUT / "mc.svg")

# 7. Intra-process
d = Diagram("intra", 1664, 470, "Communication inside one process",
            "Inside one FMS process, an order intake task writes orders into a Channel and the scheduler task reads them. A traffic task writes AGV poses into a ConcurrentDictionary that a GUI task reads.")
d.zone(0, 0, 1664, 470, "One FMS process · one memory")
a1 = [(340, 140), (570, 140)]; a2 = [(1094, 140), (1324, 140)]
d.arrow(a1); d.arrow(a2, kind="accent")
d.on(a1, "WriteAsync")
d.on(a2, "ReadAllAsync", color=ACC)
b1 = [(340, 340), (570, 340)]; b2 = [(1094, 340), (1324, 340)]
d.arrow(b1); d.arrow(b2)
d.on(b1, "writes pose")
d.on(b2, "reads")
d.node(40, 80, 300, 120, "Order intake", "task, producer")
d.node(570, 80, 524, 120, "Channel<Order>", "a thread-safe queue", kind="focal")
d.node(1324, 80, 300, 120, "Scheduler", "task, consumer")
d.node(40, 280, 300, 120, "Traffic task", "updates poses")
d.node(570, 280, 524, 120, "ConcurrentDictionary", "latest pose per AGV", kind="store")
d.node(1324, 280, 300, 120, "GUI snapshot", "task, reader")
d.text(40, 445, "No copying to the network, no serializing: only a hand-off of a reference, in microseconds.", 24, MUTED)
d.save(OUT / "intra.svg")

# 8. Latency ladder (orders of magnitude)
d = Diagram("ladder", 1664, 540, "Rough time for one message",
            "Orders of magnitude on a local network: in-process microseconds; UDP, MSMQ express, WCF and WebSocket messages around a millisecond or less; HTTPS, Modbus, MC Protocol and recoverable MSMQ a few milliseconds; Wi-Fi to an AGV and polling cycles tens of milliseconds.")
cols = [("Microseconds", ["In-process"]),
        ("0.1 to 1 ms", ["UDP (wired)", "WebSocket message", "MSMQ express", "WCF net.tcp"]),
        ("1 to 10 ms", ["HTTPS request", "Modbus TCP read", "MC Protocol read", "MSMQ recoverable"]),
        ("10 to 100 ms", ["Wi-Fi to an AGV", "Polling cycle", "Batched SQL log write"])]
for i, (h, items) in enumerate(cols):
    x = i * 422
    d.zone(x, 0, 398, 480, h)
    for j, t in enumerate(items):
        d.node(x + 24, 60 + j * 102, 350, 84, t, kind="focal" if t == "In-process" else ("external" if i == 3 else "backend"), name_size=28)
ax = [(0, 506), (1664, 506)]
d.arrow(ax, kind="soft")
d.text(0, 536, "faster", 22, SOFT)
d.text(1600, 536, "slower", 22, SOFT, anchor="end")
d.save(OUT / "ladder.svg")
print("ok")
