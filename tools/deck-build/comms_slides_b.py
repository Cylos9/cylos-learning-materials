"""Slides for the comms deck, second pass (2026-12-12): the FMS as Cylos described it.
Run after comms_slides.py; overrides cover, bigpic, msmq, msmq2, compare, sources and adds new slides."""
import pathlib, html
D = pathlib.Path(__file__).parent.parent / "comms" / "slides"
S = {}
def F(src): return f'<div class="footer"><span>Source: {src}</span><span>1 / 23</span></div>'
def C(code): return '<pre class="code sm">' + html.escape(code.strip("\n")) + '</pre>'
def stack(items):
    return '<div class="stack">' + "".join(
        f'<div class="item"><h3>{h}</h3><p class="desc">{t}</p></div>' for h, t in items) + '</div>'
MS = "Microsoft Learn"
MIT = "Mitsubishi Electric, MELSEC Communication Protocol reference manual"

S["cover"] = r'''<section class="cover">
<div class="cover-bar"></div>
<p class="eyebrow">Learning · AGV fleet management</p>
<h1 class="display">How the parts of an FMS talk</h1>
<p class="lead">UDP, HTTPS, WebSocket, MSMQ, Modbus, MC Protocol, in-process threads and service proxies: what each one is, how it behaves, and why each link in the FMS uses the one it does.</p>
<div class="spacer"></div>
<p class="meta">Cylos · December 2026 · Press N for detailed notes on every slide</p>
<aside>## What this deck is for
A fleet management system (FMS) talks to many things: the warehouse system above it, the AGVs on the floor, PLCs and I/O devices, a display, a database, and its own parts. Each of those links has different needs, so each uses a different way of communicating. This deck explains the ones used in a C# FMS made of several Windows services:
- **UDP**: small packets to and from each AGV.
- **HTTPS**: orders from the WMS.
- **WebSocket**: live data pushed to the display UI.
- **MSMQ**: work and log records passed between the Windows services; a logger service writes the logs to SQL.
- **Modbus**: other I/O, such as doors and signal lamps.
- **MC Protocol**: Mitsubishi MELSEC PLCs.
- **In-process**: C# threads inside one service sharing memory.
- **Service proxy**: a WCF-style RPC option, kept for comparison.

## How the deck is organized
- **Slide 2**: the map of what talks to what.
- **Slides 3 to 18**: two slides per option. The first is a drawing of how it works. The second has a short C# example and three points: what it is good at, what to watch out for, and its job in the FMS.
- **Slides 19 to 22**: rough speeds, a behaviour table, a table of why each link uses its option, and observations.

## How to use the notes
Each note starts with the idea in plain words, then explains the keywords on the slide, with the nearest C++ idea where there is one.</aside>
</section>'''

S["bigpic"] = rf'''<section>
<p class="eyebrow">The big picture</p>
<h2 class="title">What talks to what in the FMS, and over which protocol</h2>
<svg style="margin-top:32px"></svg>
{F("an example FMS layout; names are examples")}
<aside>## The idea in plain words
The FMS is a set of C# **Windows services** on one PC. Read the drawing from left to right.
- The **WMS** (warehouse management system) sends transport orders to the **order gateway** over **HTTPS**.
- The gateway passes each order to the **dispatcher** through an **MSMQ** queue.
- The dispatcher pushes live data (AGV positions, order states) to the **display UI** in a browser over a **WebSocket**.
- Every service sends log records to another MSMQ queue. A **logger** service takes them and writes them to the **SQL** database.
- The dispatcher talks to the **AGVs** over Wi-Fi with **UDP**, to simple **I/O devices** with **Modbus TCP**, and to Mitsubishi **PLCs** with **MC Protocol**.
- Inside the dispatcher, several **threads** (scheduler, traffic control, AGV link, I/O) share memory. That is **in-process** communication.

## Key words
- **Link**: any pair of parts that exchange messages. For each one ask: how fast, how reliable, how far, and who is on the other end.
- **Windows service**: a background program started by Windows (see the MSMQ deck).
- **PLC (programmable logic controller)**: an industrial computer wired to motors, switches and sensors. Here it runs lifts, conveyors or other equipment the AGVs work with.
- **I/O device**: a simpler box with inputs and outputs (a remote I/O module, a door controller, a signal lamp).

## Why not one option everywhere?
The needs differ by a factor of a thousand or more. Two threads swap data in microseconds. An AGV on Wi-Fi may take 20 ms and sometimes not answer. A Mitsubishi PLC speaks its own protocol. A browser needs a web standard. The WMS team expects HTTPS.

## Nearest C++ idea
A C++ system that uses a mutex-guarded queue between threads, sockets to other machines, and vendor libraries for hardware. Same idea, one tool per boundary.</aside>
</section>'''

