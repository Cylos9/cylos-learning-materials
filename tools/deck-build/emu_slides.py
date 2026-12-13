"""Slides for the AGV emulator deck (simulated AGVs as a separate process)."""
import pathlib, html, json
ROOT = pathlib.Path(__file__).parent.parent / "emu"
D = ROOT / "slides"; D.mkdir(parents=True, exist_ok=True)
S = {}
DOC = "design.html"  # the doc next to the deck
def F(src): return f'<div class="footer"><span>Source: {src}</span><span>1 / 25</span></div>'
def C(code, cls="code sm"): return f'<pre class="{cls}">' + html.escape(code.strip("\n")) + '</pre>'
def items(cls, its):
    return f'<div class="{cls}">' + "".join(
        f'<div class="item"><h3>{h}</h3><p class="desc">{t}</p><p class="kw">{k}</p></div>' for h, t, k in its) + '</div>'
def stack(its):
    return '<div class="stack">' + "".join(f'<div class="item"><h3>{h}</h3><p class="desc">{t}</p></div>' for h, t in its) + '</div>'
def table(head, rows, style="", hl=()):
    out = f'<table class="tt"{style} data-compact="1"><tbody><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>"
    for i, r in enumerate(rows):
        out += f'<tr{" class=\"hl\"" if i in hl else ""}>' + "".join(
            f'<td class="m">{c[1:]}</td>' if c.startswith("`") else f'<td class="s">{c[1:]}</td>' if c.startswith("~") else f"<td>{c}</td>"
            for c in r) + "</tr>"
    return out + "</tbody></table>"
def fig(sid, eyebrow, title, src, note, mt=44):
    S[sid] = f'<section>\n<p class="eyebrow">{eyebrow}</p>\n<h2 class="title">{title}</h2>\n<svg style="margin-top:{mt}px"></svg>\n{F(src)}\n<aside>{note.strip()}</aside>\n</section>'
def slide(sid, eyebrow, title, body, src, note):
    S[sid] = f'<section>\n<p class="eyebrow">{eyebrow}</p>\n<h2 class="title">{title}</h2>\n{body}\n{F(src)}\n<aside>{note.strip()}</aside>\n</section>'

S["cover"] = f'''<section class="cover">
<div class="cover-bar"></div>
<p class="eyebrow">Learning · AGV fleet management</p>
<h1 class="display">Simulated AGVs as a separate program</h1>
<p class="lead">An AGV emulator that talks to the FMS over UDP, exactly like real vehicles: the shared protocol, reliable commands over an unreliable network, the simulated world, and how to test with it.</p>
<div class="spacer"></div>
<p class="meta">Cylos · December 2026 · Press N for detailed notes on every slide</p>
<aside>## What this deck is for
Real AGVs talk to the FMS over plain UDP. To try the FMS without real vehicles, we want simulated vehicles that talk to it **in exactly the same way**: a second program, the emulator, that sends and receives the same UDP messages a real AGV would. The FMS cannot tell the difference, so we test the real FMS program, with its real network code, timers and error handling.

This deck is the illustrated version of the design doc in this folder, design.md (design.html on the website). The doc has every table and value; this deck explains the ideas with pictures, and the notes explain every keyword in plain words.

## How the deck is organized
- **Slides 2 to 5**: the idea. Why two programs, the big picture, the three pieces, and the shared library.
- **Slides 6 to 12**: the protocol. The message header, the three kinds of traffic, the message list, how moves follow the rolling node reservation, sequence numbers, resends and timeouts.
- **Slides 13 and 14**: addresses and config. Why switching from simulated to real vehicles is only a config change.
- **Slides 15 to 19**: inside the emulator. Its parts, the vehicle states, the motion model, faults and network problems, and time.
- **Slides 20 to 23**: using it. How to run both programs, how it fits with the path-planning bench in the repo, and a step-by-step test plan.
- **Slides 24 and 25**: open questions and sources.

## A word on names
The repo already uses `AgvSim` for the path-planning bench (the tick-based simulator from milestone 1). To keep them apart, this deck calls the new program **AgvEmu** (AGV emulator). "Emulator" fits: it imitates the real vehicles on the network so closely that the FMS treats it as the real thing. The name is a proposal; slide 24 lists it as an open question.

## How to use the notes
Each note starts with the idea in plain words, then explains the keywords on the slide (what it is, why it matters, the nearest C++ idea where there is one, and where it lives in AgvEmu or the FMS), and ends with something to try where that makes sense. All addresses, ports and numbers are example starting values, to be tuned after tests.</aside>
</section>'''

slide("why", "The goal", "Test the real FMS against vehicles that only exist in software",
 items("cols3", [
  ("Same code path", "The FMS uses its real UDP code, timers and resend logic. From sim to real is a config change only.", "no special sim mode in the FMS"),
  ("Designed on its own", "The two programs share only the protocol library. Either can be rewritten, restarted or moved to another PC.", "separate process · separate repo folder"),
  ("Bad days on demand", "The emulator can lose, delay or duplicate packets and break vehicles, so error handling gets tested without hardware.", "faults · packet loss · link down")]) +
 '\n<div class="spacer"></div>\n<p class="callout">Industry name for the pattern: a virtual commissioning or emulation setup. The software under test cannot tell the emulator from the plant.</p>',
 "design doc, Purpose and goals",
 """## The idea in plain words
You could simulate AGVs inside the FMS program: add a class that pretends to be a vehicle and call it directly. That is quick, but then you are not testing the FMS as it really runs. The network code, the threads that receive packets, the timeouts and the retries would all be skipped, and those are exactly the parts that fail on a real site.

So we split the world into two programs. The FMS stays exactly as it will be in production. A second program, the emulator, plays the vehicles. They talk over UDP with the same bytes a real AGV sends. The FMS believes it is talking to real vehicles.

## Key words on this slide
- **Same code path**: the FMS runs the same code whether the vehicles are real or emulated. There is no `if (simulation)` anywhere in the FMS. The only thing that changes is the list of AGV addresses in a config file (slide 13).
- **Process**: a running program with its own memory. Two processes cannot call each other's functions or share objects; they can only exchange messages, here UDP datagrams. That forced separation is what keeps the FMS honest.
- **Designed on its own**: because the only shared thing is the message format, you can work on the emulator (better motion, more faults) without touching the FMS, and the other way round.
- **Packet loss, delay, duplicates**: what UDP does on a real Wi-Fi network. UDP gives no guarantee that a datagram arrives, arrives once, or arrives in order. The emulator can create these problems on purpose (slide 18).
- **Link down**: no traffic at all for a few seconds, for example when an AGV drives through a Wi-Fi dead spot or switches access points.
- **Virtual commissioning / emulation**: the industry name for testing control software against a software model of the machines before the real machines exist. PLC programmers do the same with a simulated plant.

## Nearest C++ idea
Like testing a network server with a separate client program instead of calling the server's handler functions from a unit test. Unit tests are still useful (slide 23, step 1), but only a separate process tests the sockets, threads and timing.

## Where it lives
FMS: `src/Fms`. Emulator: `src/AgvEmu`. Shared: `src/Agv.Protocol`. These are proposed folders; nothing is in the repo yet.""")

fig("bigpic", "The big picture", "Two programs, one shared library, UDP between them",
 "design doc, System overview",
 """## The idea in plain words
Three pieces:
- **FMS.exe** on the left: takes orders, assigns them, plans traffic and sends commands. It has one UDP socket and a list of AGV addresses.
- **AgvEmu.exe** on the right: one virtual AGV per port, a model of the world, and a layer that can damage the network traffic on purpose.
- **Agv.Protocol** in the middle (red): a small library both programs use. It defines the messages. It is the only thing the two programs share.

The arrows are UDP datagrams on 127.0.0.1, the "this machine" address, because both programs run on the same PC. Each virtual AGV has its own port, so to the FMS it looks like a separate vehicle.

## Key words on this slide
- **127.0.0.1 (loopback)**: an address that means "this computer". Packets sent to it never leave the PC; Windows hands them straight to the receiving program. It behaves like a perfect network: no loss, almost no delay. That is why the emulator adds its own loss and delay.
- **UDP socket**: the operating system object a program uses to send and receive UDP datagrams. In C# it is `UdpClient` or `Socket`. One socket is bound to one port.
- **Port**: a number from 1 to 65535 that picks which program on a machine gets a packet. The FMS uses 41000; virtual AGVs use 41001, 41002 and so on. Ports above 49151 are avoided on purpose: Windows uses 49152 to 65535 for its own temporary ports, so a fixed port there can clash.
- **World**: the emulator's model of reality: the map, where each vehicle truly is, how it moves, its battery and its faults. Only the emulator knows the truth; the FMS only knows what the vehicles report.
- **Network impairment**: a thin layer in the emulator between each virtual AGV and its socket. It can drop, delay or duplicate datagrams. Neither the FMS nor the vehicle logic needs to know it exists.
- **The only contract**: a contract is the agreement two sides rely on. Here it is the byte layout of each message. If both sides follow it, either side can be replaced, even by a real vehicle.

## Nearest C++ idea
A shared header file with packed structs that both a client and a server include, and nothing else in common.

## Try it (later, once the code exists)
Start the emulator with three AGVs, run `netstat -ano -p udp` in a terminal, and you will see ports 41001 to 41003 owned by AgvEmu and 41000 owned by the FMS.""")

