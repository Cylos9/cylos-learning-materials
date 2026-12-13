"""Slides for the comm protocols deck, layer by layer (follow-on to the networking basics deck).
Links to the other decks default to repo-relative paths; set NET_URL and MSMQ_URL to override them."""
import pathlib, os
D = pathlib.Path(__file__).parent.parent / "comms" / "slides"
D.mkdir(parents=True, exist_ok=True)
for f in D.glob("*.html"):
    f.unlink()
NET = os.environ.get("NET_URL", "../10-networking-basics/deck.html")
MSMQ = os.environ.get("MSMQ_URL", "../../40-windows/10-msmq-windows-services/deck.html")
S = {}
def F(src): return f'<div class="footer"><span>Source: {src}</span><span>1 / 31</span></div>'
def rows(items):
    return '<div class="rows" style="margin-top:44px">' + "".join(
        f'<div class="row"><div class="k">{k}</div><div class="v">{v}</div></div>' for k, v in items) + '</div>'
def back(text): return f'<div class="spacer"></div><p class="callout">{text}</p>'
NB = f'<a href="{NET}" target="_blank">Networking basics</a>'
MS = "Microsoft Learn"

S["cover"] = rf'''<section class="cover">
<div class="cover-bar"></div>
<p class="eyebrow">Learning · networking, part 2</p>
<h1 class="display">FMS protocols, layer by layer</h1>
<p class="lead">HTTPS, WCF, Modbus TCP, MC Protocol, UDP, WebSocket, MSMQ, MQTT and in-process threads: who talks to whom, how each one talks, and where it sits in the four-layer model from {NB}.</p>
<div class="spacer"></div>
<p class="meta">Cylos · December 2026 · Press N for detailed notes on every slide</p>
<aside>## What this deck is for
The networking basics deck explained the general machinery: layers, IP addresses, ports, TCP and UDP, framing. This deck uses that machinery on real examples: every link in a C# fleet management system (FMS).

First, a short **terms** section (slides 3 to 7): point-to-point vs brokered, unicast/broadcast/multicast, queue vs publish/subscribe, and request/response vs one-way vs streaming. Every protocol then gets an **ID card** built from those terms: its **path** (direct or brokered), its **fan-out** (who receives a message) and its **pattern**.

For each protocol you get two slides:
- **A drawing** with two halves. On the left, its **layer stack**: which of the four layers (application, transport, network, link) it uses, and what it puts in each. On the right, a short **message sequence**: who sends what, in which order.
- **Five answers**, always the same five questions (slide 7): is there a connection, what is the pattern, how are messages framed, who makes it reliable, and which port and who opens it.

## The protocols, grouped by how they talk
- **Direct, request/response** (slides 9 to 16): HTTPS, WCF service proxy, Modbus TCP, MC Protocol.
- **Direct, one-way or streaming** (slides 17 to 20): UDP to the AGVs, WebSocket.
- **Brokered** (slides 21 to 24): MSMQ (a queue), MQTT (publish/subscribe).
- **No network** (slides 25 to 26): in-process threads.
- **Summary** (slides 27 to 30): who-talks-to-whom grid, all stacks, comparison table, troubleshooting.

## How to use the notes
Each note gives the idea in plain words, then explains the words on the slide, and points to the slide in the networking basics deck where the general idea was first explained.</aside>
</section>'''

S["layers"] = rf'''<section>
<p class="eyebrow">Recap · the four layers</p>
<h2 class="title">Every FMS protocol fits in the same four layers</h2>
<svg style="margin-top:40px"></svg>
{F("RFC 1122; networking basics, slide 3")}
<aside>## The idea in plain words
In the networking basics deck (slide 3), a packet was a letter inside several envelopes. Each envelope is one **layer**, and each layer answers one question:
- **Application**: what do the bytes mean? ("GOTO N42", "read coil 10", "POST /orders").
- **Transport**: which **program** on the machine gets it? That is the **port**. Also: is delivery checked (TCP) or not (UDP)?
- **Network**: which **machine**? That is the **IP address**.
- **Link**: which **network card** on this cable or radio? That is the **MAC address**.

This slide fills those four rows with the protocols of our FMS. Notice the shape: the top row is crowded, the rows below have only one or two choices. Almost every protocol in this deck is "something" on TCP or UDP, on IP, on Ethernet or Wi-Fi. What makes them different is mostly the top layer.

## Key words
- **Application layer protocol**: an agreed message format and a set of rules about who sends what, when. Modbus, MC Protocol, HTTP, WebSocket, SOAP and MSMQ's own format all live here. So does the AGV message format, which the AGV vendor or we define.
- **TCP / UDP**: the two transport choices (networking basics, slide 14). TCP gives a checked, ordered byte stream over a connection. UDP sends single packets with no checks.
- **In-process**: two threads in one program pass objects through memory. No packet is ever built, so none of these layers is involved.

## Nearest C++ idea
Like a library stack: your code calls a protocol library, which calls the socket API, which calls the OS network stack, which calls the network card driver. Each layer only talks to the layers directly above and below.</aside>
</section>'''

S["idcard"] = rf'''<section>
<p class="eyebrow">Terms · how to read the protocol slides</p>
<h2 class="title">Every protocol gets an ID card and five answers</h2>
<div class="cols2" style="margin-top:48px;gap:72px">
<div><p class="label">ID card · on the first slide</p>
<div class="rows rows-s">
<div class="row"><div class="k">Layers</div><div class="v">Its stack in the four layers, drawn on the left.</div></div>
<div class="row"><div class="k">Path</div><div class="v">Direct (point-to-point) or brokered.</div></div>
<div class="row"><div class="k">Fan-out</div><div class="v">One to one, queue, or one to many.</div></div>
<div class="row"><div class="k">Pattern</div><div class="v">Request/response, one-way, or streaming.</div></div>
</div></div>
<div><p class="label">Five answers · on the second slide</p>
<div class="rows rows-s">
<div class="row"><div class="k">Connection?</div><div class="v">Opened and kept, or none? (Basics 14)</div></div>
<div class="row"><div class="k">Pattern</div><div class="v">Who starts, who waits?</div></div>
<div class="row"><div class="k">Framing</div><div class="v">Where does a message end? (Basics 15)</div></div>
<div class="row"><div class="k">Reliability</div><div class="v">Who notices a loss and resends?</div></div>
<div class="row"><div class="k">Port, who opens</div><div class="v">Which port; who connects? (Basics 11, 21)</div></div>
</div></div>
</div>
{F("networking basics, slides 11, 14, 15 and 21")}
<aside>## The idea in plain words
Every protocol slide pair uses the same layout, so you can compare them at a glance.

## The ID card (first slide of each pair)
- **Layers**: the left half of the drawing shows which of the four layers the protocol uses and what it puts in each.
- **Path**: **direct** (point-to-point: the sender talks straight to the receiver's address) or **brokered** (a middleman holds the message). Slide 3.
- **Fan-out**: how many receive one message. **One to one** (unicast), a **queue** (many senders, each message to one reader), or **one to many** (publish/subscribe, broadcast, multicast). Slides 4 and 5.
- **Pattern**: **request/response**, **one-way** (fire and forget) or **streaming/push**. Slide 6.

## The five answers (second slide of each pair)
- **Connection?** TCP-based protocols open a connection first (SYN, SYN-ACK, ACK) and keep it. UDP-based ones just send. Networking basics slide 14.
- **Pattern**: the detail behind the ID card: who starts, who waits, and whether the FMS must poll.
- **Framing**: TCP is a byte stream, so every TCP protocol must mark where each message ends, usually with a length field (networking basics slide 15). UDP keeps each datagram whole.
- **Reliability**: TCP resends lost bytes; with UDP our own code must. Brokers add their own guarantees (stored messages, QoS levels).
- **Port, who opens**: the server listens on a known port; the client connects (networking basics slides 11 and 21). With a broker, everybody connects to the broker.

## Try it
For any new link, fill in the ID card and the five answers first. A blank cell shows what your code must handle.</aside>
</section>'''