S["ws"] = rf'''<section>
<p class="eyebrow">03 WebSocket · how it works</p>
<h2 class="title">One request opens a connection that stays open both ways</h2>
<svg style="margin-top:48px"></svg>
{F("IETF RFC 6455; " + MS + ", WebSockets in ASP.NET Core")}
<aside>## The idea in plain words
Plain HTTP is "ask, then answer", so a browser would have to keep asking "anything new?" to show moving AGVs. A **WebSocket** fixes that. The browser sends one special HTTP request asking to **upgrade** the connection. The server agrees, and from then on the same TCP connection stays open. Either side can send a message whenever it wants. The FMS can push each AGV position the moment it changes.

## The three steps
- **1 GET with `Upgrade: websocket`**: a normal HTTP request with extra headers that ask to switch protocols. In the browser this is just `new WebSocket("wss://fms:5001/live")`.
- **2 101 Switching Protocols**: the server's answer. After this, the connection no longer carries HTTP.
- **3 Messages both ways**: small text (usually JSON) or binary messages, called **frames**, in both directions, until one side closes it.

## Key words
- **wss://**: WebSocket over TLS, like https. `ws://` is unencrypted.
- **Full duplex**: both sides can send at the same time.
- **ASP.NET Core**: the .NET web framework. It can accept WebSockets directly (`app.UseWebSockets()`), or through **SignalR**, a library on top that adds reconnecting, groups and a typed API, and falls back to other methods when WebSockets are blocked.
- **In the dispatcher**: the web server can run inside the dispatcher service (ASP.NET Core can be hosted in a Windows service), or in a separate service that gets data from it.

## Nearest C++ idea
A TCP socket that both sides keep open and read in a loop, but started through HTTP so browsers and firewalls accept it. C++ libraries: Boost.Beast, websocketpp.</aside>
</section>'''

S["ws2"] = rf'''<section>
<p class="eyebrow">03 WebSocket · in practice</p>
<h2 class="title">The right tool for a live display, as long as you handle reconnects</h2>
<div class="cols2 code-left">
{C('''
// server: ASP.NET Core, push AGV poses
app.UseWebSockets();
app.Map("/live", async (HttpContext ctx) => {
    using var ws =
        await ctx.WebSockets.AcceptWebSocketAsync();
    await foreach (var p in poses.ReadAllAsync())
        await ws.SendAsync(Json(p),
            WebSocketMessageType.Text, true, default);
});