slide("pieces", "Three pieces", "Each piece owns one thing and knows nothing about the rest",
 table(["Piece", "Type", "Owns", "Knows nothing about"], [
  ["`Agv.Protocol", "class library", "~message types, byte layout, encode and decode, seq helpers", "~sockets, threads, maps"],
  ["`FMS.exe", "console now, Windows service later", "~orders, assignment, planning, reservations, AGV table", "~how vehicles move"],
  ["`AgvEmu.exe", "console app", "~map, motion, battery, loads, faults, network damage", "~orders, plans, other AGVs' routes"]], ' style="margin-top:72px"') +
 '\n<div class="spacer"></div>\n<p class="callout">The emulator is the ground truth. It knows where every vehicle really is, so it can judge the FMS afterwards.</p>',
 "design doc, System overview",
 """## The idea in plain words
Good separation means each piece has one job and does not peek into the others. If the FMS needed to know how the emulator moves vehicles, the test would be fake, because real vehicles do not share their code with the FMS. If the emulator needed to know the FMS's plans, it could "help" the FMS and hide mistakes.

## Key words on this slide
- **Class library**: a .NET project that builds a `.dll`, not an `.exe`. Other projects reference it and use its types. `Agv.Protocol.dll` ends up next to both `FMS.exe` and `AgvEmu.exe`.
- **Console app now, Windows service later**: the FMS starts as a normal console program because it is easy to run and debug. Later it can run as a Windows service, which starts with the PC and has no window (the MSMQ and Windows services deck covers this). The UDP code is the same in both.
- **Encode and decode**: turning a C# object into bytes to send (encode, also called serialize) and bytes back into an object (decode, deserialize).
- **Seq helpers**: small functions for comparing sequence numbers correctly even when the counter wraps around (slide 10).
- **AGV table**: the FMS's list of vehicles: id, address, last status, current order, connection state.
- **Reservations**: the nodes each AGV has reserved under the rolling node reservation rule (reserve 3 nodes ahead, release a node when the AGV reaches the next one).
- **Ground truth**: what really happened, as opposed to what someone believes happened. The FMS believes AGV 3 is at N12 because AGV 3 said so; the emulator knows where AGV 3 actually is.
- **Judge the FMS**: after a run, compare the emulator's truth with the FMS's beliefs. Did two vehicles ever overlap? Did the FMS think a vehicle was somewhere it was not?

## Nearest C++ idea
Three separate build targets: a static or shared library with the protocol, and two executables that link only to it.

## Where it lives
`src/Agv.Protocol`, `src/Fms`, `src/AgvEmu`, plus `tests/Agv.Protocol.Tests` (slide 20).""")

slide("protocol", "Agv.Protocol", "A small library with the messages and nothing else",
 '<div class="cols2" style="margin-top:64px"><div><p class="label">Goes in</p>' + stack([
  ("One record per message", "Plus a <code>MessageType</code> enum and protocol constants: version, ports, periods."),
  ("Encode and TryDecode", "Bytes in, message out. Bad input is counted and dropped, never thrown."),
  ("SeqNo helpers", "Compare 32-bit sequence numbers correctly across wrap-around.")]) +
 '</div><div><p class="label">Stays out</p>' + stack([
  ("Sockets and threads", "Each program does its own networking its own way."),
  ("Maps and vehicle logic", "The protocol carries node ids and positions, not map objects."),
  ("Anything one side only needs", "If only the FMS needs it, it belongs in the FMS.")]) + '</div></div>',
 "design doc, Agv.Protocol",
 """## The idea in plain words
The shared library should be boring and small. It describes what a message looks like and how to turn it into bytes and back. That is all. The smaller it is, the less the two programs depend on each other, and the easier it is to check it against a real vehicle's protocol.

## Key words on this slide
- **record**: a C# type meant for data. `public sealed record MoveCommand(uint OrderId, Node[] Nodes, int ReleasedEnd);` gives you a constructor, read-only properties, value equality and a readable `ToString()` for logs, in one line. Ideal for messages.
- **enum MessageType**: names for the type byte in the header: `Hello = 1, Status = 2, Move = 10, ...`. Writing the numbers explicitly matters: they are on the wire and must never change.
- **Protocol constants**: values both sides must agree on, such as the protocol version, the default ports and the default status period. One place, so they cannot drift apart.
- **Encode**: `byte[] ProtocolCodec.Encode(IMessage m)`. Uses `BinaryPrimitives.WriteUInt32LittleEndian` and friends so the byte order is explicit.
- **TryDecode**: `bool ProtocolCodec.TryDecode(ReadOnlySpan<byte> data, out IMessage msg, out string error)`. The "Try" pattern returns false instead of throwing. Bad packets will arrive (wrong program, damaged data, old version), and an exception per bad packet would be slow and noisy.
- **Wrap-around**: a 32-bit counter goes from 4,294,967,295 back to 0. A naive `a > b` comparison then gets it wrong. `SeqNo.IsNewer(a, b)` handles it (slide 10).
- **Node ids and positions, not map objects**: a `Move` carries a list of node ids with x and y. It does not carry a `GridMap`. Each program loads the map itself.

## Nearest C++ idea
A header with `#pragma pack(1)` structs plus `serialize()` and `deserialize()` functions, but with explicit byte order instead of copying structs with `memcpy`, which depends on the CPU and compiler.

## Try it (later)
Write a round-trip test: create each message, encode it, decode it, and check that the result equals the original. Records make "equals" one line: `Assert.Equal(original, decoded)`. (Arrays inside records compare by reference, so compare those element by element.)""")

fig("envelope", "The envelope", "Every datagram: a fixed 16-byte header, then the payload",
 "design doc, Agv.Protocol, Envelope",
 """## The idea in plain words
Every UDP datagram carries exactly one message. Each message starts with the same 16-byte header, so the receiver can always read the first 16 bytes the same way, find out what kind of message it is and who sent it, and only then read the rest.

## Field by field
- **magic (2 bytes, 0x4147)**: a fixed value, the letters "AG". If a packet from some other program lands on our port, it almost certainly does not start with these bytes, so we drop it at once.
- **ver (1 byte)**: the protocol version. If we change the layout later, we bump it. A receiver that sees a version it does not know rejects the packet and logs it, instead of misreading it.
- **type (1 byte)**: which message this is (slide 8): Status, Move, Ack and so on.
- **agvId (2 bytes)**: which vehicle the message is from or for. The FMS also knows the sender from its IP and port; checking that both agree catches config mistakes.
- **seq (4 bytes, red)**: the sender's sequence number. The key field for reliability: it is how duplicates and late packets are recognised (slides 10 and 11).
- **timeMs (4 bytes)**: the sender's clock in milliseconds when it sent the message. A monotonic clock (one that only counts up and never jumps), so it is useful for measuring delays and spotting reordering, not for the time of day. 32 bits of milliseconds wrap after about 49 days.
- **length (2 bytes)**: the payload length. It must equal the datagram size minus 16; if not, the packet is damaged or malformed and is dropped.
- **payload**: the message's own fields. Kept under 1,200 bytes so a datagram always fits in one network frame without being split (IP fragmentation), on both Ethernet and Wi-Fi.

## Other key words
- **Little-endian**: the least significant byte comes first. `0x4147` is sent as `47 41`. x86 PCs are little-endian, so writing it this way costs nothing, but it must be written down: the other side cannot guess. (Classic internet protocols use big-endian, "network byte order".)
- **One message per datagram**: UDP keeps message boundaries. One `Send` is one `Receive` on the other side, never half a message or two glued together. With TCP you would need extra framing; with UDP you do not.
- **No CRC**: UDP already has a checksum that drops damaged datagrams, so we do not add our own.

## Nearest C++ idea
A packed struct `struct Header { uint16_t magic; uint8_t ver, type; uint16_t agvId; uint32_t seq, timeMs; uint16_t length; };` — but written field by field with explicit little-endian helpers, not with `memcpy`.

## Where it lives
`Agv.Protocol/Header.cs` and `ProtocolCodec.cs`. Binary or JSON is still open (slide 24): binary matches typical vehicle controllers, JSON is easier to read in Wireshark.""")