S["paths"] = rf'''<section>
<p class="eyebrow">Terms · path</p>
<h2 class="title">Direct or brokered: does a middleman hold the message?</h2>
<svg style="margin-top:36px"></svg>
<div class="cols3" style="margin-top:44px;gap:56px">
<div class="item"><h3>Space</h3><p class="desc">The sender needs no address, only a name: a queue or a topic.</p></div>
<div class="item"><h3>Time</h3><p class="desc">Sender and receiver need not be online at the same time.</p></div>
<div class="item"><h3>Sync</h3><p class="desc">The sender does not wait for the receiver to finish.</p></div>
</div>
{F("Hohpe and Woolf, Enterprise Integration Patterns; Eugster et al., The Many Faces of Publish/Subscribe")}
<aside>## The idea in plain words
There are two ways for a message to travel.
- **Point-to-point (direct)**: the sender knows the receiver's address (IP and port) and talks to it straight away. Both must be running at the same moment. HTTPS, WCF, Modbus, MC Protocol, UDP and WebSocket work this way.
- **Brokered (indirect)**: the sender hands the message to a middleman, a **broker** (MQTT) or **queue manager** (MSMQ). The middleman stores it and delivers it to the receiver. Software built this way is called **message-oriented middleware**.

## Decoupling: what the middleman buys you
The three cards on the slide are the three kinds of **decoupling**, the standard reason for using a broker:
- **Space**: the sender only knows a name (a queue like `fms.orders`, a topic like `agv/7/state`). It does not know which machine, or how many machines, will read it. Receivers can move or be added without changing the sender.
- **Time**: the receiver can be stopped, restarting or busy. Messages wait at the broker.
- **Sync (synchronization)**: the sender drops the message and carries on; it never blocks waiting for the receiver to process it.

## The price
- One more component to install, run and monitor. If the broker is down, nobody can talk.
- One more hop, so a little more delay.
- Answers are harder: if the sender needs a reply, the receiver must send one back through the broker.

## Nearest C++ idea
Direct: calling a function on another object. Brokered: putting a task in a thread-safe queue that another thread will read later.</aside>
</section>'''

S["casts"] = rf'''<section>
<p class="eyebrow">Terms · fan-out at the network level</p>
<h2 class="title">Unicast, broadcast and multicast: one, all, or a group</h2>
<svg style="margin-top:40px"></svg>
{back(f"First seen in {NB} slide 16. These work inside one network, and only with UDP.")}
{F("RFC 919 (broadcast), RFC 1112 (multicast); networking basics, slide 16")}
<aside>## The idea in plain words
**Fan-out** means: how many receivers get one message. At the network level there are three choices.
- **Unicast (one to one)**: the packet is addressed to one IP address. Almost all traffic is unicast. Every TCP connection is unicast.
- **Broadcast (one to all)**: the packet is addressed to the network's broadcast address (for example 192.168.10.255). Every machine on that network receives it, wanted or not. Routers do not forward it to other networks.
- **Multicast (one to a group)**: the packet is addressed to a group address (224.0.0.0 to 239.255.255.255). Only machines that **joined** the group take it; switches with IGMP snooping deliver it only to their ports.

## Why only UDP
TCP is a conversation between exactly two endpoints, so it cannot broadcast or multicast. Broadcast and multicast are always UDP.

## In an FMS
- **Unicast**: everything in our FMS map, including the AGV link (the FMS sends to each AGV's own IP).
- **Broadcast**: sometimes used for discovery ("which AGVs are out there?") or a fleet-wide emergency stop message. It loads every machine on the network, so use sparingly.
- **Multicast**: used by some protocols for discovery (ROS 2's DDS) or to send the same data to many machines at once.

## Network fan-out vs broker fan-out
Brokers do fan-out at the **application** level instead: an MQTT broker sends one copy per subscriber over each subscriber's own unicast TCP connection. That works across networks and with TCP reliability, at the cost of a broker (next slide).</aside>
</section>'''

S["fanout"] = rf'''<section>
<p class="eyebrow">Terms · fan-out through a broker</p>
<h2 class="title">Queue: one reader per message. Topic: a copy for all</h2>
<svg style="margin-top:40px"></svg>
{F("Hohpe and Woolf, Enterprise Integration Patterns: Point-to-Point Channel, Publish-Subscribe Channel")}
<aside>## The idea in plain words
Both sides of this drawing use a middleman, but they deliver differently.
- **Queue (point-to-point channel)**: many senders can put messages in one queue. Each message is **taken by exactly one reader** and then it is gone. If several readers watch the same queue, they share the work: that is called **competing consumers**. MSMQ works this way.
- **Publish/subscribe (pub/sub)**: a publisher sends a message to a **topic**. The broker gives **every subscriber its own copy**. Publishers and subscribers do not know about each other. MQTT works this way.

## Key words on this slide
- **Consumer / reader**: a program that takes messages from a queue.
- **Competing consumers**: several readers on one queue; each message goes to whichever is free. A simple way to spread work over several workers.
- **Topic**: a name for a stream of messages, such as `agv/7/state`. MQTT topics are levels separated by `/`; `agv/+/state` subscribes to every AGV's state.
- **Subscriber**: a program that has asked the broker for a topic.

## How to choose
- "This job must be done once" (an order, a log record to write): use a **queue**.
- "Everyone interested should know" (an AGV's position, an alarm): use **pub/sub**.

## A note on MSMQ
MSMQ is a queue: many senders, one reader per message. It also has a rarely used multicast mode (one message to several queues through a multicast address), but in practice systems use plain queues.

## Nearest C++ idea
Queue: a `std::queue` popped by worker threads; each item is popped once. Pub/sub: the observer pattern, a signal with many slots; every slot is called.</aside>
</section>'''

S["patterns"] = rf'''<section>
<p class="eyebrow">Terms · interaction pattern</p>
<h2 class="title">Ask and wait, send and forget, or keep the updates coming</h2>
<svg style="margin-top:44px"></svg>
{F("Hohpe and Woolf, Enterprise Integration Patterns")}
<aside>## The idea in plain words
The third axis is the shape of the conversation over time.
- **Request/response**: A asks, waits, and B answers. Every request gets exactly one response (or a timeout). HTTPS, WCF, Modbus and MC Protocol.
- **One-way (fire and forget)**: A sends and moves on. There is no built-in answer; if A needs one, it must come as a separate message. UDP datagrams, an MSMQ send, an MQTT publish.
- **Streaming / push**: after A opens a channel or subscribes once, B keeps sending updates whenever something changes, without being asked each time. WebSocket pushes, an MQTT subscription, the AGV status stream.

## Key words
- **Synchronous**: the caller waits for the answer (request/response).
- **Asynchronous**: the caller does not wait (one-way, push). In C#, `async`/`await` makes waiting cheap, but the conversation can still be request/response.
- **Polling**: imitating push with repeated requests ("anything new?"). Modbus and MC Protocol must poll because the device never starts a message.

## Why it matters
- Request/response is easy to reason about: every call has a clear result.
- One-way is fast and decoupled, but you must design how failures are reported.
- Push gives the lowest delay for changes, but the receiver must cope with bursts and reconnects.

## Nearest C++ idea
Request/response: a function call with a return value. One-way: posting to a queue. Push: registering a callback.</aside>
</section>'''