// browser (JavaScript)
const ws = new WebSocket("wss://fms:5001/live");
ws.onmessage = e => draw(JSON.parse(e.data));
''')}
{stack([("Good at", "Pushing many small updates to a browser with little delay and no polling. Works through normal web ports."),
        ("Watch out", "Connections drop: the page must reconnect and reload full state. A slow browser can fall behind; send latest values, not every change."),
        ("In the FMS", "The display UI: AGV positions, order states, alarms. Commands from the UI can go back over it, or over HTTPS.")])}
</div>
{F(MS + ", WebSockets in ASP.NET Core; SignalR")}
<aside>## The idea in plain words
A WebSocket is the standard way to give a browser a live view. The code is short. The real work is in what happens when the connection breaks or the browser is slow.

## The code, line by line
- `app.UseWebSockets()`: turns on WebSocket support in ASP.NET Core.
- `app.Map("/live", ...)`: runs this function for each browser that connects to `/live`.
- `AcceptWebSocketAsync()`: finishes the handshake (the 101 answer) and gives you the open connection.
- `await foreach (var p in poses.ReadAllAsync())`: waits for each new pose from a channel inside the process (slides 15 and 16) and sends it. A real server gives each browser its own channel, or uses SignalR, which does this for you.
- `SendAsync(..., Text, true, ...)`: sends one text message; `true` means "this is the whole message".
- In the browser, `onmessage` runs for each message; `draw` updates the map.

## Keywords in the three points
- **Reconnect**: Wi-Fi blips, laptop sleep and server restarts close the socket. The page should retry with a growing delay, then ask for a full **snapshot** before applying new updates.
- **Falling behind (back pressure)**: if the FMS sends 20 AGVs × 10 updates a second and a browser reads slowly, messages pile up. Sending only the latest pose per AGV, at a fixed rate such as 5 per second, keeps it bounded.
- **SignalR**: Microsoft's library on top of WebSockets. It handles reconnects, sends to groups of clients, and lets the server call named functions in the browser. The Web GUI deck uses it.
- "**(I guess)**" in the description: whether the UI really uses raw WebSockets or SignalR, the browser side looks the same.

## In the FMS
One WebSocket per open display. The dispatcher publishes state into an in-process channel; the web part reads it and pushes to each browser.</aside>
</section>'''

S["msmq"] = rf'''<section>
<p class="eyebrow">04 MSMQ · how it works</p>
<h2 class="title">Queues let services hand off work and logs without waiting</h2>
<svg style="margin-top:32px"></svg>
<div class="spacer"></div>
<p class="callout">Full detail: the deck <a href="../../40-windows/10-msmq-windows-services/deck.html" target="_blank">MSMQ and Windows services</a>.</p>
{F(MS + ", Message Queuing (MSMQ)")}
<aside>## The idea in plain words
MSMQ is a mailbox kept by Windows. A service drops a message in a named **queue**; another service takes it out later. They never call each other. In this FMS, MSMQ has two jobs:
- **Work between services**: the order gateway puts each accepted order in a queue; the dispatcher takes it when ready. If the dispatcher is restarting, orders wait.
- **Logging**: every service sends log records to a log queue and carries on at once. A **logger** service takes the records and writes them to the SQL database, usually many rows at a time.

## Why log through a queue instead of writing to SQL directly
- **Speed for the sender**: a queue send takes about a millisecond; an SQL insert can take longer and sometimes much longer. The dispatcher's threads should never wait for the database.
- **Survives outages**: if SQL Server is down or being backed up, records pile up in the queue (on disk, if recoverable) and are written later.
- **Batching**: the logger can insert 500 rows in one go, which is far cheaper for the database than 500 single inserts.
- **One writer**: only the logger knows the database tables, so services do not need SQL connection strings.

## Key words on this slide
- **Queue name** `.\private$\fms.log`: `.` = this PC, `private$` = a private queue, `fms.log` = the name (an example).
- **Receive()**: takes one message out; each message goes to exactly one receiver.
- **Recoverable**: written to disk before Send() returns, so it survives a reboot.

## Nearest C++ idea
A producer/consumer queue where the consumer is a separate process and the queue lives on disk. Logging libraries such as spdlog's async mode do the same inside one process.</aside>
</section>'''

S["msmq2"] = rf'''<section>
<p class="eyebrow">04 MSMQ · in practice</p>
<h2 class="title">Reliable hand-off between services, on a legacy base</h2>
<div class="cols2 code-left">
{C(r'''
// any service: send a log record, don't wait
var log = new MessageQueue(
    @".\private$\fms.log");
log.Send(new Message(new LogRecord(
    DateTime.UtcNow, "Dispatcher", "AGV 7 at N42")));