slide("kinds", "Three kinds of traffic", "Status, commands and events need different delivery rules",
 items("cols3", [
  ("Status", "AGV to FMS every 100 ms: pose, speed, battery, faults. Losing one is fine: the next is 100 ms away.", "no ack · newest wins"),
  ("Commands", "FMS to AGV: Move, Extend, Action, Pause, Cancel. Must take effect exactly once.", "ack · resend · no double execution"),
  ("Events", "AGV to FMS: node reached, action done, fault raised. Must not be missed.", "ack · resend")]) +
 '\n<div class="spacer"></div>\n<p class="callout">Status doubles as the AGV\'s heartbeat. In the other direction, Ping keeps the AGV\'s watchdog fed when the FMS has nothing to say.</p>',
 "design doc, Message types",
 """## The idea in plain words
Not every message is equally important. Treating them all the same is either wasteful (acknowledging 200 status messages a second) or dangerous (not acknowledging a command). So we sort messages into three kinds and give each kind the cheapest rule that is still safe.

## Key words on this slide
- **Status**: a snapshot of the vehicle: position (x, y, heading), last node, speed, mode, battery, load, current order, active faults. It is sent periodically. If one is lost, the next one, 100 ms later, contains newer information anyway. Resending an old status would be pointless.
- **Newest wins**: the FMS keeps only the status with the highest sequence number for each AGV. A status that arrives late (after a newer one) is dropped.
- **Commands**: instructions from the FMS. A lost `Move` means the vehicle does nothing; a duplicated `Move` must not make it do the move twice. So every command is acknowledged and resent until it is.
- **Exactly once (in effect)**: on a network you can never guarantee a packet arrives exactly once. What you can do is resend until acknowledged (at least once) and make the receiver ignore repeats. Together that gives "takes effect exactly once".
- **Events**: things that happened on the vehicle that the FMS must know about: "reached node N12", "unload finished", "drive fault". A status would eventually show some of these, but a short event (a fault that cleared itself) could be missed between two status messages. So events are acknowledged and resent, like commands, but in the other direction.
- **Ack (acknowledgement)**: a small reply that says "I received message with seq 41" plus a result: accepted, rejected (with a reason) or duplicate.
- **Heartbeat**: a regular message whose main job is to say "I am still alive". The 100 ms status already does this, so the AGV needs no separate heartbeat.
- **Watchdog**: a timer on the vehicle that is reset by every message from the FMS. If it runs out (2 seconds of silence), the vehicle stops safely. **Ping** is an empty FMS message that resets it when the FMS has nothing else to send.

## Nearest C++ idea
The same split exists in many systems: telemetry over "fire and forget" UDP, and control commands with acknowledgements. Game networking uses exactly this pattern: positions every frame without acks, important events with acks.""")

slide("messages", "Message list", "Eleven message types cover the whole conversation",
 table(["Type", "Direction", "Sent when", "Acked", "Main fields"], [
  ["`Hello / Welcome", "AGV, then FMS", "~start: every 1 s until welcomed", "~by Welcome", "~bootIds, model, status period"],
  ["`Status", "AGV to FMS", "~every 100 ms", "~no", "~pose, nodes, speed, battery, faults"],
  ["`Ping", "FMS to AGV", "~every 500 ms when idle", "~no", "~none"],
  ["`Move", "FMS to AGV", "~new route", "yes", "~order id, nodes, released end"],
  ["`Extend", "FMS to AGV", "~more nodes reserved", "yes", "~order id, new released end"],
  ["`Action", "FMS to AGV", "~at a node", "yes", "~load, unload, charge, wait"],
  ["`Pause, Resume, Cancel", "FMS to AGV", "~traffic hold, operator, order dropped", "yes", "~reason, order id"],
  ["`Ack", "both", "~on every command or event", "~no", "~acked seq, result, reason"],
  ["`Event", "AGV to FMS", "~node reached, action done, fault", "yes", "~event code, order, node, fault"]],
  ' style="margin-top:32px;font-size:24px"', hl=(3, 4)),
 "design doc, Message types",
 """## The idea in plain words
This is the full vocabulary between the FMS and a vehicle. Read it top to bottom as the life of a connection: the vehicle says hello, the FMS welcomes it, the vehicle reports its status ten times a second, the FMS sends moves and actions, and both sides acknowledge what matters. The two red rows, `Move` and `Extend`, carry the traffic control; the next slide shows how.

## Row by row
- **Hello / Welcome** (two types, one row): the handshake. When a vehicle (or the emulator) starts, it sends `Hello` every second until the FMS answers `Welcome`. **bootId** is a random number chosen at every start. If the FMS sees a new bootId from AGV 3, it knows AGV 3 restarted and has forgotten its route, so it resyncs: it reads the new status and resends the current route. The FMS sends its own bootId in `Welcome`, so the vehicle can detect an FMS restart the same way.
- **Status**: the 100 ms snapshot from the previous slide.
- **Ping**: keeps the vehicle's watchdog fed when nothing else is being sent.
- **Move**: a new route: the order id, the full list of nodes (id, x, y), and the **released end**, the index of the last node the vehicle may enter now.
- **Extend**: "you may now go further": the same order id and a larger released end.
- **Action**: do something at a node: load, unload, charge or wait.
- **Pause / Resume**: hold the vehicle where it is (for traffic or an operator), then let it go on.
- **Cancel**: drop the order; stop immediately or at the next node. (Pause, Resume and Cancel share a row on the slide to save space; they are three separate types.)
- **Ack**: the acknowledgement, used in both directions.
- **Event**: something happened on the vehicle that must not be missed.

## Other key words
- **Firmware**: the software inside the vehicle's controller. Reporting its version helps when two vehicles behave differently.
- **Resync**: bring both sides back to the same picture after one restarted.

## Compare with the industry standard
VDA 5050, the open German standard for AGV-to-fleet-manager communication, has a similar set: `order` (like Move plus Extend), `instantActions` (like Pause, Cancel), `state` (like Status), `connection` and `visualization`. It runs over MQTT with JSON instead of UDP, but the ideas carry over well.""")

fig("reserve", "Moves and the rolling reservation", "Move releases the first nodes; each Extend releases more",
 "design doc, Message types, Moves and the rolling reservation",
 """## The idea in plain words
The FMS uses rolling node reservation for collision avoidance: an AGV reserves a few nodes ahead (3 in the baseline), and a node is freed when the AGV reaches the next one. `Move` and `Extend` are how that rule reaches the vehicle.

- **Row 1, after Move**: the FMS sends the whole route, N1 to N10, so the vehicle knows where it is going. But only N2, N3 and N4 are reserved, so the released end is N4 (red line). The vehicle may drive up to N4 and no further.
- **Row 2, after Extend**: the vehicle has reached N3. The FMS freed N1 and N2 (other vehicles may now use them), reserved N5 and N6, and sent `Extend` with released end N6. The red line moved two nodes forward.

This repeats until the route is done. A 20-node route is one `Move` and about 17 `Extend` messages.

## Key words on this slide
- **Node**: a point on the map where a vehicle can stop, here a grid cell centre. Routes are lists of nodes.
- **Released**: the FMS has reserved this node for this vehicle and allows it to enter.
- **Planned**: part of the route, but not reserved yet. Another vehicle may be on it right now.
- **Released end**: the last released node. The most important number in the protocol: the vehicle must always be able to stop there (slide 17).
- **Freed**: the vehicle has left the node, so the FMS gives the reservation back. Following the baseline rule, a node is freed when the vehicle reaches the next node.
- **Why send the whole route**: the vehicle can plan its speed (it knows a turn is coming) and show its route on a display. Safety still comes only from the released end.

## Nearest idea in the repo
In the path-planning bench, the rolling reservation will be an `IExecutor` (milestone 2) that approves or holds each step. In the two-process setup, the same decision becomes "when do I send `Extend`, and with which released end?".

## Compare with the industry standard
VDA 5050 calls released nodes the **base** and planned nodes the **horizon**. An order update extends the base. Same idea, different words.""")