S["map"] = rf'''<section>
<p class="eyebrow">The map</p>
<h2 class="title">Solid links are TCP; the dashed one is UDP</h2>
<svg style="margin-top:28px"></svg>
{F("FMS layout as described for this deck; networking basics, slide 21")}
<aside>## The idea in plain words
This is the same FMS map as before, now drawn by **transport**. Solid arrows are **TCP connections**; the dashed arrow is **UDP**. The services on one PC talk through **MSMQ**, which needs no network when sender and receiver are on the same PC. Inside the dispatcher, threads share memory (**in-process**).

## Link by link
- **WMS to order gateway, HTTPS**: TCP, port 443 (or another port the FMS chooses). The WMS connects.
- **Display UI to dispatcher, WebSocket**: TCP, usually the same port as HTTPS. The browser connects.
- **Gateway to dispatcher, MSMQ**: on one PC, no network at all; between PCs, TCP port 1801.
- **Services to logger, MSMQ**: the same.
- **Logger to SQL DB**: TCP port 1433 (the SQL Server protocol, called TDS). Not covered in detail here.
- **Dispatcher to AGVs, UDP**: port 5000 in our examples. Either side can send at any time.
- **Dispatcher to I/O devices, Modbus TCP**: TCP port 502. The FMS connects.
- **Dispatcher to PLCs, MC Protocol**: TCP or UDP, port chosen in the PLC. The FMS connects.

## Why this matters
- The **firewall** on the FMS PC must allow incoming TCP on the ports it listens on (HTTPS, WebSocket) and UDP on the AGV port. Outgoing connections to I/O devices and PLCs are usually allowed by default (networking basics, slide 18).
- When a link fails, the transport tells you which tools work: TCP links can be tested with "is the port open?"; UDP links cannot, because there is no connection to test (slide 30 here).

## Key words
- **Listens**: a server program waits for connections on a fixed port. **Connects**: a client opens a connection to that port.
- **TDS (Tabular Data Stream)**: the application protocol SQL Server uses on TCP 1433.</aside>
</section>'''

# ---------------- per protocol ----------------
IDC = {  # key: (number, group, path, fan-out, pattern)
    "https": ("01", "Direct · request/response", "Direct", "One to one", "Request/response"),
    "wcf": ("02", "Direct · request/response", "Direct", "One to one", "Request/response (RPC)"),
    "modbus": ("03", "Direct · request/response", "Direct", "One to one", "Request/response, polled"),
    "mc": ("04", "Direct · request/response", "Direct", "One to one", "Request/response, polled"),
    "udp": ("05", "Direct · one-way, streaming", "Direct", "One to one (can broadcast)", "One-way, both ways"),
    "ws": ("06", "Direct · one-way, streaming", "Direct", "One to one", "Streaming, push"),
    "msmq": ("07", "Brokered", "Brokered", "Queue: many to one reader", "One-way"),
    "mqtt": ("08", "Brokered", "Brokered", "Pub/sub: one to many", "One-way, push"),
    "intra": ("09", "No network", "None: shared memory", "Queue or shared value", "Hand-off"),
}
def idcard(key):
    n, g, pa, fo, pt = IDC[key]
    return (f'<p class="idc"><span><b>Path</b> {pa}</span><span><b>Fan-out</b> {fo}</span>'
            f'<span><b>Pattern</b> {pt}</span></p>')

def pair(key, num, name, title_a, title_b, src, answers, callout, note_a, note_b):
    num, group = IDC[key][0], IDC[key][1]
    S[key] = f'''<section>
<p class="eyebrow">{num} {name} · {group}</p>
<h2 class="title">{title_a}</h2>
{idcard(key)}
<svg style="margin-top:28px"></svg>
{F(src)}
<aside>{note_a}</aside>
</section>'''
    S[key + "2"] = f'''<section>
<p class="eyebrow">{num} {name} · how it talks</p>
<h2 class="title">{title_b}</h2>
{rows(answers)}
{back(callout)}
{F(src)}
<aside>{note_b}</aside>
</section>'''

pair("udp", "01", "UDP to AGVs",
     "Our own message on bare UDP: the thinnest stack",
     "No connection, no framing work, and no safety net",
     "RFC 768 (UDP); networking basics, slides 13, 14, 20",
     [("Connection?", "None. The first packet already carries a command."),
      ("Pattern", "Both sides send when they like: commands out, a status stream back."),
      ("Framing", "Free: one datagram is one message, delivered whole or not at all."),
      ("Reliability", "None from UDP. Our code adds sequence numbers, acks, resends and a heartbeat."),
      ("Port, who opens", "UDP 5000 on both sides in our examples. Nobody opens; the FMS knows each AGV's IP.")],
     f"Seen in {NB}: one socket for 20 AGVs (slide 13), TCP vs UDP (slide 14), Wi-Fi gaps (slide 20).",
     '''## The idea in plain words
The AGV link is the simplest stack in the FMS. On top is **our own message format** (for example: sequence number, message type, data). Right under it is **UDP**. There is no extra protocol in between, and no connection: the FMS just sends a datagram to the AGV's IP address and port.

## The left half: the stack
- **Application, AGV message**: the bytes we define or the AGV vendor defines. Only our code understands them.
- **Transport, UDP**: adds an 8-byte header with the source and destination **ports** and a length. That is all UDP adds.
- **Network, IP**: the AGV's IP address, such as 192.168.10.7.
- **Link, Wi-Fi**: the AGV is on Wi-Fi. The FMS PC is usually on Ethernet; an access point bridges the two (networking basics, slide 20).

Both the application and the transport boxes are red, because on this link our code does the work that TCP would normally do.

## The right half: the messages
- The FMS sends **GOTO N42** with **sequence number 101**.
- The AGV answers **ack 101**: "I got command 101". This ack is our own idea, not UDP's.
- The AGV then sends **status** every 100 ms or so.
- One status is **lost** on Wi-Fi (dashed). Nothing tells either side. The next status, 100 ms later, replaces it.

## Nearest C++ idea
`sendto()` and `recvfrom()` on a `SOCK_DGRAM` socket. In C#, `UdpClient.SendAsync` and `ReceiveAsync`.''',
     '''## The idea in plain words
UDP is the protocol that does the least. That makes it fast and simple on the wire, and it moves all the responsibility for reliability into our code.

## The five answers explained
- **Connection: none.** There is no handshake, so there is nothing to lose when Wi-Fi drops for a second: the next packet simply gets through. A TCP connection would have to notice the break and reconnect.
- **Pattern: both sides send when they like.** The FMS sends commands when it decides; the AGV streams status on its own clock. Neither waits for the other.
- **Framing: free.** UDP keeps message boundaries: one `SendAsync` = one datagram = one `ReceiveAsync` on the other side. Keep each message small (well under about 1400 bytes, networking basics slide 3, MTU) so it is never split.
- **Reliability: ours.**
  - **Sequence numbers** spot lost, repeated and out-of-order packets.
  - **Acks and resends**: if no ack for command 101 within, say, 200 ms, send it again. The AGV must ignore a repeat of 101 (**idempotent** handling).
  - **Heartbeat**: no status from AGV 7 for 1 second means "lost": stop routing other AGVs through its reserved nodes.
- **Port, who opens: nobody opens.** One UDP socket on the FMS can talk to all AGVs; the **IP address** picks the AGV (networking basics slide 13). The FMS needs a fixed list of AGV IP addresses (slide 17 there: fixed addresses).

## Common mistakes
- Treating a successful `SendAsync` as "delivered". It only means "handed to the network card".
- Two threads reading the same socket. Use one receive loop that hands messages to the rest of the FMS through a channel (slides 25 and 26 here).''')