// logger service: insert in batches
var batch = new List<LogRecord>();
while (!ct.IsCancellationRequested) {
    var m = log.Receive(TimeSpan.FromSeconds(1));
    batch.Add((LogRecord)m.Body);
    if (batch.Count < 500) continue;
    BulkInsert(batch);   // e.g. SqlBulkCopy
    batch.Clear();
}
''')}
{stack([("Good at", "Decoupled services, messages that survive crashes and restarts, and fast fire-and-forget logging."),
        ("Watch out", "Windows only; no Microsoft API on modern .NET. Express messages vanish on reboot. A stopped logger fills the disk."),
        ("In the FMS", "Orders from gateway to dispatcher, and log records from every service to the logger and then SQL.")])}
</div>
{F(MS + ", System.Messaging; MSMQ.Messaging on NuGet")}
<aside>## The idea in plain words
MSMQ's strength is that work and logs are not lost and nobody waits. Its weaknesses are its age and that a queue nobody empties keeps growing.

## The code, line by line
- `new MessageQueue(@".\private$\fms.log")`: opens the log queue on this PC.
- `log.Send(new Message(...))`: puts one record in the queue and returns at once. The record is converted to bytes by a **formatter** (XML by default).
- `Receive(TimeSpan.FromSeconds(1))`: waits up to 1 second for a record. In real code a timeout throws `MessageQueueException`; catch it and flush the batch, so a quiet system still writes its last records.
- `BulkInsert(batch)`: writes many rows in one database call, for example with `SqlBulkCopy`.
- Simplified: the example skips error handling and the timeout flush.

## Keywords in the three points
- **No Microsoft API on modern .NET**: `System.Messaging` exists only on .NET Framework (4.8). On .NET 10 the options are the community port `MSMQ.Messaging`, or frameworks such as NServiceBus (see the MSMQ deck, slide 21).
- **Express vs recoverable**: by default messages are kept only in memory (express). Set `Recoverable = true`, or use a transactional queue, for orders.
- **Queue quota**: MSMQ has storage limits. If the logger stops, the log queue grows until it hits the limit, and then sends fail. Monitor queue length.
- **Poison message**: a message that always fails to process. Move it to a separate error queue so it does not block the rest.

## In the FMS
Two good uses. For orders, use recoverable or transactional messages. For logs, express may be acceptable if losing the last few seconds of logs on a crash is fine.</aside>
</section>'''

S["mc"] = rf'''<section>
<p class="eyebrow">06 MC Protocol · how it works</p>
<h2 class="title">The FMS reads and writes PLC memory by device name</h2>
<svg style="margin-top:40px"></svg>
{F(MIT + "; SLMP reference manual")}
<aside>## The idea in plain words
**MC Protocol** (MELSEC Communication Protocol) is how a PC talks to a Mitsubishi MELSEC PLC over Ethernet (or serial). The PC sends a request such as "read 10 words starting at D100"; the PLC answers with the values. It is the same idea as Modbus: the PC asks, the PLC answers. The difference is that MC Protocol uses Mitsubishi's own **device names** (D, M, X, Y and others) and its own message layout, so you address PLC memory exactly as the PLC programmer sees it.

## Key words on this slide
- **MC client**: the FMS. It opens a TCP connection (or sends UDP) to the PLC's Ethernet port.
- **Port set in the PLC**: unlike Modbus (always 502), the port number is chosen in the PLC's Ethernet settings (GX Works). Both sides must agree.
- **Batch read, command 0401**: read many consecutive devices in one request. **1401** is batch write. Others read random devices, or many blocks at once.
- **End code + data**: the answer starts with an end code: 0 means success; anything else is an error number from the PLC.
- **D (data register)**: a 16-bit word, used for numbers such as states, counts and positions.
- **M (internal relay)**: a bit inside the PLC program, used for flags such as "lift ready".
- **X, Y**: physical inputs and outputs (bits).

## Frames and SLMP
- **3E frame**: the most common message format for Q, L and iQ-R series PLCs. Older A-series use 1E; **4E** adds a serial number so replies can be matched when several requests are in flight.
- **Binary or ASCII**: the same frame can be sent as raw bytes (smaller, faster) or as ASCII text (easier to read in a network trace). The PLC setting decides.
- **SLMP (Seamless Message Protocol)**: the open, published version of MC Protocol, managed by the CC-Link Partner Association. A 3E-frame MC request is also a valid SLMP request.

## Nearest C++ idea
Reading and writing a remote process's memory by address, through a fixed binary message layout, like a hand-written `struct` sent over a socket.</aside>
</section>'''