slide("seq", "Sequence numbers", "One counter per sender lets each side spot repeats and late packets",
 '<div class="rows" style="margin-top:56px">' + "".join(
  f'<div class="row"><span class="k">{k}</span><span class="v">{v}</span></div>' for k, v in [
  ("Counter", "Each sender keeps its own 32-bit counter per AGV, starting at a random value, +1 for every message."),
  ("Resend", "A resend reuses the same seq. That is how the receiver recognises a duplicate."),
  ("Compare", "a is newer than b when (int)(a - b) &gt; 0. Works across the wrap from 4,294,967,295 to 0."),
  ("Status", "The FMS keeps the highest seq per AGV and drops any older status that arrives late."),
  ("Commands", "The AGV remembers the last 64 command seqs. A repeat gets the same Ack again and is not executed."),
  ("Restart", "A new bootId in Hello resets seq tracking for that AGV, and the FMS resyncs the route.")]) + '</div>',
 "design doc, Sequence numbers, retries and timeouts",
 """## The idea in plain words
UDP can lose, duplicate and reorder datagrams. A sequence number is a counter stamped on every message so the receiver can tell "is this new, old, or something I already have?". That one number solves three problems:
- a **late** status (older than one already received) is dropped;
- a **duplicate** command is acknowledged again but not executed again;
- a **missing** acknowledgement makes the sender resend with the same number.

## Row by row
- **Counter**: each side counts its own messages, separately for each AGV. Starting at a random value (not 0) makes it unlikely that messages from before a restart are mistaken for new ones.
- **Resend**: the most important rule. A resent command carries the **same** seq as the original. If it got a new number, the vehicle could not know it was the same command and might execute it twice.
- **Compare**: computing `a - b` in 32-bit unsigned arithmetic and reading the result as a signed int gives the right answer as long as the two numbers are less than about 2 billion apart, which they always are. This is the same trick TCP uses. `SeqNo.IsNewer(a, b)` in `Agv.Protocol` does it once, for both sides, so nobody writes `a > b` by mistake.
- **Status**: "newest wins" from slide 7.
- **Commands**: the vehicle keeps a small window of recent command seqs (64 is plenty at a few commands per second). For a repeat it sends the same Ack with result **duplicate**. Being safe to repeat is called **idempotent**.
- **Restart**: after a restart, the counter starts at a new random value and the old window is gone. The new **bootId** tells the other side to throw away its old tracking for that vehicle.

## Nearest C++ idea
`uint32_t a, b; bool newer = (int32_t)(a - b) > 0;` — exactly the same in C# with `unchecked((int)(a - b)) > 0`.

## Where it lives
`Agv.Protocol/SeqNo.cs` (comparison), the FMS's per-AGV connection object (status filter, pending commands), and each `VirtualAgv`'s command handler (duplicate window).""")

fig("ladder", "Resends", "Lost packets are fixed by resending the same seq",
 "design doc, Sequence numbers, retries and timeouts",
 """## The idea in plain words
Read the picture top to bottom; time runs downwards. Two things go wrong, and the same simple rule fixes both.
- 1. The FMS sends `Move` with seq 41. The datagram is lost (red cross). The vehicle never sees it.
- 2. After 200 ms with no `Ack`, the FMS resends the **same** message with the **same** seq 41. This time it arrives. The vehicle has never seen seq 41, so it executes the move and sends `Ack 41, accepted`.
- 3. That ack is lost. The FMS cannot tell this case from case 1: it only knows it got no ack.
- 4. After another 200 ms the FMS resends seq 41 again. The vehicle recognises 41 from its duplicate window. It does **not** start the move again; it just sends the ack again, with result `duplicate`.
- 5. The ack arrives (red). The FMS stops resending. The move was executed exactly once.

## Key words on this slide
- **Lifeline**: the dashed vertical line under each participant in a sequence diagram. Arrows between lifelines are messages; lower means later.
- **Timeout**: how long the sender waits for an ack before resending. 200 ms is a starting value: much longer than the normal round trip (a few ms on a good network) but short enough that a lost command costs little time.
- **Resend limit**: after 5 tries with no ack, the FMS gives up on that command, marks the vehicle as degraded and alerts. Resending forever would hide a broken link.
- **Duplicate**: the result code that says "I already had this". The FMS treats it like accepted.

## Why this matters
Without the duplicate check, step 4 would make the vehicle start the same route twice, or perform an unload twice. Without resends, step 1 would leave the vehicle standing still while the FMS believes it is moving. Both are real bugs that a perfect loopback network never shows, which is why the emulator can drop packets on purpose.

## Nearest C++ idea
A "stop-and-wait" reliable channel, the textbook building block under TCP. Here it is per command, and several commands to different AGVs can be in flight at once.""")

slide("timeouts", "Timeouts", "Starting values for every timer, to be tuned after tests",
 table(["What", "Value", "What happens"], [
  ["Status period", "`100 ms", "~AGV sends Status"],
  ["Command resend", "`200 ms, 5 tries", "~FMS resends the same seq; then the command fails, AGV degraded"],
  ["Event resend", "`200 ms, 5 tries", "~AGV resends until the FMS acks"],
  ["FMS: AGV lost", "`1 s silence", "~AGV shown as lost; its reserved nodes stay reserved"],
  ["AGV: FMS watchdog", "`2 s silence", "~AGV makes a controlled stop and waits"],
  ["Ping period", "`500 ms idle", "~FMS keeps the AGV watchdog fed"]], ' style="margin-top:64px"', hl=(3,)) +
 '\n<div class="spacer"></div>\n<p class="callout">All timers use a monotonic clock (Stopwatch or TimeProvider), never DateTime.Now, which jumps when the PC clock is adjusted.</p>',
 "design doc, Timeouts",
 """## The idea in plain words
Every reliable protocol is a set of timers. These are the six that matter here. The values are a reasonable start; the experiments on slide 23 will show whether they are too tight or too loose.

## Row by row
- **Status period, 100 ms**: ten updates per second per vehicle. For 20 vehicles that is 200 small datagrams per second, very little for a network.
- **Command resend, 200 ms, 5 tries**: slide 11. After about one second of failed tries, the FMS stops and treats it as a problem.
- **Event resend**: the same rule in the other direction.
- **FMS: AGV lost after 1 s (red)**: one second without any message from a vehicle (10 missed status messages) means something is wrong. The important rule: the FMS **keeps that vehicle's reserved nodes reserved**. It does not know where the vehicle is, so it must not give those nodes to anyone else. Releasing them could send another vehicle into it.
- **AGV: FMS watchdog after 2 s**: the vehicle's side of the same idea. If it hears nothing from the FMS for 2 seconds, it stops in a controlled way and waits. It would not drive past its released end anyway (slide 17), so this is a second safety layer.
- **Ping period, 500 ms**: so the watchdog never fires just because the FMS had nothing to say. Four pings fit in one watchdog period, so one or two lost pings do no harm.

## Other key words
- **Monotonic clock**: a clock that only moves forward at a steady rate, from some arbitrary start. `Stopwatch` in .NET is one. Ideal for measuring "how long since".
- **DateTime.Now**: the wall clock. It can jump forwards or backwards when Windows syncs the time or daylight saving changes. A timeout measured with it can fire far too early or never.
- **TimeProvider**: a .NET class (since .NET 8) that wraps "what time is it" and "start a timer". Code that uses it can be given a fake or a sped-up clock in tests (slide 19).

## Nearest C++ idea
`std::chrono::steady_clock` (monotonic) versus `std::chrono::system_clock` (wall time). Same lesson.""")

