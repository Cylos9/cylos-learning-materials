"""Diagrams for the MSMQ + Windows Services deck (Swiss profile, slide scale)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dd import *
OUT = pathlib.Path(__file__).parent.parent / "msmq" / "dia"

# 1. Big picture
d = Diagram("bigpic", 1664, 520, "Two Windows services talk through an MSMQ queue",
            "The Service Control Manager starts two background processes; one sends messages into a queue, the other receives them.")
d.zone(0, 0, 1664, 520, "One Windows PC")
a1 = [(700, 170), (700, 235), (260, 235), (260, 300)]
a2 = [(964, 170), (964, 235), (1404, 235), (1404, 300)]
d.arrow(a1); d.arrow(a2)
d.on(a1, "starts and stops", seg=1)          # mirrored pair, both above their line
d.on(a2, "starts and stops", seg=1)
a3 = [(460, 370), (612, 370)]; a4 = [(1052, 370), (1204, 370)]
d.arrow(a3, kind="accent"); d.arrow(a4, kind="accent")
d.on(a3, "Send", at=528, color=ACC)           # centred on the open part (arrowhead excluded)
d.on(a4, "Receive", at=1120, color=ACC)
d.node(632, 60, 400, 110, "Service Control Manager", "services.exe, part of Windows")
d.node(40, 300, 420, 140, "Order gateway", "a Windows service", sub2="(your .exe, no window)")
d.node(612, 300, 440, 140, "MSMQ queue", ".\\private$\\agv.orders", kind="focal", mono_sub=True, sub2="kept by the MSMQ service")
d.node(1204, 300, 420, 140, "Dispatcher", "a Windows service", sub2="(your .exe, no window)")
d.text(40, 490, "The two processes never call each other. They only meet at the queue.", 24, MUTED)
d.save(OUT / "bigpic.svg")

# 2. Service states
d = Diagram("states", 1664, 440, "Service states", "Stopped, start pending, running, stop pending, back to stopped; running can pause and continue.")
xs = [0, 448, 896, 1344]
for (a, b), t in zip(zip(xs, xs[1:]), ["start", "ready", "stop"]):
    pts = [(a + 320, 120), (b, 120)]
    d.arrow(pts)
    d.on(pts, t, at=a + 376)                  # above, centred on the open part
back = [(1504, 180), (1504, 400), (160, 400), (160, 180)]
d.arrow(back, kind="soft")
d.on(back, "process exits, or stays for the next start", seg=1, at=528, color=SOFT)
p1 = [(1000, 180), (1000, 260)]; p2 = [(1112, 260), (1112, 180)]
d.arrow(p1); d.arrow(p2)
d.on(p1, "pause", side="left")                # mirrored pair: labels outside the two arrows
d.on(p2, "continue", side="right")
for x, (n, s, k) in zip(xs, [("Stopped", "not running", "backend"), ("Start pending", "OnStart runs", "backend"),
                              ("Running", "doing its work", "focal"), ("Stop pending", "OnStop runs", "backend")]):
    d.node(x, 60, 320, 120, n, s, kind=k)
d.node(896, 260, 320, 100, "Paused", "optional", kind="optional")
d.save(OUT / "states.svg")

# 3. How a service starts underneath (mirror-symmetric around the SCM box)
d = Diagram("svcint", 1664, 480, "How the SCM runs a service",
            "The SCM reads service settings from the registry, starts the exe under its account, and sends control codes to its handler.")
d.zone(1150, 0, 514, 480, "Your service process")
L1 = [(380, 110), (490, 110), (490, 190), (600, 190)]
L2 = [(380, 370), (490, 370), (490, 270), (600, 270)]
R1 = [(940, 190), (1040, 190), (1040, 115), (1170, 115)]
R2 = [(940, 270), (1040, 270), (1040, 395), (1170, 395)]
d.arrow(L1); d.arrow(L2); d.arrow(R1); d.arrow(R2, kind="accent")
# each label on the segment that touches the outer box; top arrows labelled above, bottom arrows below,
# so the left and right pairs mirror each other and no label sits next to a bend
d.on(L1, "config", seg=0)
d.on(L2, "orders", seg=0, side="below")
d.on(R1, "starts", seg=2, at=1097)
d.on(R2, "stop", seg=2, at=1097, side="below", color=ACC)
d.arrow([(1402, 170), (1402, 210)])
d.node(0, 40, 380, 140, "Registry", "...\\Services\\<name>", sub2="exe path, account, start type", mono_sub=False)
d.node(0, 300, 380, 140, "services.msc, sc.exe", "you, as admin", kind="external")
d.node(600, 140, 340, 180, "SCM", "services.exe", sub2="starts at boot", kind="focal")
d.node(1170, 60, 464, 110, "Main thread", "StartServiceCtrlDispatcher")
d.node(1170, 210, 464, 110, "ServiceMain", "your OnStart / ExecuteAsync")
d.node(1170, 350, 464, 100, "Control handler", "gets Stop, Shutdown")
d.save(OUT / "svcint.svg")

# 4. MSMQ underneath
d = Diagram("flow", 1664, 560, "Store and forward",
            "PC 1's queue manager stores the message on disk, sends it over TCP 1801 to PC 2's queue manager, which stores it in the destination queue until the receiver takes it.")
d.zone(0, 0, 780, 445, "PC 1 · sender")
d.zone(884, 0, 780, 445, "PC 2 · receiver")
s1 = [(356, 130), (410, 130)]; s2 = [(580, 190), (580, 300)]
s3 = [(750, 360), (832, 360), (832, 130), (914, 130)]
s4 = [(1084, 190), (1084, 300)]; s5 = [(1254, 360), (1324, 360)]
d.arrow(s1); d.arrow(s2); d.arrow(s3, kind="accent"); d.arrow(s4); d.arrow(s5)
d.on(s2, "1", color=ACC, weight=700)
d.on(s3, "2", seg=1, color=ACC, weight=700)
d.on(s4, "3", color=ACC, weight=700)
d.on(s5, "4", at=1281, color=ACC, weight=700)
d.node(16, 70, 340, 120, "Sender app", "calls Send()", sub2="via mqrt.dll")
d.node(410, 70, 340, 120, "Queue manager", "MSMQ service", sub2="mqsvc.exe", kind="focal")
d.node(410, 300, 340, 120, "Outgoing queue", "on disk, waits for PC 2", kind="store")
d.node(914, 70, 340, 120, "Queue manager", "MSMQ service", sub2="mqsvc.exe")
d.node(914, 300, 340, 120, "agv.orders", "on disk at PC 2", kind="store")
d.node(1324, 300, 310, 120, "Receiver app", "calls Receive()")
d.text(0, 500, "1 Store on disk.  2 Send over TCP 1801, retry until PC 2 confirms.  3 Store in the queue.  4 Receiver takes it.", 24, INK, 600)
d.text(0, 542, "Same PC? Step 2 disappears: the queue manager writes straight into the local queue.", 24, SOFT)
d.save(OUT / "flow.svg")

# 5. MSMQ vs MQTT vs ROS 2
d = Diagram("three", 1664, 470, "Queue, broker, peers",
            "MSMQ: a sender puts a message in a queue on disk and one receiver takes it. MQTT: a publisher sends to a broker, which copies it to every subscriber of the topic. ROS 2: nodes find each other and send directly, with no broker.")
for i, lab in enumerate(["MSMQ · queue", "MQTT · broker", "ROS 2 · DDS peers"]):
    d.zone(i * 576, 0, 512, 470, lab)
x = 0
d.arrow([(x + 256, 150), (x + 256, 200)]); d.arrow([(x + 256, 300), (x + 256, 350)], kind="accent")
d.node(x + 56, 60, 400, 90, "Sender", "Send()")
d.node(x + 56, 200, 400, 100, "Queue", "kept on disk until taken", kind="focal")
d.node(x + 56, 350, 400, 90, "One receiver", "takes it; then it is gone")
x = 576
d.arrow([(x + 256, 150), (x + 256, 200)])
d.arrow([(x + 131, 300), (x + 131, 350)]); d.arrow([(x + 381, 300), (x + 381, 350)])
d.node(x + 56, 60, 400, 90, "Publisher", "to topic agv/7/state", mono_sub=False)
d.node(x + 56, 200, 400, 100, "Broker", "central server")
d.node(x + 16, 350, 230, 90, "Subscriber", "gets a copy")
d.node(x + 266, 350, 230, 90, "Subscriber", "gets a copy")
x = 1152
d.arrow([(x + 131, 150), (x + 131, 350)]); d.arrow([(x + 381, 150), (x + 381, 350)])
d.text(x + 256, 262, "no broker", 24, SOFT, 500, anchor="middle")
d.node(x + 56, 60, 400, 90, "Node A", "publishes /agv_state")
d.node(x + 16, 350, 230, 90, "Node B", "subscribed")
d.node(x + 266, 350, 230, 90, "Node C", "subscribed")
d.save(OUT / "three.svg")