S["mc2"] = rf'''<section>
<p class="eyebrow">06 MC Protocol · in practice</p>
<h2 class="title">Direct PLC access, but only for Mitsubishi</h2>
<div class="cols2 code-left">
{C('''
// 3E frame, binary: read D100..D109
byte[] req = {
  0x50, 0x00,             // subheader: request
  0x00, 0xFF, 0xFF, 0x03, 0x00, // route
  0x0C, 0x00,             // length: 12 bytes follow
  0x10, 0x00,             // timer: 16 x 250 ms
  0x01, 0x04, 0x00, 0x00, // command 0401, words
  0x64, 0x00, 0x00, 0xA8, // device 100, code D
  0x0A, 0x00 };           // 10 points
await stream.WriteAsync(req, ct);
// reply: D0 00 ... end code, then 10 words
''')}
{stack([("Good at", "Reading and writing PLC devices directly, by the names the PLC program uses. Many words in one request."),
        ("Watch out", "Mitsubishi only. No security by default. PLC settings must match (port, binary or ASCII, frame). The FMS polls."),
        ("In the FMS", "Lifts, conveyors and stations run by MELSEC PLCs: handshake bits and state words such as 'AGV may enter'.")])}
</div>
{F(MIT)}
<aside>## The idea in plain words
MC Protocol gives the FMS a direct line into a Mitsubishi PLC's memory. That is very convenient when the plant uses Mitsubishi PLCs, and useless with any other brand. The C# side is just bytes on a TCP socket; the hard part is agreeing with the PLC programmer on which device means what.

## The request, byte by byte (3E frame, binary)
- `50 00` **subheader**: "this is a 3E request". The reply starts with `D0 00`.
- `00 FF FF 03 00` **route**: network 0, PC 255, module I/O 03FF, station 0. This means "the PLC I am connected to". Different values reach PLCs behind it.
- `0C 00` **request data length**: 12 bytes follow (numbers are little endian: low byte first).
- `10 00` **monitoring timer**: how long the PLC may take, in 250 ms units. 16 = 4 seconds.
- `01 04` **command 0401** (batch read) and `00 00` **subcommand** (word units).
- `64 00 00` **head device number** 100, and `A8` **device code** for D.
- `0A 00` **number of points**: 10 words.
- **Reply**: subheader `D0 00`, the same route, a length, a 2-byte **end code** (0 = OK), then 10 words of data.

## Keywords in the three points
- **Handshake bits**: a typical AGV-to-station exchange. The AGV arrives; the FMS sets "AGV at station" (an M bit); the PLC sets "OK to transfer"; the FMS sets "transfer done"; the PLC clears its bit. Each step is a read or write.
- **No security**: anyone on the network can write PLC devices. Keep PLCs on a separate network. Newer PLCs can restrict which IP addresses may connect.
- **Libraries**: you can write the frames yourself, as here, or use a .NET library (several on NuGet support MC Protocol or SLMP).

## In the FMS
Wrap each PLC in one C# class with a polling task that reads a block of D and M devices every cycle and keeps the latest values. The scheduler asks that class; it never builds frames.</aside>
</section>'''