fig("config", "Addresses", "Same FMS.exe; only the address list changes",
 "design doc, Addressing and configuration",
 """## The idea in plain words
The FMS reads its list of vehicles from a config file: id, IP address, port. Everything else is the same code.
- **Left, emulated fleet**: all virtual AGVs live in one program on one PC, so they all have the same IP address, 127.0.0.1. To tell them apart, each gets its own port: 41001, 41002, 41003.
- **Right, real fleet**: each vehicle is a separate machine with its own IP address, so they can all use the same port, 41001.

In both cases the FMS (red) has one socket on port 41000 and sends to each vehicle's address-and-port pair. It does not care which pattern is used.

## Key words on this slide
- **Endpoint**: an IP address plus a port, written `127.0.0.1:41001`. In C# it is `IPEndPoint`. A UDP datagram goes from one endpoint to another.
- **One socket for all AGVs**: the FMS does not need a socket per vehicle. It calls `SendAsync(bytes, endpointOfAgv3)` to send, and every received datagram tells it the sender's endpoint, which it looks up in its table. The header's `agvId` must match that table entry; if not, the packet is logged and dropped (a config mistake or a stray packet).
- **One socket per virtual AGV**: inside the emulator each vehicle has its own socket on its own port. That is what makes each one look exactly like a separate real vehicle.
- **192.168.10.x**: example private addresses for an AGV network, the same made-up values as in the networking deck.
- **Config change only**: switching from the left picture to the right one means starting the FMS with a different file. No rebuild.

## Try it (later)
Run the emulator on a second PC: set its `FmsEndpoint` to the FMS PC's address and list the second PC's address in the FMS config. Now the packets cross a real network, and you also test the Windows firewall rule for UDP 41000.""")

slide("configfiles", "Config files", "The FMS reads addresses; the emulator reads its own world",
 '<div class="cols2 code-left"><div><p class="label">FMS: agvs.emu.json</p>' + C('''
{
  "FmsPort": 41000,
  "Agvs": [
    { "Id": 1, "Host": "127.0.0.1", "Port": 41001 },
    { "Id": 2, "Host": "127.0.0.1", "Port": 41002 },
    { "Id": 3, "Host": "127.0.0.1", "Port": 41003 }
  ]
}''') + '<p class="label" style="margin-top:28px">FMS: agvs.real.json (one line per AGV)</p>' + C('''
    { "Id": 1, "Host": "192.168.10.101", "Port": 41001 },''') +
 '</div><div><p class="label">Emulator: emu.json</p>' + C('''
{
  "FmsEndpoint": "127.0.0.1:41000",
  "Map": "maps/warehouse-small.map",
  "CellSizeM": 1.0,
  "Vehicle": { "MaxSpeed": 1.2, "Accel": 0.5,
               "Decel": 0.8, "TurnRateDeg": 90,
               "LengthM": 0.9, "WidthM": 0.6 },
  "Agvs": [
    { "Id": 1, "Port": 41001, "StartNode": "H1" },
    { "Id": 2, "Port": 41002, "StartNode": "H2" }
  ],
  "Seed": 42
}''') + '</div></div>',
 "design doc, Addressing and configuration",
 """## The idea in plain words
There are two kinds of config, and they never mix. The FMS's file says **where** the vehicles are on the network. The emulator's file says **what** the simulated vehicles are: how fast, how big, where they start. The FMS never reads the emulator's file, because a real fleet does not have one.

## Key words on this slide
- **JSON config**: a text file the program reads at start. In .NET, `builder.Configuration` with `AddJsonFile(...)` plus a C# class with the same property names (`AgvsConfig`, `AgvEntry`) turns it into typed objects.
- **FmsPort**: the port of the FMS's single UDP socket.
- **Agvs list (FMS)**: id, host and port for each vehicle. In the real file only the host changes per vehicle (`192.168.10.101`, `.102`, ...), and the port is the same for all.
- **FmsEndpoint (emulator)**: where the virtual vehicles send their `Hello` and `Status`. 127.0.0.1 when both programs share a PC.
- **Map**: the same text map format as the path-planning bench (`H` parking, `P` pickup, `D` drop, `@` shelf). Each program loads it itself.
- **CellSizeM**: how many metres one grid cell is. Turns node coordinates into real distances for the motion model.
- **Vehicle**: motion parameters (slide 17). MaxSpeed in m/s, Accel and Decel in m/s², TurnRateDeg in degrees per second, and the footprint size in metres.
- **StartNode**: where each virtual vehicle stands when the emulator starts, here its parking spot (`H1`, `H2`).
- **Seed**: the starting value for the emulator's random generator, used for random faults and packet loss. The same seed gives the same sequence of random choices (slide 18).

## Nearest C++ idea
Reading an INI or JSON file into a struct at start-up, for example with nlohmann::json.

## Where it lives
Proposed: `config/agvs.emu.json`, `config/agvs.real.json`, `config/emu.json` in the repo.""")

fig("structure", "Inside the emulator", "Vehicles, world, physics loop and a referee",
 "design doc, Simulator internals, Structure",
 """## The idea in plain words
The emulator imitates two things: the vehicles' controllers (left half) and the physical world they move in (right half). Each **VirtualAgv** behaves like a real controller: it has its own socket, receives commands, runs a state machine and reports its status. It knows only about itself. The **World** knows everything: the map and where every vehicle really is.

## Box by box
- **Impairment**: wraps every vehicle's socket. Before a datagram is sent or after it is received, this layer can drop it, hold it back (delay), send it twice or block everything for a while (link down). Slide 18.
- **VirtualAgv 1 to n**: one object per vehicle. Its own UDP socket on its own port, a command handler (with the duplicate window from slide 10), the state machine (next slide), the motion model (slide 17), battery and load.
- **World** (grey): loads the map, turns grid cells into nodes, and holds every vehicle's true position and footprint.
- **Physics loop**: one loop that runs every 20 ms (50 times a second) and moves every vehicle a small step according to its motion model. One loop for all vehicles keeps them in step with each other. Each vehicle sends its status on its own 100 ms timer.
- **Referee** (red): after each physics step, it checks whether any two footprints overlap. An overlap is a collision: logged with time, vehicles and positions. The FMS never hears about it. It is for judging the FMS afterwards, like the `CollisionChecker` in the path-planning bench.
- **Control API**: a small local web API (for example on port 5090) for the person running the test: inject a fault, change the packet loss, pause the world, read the true positions. It is separate from the vehicle protocol on purpose: real vehicles have no such door, so the FMS must not use it.

## Other key words
- **Footprint**: the rectangle a vehicle covers on the floor, larger when it carries a load that overhangs.
- **Fixed time step**: moving the physics forward by the same 20 ms each time, measured with a monotonic clock, so motion does not depend on how busy the PC is.

## Nearest C++ idea
A game loop: a fixed-step `update()` for all entities, with networking on separate threads that pass messages in through thread-safe queues.""")

fig("states", "Vehicle states", "Each VirtualAgv runs a small state machine",
 "design doc, Simulator internals, Vehicle states",
 """## The idea in plain words
A state machine is a simple way to describe behaviour: the vehicle is always in exactly one state, and specific events move it to another. It makes the vehicle's behaviour easy to read, test and log ("AGV 2: Driving to Waiting at N4").

## State by state
- **Idle**: no route, standing on a node. A `Move` that is accepted starts it.
- **Rotating**: a differential-drive vehicle turns on the spot before driving in a new direction. It leaves this state when it faces the next segment ("aligned").
- **Driving** (red, where most of the time is spent): moving along released nodes. At each node it tells the FMS (an `Event`), which lets the FMS free nodes behind it and extend the route. At a node where the route turns, it goes back to Rotating ("turn").
- **Waiting**: the vehicle reached its released end but the route continues. It stands still until an `Extend` arrives, then drives on. Time spent here is a key measure of how well the traffic control works.
- **Handling**: doing an action at a node: load, unload or charge. Takes a fixed time (for example 5 seconds for a load), then the vehicle is Idle again.
- **Paused**: held by a `Pause` command or by its own watchdog (2 seconds without hearing the FMS). `Resume`, or messages arriving again, ends it.
- **Fault**: something went wrong: drive fault, obstacle stop, emergency stop, lost localisation. Cleared after a time or by the tester through the control API.

## Other key words
- **Differential drive**: two driven wheels, one on each side, steered by turning them at different speeds. It can rotate in place by turning them in opposite directions.
- **Localisation**: the vehicle knowing where it is (from markers, lidar or similar). "Localisation lost" means it no longer knows, and it must stop.

## Nearest C++ idea
An `enum class State` and a `switch` in `update()`, with transitions in one place. In C# the same, with a `switch` expression; or the State pattern with one class per state if it grows.""")