pair("modbus", "02", "Modbus TCP",
     "A tiny request format on top of a TCP connection",
     "One kept connection, and the FMS always asks",
     "Modbus Organization, Modbus Messaging on TCP/IP Implementation Guide",
     [("Connection?", "One TCP connection, opened by the FMS and kept open."),
      ("Pattern", "Request and response. The device never starts, so the FMS polls."),
      ("Framing", "The MBAP header carries a length field, so the stream can be cut into messages."),
      ("Reliability", "TCP delivers in order. Modbus adds a transaction ID, timeouts and exception codes."),
      ("Port, who opens", "TCP 502 on the device. The FMS connects to it.")],
     f"Seen in {NB}: TCP is a stream, so mark message ends (slide 15); ports you will meet (slide 12).",
     '''## The idea in plain words
Modbus TCP is a very small application protocol. Each request says "read these inputs" or "write this coil". It travels inside a **TCP connection** to port **502** on the device. Compared with UDP, one extra layer of help is underneath: TCP makes sure every byte arrives, in order.

## The left half: the stack
- **Application, Modbus**: a 7-byte **MBAP header** (transaction ID, protocol ID, length, unit ID), then a **function code** (such as 2 = read discrete inputs, 5 = write single coil) and its data.
- **Transport, TCP**: one connection to port 502, kept open.
- **Network, IP** and **Link, Ethernet**: I/O devices are usually wired, on the equipment network (networking basics, slide 19).

## The right half: the messages
- **TCP connect, once** (grey): the three-way handshake. After that the connection stays open for hours.
- **Read inputs 0-15, id 7**: the FMS asks for 16 input bits. **id 7** is the transaction ID.
- **Reply id 7**: the device answers with the bits, quoting the same ID, so the FMS knows which request it answers.
- **Write coil 10 = on, id 8**: switch an output, such as "open door 3".
- **Reply id 8**: the device confirms by echoing the request.

## Key words
- **Coil / discrete input**: an output bit / an input bit on the device.
- **Unit ID**: picks a device behind a gateway; usually 1 or 255 for a single device.
- **Function code**: a number that says which operation the request is.

## Nearest C++ idea
A packed struct with a length field, written to a TCP socket, then a blocking read of the reply.''',
     '''## The idea in plain words
Modbus is "ask, then wait for the answer", over one TCP connection that stays open. The device can never tell the FMS something on its own, so the FMS asks again on a fixed cycle (polling).

## The five answers explained
- **Connection: one TCP connection, kept open.** Opening a new connection for every request works, but costs a handshake each time. Keep one per device and reconnect if it breaks.
- **Pattern: request and response, with polling.** To notice that a door has opened, the FMS reads its input every, say, 100 ms. The **poll rate** sets how late the FMS can be: up to one cycle.
- **Framing: a length field.** TCP is a byte stream (networking basics slide 15), so the receiver could get half a message or one and a half. The MBAP header's **length** says how many bytes follow, so the receiver reads exactly that many.
- **Reliability: TCP plus Modbus.** TCP resends lost bytes. Modbus adds:
  - **transaction ID**: matches replies to requests,
  - **timeout**: our code gives up if no reply comes (device off, cable pulled),
  - **exception code**: a reply with the function code + 0x80 means "error", such as 2 = illegal address.
- **Port, who opens: TCP 502, FMS connects.** The device is the server and listens on 502. Many small devices allow only a few connections at once, so do not open one per thread.

## Common mistakes
- Off-by-one addresses: manuals often write "40101" for register 100.
- Several threads sharing one connection without a lock: replies get mixed up.''')

pair("mc", "03", "MC Protocol",
     "Mitsubishi frames, on TCP or UDP, into PLC memory",
     "Like Modbus, with Mitsubishi frames and TCP or UDP",
     "Mitsubishi Electric, MELSEC Communication Protocol reference manual",
     [("Connection?", "TCP connection kept open, or UDP datagrams. The PLC setting decides."),
      ("Pattern", "Request and response. The PLC does not start, so the FMS polls."),
      ("Framing", "On TCP, the 3E header carries a data length. On UDP, one datagram is one frame."),
      ("Reliability", "TCP, or none on UDP. MC adds an end code and a monitoring timer."),
      ("Port, who opens", "Port chosen in the PLC's Ethernet settings. The FMS connects or sends.")],
     f"Seen in {NB}: TCP vs UDP (slide 14), framing (slide 15), PLC on the equipment network (slide 19).",
     '''## The idea in plain words
MC Protocol (MELSEC Communication Protocol) is how a PC reads and writes the memory of a Mitsubishi PLC. In shape it is like Modbus: a small request, a small reply. The differences: it uses Mitsubishi's own frame layout and device names (D, M, X, Y), and it can run on **TCP or UDP**.

## The left half: the stack
- **Application, MC Protocol**: a **3E frame**: subheader (50 00 for a request), route, data length, monitoring timer, command (0401 = batch read, 1401 = batch write), device and count.
- **Transport, TCP or UDP**: chosen in the PLC's Ethernet settings, together with the port number and binary or ASCII coding.
- **Network, IP** and **Link, Ethernet**: PLCs are wired, on the equipment network.

## The right half: the messages
- **TCP connect, once** (only when TCP is chosen).
- **0401 batch read D100, 10 words**: read data registers D100 to D109 in one request.
- **End code 0 + 10 words**: 0 means success; then the 10 values.
- **1401 batch write M100 = 1**: set an internal relay, for example "AGV at station".
- **End code 0**: done.

## Key words
- **D (data register)**: a 16-bit word. **M (internal relay)**: a bit. **X / Y**: physical inputs / outputs.
- **End code**: the first field of the reply data; anything other than 0 is an error number from the PLC.
- **SLMP**: the open, published version of the same protocol; a 3E request is also a valid SLMP request.

## Nearest C++ idea
A hand-built binary struct sent to a socket, exactly like a custom AGV protocol, but defined by the PLC maker.''',
     '''## The idea in plain words
MC Protocol talks like Modbus: the FMS asks, the PLC answers, and the FMS polls to notice changes. Its special points are the choice of TCP or UDP and the settings that both sides must match.

## The five answers explained
- **Connection: your choice in the PLC.** With **TCP**, open one connection and keep it. With **UDP**, there is no connection; each request is one datagram, like the AGV link.
- **Pattern: request and response, with polling.** Read a block of D and M devices every cycle and keep the latest values.
- **Framing**:
  - On TCP, the 3E header's **request data length** says how many bytes follow, the same trick as Modbus's MBAP length.
  - On UDP, one datagram is one frame.
- **Reliability**:
  - On TCP, bytes are resent by TCP. On UDP, a lost request just gets no reply: our code must time out and retry.
  - The **end code** reports PLC-side errors (wrong device, wrong command).
  - The **monitoring timer** (in 250 ms units) tells the PLC how long it may take before giving up.
- **Port, who opens: set in the PLC.** Unlike Modbus (always 502), the port is configured in the PLC's Ethernet settings, as are **binary or ASCII** and the frame type. If any of these differ between FMS and PLC, nothing works, and the error can look like a network fault.

## Common mistakes
- PLC set to ASCII, FMS sending binary (or the reverse): the PLC ignores or rejects every frame.
- Forgetting that UDP mode has no delivery guarantee.
- No agreed **device map**: the FMS and the PLC program must agree which D and M devices mean what.''')

pair("https", "04", "HTTPS",
     "HTTP inside TLS on TCP: one extra layer for encryption",
     "Request, response and status code on one encrypted link",
     "IETF RFC 9110 (HTTP), RFC 8446 (TLS 1.3)",
     [("Connection?", "TCP, then a TLS handshake. Kept alive and reused for later requests."),
      ("Pattern", "Request and response. The client always starts; the server only answers."),
      ("Framing", "Headers end with a blank line; Content-Length says how long the body is."),
      ("Reliability", "TCP delivers. Every request gets a status code or a timeout; retries must be safe."),
      ("Port, who opens", "TCP 443 by default. The WMS connects to the FMS.")],
     f"Seen in {NB}: ports (slides 11 and 12), firewall rules for incoming connections (slide 18).",
     '''## The idea in plain words
HTTPS is HTTP (the web's request format) sent inside **TLS** (encryption) on a **TCP** connection. TLS sits between the application and transport layers: it takes HTTP's bytes, encrypts them, and hands them to TCP. That is why the stack has five boxes here.

## The left half: the stack
- **Application, HTTP**: text headers such as `POST /orders HTTP/1.1`, `Content-Type: application/json`, then the JSON body.
- **Between application and transport, TLS**: encryption and proof of the server's identity (a **certificate**). The four-layer model has no row for it, so it is drawn in between.
- **Transport, TCP**: port 443.
- **Network, IP** and **Link, Ethernet**.

## The right half: the messages
- **TCP connect** (grey): SYN, SYN-ACK, ACK.
- **TLS handshake** (grey): client and server agree on keys; the server shows its certificate.
- **POST /orders {json}**: the WMS sends an order.
- **201 Created**: the FMS answers with a status code.
- **Next POST, same connection**: HTTP **keep-alive** reuses the TCP and TLS setup, so later requests skip both handshakes.

## Key words
- **Status code**: three digits: 2xx success, 4xx the client's mistake, 5xx the server's.
- **Certificate**: a signed file that proves "this server really is fms.local". The client checks it.
- **Keep-alive**: keeping the TCP connection open between requests.

## Nearest C++ idea
libcurl over OpenSSL: build a request, get back a status and a body.''',
     '''## The idea in plain words
HTTPS is a polite conversation: the client asks, the server always answers with a status code, and everything is encrypted. It is ideal when another team's system (the WMS) must call the FMS.

## The five answers explained
- **Connection: TCP + TLS, reused.** The first request pays for two handshakes (TCP and TLS, a few round trips). After that the connection is kept alive. In C#, reuse one `HttpClient` so it can reuse connections.
- **Pattern: request and response.** The server cannot speak first. For live updates to a browser, that is why we need WebSocket (next protocol).
- **Framing**: HTTP/1.1 headers are lines of text ending with an empty line. The body length is in **Content-Length**, or the body is sent in **chunks**, each with its own length. HTTP/2 and HTTP/3 use binary frames instead, but the idea is the same.
- **Reliability**: TCP delivers bytes. HTTP adds a clear result for every request: a status code, or a timeout on the client. After a timeout, the client does not know if the order was created, so creating orders must be **idempotent**: the WMS sends its own order ID, and the FMS ignores a repeat.
- **Port, who opens: TCP 443, the WMS connects.** The FMS listens, so its firewall must allow incoming TCP on that port (networking basics slide 18).

## Common mistakes
- A new `HttpClient` per request: wastes connections and handshakes.
- Self-signed certificates on test PCs: clients reject them until the certificate is trusted.''')