S["compare"] = rf'''<section>
<p class="eyebrow">Comparison · behaviour</p>
<h2 class="title">Side by side: delivery, order, speed and who starts</h2>
<table class="tt" style="margin-top:28px;font-size:24px" data-compact="1"><tbody>
<tr><th></th><th>Delivered?</th><th>In order?</th><th>Typical time</th><th>Who starts</th><th>Ties you to</th></tr>
<tr><td style="white-space:nowrap">UDP</td><td class="s">Maybe</td><td class="s">No</td><td class="s">0.1 ms wired</td><td class="s">Either side</td><td class="s">Nothing</td></tr>
<tr><td style="white-space:nowrap">HTTPS</td><td class="s">Yes, or an error</td><td class="s">Per request</td><td class="s">1 to 10 ms</td><td class="s">Client asks</td><td class="s">Nothing</td></tr>
<tr><td style="white-space:nowrap">WebSocket</td><td class="s">Yes, while open</td><td class="s">Yes</td><td class="s">Under 1 ms</td><td class="s">Either side</td><td class="s">Nothing</td></tr>
<tr><td style="white-space:nowrap">MSMQ</td><td class="s">Yes, can be on disk</td><td class="s">Yes, per queue</td><td class="s">1 to 10 ms</td><td class="s">Sender</td><td class="s">Windows</td></tr>
<tr><td style="white-space:nowrap">Modbus</td><td class="s">Yes, or a timeout</td><td class="s">One at a time</td><td class="s">Poll cycle</td><td class="s">FMS polls</td><td class="s">Nothing</td></tr>
<tr><td style="white-space:nowrap">MC Protocol</td><td class="s">Yes, or a timeout</td><td class="s">Per request</td><td class="s">Poll cycle</td><td class="s">FMS polls</td><td class="s">Mitsubishi</td></tr>
<tr><td style="white-space:nowrap">Service proxy</td><td class="s">Yes, or an error</td><td class="s">Per call</td><td class="s">About 1 ms</td><td class="s">Client calls</td><td class="s">.NET mostly</td></tr>
<tr class="hl"><td style="white-space:nowrap">In-process</td><td>Yes, while running</td><td>Yes, per channel</td><td>Microseconds</td><td>Either thread</td><td>One process</td></tr>
</tbody></table>
{F("summary of slides 3 to 18")}
<aside>## The idea in plain words
This table puts the behaviour of all eight options next to each other. Read a column to compare one property; read a row to recall one option.

## Column by column
- **Delivered?**
  - UDP: maybe. Nothing tells you if a packet was lost.
  - HTTPS, Modbus, MC Protocol, service proxy: the sender always learns the result: success, an error, or a timeout. After a timeout you do not know whether the other side acted, so retries must be safe.
  - WebSocket: TCP delivers everything while the connection is open; messages sent just before it breaks can be lost.
  - MSMQ: yes; recoverable messages survive restarts.
  - In-process: yes, as long as the process runs.
- **In order?** UDP can reorder. TCP-based options keep order on one connection. MSMQ keeps order per queue. A channel keeps order for one producer.
- **Typical time**: from the speed slide; orders of magnitude only. For Modbus and MC Protocol the polling cycle usually matters more than one request.
- **Who starts**: important for design. With polling protocols (Modbus, MC Protocol) the PLC or I/O module never starts a message, so the FMS only learns of a change at its next poll. With WebSocket and UDP either side can send at any time.
- **Ties you to**: MSMQ needs Windows. MC Protocol needs Mitsubishi PLCs. WCF proxies are mainly a .NET thing.

## The highlighted row
In-process is the fastest and simplest, but only inside one service. Everything else is for links that leave the process.</aside>
</section>'''