fig("motion", "Motion model", "Speed plan: always able to stop at the released end",
 "design doc, Simulator internals, Motion model",
 """## The idea in plain words
The vehicle's speed along its route follows a trapezoid: speed up, cruise, slow down. The rule that makes the whole system safe is on the right: the vehicle always plans its braking so it stops at, or before, the **released end** (red). If an `Extend` arrives before it must start braking, it simply keeps cruising (dashed line). If the `Extend` is late, it brakes and waits. A late `Extend` costs time, never safety.

## Key words on this slide
- **Speed profile**: speed plotted against distance travelled. Horizontal axis: nodes N1 to N7 along the route. Vertical axis: speed, up to the maximum.
- **Accelerate**: speed increases at the `Accel` rate (for example 0.5 m/s²) until it reaches `MaxSpeed` (for example 1.2 m/s).
- **Cruise**: constant maximum speed.
- **Brake**: speed decreases at the `Decel` rate (for example 0.8 m/s²) so that it reaches zero exactly at the released end.
- **Braking distance**: how far the vehicle travels while stopping: speed² / (2 × Decel). At 1.2 m/s and 0.8 m/s², that is 0.9 m, less than one 1 m cell. The vehicle must start braking at least that far before the released end.
- **Braking point**: the place where braking must start. It moves forward every time the released end moves forward.
- **Rotate in place**: at a node where the route turns, the vehicle stops, turns at `TurnRateDeg` (for example 90 degrees per second), then accelerates again. So a turn costs a stop plus about a second for 90 degrees.

## Why this matters for the FMS
How far ahead the FMS reserves (3 nodes in the baseline) decides whether vehicles can keep cruising. If the reservation horizon is shorter than the braking distance plus the time for one `Extend` round trip, vehicles will brake and wait at every node. The emulator makes this visible: watch the time spent in the Waiting state.

## Nearest C++ idea
A motion controller's trajectory generator, run each physics step: compute the distance to the released end, compare with the braking distance at the current speed, then accelerate, hold or brake.""")

slide("faults", "Faults and network damage", "Break things on purpose, scripted or random with a seed",
 table(["Kind", "Examples", "What the FMS should do"], [
  ["Vehicle fault", "~obstacle stop 10 s; drive fault until reset; e-stop; lost localisation", "~keep reservations, hold or replan others, alert"],
  ["Packet loss", "~drop 5% or 20%, per AGV and direction", "~resends and seq handling keep working"],
  ["Delay, jitter", "~add 50 ms ± 30 ms", "~timeouts not too tight; late status dropped"],
  ["Duplicate, reorder", "~send 2% twice; swap neighbours", "~duplicates acked, never executed twice"],
  ["Link down", "~no traffic for 3 s (Wi-Fi dead spot)", "~AGV marked lost, then recovers cleanly"]], ' style="margin-top:56px"') +
 '\n<div class="spacer"></div>\n<p class="callout">The impairment layer wraps each VirtualAgv\'s socket, so neither the vehicle logic nor the FMS changes to use it.</p>',
 "design doc, Simulator internals, Faults and network impairment",
 """## The idea in plain words
A test that only runs on a perfect network with perfect vehicles proves little. Real sites have Wi-Fi gaps, people stepping in front of vehicles, and controllers that throw errors. The emulator creates these problems on purpose, so the FMS's handling can be tested and measured long before a real site.

## Key words on this slide
- **Scripted**: written in a scenario file: "at 120 s, AGV 4 gets an obstacle stop for 10 s". Good for testing one specific situation again and again.
- **Random with a seed**: "each AGV has a 1% chance per minute of an obstacle stop", using a random generator started from a fixed seed. The same seed makes the same random choices. (Because the run is real time, timing still varies slightly, so it is "as repeatable as real time allows".)
- **Obstacle stop**: the vehicle's safety scanner sees something in its path and stops until it is clear. Very common on real sites.
- **Drive fault**: a motor or drive error that needs a reset.
- **E-stop (emergency stop)**: someone pressed the red button. The vehicle stops hard and needs a person to release it.
- **Keep reservations**: a stopped vehicle still occupies its nodes. The FMS must not give them away, and should hold or reroute vehicles behind it.
- **Jitter**: variation in delay. "50 ms ± 30 ms" means each datagram is delayed somewhere between 20 and 80 ms. Jitter is what causes reordering.
- **Reorder**: datagrams arrive in a different order than they were sent. The seq numbers catch this (slide 10).
- **Link down**: all traffic to and from one vehicle stops for a while, as when it passes through a Wi-Fi dead spot or switches access points. The FMS should mark it lost after 1 s, keep its reservations, and resume cleanly when status messages return.

## Nearest C++ idea
A "chaos" wrapper around a socket: `send()` first rolls a random number and maybe drops or delays the packet. Linux has this built in (`tc netem`); on Windows a tool like clumsy does it from outside, but building it into the emulator makes it per vehicle and scriptable.

## Where it lives
`AgvEmu/Impairment/` (wraps the socket) and `AgvEmu/Faults/` (scenario scripts and random faults), driven by `emu.json` and the control API.""")

slide("time", "Time", "Both programs run in real time, each on its own clock",
 '<div class="cols2" style="margin-top:64px"><div><p class="label">Now: real time</p>' + stack([
  ("One second is one second", "A 20-node route takes as long as on the floor. Real vehicles do not wait for the FMS, so the emulator does not either."),
  ("No shared clock", "Each side trusts only its own monotonic clock. The header timeMs is for measuring delay, not for decisions."),
  ("Not bit-exact", "Thread scheduling differs every run. Repeat each test and compare averages and spread.")]) +
 '</div><div><p class="label">Later: sped-up mode</p>' + stack([
  ("Scaled TimeProvider", "Both programs take a TimeProvider. ScaledTimeProvider(k) runs every timer k times faster."),
  ("Both must agree", "Welcome carries the FMS's k. The emulator refuses to run if its own k differs."),
  ("Up to about k = 10", "Beyond that, timer resolution distorts timing. Use the tick-based bench instead.")]) + '</div></div>',
 "design doc, Time",
 """## The idea in plain words
The two programs share no clock. Real vehicles run on their own time and never wait for the FMS, so the emulator must not wait either. That means a test takes as long as the real thing: an 8-hour shift takes 8 hours. Later, a sped-up mode can help, but only if both programs speed up by exactly the same factor.

## Left: real time
- **No shared clock**: the FMS and each vehicle have different clocks that started at different moments. Comparing "my time" with "your time" is meaningless without synchronisation. So each side measures timeouts with its own clock only.
- **timeMs in the header**: the sender's own clock value. Two messages from the same sender can be compared (the difference tells you their spacing), which helps to measure jitter and spot reordering.
- **Not bit-exact**: the path-planning bench gives exactly the same result for the same seed. The emulator cannot: Windows schedules threads slightly differently each time, so a packet is sometimes 1 ms later, and a vehicle sometimes waits at a node one cycle longer. So you repeat each experiment 3 to 5 times and compare averages and spread, not single numbers.

## Right: sped-up mode
- **TimeProvider**: a .NET class (since .NET 8) that answers "what time is it" and creates timers. If all code uses an injected `TimeProvider` instead of `Stopwatch` directly, a test can swap in a different one.
- **ScaledTimeProvider(k)**: a small class we would write that makes time run `k` times faster. With `k = 5`, the 100 ms status period becomes 20 ms of real time, a 5-second load becomes 1 second, and the FMS's 200 ms resend timeout becomes 40 ms. Behaviour in "emulated seconds" stays the same.
- **Both must agree**: if only the emulator sped up, its vehicles would finish moves in a fifth of the time the FMS expects, and every timeout would be wrong. So the FMS sends its `k` in `Welcome`, and the emulator stops with an error if its own `k` differs.
- **Timer resolution**: Windows timers fire with a granularity of about 1 to 15 ms. At `k = 10` the status period is 10 ms, close to that limit, and the timing starts to blur. For faster runs, use the tick-based bench, which does not depend on real timers at all.
- **Final checks at k = 1**: real vehicles always run at real speed, so the last tests of timeouts and comm-loss handling happen without speed-up.

## Why no lockstep mode
Lockstep means the emulator waits for the FMS each tick. It would make runs repeatable, but it would hide exactly the timing problems (slow responses, late Extends) this setup exists to find.

## Nearest C++ idea
Injecting a clock interface (`IClock`) instead of calling `steady_clock::now()` everywhere, so tests can control time.""")