pair("ws", "05", "WebSocket",
     "Starts as HTTPS, then becomes a two-way pipe",
     "One kept connection, and either side may send at any time",
     "IETF RFC 6455 (WebSocket); " + MS + ", WebSockets in ASP.NET Core",
     [("Connection?", "One TCP + TLS connection, opened by an HTTP upgrade and kept open."),
      ("Pattern", "Push both ways. The FMS sends updates without being asked."),
      ("Framing", "Each WebSocket frame has its own length field; messages arrive whole."),
      ("Reliability", "TCP while the connection is open. After a drop: reconnect, then reload a snapshot."),
      ("Port, who opens", "TCP 443, the same as HTTPS. The browser connects.")],
     f"Seen in {NB}: ports (slide 11), TCP keeps order (slide 14), framing (slide 15).",
     '''## The idea in plain words
A WebSocket begins as a normal HTTPS request: "please upgrade this connection to WebSocket". The server answers **101 Switching Protocols**, and from then on the same TCP connection carries **WebSocket frames** in both directions. HTTP is only used for that first exchange.

## The left half: the stack
- **Application, WebSocket**: small frames (text or binary), each with a short header and a length.
- **Between application and transport, TLS**: the same encryption as HTTPS (`wss://`).
- **Transport, TCP**: port 443, kept open as long as the page is open.
- **Network, IP** and **Link, Ethernet** (or the operator's Wi-Fi).

## The right half: the messages
- **GET /live, Upgrade: websocket**: the browser's opening request.
- **101 Switching Protocols**: the server agrees. The connection is now a WebSocket.
- **Push: AGV 3 at N12**, **push: AGV 7 at N40**: the FMS sends updates whenever something changes. No request needed.
- **Command: pause AGV 7**: the browser can send on the same connection too.

## Key words
- **Upgrade**: an HTTP header asking to switch protocols on this connection.
- **Frame**: one WebSocket unit of data. A message can be split over several frames, but the API gives you whole messages.
- **Ping / pong**: small control frames that check the connection is still alive.

## Nearest C++ idea
A TCP socket that both sides read in a loop, but opened through HTTP so browsers and firewalls accept it.''',
     '''## The idea in plain words
WebSocket keeps one connection open so the FMS can push changes the moment they happen. Your code must expect that connection to break, and recover cleanly.

## The five answers explained
- **Connection: one, kept open.** Opened by the browser with an HTTP upgrade; it stays open for hours. Proxies and some firewalls close idle connections, so **ping/pong** frames every 20 to 30 seconds keep it alive.
- **Pattern: push both ways.** This is the big difference from HTTPS. No polling: updates arrive as they happen.
- **Framing: WebSocket frames.** TCP is a stream (networking basics slide 15), so WebSocket puts a small header with a **length** in front of each frame. The receiver always gets whole messages.
- **Reliability**:
  - While the connection is open, TCP delivers everything in order.
  - When it drops (laptop sleep, Wi-Fi gap, FMS restart), messages sent just before can be lost. The page must **reconnect** with a growing delay and then ask for a **full snapshot** of the current state before applying new updates.
  - If a browser reads slowly, messages pile up on the server. Send the latest value per AGV at a fixed rate instead of every change.
- **Port, who opens: TCP 443, browser connects.** Same port and firewall rule as HTTPS; one server can serve both.

## In .NET
ASP.NET Core accepts WebSockets directly, or through **SignalR**, a library that adds reconnects, groups and fallbacks on top.''')

pair("wcf", "06", "WCF service proxy",
     "A method call sent as a SOAP message on TCP",
     "Looks like a local call, behaves like a network request",
     MS + ", WCF bindings and CoreWCF",
     [("Connection?", "TCP. net.tcp keeps a session open; the HTTP binding works per request."),
      ("Pattern", "Request and response, shaped as a method call (RPC). The client starts."),
      ("Framing", "HTTP lengths, or net.tcp's own framing records around each message."),
      ("Reliability", "TCP plus faults and timeouts (1 minute by default). A faulted channel must be rebuilt."),
      ("Port, who opens", "TCP 808 for net.tcp, or 80/443 for HTTP. The client connects.")],
     f"Seen in {NB}: ports (slide 11), TCP (slide 14), framing (slide 15).",
     '''## The idea in plain words
With a WCF **service proxy**, your code calls `proxy.CreateOrder(order)` as if it were a local method. Underneath, the proxy turns the call into a **SOAP message**, the **binding** wraps it for the wire, and TCP carries it. The service host does the reverse and calls the real method.

## The left half: the stack
- **Application, SOAP message**: the method name and arguments, as XML (or compact binary XML for net.tcp).
- **Application, lower part: binding framing**: how messages are wrapped. The HTTP binding puts each SOAP message in an HTTP request. The **net.tcp** binding uses its own small framing protocol: records with lengths, on a kept connection.
- **Transport, TCP**: port 808 for net.tcp by default, or 80/443 for HTTP.
- **Network, IP** and **Link, Ethernet**.

## The right half: the messages
- **TCP connect, session opens** (grey).
- **CreateOrder(order)**: one SOAP request.
- **return 17**: one SOAP reply carrying the return value.
- **GetState(17)**: another call.
- **fault: timeout** (red): the service did not answer in time, and the client gets an exception instead of a return value.

## Key words
- **RPC (remote procedure call)**: a request and response dressed up as a function call.
- **Binding**: WCF's choice of message encoding and transport.
- **Fault**: WCF's error reply; in C# it arrives as an exception.

## Nearest C++ idea
A gRPC or CORBA stub: an object whose methods are really network calls.''',
     '''## The idea in plain words
A service proxy is pleasant to code against, but every call is still a network request with all the usual failure modes. It is not on the FMS map; it is here as the RPC alternative to MSMQ between services.

## The five answers explained
- **Connection**: always TCP underneath. With **net.tcp**, a session can stay open across many calls. With the HTTP binding, each call is an HTTP request (connections are still reused).
- **Pattern: request and response as RPC.** The caller waits for the return value. Compare MSMQ (next), where the sender never waits.
- **Framing**: the HTTP binding uses HTTP's lengths. net.tcp has its own **framing protocol**: small records (preamble, sized envelopes, end) around each SOAP message.
- **Reliability**:
  - TCP delivers bytes.
  - If the service is slow or down, the call fails with a **timeout** (SendTimeout, 1 minute by default) or a **fault**.
  - After some errors the channel enters the **Faulted** state: every later call fails until you `Abort()` it and create a new proxy.
- **Port, who opens**: the service host listens (808 for net.tcp by default); the client connects.

## When it fits
When one service needs an immediate answer from another ("is this AGV free?"). For hand-offs where nobody needs to wait, a queue is simpler and survives restarts.''')