S["yours"] = rf'''<section>
<p class="eyebrow">Comparison · the FMS</p>
<h2 class="title">Why each link in the FMS uses the option it does</h2>
<table class="tt" style="margin-top:28px;font-size:24px" data-compact="1"><tbody>
<tr><th>Link</th><th>Option</th><th>Why it fits</th><th>Watch out for</th></tr>
<tr><td style="white-space:nowrap">WMS to FMS</td><td class="m">HTTPS</td><td class="s">Standard, secure, every WMS can call it</td><td class="s">Retries must not create an order twice</td></tr>
<tr><td style="white-space:nowrap">FMS to display UI</td><td class="m">WebSocket</td><td class="s">Pushes live positions, no polling</td><td class="s">Reconnects and slow browsers</td></tr>
<tr><td style="white-space:nowrap">Between services</td><td class="m">MSMQ</td><td class="s">Services restart alone; work waits</td><td class="s">Legacy on modern .NET</td></tr>
<tr><td style="white-space:nowrap">Logs to SQL</td><td class="m">MSMQ</td><td class="s">Services never wait for the database</td><td class="s">Queue grows if the logger stops</td></tr>
<tr><td style="white-space:nowrap">FMS to AGVs</td><td class="m">UDP</td><td class="s">Small, frequent, Wi-Fi friendly</td><td class="s">Acks, retries and timeouts are yours</td></tr>
<tr><td style="white-space:nowrap">FMS to I/O</td><td class="m">Modbus TCP</td><td class="s">Almost every I/O device speaks it</td><td class="s">Polling delay, address offsets</td></tr>
<tr><td style="white-space:nowrap">FMS to PLCs</td><td class="m">MC Protocol</td><td class="s">Direct access to MELSEC devices</td><td class="s">Vendor lock-in, PLC settings</td></tr>
<tr class="hl"><td style="white-space:nowrap">Inside a service</td><td class="m">In-process</td><td>Microseconds, no conversion</td><td>Shared state needs care</td></tr>
</tbody></table>
{F("an example FMS layout")}
<aside>## The idea in plain words
Each row is one link from the map on slide 2. The FMS picks a different option per link, and each choice is a common, sensible one for that kind of link. The last column is where problems usually show up, so it is a good checklist when reading or changing the code.

## Row by row
- **WMS to FMS, HTTPS**: the WMS is often another team's or vendor's system. HTTPS is what they expect. Make order creation **idempotent**: if the same WMS order ID arrives twice (after a timeout and retry), accept it once.
- **FMS to display UI, WebSocket**: a display needs changes as they happen. Plan for the connection dropping, and send the latest state rather than every change.
- **Between services, MSMQ**: each service can be stopped and updated alone. Orders should be recoverable or transactional.
- **Logs to SQL, MSMQ**: logging never slows down the dispatcher, and a database outage does not lose logs. Watch queue length.
- **FMS to AGVs, UDP**: right for frequent small messages over Wi-Fi, but only with a reliability layer: sequence numbers, acks, resends, and a heartbeat timeout per AGV.
- **FMS to I/O, Modbus TCP**: universal for simple I/O. Check every address against the device manual (0-based vs 1-based) and choose polling rates per device.
- **FMS to PLCs, MC Protocol**: the natural choice for Mitsubishi PLCs. Agree a fixed device map with the PLC programmer (which D and M devices mean what).
- **Inside a service, in-process**: threads share data through thread-safe queues and dictionaries. The risk is two threads changing the same object.

## Service proxy
Not in this map. It would be an alternative to MSMQ between services when one service needs an immediate answer from another.</aside>
</section>'''