slide("run", "Running both", "Two terminals, any start order",
 '<div class="cols2 code-left"><div><p class="label">Proposed layout</p>' + C('''
src/Agv.Protocol/          messages, codec, SeqNo
src/Fms/                   FMS host
src/AgvEmu/                emulator
tests/Agv.Protocol.Tests/  round trips, seq wrap
config/agvs.emu.json       FMS: emulated fleet
config/agvs.real.json      FMS: real fleet
config/emu.json            emulator: vehicles, map''') +
 '</div><div><p class="label">Commands, from the repo root</p>' + C('''
# terminal 1: the emulator
dotnet run --project src/AgvEmu -- \\
    --config config/emu.json

# terminal 2: the FMS, emulated fleet
dotnet run --project src/Fms -- \\
    --agvs config/agvs.emu.json

# real fleet: only terminal 2 changes
dotnet run --project src/Fms -- \\
    --agvs config/agvs.real.json''') + '</div></div>\n<div class="spacer"></div>\n<p class="callout">Watch the wire with Wireshark on the loopback adapter, filter udp.port &gt;= 41000 &amp;&amp; udp.port &lt;= 41020.</p>',
 "design doc, Running both processes",
 """## The idea in plain words
Each program is started on its own, in its own terminal. It does not matter which starts first. The FMS lists every vehicle as "not connected" until that vehicle's first `Hello` arrives. The emulator's vehicles keep sending `Hello` every second until the FMS answers. Either program can be stopped and restarted at any time, and the `bootId` in the handshake lets the other side resync.

## Key words on this slide
- **dotnet run --project**: builds a project if needed and runs it. Everything after `--` is passed to the program as its own arguments (`args` in `Main`).
- **--config / --agvs**: our own command-line options that name the config file. Keeping the file name on the command line, not hard-coded, is what makes "sim or real" a choice at start-up.
- **The backslash (\\)**: continues a long command on the next line in bash. In Windows PowerShell use a backtick (`) instead, or write the command on one line.
- **tests/Agv.Protocol.Tests**: an xUnit test project, like `tests/AgvSim.Tests` in the repo today.
- **Wireshark**: a free tool that shows every packet on a network card, decoded layer by layer. On Windows it captures traffic to 127.0.0.1 through the **Npcap loopback adapter**, which its installer can add. Installing it is a download, so it needs your go-ahead first.
- **Display filter**: `udp.port >= 41000 && udp.port <= 41020` shows only our protocol's traffic. A small Lua plugin (a "dissector") could decode our 16-byte header into named fields; optional.
- **Logs**: both programs log every message sent and received at debug level: time, AGV, type, seq. Often quicker than Wireshark.

## Nearest C++ idea
Running a server and a client in two terminals, each with its own command-line arguments. Same thing.

## Where it lives
Nothing is in the repo yet; this is the proposed layout. It can sit next to the existing `AgvSim.*` projects in the same solution or in a separate one (slide 24).""")

slide("bench", "Fit with the path-planning bench", "Two simulators, two questions; both stay",
 table(["", "Path-planning bench (AgvSim, in the repo)", "AGV emulator (AgvEmu, this design)"], [
  ["Question", "~which algorithm gives more throughput", "~does the whole FMS work on a real network"],
  ["Processes", "~one", "~two, over UDP"],
  ["Time", "~discrete ticks, 1 cell per tick", "~real time, continuous motion"],
  ["Vehicle", "~1-cell AGV, no acceleration", "~differential drive, acceleration, footprint"],
  ["Repeatable", "~exactly", "~roughly"],
  ["Speed", "~thousands of ticks per second", "~1x real time, later up to about 10x"],
  ["Faults, network", "~none yet", "~vehicle faults, loss, delay, link down"],
  ["Referee", "~CollisionChecker in the engine", "~footprint overlap in the emulator"]], ' style="margin-top:44px;font-size:25px"'),
 "design doc, Fit with the existing path-planning simulator; repo Cylos9/AGV-FMS",
 """## The idea in plain words
The repo already has a simulator: the path-planning bench from milestone 1 (`AgvSim.Core`, `AgvSim.Algorithms`, the web GUI). It is not replaced. The two simulators answer different questions:
- The **bench** asks: which traffic algorithm is better? It is fast and exact, so you can run thousands of comparisons.
- The **emulator** asks: does the whole FMS program behave correctly with vehicles on a network? It is slow (real time) but realistic.

Nothing in the repo needs to change for this design.

## Row by row
- **Processes**: the bench runs engine and algorithms in one program; the emulator setup is two programs.
- **Time**: the bench moves in discrete ticks: each tick, a vehicle moves one cell or waits. The emulator moves continuously in real time.
- **Vehicle**: the bench's vehicle fills one cell and changes speed instantly. The emulator's vehicle accelerates, brakes, rotates in place and has a footprint.
- **Repeatable**: the bench gives exactly the same result for the same seed and settings (its tests check this). The emulator cannot, because of real-time scheduling.
- **Speed**: the bench runs as fast as the CPU allows. The emulator runs at real speed.
- **Faults, network**: the bench has none yet (random delays are planned for milestone 3). Faults and network damage are the emulator's main purpose.
- **Referee**: both have one. The bench's `CollisionChecker` counts conflicts on cells; the emulator checks overlapping footprints.

## What carries over
- **Map format**: the emulator loads the same `maps/*.map` files.
- **The algorithms**: the plug-in slots (`IPathPlanner`, `ITrafficPlanner`, `IExecutor`) move into the FMS. A planner's `Route` of cells becomes the node list in a `Move`. The rolling reservation executor becomes the code that decides when to send `Extend`.
- **The referee idea**: algorithms only propose; something else judges. In the two-process setup, the emulator judges the FMS.""")

fig("path", "From idea to vehicles", "A new algorithm goes through three stages",
 "design doc, Fit with the existing path-planning simulator", """## The idea in plain words
The two simulators line up into a path from a new idea to real vehicles:
- 1. **Bench**: try the algorithm in the tick-based bench. It is fast and exact, so you can compare it against the baseline over many runs and see the metrics.
- 2. **FMS + emulator** (red): move the winner into the FMS and run it against the emulator. Now it meets real time, real messages, acceleration, faults and packet loss. Many surprises appear here: an algorithm that was perfect in ticks may send too many `Extend` messages or react badly to a late status.
- 3. **FMS + real AGVs**: run the very same FMS build against real vehicles. Only the config file changes, so what you tested is what you run.

## Key words on this slide
- **Port it**: move the algorithm's code from the bench's plug-in into the FMS. If the plug-in interfaces are kept the same in both, this is mostly a copy; designing that shared interface is future work.
- **Swap config**: start the FMS with `agvs.real.json` instead of `agvs.emu.json`.
- **Same build**: the exact same compiled program, not a "release version" that differs from what was tested.
- **Final checks**: things only real vehicles show: real Wi-Fi, real sensors, real people. The emulator reduces these surprises; it cannot remove them.

## Nearest C++ idea
Unit tests, then integration tests against a simulator, then hardware-in-the-loop on the real device: the usual path for embedded and control software.""")