pair("msmq", "07", "MSMQ",
     "Into a queue: no network on one PC, TCP 1801 between",
     "One-way: the sender never waits, the reader takes it later",
     MS + ", Message Queuing (MSMQ)",
     [("Connection?", "None between the services. Between PCs, the queue managers keep TCP 1801 links."),
      ("Pattern", "Queue: one way. Each message goes to exactly one receiver, whenever it is ready."),
      ("Framing", "Whole messages. MSMQ stores and delivers each one as a unit."),
      ("Reliability", "Store and forward; recoverable messages survive reboots; transactions for exactly once."),
      ("Port, who opens", "TCP 1801 between PCs, opened by the sending queue manager. None on one PC.")],
     f'Seen in {NB}: same machine, the packet never leaves the PC (slide 7). More: <a href="{MSMQ}" target="_blank">MSMQ deck</a>.',
     '''## The idea in plain words
MSMQ is different from the protocols before it: the two services never talk to each other directly. The sender gives a message to the **queue manager** (the MSMQ Windows service), which stores it in a **queue**. Later, the receiver asks the queue manager for the next message. On one PC, no network is involved at all. Between PCs, the two queue managers move the message over **TCP port 1801**.

## The left half: the stack
- **Application, MSMQ message**: a **label**, a **body** (your data) and **properties** (priority, recoverable, time to live...).
- **Transport, TCP**: port 1801, but only when the queue is on another PC.
- **Network, IP** and **Link, Ethernet**: likewise, only between PCs.

## The right half: the messages
This sequence has three columns: sender, queue, receiver.
- **Send(order 17)**, **Send(order 18)**: the gateway drops two orders in the queue and carries on at once.
- Time passes; the dispatcher may be busy or restarting.
- **Receive()**: the dispatcher asks for the next message.
- **order 17**, then **order 18**: the queue hands them over, in order, one per receive.

## Key words
- **Queue manager**: the MSMQ service (`mqsvc.exe`) on each PC that stores and forwards messages.
- **Store and forward**: write the message locally first, send it on when the other side is reachable.
- **Recoverable**: written to disk, so it survives a reboot.

## Nearest C++ idea
A producer/consumer queue where the queue lives in another process and on disk.''',
     '''## The idea in plain words
MSMQ turns communication into a hand-off: the sender leaves a message and moves on; the receiver collects it when it can. That is why it suits work and logs between Windows services that start and stop independently.

## The five answers explained
- **Connection: none between the services.** They never connect to each other. Between PCs, the queue managers open and keep their own TCP connections on port 1801; your code does not see them.
- **Pattern: queue, one way.** The sender does not wait for the receiver. Each message goes to exactly one receiver, even if several read the same queue. If the sender needs an answer, the receiver must send one back on another queue.
- **Framing: whole messages.** You send an object; the receiver gets the same whole message. MSMQ handles any framing on the wire.
- **Reliability**:
  - **Store and forward**: messages wait while the receiver, or the other PC, is down.
  - **Recoverable** messages are on disk and survive reboots; the default **express** messages are in memory only.
  - **Transactional** queues give exactly-once hand-off.
- **Port, who opens**: TCP 1801 (plus some RPC ports for remote reads) between PCs, opened by the sending queue manager. On one PC, nothing goes through the network stack at all (networking basics slide 7 showed that even loopback traffic stays inside the PC; MSMQ on one PC skips sockets entirely).

## More detail
The MSMQ and Windows services deck covers queues, messages, transactions and store and forward step by step.''')

pair("mqtt", "08", "MQTT",
     "Publish to a broker; it copies to every subscriber",
     "Everyone connects to the broker; it fans out by topic",
     "OASIS MQTT Version 5.0; VDA 5050",
     [("Connection?", "Every client keeps one TCP connection to the broker. Nobody connects to anyone else."),
      ("Pattern", "Publish/subscribe. Publishing is one-way; a subscription is a push stream."),
      ("Framing", "Each MQTT packet has a fixed header with a remaining-length field."),
      ("Reliability", "TCP plus QoS 0, 1 or 2; retained messages; sessions; a last-will message."),
      ("Port, who opens", "TCP 1883, or 8883 with TLS, on the broker. All clients connect to it.")],
     f"Not in today's FMS map. It is the transport of VDA 5050, the standard FMS-to-AGV interface. Basics slide 22.",
     '''## The idea in plain words
MQTT is a small publish/subscribe protocol. Every program is a **client** that connects to one central **broker**. A client **publishes** messages to a **topic** (such as `agv/7/state`); other clients **subscribe** to topics; the broker sends each published message to every matching subscriber. Nobody talks to anybody directly.

## The left half: the stack
- **Application, MQTT**: small binary packets: CONNECT, PUBLISH, SUBSCRIBE, PUBACK and so on. A PUBLISH carries the topic name and the **payload** (often JSON).
- **TLS (optional)**: encryption on port 8883. Dashed, because plain 1883 is common on closed plant networks.
- **Transport, TCP**: one long-lived connection from each client to the broker.
- **Network, IP** and **Link**: AGVs on Wi-Fi, servers on Ethernet.

## The right half: the messages
- **SUBSCRIBE agv/+/state**: the FMS asks for every AGV's state. `+` matches one topic level.
- **PUBLISH agv/7/state**: AGV 7 sends its state to the broker.
- **PUBACK (QoS 1)**: the broker confirms it has the message.
- **Copy to subscribers** (red): the broker forwards it to the FMS and to anyone else subscribed (a dashboard, a logger).
- **Next PUBLISH**: one second later, the next state.

## Key words
- **Broker**: the server in the middle, such as Mosquitto, EMQX or HiveMQ.
- **Topic**: a `/`-separated name. Wildcards: `+` (one level), `#` (all remaining levels).
- **QoS (quality of service)**: 0 = at most once, 1 = at least once (may duplicate), 2 = exactly once.

## Nearest C++ idea
The observer pattern across machines, with the broker as the subject.''',
     '''## The idea in plain words
MQTT is brokered and one-to-many: publishers and subscribers never meet, and one published message can reach any number of subscribers. That makes it popular for fleets of devices reporting to servers.

## The five answers explained
- **Connection: every client to the broker.** AGVs, the FMS and dashboards all connect **out** to the broker, which helps with firewalls: devices never need to accept incoming connections. A **keep-alive** ping detects dead connections.
- **Pattern: publish/subscribe.** Publishing is **one-way**: the publisher does not know who, if anyone, receives it. A subscription turns into a **push** stream.
- **Framing**: each packet starts with a fixed header whose **remaining length** field says how many bytes follow, the usual answer to TCP being a stream (networking basics slide 15).
- **Reliability**:
  - **QoS 0** (at most once): fire and forget; fine for frequent state.
  - **QoS 1** (at least once): resent until acknowledged; may arrive twice, so handle duplicates.
  - **QoS 2** (exactly once): a four-step handshake; slower.
  - **Retained message**: the broker keeps the last message on a topic and gives it to new subscribers at once (a late dashboard still sees each AGV's latest state).
  - **Persistent session**: the broker queues QoS 1 and 2 messages for a client that is briefly offline.
  - **Last will**: a message the broker publishes if a client disappears, such as "AGV 7 offline".
- **Port, who opens**: TCP 1883 (8883 with TLS) on the broker; everyone else is a client.

## MQTT and MSMQ compared
Both are brokered. MSMQ is a **queue** (each message to one reader, stored on disk, Windows only). MQTT is **pub/sub** (a copy per subscriber, kept briefly, runs on anything from a microcontroller to a server).

## Where it fits for AGVs
**VDA 5050**, the German standard interface between a fleet manager and AGVs from different makers, runs on MQTT: the fleet manager publishes `order` and `instantActions` per AGV; each AGV publishes `state`, `visualization` and `connection`. Our FMS uses vendor UDP today; VDA 5050 would replace that link with MQTT.''')