S["observations"] = rf'''<section>
<p class="eyebrow">Observations</p>
<h2 class="title">The mix is sound; the risks sit in the reliability layers</h2>
<div class="cols3">
<div class="item"><h3>Each choice fits its link</h3><p class="desc">Standards at the edges, a queue between services, shared memory inside. This is the usual shape of an industrial FMS.</p><p class="kw">HTTPS · WebSocket · MSMQ · Modbus · MC</p></div>
<div class="item"><h3>Check the hand-made parts</h3><p class="desc">UDP acks and timeouts, polling rates for Modbus and MC, and the order of steps in PLC handshakes are where bugs hide.</p><p class="kw">sequence numbers · heartbeat · device map</p></div>
<div class="item"><h3>Plan for MSMQ's age</h3><p class="desc">It keeps working on Windows, but .NET 10 has no Microsoft API for it. A move would touch every service.</p><p class="kw">MSMQ.Messaging · outbox table · other brokers</p></div>
</div>
<div class="spacer"></div>
<p class="callout">For the learning FMS: keep the same split, and put each link behind one C# interface so the simulator can stand in.</p>
{F("A reading of the layout, for discussion")}
<aside>## The idea in plain words
Looking at the whole map, the choices are the ones most engineers would make for these links. The places that need the most care are not the protocols themselves but the code written on top of them.

## Each card
- **Each choice fits its link**: open standards (HTTPS, WebSocket) where other teams or browsers connect; a durable queue (MSMQ) between independently restartable services; industrial protocols (Modbus, MC Protocol) where the hardware dictates; shared memory inside a service where speed matters.
- **Check the hand-made parts**:
  - UDP has no reliability of its own, so the AGV link code must add **sequence numbers**, **acks**, **resends** and a **heartbeat** timeout per AGV.
  - Modbus and MC Protocol are polled, so the **polling rate** decides how quickly the FMS notices a door opening or a lift becoming ready.
  - PLC **handshakes** (set a bit, wait for an answer bit, clear it) fail in subtle ways if a step is skipped after a restart or timeout.
- **Plan for MSMQ's age**: MSMQ is still part of Windows, but Microsoft gives no API for it in modern .NET, so a service moved to .NET 10 needs the community port or a different queue. Common replacements: an **outbox table** in SQL (the sender writes a row; a worker reads and processes it), RabbitMQ, or MQTT.

## For the learning FMS
Use the same split. Give each outside link a small interface (`IAgvLink`, `IOrderSource`, `IPlc`, `IIoDevice`, `ILogSink`). The simulator then plugs in fake versions, and later a real UDP, Modbus or MC Protocol class can replace them without touching the scheduler.</aside>
</section>'''

S["sources"] = rf'''<section>
<p class="eyebrow">Sources</p>
<h2 class="title">Where to read more</h2>
<div class="links">
<a href="https://learn.microsoft.com/dotnet/api/system.net.sockets.udpclient" target="_blank">UdpClient class <span class="s">· Microsoft Learn</span></a>
<a href="https://learn.microsoft.com/aspnet/core/fundamentals/minimal-apis" target="_blank">Minimal APIs in ASP.NET Core <span class="s">· Microsoft Learn</span></a>
<a href="https://learn.microsoft.com/aspnet/core/fundamentals/websockets" target="_blank">WebSockets support in ASP.NET Core <span class="s">· Microsoft Learn</span></a>
<a href="https://www.rfc-editor.org/rfc/rfc6455" target="_blank">RFC 6455, The WebSocket Protocol <span class="s">· IETF</span></a>
<a href="../../40-windows/10-msmq-windows-services/deck.html" target="_blank">MSMQ and Windows services <span class="s">· our deck</span></a>
<a href="https://www.modbus.org/specs.php" target="_blank">Modbus specifications <span class="s">· modbus.org</span></a>
<a href="https://www.mitsubishielectric.com/fa/" target="_blank">MELSEC Communication Protocol reference manual (SH-080008) <span class="s">· Mitsubishi Electric FA</span></a>
<a href="https://plc4x.apache.org/plc4x/latest/users/protocols/slmp.html" target="_blank">SLMP protocol overview <span class="s">· Apache PLC4X</span></a>
<a href="https://learn.microsoft.com/dotnet/core/extensions/channels" target="_blank">System.Threading.Channels <span class="s">· Microsoft Learn</span></a>
<a href="https://dotnet.microsoft.com/platform/support/policy/wcf-client" target="_blank">WCF client support policy <span class="s">· dotnet.microsoft.com</span></a>
</div>
{F("Microsoft Learn; IETF; modbus.org; Mitsubishi Electric; Apache PLC4X")}
<aside>## How to use these
- Microsoft Learn pages cover the C# side of UDP, HTTPS, WebSockets and channels, with short runnable examples.
- The MELSEC Communication Protocol reference manual (Mitsubishi document SH-080008) lists every frame, command and device code. Download it from Mitsubishi Electric's FA site (free account may be needed).
- The Apache PLC4X SLMP page is a short readable overview of the frame layout.
- For MSMQ, read our own deck first.</aside>
</section>'''

for k, v in S.items():
    (D / f"{k}.html").write_text(v)
print(len(S))