slide("testing", "Test workflow", "Build confidence in layers, from bytes to a fleet on a bad network",
 '<div class="grid3x2">' + "".join(
  f'<div class="item"><span class="num">{n}</span><h3>{h}</h3><p class="desc">{t}</p></div>' for n, h, t in [
  ("1", "Protocol tests", "Round trips, bad packets rejected, seq wrap, duplicate window."),
  ("2", "One AGV, clean", "Send a Move, watch Status and Events. It stops at the released end."),
  ("3", "One AGV, bad network", "20% loss, 100 ms delay. Route completes, nothing runs twice."),
  ("4", "Fleet, clean", "10 to 20 AGVs, steady orders. Throughput, waiting time, 0 collisions."),
  ("5", "Fault matrix", "Loss 0, 5, 20% × delay 0, 50, 200 ms, plus scripted faults."),
  ("6", "Soak", "8 hours or more: memory leaks, counter wrap, slow drift.")]) + '</div>',
 "design doc, Test and experiment workflow",
 """## The idea in plain words
Do not start with 20 vehicles on a lossy network. Start with the bytes, then one vehicle, then one vehicle on a bad network, and only then the whole fleet. Each step should pass before the next one starts, because a failure in a big test is hard to trace back to its cause.

## Step by step
- **1. Protocol tests**: plain unit tests on `Agv.Protocol`, no sockets. Every message survives encode then decode unchanged. Bad magic, wrong version and a wrong length are rejected without exceptions. `SeqNo.IsNewer` is correct around the wrap from 4,294,967,295 to 0. The duplicate window recognises repeats.
- **2. One AGV, clean network**: start the emulator with one vehicle, send a `Move` by hand (a tiny test client or an FMS debug command) and watch the `Status` and `Event` messages come back. Then the key safety test: send no `Extend` and check that the vehicle stops at the released end.
- **3. One AGV, bad network**: turn on 20% loss and 100 ms delay. The route must still complete, no command may execute twice, and the logs should show resends.
- **4. Fleet, clean network**: 10 to 20 vehicles and a steady stream of orders from a fake WMS (a small script posting orders to the FMS over HTTPS). Measure **throughput** (orders per hour), **waiting time** at released ends, and **collisions** from the referee, which must be 0.
- **5. Fault matrix**: repeat step 4 over a grid of conditions, for example loss 0, 5 and 20% combined with delay 0, 50 and 200 ms (9 combinations), plus scripted vehicle faults. Record how throughput drops and whether any deadlock or collision appears.
- **6. Soak test**: leave it running for 8 hours or more. Finds problems that only appear over time: memory that is never freed, counters that wrap, logs that fill the disk.

## Recording a run
Save each run as a folder: the three config files, the seed, the git commit of both programs, the FMS log (what it believed and decided), the emulator's ground-truth log (true positions at 10 Hz, collisions, injected faults), and a summary (throughput, mean and worst order time, resends, comm-loss events, collisions). Repeat each condition 3 to 5 times and compare averages and spread.

## Other key words
- **Deadlock**: vehicles waiting for each other in a circle, so none can move. A traffic-control bug the fleet test should reveal.
- **Throughput**: the main metric chosen for this project, for a continuous order stream.""")

slide("questions", "Open questions", "Six choices to make before writing code",
 '<div class="rows" style="margin-top:56px">' + "".join(
  f'<div class="row"><span class="k">{k}</span><span class="v">{v}</span></div>' for k, v in [
  ("Name", "AgvEmu (proposed), or reuse AgvSim and rename the existing bench?"),
  ("Layout", "Copy a real vehicle protocol you know byte for byte, or keep this invented one?"),
  ("Encoding", "Binary like typical controllers, or JSON, easier to read and debug?"),
  ("Status rate", "100 ms is 200 packets per second for 20 AGVs. Closer to real at a slower rate?"),
  ("Code location", "New projects next to the bench in Cylos9/AGV-FMS, or a separate solution in the same repo?"),
  ("Viewer", "Console and logs first, or reuse the web GUI to draw the ground truth?")]) + '</div>',
 "design doc, Open questions",
 """## The idea in plain words
These are the decisions the design leaves open. None of them changes the overall shape (two programs, one shared protocol library, UDP), but each changes details of the first milestone.

## Question by question
- **Name**: two simulators with similar names would be confusing. "AgvEmu" says "pretends to be the vehicles on the network". The alternative is to call the new one AgvSim and rename the bench (for example to `PlanBench`), which touches more existing code.
- **Layout**: if you know a real vehicle protocol well, copying its message layout makes the emulator a closer stand-in and the FMS code more directly reusable. The invented layout in this deck is a clean starting point when there is no such reference.
- **Encoding**: binary is compact and matches typical vehicle controllers, but you need a decoder (or a Wireshark plugin) to read it. JSON is readable in any log or capture but bigger and slower to parse. With 200 small messages a second, either is fast enough.
- **Status rate**: 100 ms is a comfortable value. Some vehicles report more slowly (200 to 500 ms). A slower rate means the FMS reacts later, so tests should use the rate the real vehicles use.
- **Code location**: next to the bench in the same solution makes sharing the map loader easy. A separate solution keeps the bench untouched and builds stay small.
- **Viewer**: logs are enough to start. Later, the emulator could stream the true positions to the existing web GUI, so you can watch the fleet move and compare with what the FMS believes.

## What happens next
After you choose, the first milestone would be: `Agv.Protocol` with tests (step 1 on slide 23), then a minimal emulator with one vehicle and a tiny test client (step 2).""")

S["sources"] = f'''<section>
<p class="eyebrow">Sources</p>
<h2 class="title">Where to read more</h2>
<div class="links">
<a href="{DOC}" target="_blank">AGV emulator: design doc <span class="s">· our doc</span></a>
<a href="https://github.com/VDA5050/VDA5050" target="_blank">VDA 5050 interface specification (order, state, instantActions) <span class="s">· GitHub, VDA</span></a>
<a href="https://www.vda.de/en/press/press-releases/2026/260421_PM_VDA_5050_EN" target="_blank">Version 3.0 of VDA 5050 released (April 2026) <span class="s">· VDA</span></a>
<a href="https://www.rfc-editor.org/rfc/rfc768" target="_blank">RFC 768, User Datagram Protocol <span class="s">· IETF</span></a>
<a href="https://learn.microsoft.com/dotnet/api/system.timeprovider" target="_blank">TimeProvider class <span class="s">· Microsoft Learn</span></a>
<a href="https://learn.microsoft.com/dotnet/api/system.buffers.binary.binaryprimitives" target="_blank">BinaryPrimitives class (explicit byte order) <span class="s">· Microsoft Learn</span></a>
<a href="https://learn.microsoft.com/dotnet/api/system.net.sockets.udpclient" target="_blank">UdpClient class <span class="s">· Microsoft Learn</span></a>
<a href="https://learn.microsoft.com/troubleshoot/windows-server/networking/default-dynamic-port-range-tcpip-chang" target="_blank">The default dynamic port range for TCP/IP (49152 to 65535) <span class="s">· Microsoft Learn</span></a>
<a href="https://www.wireshark.org/docs/wsug_html_chunked/" target="_blank">Wireshark User's Guide <span class="s">· wireshark.org</span></a>
<a href="https://github.com/Cylos9/AGV-FMS" target="_blank">Cylos9/AGV-FMS, the path-planning bench (README) <span class="s">· GitHub</span></a>
</div>
{F("VDA; IETF; Microsoft Learn; wireshark.org; Cylos9/AGV-FMS")}
<aside>## How to use these
- The design doc has every table and value from this deck in one place, plus the config files and the open questions.
- VDA 5050 is the open industry standard for AGV-to-fleet-manager communication. It uses MQTT and JSON, not UDP, but reading its `order` and `state` messages is a good check on our message list. Version 3.0 (April 2026) adds zones for free navigation and path sharing.
- RFC 768 is the three-page definition of UDP. It shows how little UDP promises: no delivery guarantee, no order, no duplicate protection. Everything on slides 7 to 12 exists to fill that gap.
- The Microsoft Learn pages cover the .NET pieces: `TimeProvider` for testable and scalable time, `BinaryPrimitives` for explicit little-endian encoding, `UdpClient` for the sockets.
- The dynamic port range article explains why our fixed ports sit below 49152.
- The Wireshark guide explains capture on the loopback adapter and display filters.
- The AGV-FMS repo is private; the link works for you.</aside>
</section>'''

order = ["cover", "why", "bigpic", "pieces", "protocol", "envelope", "kinds", "messages", "reserve", "seq", "ladder",
         "timeouts", "config", "configfiles", "structure", "states", "motion", "faults", "time", "run", "bench", "path",
         "testing", "questions", "sources"]
assert set(order) == set(S), set(order) ^ set(S)
for k, v in S.items():
    (D / f"{k}.html").write_text(v)
(ROOT / "deck.json").write_text(json.dumps({"title": "Simulated AGVs as a separate program: an AGV emulator that talks UDP like real vehicles", "order": order}))
print(len(order), "slides")