pair("intra", "09", "In-process",
     "Threads pass objects through memory: only the top layer",
     "No connection, framing or port: just hand over a reference",
     MS + ", System.Threading.Channels",
     [("Connection?", "None. Both threads already share the same memory."),
      ("Pattern", "Hand-off through a queue (Channel), or a shared latest value (ConcurrentDictionary)."),
      ("Framing", "None needed: whole objects are passed by reference, nothing is turned into bytes."),
      ("Reliability", "Complete while the process runs; everything in memory is lost if it crashes."),
      ("Port, who opens", "None. Nothing listens, nothing connects.")],
     f"Compare {NB} slide 7: even a packet to the same machine goes through the network stack. In-process does not.",
     '''## The idea in plain words
When two parts of the FMS are threads in the same process, they do not need any network layer. One thread puts an object into a thread-safe container; another thread takes it out. No packet is built, no header is added, no port is used. Only the "application" idea is left: what the object means.

## The left half: the stack
- **Application, Channel<T>**: the objects themselves, such as an `Order` or a `Pose`, handed over through `Channel<T>` or stored in a `ConcurrentDictionary`.
- **Transport, network, link: not used** (dashed). There is nothing to address: both threads see the same memory.

## The right half: the messages
- **WriteAsync(order 17)**, **WriteAsync(order 18)**: the intake thread adds orders to the channel.
- The scheduler thread reads them in order with `ReadAllAsync`.
- **poses[7] = new pose**: the traffic thread replaces the latest pose of AGV 7 in a shared dictionary; any thread can read it.

## Key words
- **Thread**: a path of execution inside a process. All threads of a process share its memory.
- **Channel<T>**: an async, thread-safe queue in .NET.
- **ConcurrentDictionary**: a thread-safe dictionary, good for "latest value per key".
- **Reference**: passing the object's address, not a copy of its bytes.

## Nearest C++ idea
A `std::queue` guarded by a `std::mutex` and a `std::condition_variable`, or a lock-free queue between `std::thread`s.''',
     '''## The idea in plain words
In-process communication is the fastest and simplest kind, because there is no communication protocol at all, only shared memory. Its limits are the process itself: it ends where the process ends.

## The five answers explained
- **Connection: none.** Threads in one process share an address space, so there is nothing to connect.
- **Pattern**:
  - **Queue (Channel)** for hand-offs: each order is read once, in order.
  - **Shared latest value (ConcurrentDictionary)** for state that many threads read, such as the current pose of each AGV.
- **Framing: none.** Every network option in this deck must turn objects into bytes (**serialize**) and mark message ends. Here a reference to the object is handed over: microseconds, no copying.
- **Reliability: complete, then nothing.** While the process runs, nothing is lost. If it crashes, everything in memory is gone, so anything that must survive (accepted orders) should also be stored durably (MSMQ recoverable, or a database).
- **Port, who opens: none.** No firewall rules, no addresses.

## The catch: shared objects
The channel is thread-safe; the objects inside it are not. If two threads change the same `Order`, you get data races. Use immutable objects (C# `record`s) or give each piece of state one owner thread.

## Where it sits in the FMS
Inside the dispatcher: order intake, scheduler, traffic control, the AGV link's receive loop and the I/O polling loops all exchange data this way.''')

S["grid"] = rf'''<section>
<p class="eyebrow">Summary · who talks to whom</p>
<h2 class="title">Nine protocols on one grid: path down, fan-out across</h2>
<svg style="margin-top:28px"></svg>
{F("summary of slides 9 to 26")}
<aside>## The idea in plain words
This grid places every protocol by the two questions from the terms section: is there a middleman (rows), and how many receive one message (columns). It is the quickest way to pick a protocol for a new link.

## Reading the grid
- **Direct, one to one**: HTTPS, WCF, Modbus TCP, MC Protocol, UDP and WebSocket. The sender knows the receiver's address. Most FMS links live here.
- **Brokered, queue**: MSMQ. Many services drop messages in one queue; each message is taken by one reader (the logger, the dispatcher). The reader may be offline for a while.
- **Brokered, one to many**: MQTT. One AGV publishes its state once; every subscriber gets a copy.
- **No network**: in-process. Threads share memory inside one program.
- **UDP** can also broadcast or multicast (the dashed note), but our AGV link uses plain unicast.

## How to use it
- Need an answer right now from one device? Pick a direct request/response protocol.
- Need the message to survive while the receiver is down? Pick a queue.
- Need many listeners without the sender knowing them? Pick pub/sub.

## Key words
- **Decoupling**: the broker separates sender and receiver in space (no address needed), time (not both online) and sync (sender does not wait).</aside>
</section>'''

S["stacks"] = rf'''<section>
<p class="eyebrow">Comparison · layers</p>
<h2 class="title">Nine stacks: only the top layer really differs</h2>
<svg style="margin-top:40px"></svg>
{F("summary of slides 9 to 26")}
<aside>## The idea in plain words
Put all nine stacks side by side and a pattern jumps out: the bottom three rows are nearly identical. Eight of the nine protocols use IP on Ethernet or Wi-Fi, and all of those use TCP except the AGV link (UDP) and MC Protocol (either). The real differences are in the top row: what the messages look like and how the conversation goes.

## Reading the chart
- **Application row**: the protocol's own format. HTTPS and WebSocket add TLS here (drawn as "+TLS"); MQTT can too (port 8883 instead of 1883).
- **Transport row**: TCP almost everywhere. UDP only where the link needs speed and tolerates loss (AGVs), or where the PLC is set that way (MC Protocol).
- **Network row**: always IP when there is a network.
- **Link row**: Ethernet for wired equipment; Wi-Fi for the AGVs.
- **MSMQ** (starred): uses TCP/IP/Ethernet only between PCs.
- **In-process**: has only the top row.

## Why this is useful
- Problems in the bottom three rows (cable, Wi-Fi, IP address, firewall, port) look the same for every protocol, and the same tools find them (slide 30).
- Problems in the top row are protocol-specific: an HTTP status code, a Modbus exception code, an MC end code.
- Learning a new protocol means learning mostly its top row. The rest you already know from the networking basics deck.</aside>
</section>'''

S["compare"] = rf'''<section>
<p class="eyebrow">Summary · ID cards and answers</p>
<h2 class="title">All nine protocols in one table</h2>
<table class="tt" style="margin-top:24px;font-size:22px" data-compact="1"><tbody>
<tr><th></th><th>Path</th><th>Fan-out</th><th>Pattern</th><th>Transport</th><th>Port</th><th>Reliability</th></tr>
<tr><td style="white-space:nowrap">HTTPS</td><td class="s">Direct</td><td class="s">1 to 1</td><td class="s">Request/response</td><td class="s">TCP + TLS</td><td class="s">443</td><td class="s">TCP + status code</td></tr>
<tr><td style="white-space:nowrap">WCF proxy</td><td class="s">Direct</td><td class="s">1 to 1</td><td class="s">Request/response</td><td class="s">TCP</td><td class="s">808 or 443</td><td class="s">TCP + faults</td></tr>
<tr><td style="white-space:nowrap">Modbus TCP</td><td class="s">Direct</td><td class="s">1 to 1</td><td class="s">Request, polled</td><td class="s">TCP</td><td class="s">502</td><td class="s">TCP + transaction ID</td></tr>
<tr><td style="white-space:nowrap">MC Protocol</td><td class="s">Direct</td><td class="s">1 to 1</td><td class="s">Request, polled</td><td class="s">TCP or UDP</td><td class="s">Set in PLC</td><td class="s">TCP or our code</td></tr>
<tr class="hl"><td style="white-space:nowrap">UDP to AGVs</td><td>Direct</td><td>1 to 1</td><td>One-way, both ways</td><td>UDP</td><td>5000</td><td>Our code</td></tr>
<tr><td style="white-space:nowrap">WebSocket</td><td class="s">Direct</td><td class="s">1 to 1</td><td class="s">Streaming, push</td><td class="s">TCP + TLS</td><td class="s">443</td><td class="s">TCP, reconnect</td></tr>
<tr><td style="white-space:nowrap">MSMQ</td><td class="s">Brokered</td><td class="s">Queue</td><td class="s">One-way</td><td class="s">TCP between PCs</td><td class="s">1801</td><td class="s">Stored, forwarded</td></tr>
<tr><td style="white-space:nowrap">MQTT</td><td class="s">Brokered</td><td class="s">1 to many</td><td class="s">One-way, push</td><td class="s">TCP</td><td class="s">1883 / 8883</td><td class="s">TCP + QoS 0/1/2</td></tr>
<tr><td style="white-space:nowrap">In-process</td><td class="s">None</td><td class="s">Queue / shared</td><td class="s">Hand-off</td><td class="s">None</td><td class="s">None</td><td class="s">Until a crash</td></tr>
</tbody></table>
{F("summary of slides 9 to 26")}
<aside>## The idea in plain words
This table puts every protocol's ID card and its key answers in one place. The highlighted row is the AGV link, the only one where our own code must provide all the reliability.

## Patterns to notice
- **Path**: six of nine are direct. Only MSMQ and MQTT put a broker in the middle; in-process needs no network at all.
- **Fan-out**: everything direct is one to one. A queue (MSMQ) gives each message to one reader; pub/sub (MQTT) copies it to every subscriber.
- **Pattern**: Modbus and MC Protocol are the only ones where the FMS must poll, because the device cannot start a message. WebSocket, UDP and MQTT let data be pushed as it happens.
- **Transport**: TCP almost everywhere. UDP only for the AGV link (and MC Protocol if the PLC is set that way).
- **Port**: well-known defaults (443, 502, 808, 1801, 1883) except where we or the PLC choose (AGV port, MC port).
- **Reliability**: TCP does most of the work for most links. Each protocol adds its own way to report failure: a status code (HTTP), a fault (WCF), an exception code (Modbus), an end code (MC). Brokers add storage (MSMQ) or QoS levels (MQTT: 0 at most once, 1 at least once, 2 exactly once).

## How to use it
When you add a new link to the FMS, fill in a new row first. The empty or difficult cells show what your code must handle.</aside>
</section>'''

S["trouble"] = rf'''<section>
<p class="eyebrow">When a link fails</p>
<h2 class="title">Check from the bottom up: lower layers fail alike</h2>
<table class="tt" style="margin-top:28px;font-size:25px" data-compact="1"><tbody>
<tr><th>Layer</th><th>Question</th><th>Windows tool</th></tr>
<tr><td style="white-space:nowrap">Link</td><td class="s">Is the cable or Wi-Fi up, on the right network?</td><td class="m">ipconfig</td></tr>
<tr><td style="white-space:nowrap">Network</td><td class="s">Does the other machine answer at its IP?</td><td class="m">ping, tracert</td></tr>
<tr><td style="white-space:nowrap">Transport</td><td class="s">Is the TCP port open and listening? (Not testable for UDP)</td><td class="m">Test-NetConnection -Port</td></tr>
<tr class="hl"><td style="white-space:nowrap">Application</td><td>What did the protocol say? Status, exception or end code</td><td class="m">logs, Wireshark</td></tr>
</tbody></table>
{back(f"Same checklist as {NB} slide 24, applied to each protocol. UDP links need Wireshark or our own logs.")}
{F("networking basics, slides 23 and 24")}
<aside>## The idea in plain words
Because the bottom three layers are shared (slide 28), the first checks are the same for every link. Start at the bottom: if the cable is unplugged, no amount of Modbus debugging will help. Only when the lower layers are fine, look at the protocol's own error.

## Layer by layer
- **Link**: `ipconfig` shows whether the network card has an address on the expected network. For AGVs, check the Wi-Fi signal and access point.
- **Network**: `ping 192.168.20.10` checks that the machine answers. `tracert` shows the route through routers. Some devices block ping; then try the next step.
- **Transport**: `Test-NetConnection 192.168.20.10 -Port 502` (PowerShell) tells you whether a TCP connection to that port works. `netstat -ano` on the server shows which ports it is listening on. This does **not** work for UDP, because there is no connection to test: for the AGV link and MC Protocol in UDP mode, use **Wireshark** to see whether packets go out and come back, or our own logs.
- **Application**: each protocol reports its own failure:
  - HTTPS: a **status code** (401 unauthorized, 500 server error) or a TLS certificate error.
  - WebSocket: a **close code**, or the upgrade refused.
  - Modbus: an **exception code** in the reply, or no reply (timeout).
  - MC Protocol: a non-zero **end code**, or no reply if binary/ASCII or the port do not match.
  - WCF: a **fault**, or a Faulted channel.
  - MSMQ: messages stuck in an **outgoing queue** (other PC unreachable) or in the **dead-letter queue**.
  - MQTT: the **CONNACK return code** (bad credentials, refused) and the **broker's log**; a subscriber gets nothing if its topic filter does not match.
  - UDP to AGVs: missing **acks** or a heartbeat timeout in our logs.

## Try it
Pick one device on your network and run the four checks in order. Note which step first fails when you unplug its cable or stop its service.</aside>
</section>'''

S["sources"] = rf'''<section>
<p class="eyebrow">Sources</p>
<h2 class="title">Where to read more</h2>
<div class="links">
<a href="{NET}" target="_blank">Networking basics for AGV systems <span class="s">· part 1 of this series</span></a>
<a href="https://www.rfc-editor.org/rfc/rfc1122" target="_blank">RFC 1122, Requirements for Internet Hosts (the four layers) <span class="s">· IETF</span></a>
<a href="https://www.rfc-editor.org/rfc/rfc768" target="_blank">RFC 768, User Datagram Protocol <span class="s">· IETF</span></a>
<a href="https://www.modbus.org/specs.php" target="_blank">Modbus Messaging on TCP/IP Implementation Guide <span class="s">· modbus.org</span></a>
<a href="https://plc4x.apache.org/plc4x/latest/users/protocols/slmp.html" target="_blank">SLMP / MC Protocol frame overview <span class="s">· Apache PLC4X</span></a>
<a href="https://www.rfc-editor.org/rfc/rfc9110" target="_blank">RFC 9110, HTTP Semantics <span class="s">· IETF</span></a>
<a href="https://www.rfc-editor.org/rfc/rfc6455" target="_blank">RFC 6455, The WebSocket Protocol <span class="s">· IETF</span></a>
<a href="https://learn.microsoft.com/dotnet/framework/wcf/system-provided-bindings" target="_blank">WCF system-provided bindings <span class="s">· Microsoft Learn</span></a>
<a href="{MSMQ}" target="_blank">MSMQ and Windows services <span class="s">· deck in this series</span></a>
<a href="https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html" target="_blank">MQTT Version 5.0 <span class="s">· OASIS</span></a>
<a href="https://github.com/VDA5050/VDA5050" target="_blank">VDA 5050, AGV to master control over MQTT <span class="s">· VDA / VDMA</span></a>
<a href="https://learn.microsoft.com/dotnet/core/extensions/channels" target="_blank">System.Threading.Channels <span class="s">· Microsoft Learn</span></a>
</div>
{F("IETF; modbus.org; Apache PLC4X; Microsoft Learn; OASIS; VDA")}
<aside>## How to use these
- The RFCs are the official definitions. RFC 768 (UDP) is only three pages and worth reading once.
- The MQTT 5.0 standard is long; read the sections on PUBLISH, SUBSCRIBE and QoS. VDA 5050 shows MQTT topics used for AGVs.
- The Modbus TCP implementation guide explains the MBAP header and connection handling.
- For MC Protocol, Mitsubishi's MELSEC Communication Protocol reference manual (document SH-080008) is the full source; the PLC4X page is a short overview.
- Wireshark decodes HTTP, WebSocket and Modbus TCP, so you can see every layer of a real packet. For MC Protocol and our AGV format it shows the raw bytes under the UDP or TCP header.</aside>
</section>'''

for k, v in S.items():
    (D / f"{k}.html").write_text(v)
print(len(S))
