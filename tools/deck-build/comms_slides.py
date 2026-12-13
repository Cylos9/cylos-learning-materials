"""Slides for the FMS communication options deck."""
import pathlib, html
D = pathlib.Path(__file__).parent.parent / "comms" / "slides"
D.mkdir(parents=True, exist_ok=True)
S = {}
def F(src): return f'<div class="footer"><span>Source: {src}</span><span>1 / 19</span></div>'
def C(code): return '<pre class="code sm">' + html.escape(code.strip("\n")) + '</pre>'
def stack(items):
    return '<div class="stack">' + "".join(
        f'<div class="item"><h3>{h}</h3><p class="desc">{t}</p></div>' for h, t in items) + '</div>'
MS = "Microsoft Learn"

S["cover"] = r'''<section class="cover">
<div class="cover-bar"></div>
<p class="eyebrow">Learning · AGV fleet management</p>
<h1 class="display">Six ways for FMS parts to talk</h1>
<p class="lead">UDP sockets, HTTPS, service proxies, MSMQ, Modbus I/O and in-process channels: what each one is, how it behaves, and which link in an AGV fleet manager it suits.</p>
<div class="spacer"></div>
<p class="meta">Cylos · December 2026 · Press N for detailed notes on every slide</p>
<aside>## What this deck is for
A fleet management system (FMS) is not one program talking to one thing. It talks to the warehouse system above it, to the AGVs on the floor, to doors and chargers, and its own parts talk to each other. Each of those links has different needs, so each usually uses a different way of communicating.

This deck compares six options, all used from C#:
- **UDP socket**: small packets sent straight to each AGV, with no connection.
- **HTTPS**: web requests, encrypted.
- **Service proxy**: a WCF-style client object that makes a remote service look like a local object.
- **MSMQ**: Windows message queues.
- **I/O via Modbus**: reading and writing signals on a PLC.
- **Intra-process**: threads or tasks inside one program sharing memory, for example through `Channel<T>` or `ConcurrentQueue<T>`.

## How the deck is organized
- **Slide 2**: where each option sits in an FMS.
- **Slides 3 to 14**: one pair of slides per option. The first slide shows a drawing of how it works. The second shows a small C# example and three points: what it is good at, what to watch out for, and where it fits in an FMS.
- **Slides 15 to 18**: rough speeds, a comparison table, a fit table for FMS links, and suggested picks.

## How to use the notes
Each note starts with the idea in plain words, then explains the keywords on the slide, with the nearest C++ idea where there is one. MSMQ has its own deck, so its slides here are short and link to it.</aside>
</section>'''

S["bigpic"] = rf'''<section>
<p class="eyebrow">The big picture</p>
<h2 class="title">Each link in an FMS has different needs, so each can use a different option</h2>
<svg style="margin-top:40px"></svg>
{F("typical layout; names are examples")}
<aside>## The idea in plain words
This drawing is one plausible FMS on one Windows PC. Read it from left to right.
- The **WMS** (warehouse management system) sends transport orders to the FMS. That link usually uses **HTTPS** today, or a **WCF service proxy** in older .NET systems.
- Inside the FMS PC there are two **Windows services**. The order gateway accepts orders and puts them into an **MSMQ** queue. The dispatcher takes them out when it is ready.
- Inside the dispatcher process, several **tasks** (threads) work together. They pass data through memory: a `Channel` from order intake to the scheduler. This is **intra-process** communication.
- The dispatcher talks to the **AGVs** over Wi-Fi with a **UDP socket**.
- It opens doors and checks chargers through a **PLC**, using **Modbus**.

## Key words
- **Link**: any pair of parts that exchange messages. The question for each link: how fast, how reliable, how far, and who is on the other end.
- **PLC (programmable logic controller)**: a small industrial computer wired to motors, switches and sensors.
- **Windows service**: a background program started by Windows (see the MSMQ deck).

## Why not one option everywhere?
Because the needs differ by a factor of a thousand or more. Two threads can swap data in a microsecond. An AGV on Wi-Fi may take 20 ms and sometimes not answer at all. A PLC only understands its own simple protocol. A WMS from another company wants a standard, secure, documented interface.

## Nearest C++ idea
Like a C++ program that uses a `std::queue` with a mutex between threads, sockets to talk to other machines, and a vendor library to talk to hardware. Same idea, different tools per boundary.</aside>
</section>'''

S["udp"] = rf'''<section>
<p class="eyebrow">01 UDP socket · how it works</p>
<h2 class="title">UDP: small packets out to each AGV, status packets back</h2>
<svg style="margin-top:48px"></svg>
{F(MS + ", UdpClient and Socket classes")}
<aside>## The idea in plain words
The FMS has one C# class that owns a **UDP socket** (`UdpClient`). The scheduler hands it a command such as "AGV 7, go to node 42". The class turns that into a few bytes, adds a sequence number, and sends it as one **datagram** to the AGV's IP address over Wi-Fi. Each AGV sends status packets back to the same socket, many times a second.

## Key words on this slide
- **UDP (User Datagram Protocol)**: a way to send single packets over an IP network. There is no connection to open, and no guarantee the packet arrives.
- **AGV link class**: our own C# class (for example `UdpAgvLink`). It hides the socket from the rest of the FMS, and it is where sequence numbers, acks and timeouts live.
- **UdpClient**: the .NET class for a UDP socket. `SendAsync` sends one datagram to an address and port; `ReceiveAsync` waits for the next one from anyone. Underneath is `System.Net.Sockets.Socket`.
- **Port 5000**: the number that picks which program on a PC gets the packet. The FMS and each AGV agree on the ports. 5000 is just an example.
- **Datagram**: one self-contained packet. Each one is delivered whole or not at all, but may be lost, duplicated, or arrive out of order.
- **Command / status**: the FMS sends commands; each AGV sends status (position, battery, errors) every 100 ms or so. The status arrow is dashed because any single status packet may be lost.

## Why people use UDP for AGVs
- Very low overhead and no connection to keep alive. When Wi-Fi drops for a moment, there is no broken connection to rebuild: the next packet just gets through.
- Old news is useless: if a status packet is lost, the next one, 100 ms later, is newer anyway. TCP would hold back the new packet until the old one is resent.

## Nearest C++ idea
Exactly `socket(AF_INET, SOCK_DGRAM, 0)`, `sendto()` and `recvfrom()`. `UdpClient` is a thin wrapper over the same calls.</aside>
</section>'''

S["udp2"] = rf'''<section>
<p class="eyebrow">01 UDP socket · in practice</p>
<h2 class="title">Fast and simple on the wire, but reliability is your job</h2>
<div class="cols2 code-left">
{C('''
using var udp = new UdpClient(5000); // local port
var agv7 = new IPEndPoint(
    IPAddress.Parse("192.168.10.7"), 5000);

// send one command with a sequence number
byte[] msg = Encode(seq++, "GOTO N42");
await udp.SendAsync(msg, agv7, ct);

// receive loop: status from every AGV
while (!ct.IsCancellationRequested) {
    var r = await udp.ReceiveAsync(ct);
    OnStatus(r.RemoteEndPoint, r.Buffer);
}
''')}
{stack([("Good at", "Small, frequent messages to many vehicles with little delay. A lost status is replaced by the next one."),
        ("Watch out", "No delivery, order or duplicate guarantees, and no sign that a vehicle has gone. You build acks, retries and timeouts."),
        ("In the FMS", "The AGV link, when the vehicle protocol is UDP. Keep it in one class so the scheduler never sees packets.")])}
</div>
{F(MS + ", UdpClient; Socket")}
<aside>## The idea in plain words
UDP gives you speed and simplicity, and nothing else. Everything that makes communication dependable (knowing a command arrived, ignoring a duplicate, noticing a vehicle went silent) must be built on top, in our own C# code.

## The code, line by line
- `new UdpClient(5000)`: opens a UDP socket on local port 5000. One socket can talk to all AGVs.
- `IPEndPoint`: an IP address plus a port, here AGV 7.
- `Encode(seq++, ...)`: our own message format. A **sequence number** lets the receiver spot lost, repeated or late packets.
- `SendAsync(msg, agv7, ct)`: sends one datagram. It returns as soon as the packet is handed to the network card; it does not mean the AGV got it.
- `ReceiveAsync(ct)`: waits for the next datagram from anyone. `RemoteEndPoint` says which AGV sent it. `ct` (a cancellation token) stops the loop at shutdown.

## Keywords in the three points
- **Ack (acknowledgement)**: the AGV replies "got command 1234". If no ack comes within a **timeout**, the FMS resends. Because a resend can arrive twice, the AGV must ignore a sequence number it has already seen (**idempotent** handling).
- **Heartbeat**: if no status arrives from an AGV for, say, 1 second, treat it as lost and stop routing others through its reserved nodes until it is back.
- **Packet size**: keep each message small (well under about 1400 bytes) so it fits in one network frame and is not split.
- **One receive loop**: only one task should read from the socket. It hands each status to the rest of the FMS through a channel (slides 15 and 16).

## For our FMS
Put the UDP code behind an interface such as `IAgvLink` (`SendRoute`, `StatusReceived`). The simulator can then use a fake link with no network, and a later switch to another protocol (for example VDA 5050 over MQTT) changes only that one class.</aside>
</section>'''

S["https"] = rf'''<section>
<p class="eyebrow">02 HTTPS · how it works</p>
<h2 class="title">A client asks, the server answers, and every answer says what happened</h2>
<svg style="margin-top:56px"></svg>
{F(MS + ", HttpClient and ASP.NET Core minimal APIs")}
<aside>## The idea in plain words
HTTPS is the protocol of the web. A **client** sends a **request** (a verb such as POST, a path such as `/orders`, and usually a JSON body). The **server** sends back a **response** with a **status code** (201 Created, 400 Bad Request, 500 Server Error) and maybe a body. The S means the whole exchange is encrypted with **TLS**.

## Key words on this slide
- **POST /orders**: "create something under /orders". GET reads, PUT replaces, DELETE removes. This style of API, built around resources and verbs, is called **REST**.
- **JSON**: the text format for the data, for example `{{"id":17,"from":"A3","to":"B9","priority":2}}`.
- **201 Created**: success, and a new order exists. The client always gets some answer, or a timeout, so it always knows whether to retry.
- **HttpClient**: the .NET class for sending requests. Create one and reuse it; creating one per request wastes connections.
- **ASP.NET Core / Kestrel**: the .NET web framework and its built-in web server. A minimal API maps a path to a C# function in one line.
- **TLS**: encryption and server identity (a certificate). TCP underneath makes sure bytes arrive complete and in order.

## Why HTTPS for the WMS link
The WMS is often another company's product. HTTPS is understood by every language and tool, passes through firewalls, can be secured with certificates and API keys, and can be tested with a browser or `curl`. OpenAPI (Swagger) can describe the interface so both sides agree on it.

## Nearest C++ idea
Like calling a library such as libcurl or cpp-httplib: build a request, get back a status and body.</aside>
</section>'''

S["https2"] = rf'''<section>
<p class="eyebrow">02 HTTPS · in practice</p>
<h2 class="title">The standard way to connect to systems you do not own</h2>
<div class="cols2 code-left">
{C('''
// client side (e.g. FMS calling the WMS)
var http = new HttpClient {
    BaseAddress = new("https://fms:5001") };
var res = await http.PostAsJsonAsync("/orders", o);
res.EnsureSuccessStatusCode();

// server side (FMS, ASP.NET Core)
app.MapPost("/orders", (Order o, OrderBook b) => {
    b.Add(o);
    return Results.Created($"/orders/{o.Id}", o);
});
''')}
{stack([("Good at", "Open, well-known interface with security, tooling and clear success or error for every call."),
        ("Watch out", "Each request costs milliseconds. The server cannot push to the client without polling or WebSockets."),
        ("In the FMS", "Orders from the WMS. Too slow and chatty for AGV control loops or a live display.")])}
</div>
{F(MS + ", HttpClient; ASP.NET Core minimal APIs")}
<aside>## The idea in plain words
HTTPS is the default choice whenever two different systems, often from different companies, must agree on an interface. It is not the fastest option, but it is the one everybody understands.

## The code, line by line
- `new HttpClient {{ BaseAddress = ... }}`: one client for one server, reused for all requests.
- `PostAsJsonAsync("/orders", o)`: turns `o` into JSON and sends it. `await` frees the thread while waiting.
- `EnsureSuccessStatusCode()`: throws if the status is not 2xx, so errors are never silently ignored.
- `app.MapPost(...)`: on the server, runs this function for every POST to `/orders`. ASP.NET Core reads the JSON into an `Order` and gets the `OrderBook` from dependency injection.
- `Results.Created(...)`: answers 201 with the new order's address.

## Keywords in the three points
- **Polling**: the client asks again and again ("any news?"). Simple but wasteful.
- **WebSockets / Server-Sent Events / SignalR**: ways for the server to push updates to a client over a long-lived connection. The web GUI deck uses SignalR to push AGV positions to the browser.
- **Idempotency**: if the WMS retries an order after a timeout, the FMS must not create it twice. Common fix: the WMS sends its own order ID, and the FMS ignores an ID it already has.
- **HTTP/2 and HTTP/3**: newer versions that reuse one connection for many requests and cut delay. .NET supports both.

## For our FMS
Use HTTPS (REST + JSON) for the WMS interface and for the GUI's commands. For pushing live AGV positions to the GUI, use SignalR on top of the same server.</aside>
</section>'''

S["proxy"] = rf'''<section>
<p class="eyebrow">08 Service proxy · how it works</p>
<h2 class="title">A proxy makes a remote service look like a local object</h2>
<svg style="margin-top:40px"></svg>
<div class="spacer"></div>
<p class="callout">Read here as a WCF client proxy. gRPC clients work the same way.</p>
{F(MS + ", WCF client; CoreWCF project")}
<aside>## The idea in plain words
"serviceProxy" is read here as a **WCF client proxy**, the most common meaning in C# systems. If your system means something else, the slide can be redone.

With a service proxy you do not think about messages at all. You call `proxy.CreateOrder(order)` as if the service were an object in your own program. Behind the scenes the proxy packs the call into a message, sends it, waits for the reply message and unpacks the return value. This is called **RPC (remote procedure call)**.

## Key words on this slide
- **Service contract**: a C# interface marked `[ServiceContract]`, with methods marked `[OperationContract]`. Both sides agree on it. It can also be published as **WSDL**, an XML description from which other languages generate their own proxy.
- **Proxy**: the client object. Generated by "Add Service Reference" or `dotnet-svcutil`, or created at run time with `ChannelFactory<IOrderService>`.
- **SOAP**: the XML message format WCF uses by default. The **binding** decides how it travels: `BasicHttpBinding` (SOAP over HTTP), `NetTcpBinding` (binary over TCP, faster, .NET only), `NetNamedPipeBinding` (same PC only).
- **Service host**: the server side that listens, unpacks messages and calls your **service class**, which implements the interface.
- **WCF and CoreWCF**: WCF is the .NET Framework technology. On modern .NET, the **client** side is supported by Microsoft (System.ServiceModel packages); the **server** side lives on as **CoreWCF**, a community project that Microsoft supports.

## Nearest C++ idea
A CORBA or gRPC stub, or DCOM: an object whose methods are really network calls.</aside>
</section>'''

S["proxy2"] = rf'''<section>
<p class="eyebrow">08 Service proxy · in practice</p>
<h2 class="title">Easy to call, but every call can be slow, fail, or time out</h2>
<div class="cols2 code-left">
{C('''
[ServiceContract]
public interface IOrderService {
    [OperationContract]
    int CreateOrder(OrderDto o);
}

// client: build a proxy at run time
var f = new ChannelFactory<IOrderService>(
    new NetTcpBinding(), "net.tcp://fms:8090/orders");
IOrderService proxy = f.CreateChannel();
int id = proxy.CreateOrder(dto); // looks local
''')}
{stack([("Good at", "Typed calls with return values and errors, and little code to write between .NET programs."),
        ("Watch out", "Hides the network: timeouts, faulted channels and version changes. New projects mostly use gRPC or HTTPS."),
        ("In the FMS", "Not on the map. An option when one service needs an immediate answer from another.")])}
</div>
{F(MS + ", WCF client support policy; CoreWCF")}
<aside>## The idea in plain words
A proxy is pleasant to use: a method call with types checked by the compiler. The danger is that it looks like a normal call, so code forgets that it can take seconds, throw network errors, or leave the proxy unusable.

## The code, line by line
- `[ServiceContract]` / `[OperationContract]`: attributes that mark the interface and its methods as remotely callable.
- `ChannelFactory<IOrderService>`: builds proxies for this interface. `NetTcpBinding` picks fast binary messages over TCP. The address `net.tcp://fms:8090/orders` says where the service host listens.
- `CreateChannel()`: returns an object that implements `IOrderService`. Each method call becomes a message.

## Keywords in the three points
- **Timeout**: each binding has `SendTimeout` (1 minute by default). A stuck service blocks the caller that long unless you shorten it.
- **Faulted channel**: after certain errors, a WCF channel goes to the Faulted state and every later call fails. You must `Abort()` it and create a new one. This is a classic source of bugs.
- **Versioning**: adding or renaming a method or field must be done carefully so old clients keep working.
- **gRPC**: the modern RPC choice in .NET. Contracts are written in `.proto` files, messages are compact binary over HTTP/2, and clients exist for most languages.

## For our FMS
If the WMS you connect to only offers a WCF/SOAP service, a generated proxy is the quickest way in. For our own new interfaces, use HTTPS (or gRPC if both sides are ours and need speed).</aside>
</section>'''

S["msmq"] = rf'''<section>
<p class="eyebrow">04 MSMQ · how it works</p>
<h2 class="title">A queue on disk lets two programs work at different times</h2>
<svg style="margin-top:56px"></svg>
<div class="spacer"></div>
<p class="callout">Full detail: the deck <a href="../../40-windows/10-msmq-windows-services/deck.html" target="_blank">MSMQ and Windows services</a>.</p>
{F(MS + ", Message Queuing (MSMQ)")}
<aside>## The idea in plain words
MSMQ is a mailbox kept by Windows. One program drops a message in a named **queue**; another takes it out later. The two never call each other. If the receiver is stopped, crashed or busy, messages simply wait, and with **recoverable** messages they wait on disk and survive a reboot.

## Key words on this slide
- **Queue**: a named list of messages, such as `.\private$\agv.orders` (`.` = this PC, `private$` = a private queue).
- **Send() / Receive()**: put one message in, take one message out. Each message goes to exactly one receiver.
- **Kept on disk**: a recoverable message is written to disk before `Send()` returns, so it is not lost if the PC restarts.
- **Same PC or another PC**: to another PC, MSMQ stores the message locally first and forwards it when the network allows (store and forward).

## Where to read more
The separate MSMQ deck explains queue names, message properties, transactions, how store and forward works underneath, the .NET versions that can use it, and how MSMQ compares with MQTT and ROS 2. This deck only places it next to the other five options.

## Nearest C++ idea
A thread-safe producer/consumer queue, except the two ends are separate processes, possibly on separate PCs, and the queue lives on disk.</aside>
</section>'''

S["msmq2"] = rf'''<section>
<p class="eyebrow">04 MSMQ · in practice</p>
<h2 class="title">Reliable hand-off between services, but legacy technology</h2>
<div class="cols2 code-left">
{C(r'''
// .NET Framework 4.8: System.Messaging
// (.NET 10: community port MSMQ.Messaging)
using var q = new MessageQueue(
    @".\private$\agv.orders");
q.Send(new Message(order) {
    Recoverable = true });

var m = q.Receive(TimeSpan.FromSeconds(5));
var next = (Order)m.Body;
''')}
{stack([("Good at", "Messages survive crashes and restarts, sender and receiver are decoupled, and transactions give exactly-once hand-off."),
        ("Watch out", "Windows only. No Microsoft API in modern .NET. Disk writes add milliseconds. Not for real-time control."),
        ("In an FMS", "Order hand-off between Windows services in existing systems. For new work, consider a database table or another broker.")])}
</div>
{F(MS + ", System.Messaging; MSMQ.Messaging on NuGet")}
<aside>## The idea in plain words
MSMQ's strength is that work is not lost: an order accepted by one service will reach the next one, even across a crash. Its weakness is that it is old, Windows only, and not directly supported by modern .NET.

## The code, line by line
- `new MessageQueue(@".\private$\agv.orders")`: opens an existing private queue on this PC.
- `Recoverable = true`: write the message to disk, so it survives a restart. The default is express (memory only).
- `Receive(TimeSpan.FromSeconds(5))`: waits up to 5 seconds for a message, otherwise throws.
- `(Order)m.Body`: the formatter turns the stored bytes back into an object.

## Keywords in the three points
- **Transactions**: with a transactional queue, a receive and the work done with it can commit or roll back together, so a message is processed exactly once.
- **No Microsoft API in modern .NET**: `System.Messaging` exists only on .NET Framework. On .NET 10 you need the community port `MSMQ.Messaging`, or a framework such as CoreWCF.MSMQ or NServiceBus (MSMQ deck, slide 21).
- **Alternatives**: a database "outbox" table, RabbitMQ, or MQTT give similar decoupling with current support.

## For our FMS
If we must fit into a Windows system that already uses MSMQ, use it at that boundary. Inside our new FMS, a single process with channels (slide 13) is simpler, and a database gives durability when we need it.</aside>
</section>'''

S["modbus"] = rf'''<section>
<p class="eyebrow">05 I/O via Modbus · how it works</p>
<h2 class="title">The FMS reads and writes numbered I/O signals</h2>
<svg style="margin-top:48px"></svg>
{F("Modbus Organization, Modbus Application Protocol v1.1b3")}
<aside>## The idea in plain words
Modbus is a very simple industrial protocol from 1979 that nearly every PLC, drive and sensor box understands. A device exposes numbered **signals**: on/off bits and 16-bit numbers. The FMS reads or writes them by number. "Set coil 10 to on" might open door 3; "read input 0" tells whether it is open. What each number means is written in the device's documentation (a **register map**), not in the protocol.

## Key words on this slide
- **Modbus client / server**: the client (the FMS) asks; the server (the PLC) answers. Older documents say **master / slave**. The PLC never starts a conversation.
- **Coil**: a single on/off output the client can write (open door, start charging).
- **Discrete input**: a single on/off input the client can only read (door is open, beam broken).
- **Holding register**: a 16-bit number the client can read and write (a setpoint, a current value). **Input registers** are read-only numbers.
- **TCP port 502**: Modbus TCP runs over Ethernet. Each request carries a **unit identifier** to pick a device behind a gateway.
- **Modbus RTU**: the same requests over a serial line (RS-485 or RS-232), on a Windows **COM port**. Only one request at a time on the wire.
- **Polling**: because the PLC cannot notify, the FMS asks again on a fixed cycle, such as every 100 ms.

## Nearest C++ idea
Reading and writing memory-mapped hardware registers, except each read is a network round trip.</aside>
</section>'''

S["modbus2"] = rf'''<section>
<p class="eyebrow">05 I/O via Modbus · in practice</p>
<h2 class="title">Simple and universal for hardware, but you poll and you map every number</h2>
<div class="cols2 code-left">
{C('''
// FluentModbus (NuGet), Modbus TCP
var plc = new ModbusTcpClient();
plc.Connect(IPAddress.Parse("192.168.20.5"));

// open door 3: coil 10 on unit 1
plc.WriteSingleCoil(1, 10, true);

// read 16 door sensors (discrete inputs)
var doors = plc.ReadDiscreteInputs(1, 0, 16);
// charger current (holding register 100)
short amps = plc.ReadHoldingRegisters<short>(1, 100, 1)[0];
''')}
{stack([("Good at", "Talking to doors, chargers, lifts, conveyors and sensors from almost any vendor. Tiny, fast and predictable."),
        ("Watch out", "No security, no events, no meaning in the data. Polling adds delay; byte order and address offsets cause bugs."),
        ("In the FMS", "Doors, signal lamps, sensors and other simple I/O. Keep it on a separate, closed network.")])}
</div>
{F("FluentModbus on NuGet; Modbus Organization specification")}
<aside>## The idea in plain words
Modbus is how a software system pushes buttons and reads switches on factory equipment. It is easy to start with, but you carry all the meaning yourself: which number is which door, what units a register uses, and how often to check.

## The code, line by line
- `ModbusTcpClient` and `Connect(...)`: from the open-source **FluentModbus** library (NuGet). It connects to port 502 by default. **NModbus** is another common library.
- `WriteSingleCoil(1, 10, true)`: unit 1, coil 10, on.
- `ReadDiscreteInputs(1, 0, 16)`: 16 on/off inputs starting at 0, returned packed into bytes (8 bits per byte).
- `ReadHoldingRegisters<short>(1, 100, 1)`: one 16-bit register at address 100, read as a signed number.

## Keywords in the three points
- **No security**: anyone on the network can write a coil. That is why Modbus networks are kept separate from office networks.
- **Byte order**: 32-bit values span two registers, and vendors disagree on which comes first. FluentModbus lets you choose the endianness.
- **Address offsets**: documents may say "40101" for holding register 100 (the 4xxxx prefix and a 1-based count). Off-by-one errors are common.
- **Handover station**: a conveyor or stand where an AGV drops or picks a load. The FMS and the station exchange "ready" and "done" signals, often over Modbus.

## For our FMS
Wrap each device in a small C# class (`Door`, `Charger`) with a polling task that keeps its latest state. The scheduler asks the class, never the PLC directly. A simulated `Door` can then stand in during tests.</aside>
</section>'''

S["intra"] = rf'''<section>
<p class="eyebrow">07 Intra-process · how it works</p>
<h2 class="title">Inside one program, tasks hand each other data through shared memory</h2>
<svg style="margin-top:48px"></svg>
{F(MS + ", System.Threading.Channels; concurrent collections")}
<aside>## The idea in plain words
When two parts of the FMS live in the same process, they do not need a network or a protocol at all. They share memory. One **task** puts an object into a thread-safe container; another task takes it out. Nothing is copied or converted: only a reference to the object is handed over. That makes it thousands of times faster than any other option in this deck.

## Key words on this slide
- **Task / thread**: a piece of code running at the same time as others. In .NET you usually start a `Task`, and the thread pool runs it on some thread.
- **Producer / consumer**: one side makes items, the other uses them. The queue in the middle lets them run at different speeds.
- **Channel<T>** (`System.Threading.Channels`): an async producer/consumer queue. `WriteAsync` adds; `ReadAllAsync` gives each item to the consumer as it arrives. A **bounded** channel makes the producer wait when it is full (back pressure).
- **ConcurrentDictionary<K,V>**: a thread-safe dictionary. Good for "latest value per key", such as the newest pose of each AGV.
- **ConcurrentQueue<T>**: a simple thread-safe queue with `Enqueue` and `TryDequeue`, but no waiting. Channels add the waiting.

## Nearest C++ idea
`std::queue` guarded by a `std::mutex` and a `std::condition_variable`, or a lock-free queue. `Channel<T>` is that, already written and tested, with async waiting.</aside>
</section>'''

S["intra2"] = rf'''<section>
<p class="eyebrow">07 Intra-process · in practice</p>
<h2 class="title">The fastest option, but it ends where the process ends</h2>
<div class="cols2 code-left">
{C('''
var ch = Channel.CreateBounded<Order>(1000);

// producer: order intake task
await ch.Writer.WriteAsync(order, ct);

// consumer: scheduler task
await foreach (var o in ch.Reader.ReadAllAsync(ct))
    scheduler.Assign(o);

// latest pose per AGV, many readers
var poses = new ConcurrentDictionary<int, Pose>();
poses[agvId] = pose;
''')}
{stack([("Good at", "Microsecond hand-offs, no serializing, full type safety. Simple to test: no network, no setup."),
        ("Watch out", "Gone when the process stops. Shared objects need care: change them only on one task, or copy them."),
        ("In the FMS", "Between threads in one service: order intake, scheduler, traffic control, AGV links, GUI updates.")])}
</div>
{F(MS + ", Channels; ConcurrentDictionary")}
<aside>## The idea in plain words
Inside one process is the best place for parts that must talk often and fast, like the scheduler and traffic control. The price: if the process crashes, whatever is in memory is lost, so anything that must survive (accepted orders) should also be saved somewhere durable.

## The code, line by line
- `Channel.CreateBounded<Order>(1000)`: a queue that holds up to 1000 orders. When full, `WriteAsync` waits instead of using unlimited memory.
- `WriteAsync(order, ct)`: adds one order; `ct` is a cancellation token so shutdown can stop the wait.
- `await foreach (... ReadAllAsync(ct))`: loops forever, waking up only when an order arrives. No busy waiting, no sleep loops.
- `poses[agvId] = pose`: replaces the latest pose for that AGV. Readers on other threads always see a whole value, never half of one.

## Keywords in the three points
- **Serializing**: turning an object into bytes (JSON, binary) to send it. Every other option in this deck needs it; in-process does not.
- **Shared objects**: the channel is thread-safe, but the `Order` inside it is not. If two tasks change the same object, you get data races. Use **immutable** objects (C# `record` types) or give each object one owner.
- **Single writer**: a simple rule that removes most locking: only one task ever changes a given piece of state; others read copies.

## For our FMS
This matches the simulator design: one process, a tick loop, modules exchanging data through channels and snapshots. Use one of the other options only where a link leaves the process.</aside>
</section>'''

S["ladder"] = rf'''<section>
<p class="eyebrow">Comparison · speed</p>
<h2 class="title">Rough time per message: each column is ten times slower</h2>
<svg style="margin-top:40px"></svg>
{F("orders of magnitude on a local network, not measurements")}
<aside>## The idea in plain words
This drawing sorts the options by how long one message typically takes on a local network. The point is the size of the steps: about ten times per column. Do not quote these as exact numbers; they depend on hardware, message size, load and settings.

## Why each one sits where it does
- **In-process**: handing over a reference between tasks takes well under a microsecond to a few microseconds, mostly the cost of waking the consumer.
- **UDP on a wired network**: one packet, no handshake, typically a fraction of a millisecond.
- **MSMQ on the same PC (express)** and **WCF net.tcp**: a local round trip through the OS, around a millisecond.
- **HTTPS request**: a few milliseconds per request on a reused connection; the first request also pays for the TCP and TLS handshakes.
- **Modbus TCP read**: a request and reply plus the PLC's own scan time, often a few milliseconds.
- **MSMQ recoverable**: the disk write adds time.
- **WebSocket message**: once the connection is open, one small message on a LAN takes well under a millisecond.
- **MC Protocol read**: like Modbus, a request and reply plus the PLC scan time.
- **Batched SQL log write**: the logger waits to collect a batch, so a log row reaches SQL tens of milliseconds or more after it was sent. That is fine for logs.
- **Wi-Fi to an AGV**: often 5 to 50 ms, with occasional spikes and drops when the vehicle roams between access points.
- **Polling cycle**: if Modbus or MC Protocol devices are read every 100 ms, a change is seen up to 100 ms late, whatever the protocol speed.

## Key words
- **Latency**: time for one message to arrive. Different from **throughput**, how many messages per second fit through.
- **Round trip**: there and back, for request/reply options.

## For our FMS
Traffic control works on AGV time scales (hundreds of milliseconds per node). So Wi-Fi delay and polling cycles matter far more than the protocol choice between the faster options.</aside>
</section>'''

S["compare"] = rf'''<section>
<p class="eyebrow">Comparison · behaviour</p>
<h2 class="title">Side by side: delivery, order, speed and platform</h2>
<table class="tt" style="margin-top:32px;font-size:25px" data-compact="1"><tbody>
<tr><th></th><th>Delivered?</th><th>In order?</th><th>Typical time</th><th>Pattern</th><th>Runs on</th></tr>
<tr><td style="white-space:nowrap">UDP socket</td><td class="s">Maybe</td><td class="s">No</td><td class="s">0.1 ms wired</td><td class="s">Fire and forget</td><td class="s">Anywhere</td></tr>
<tr><td style="white-space:nowrap">HTTPS</td><td class="s">Yes, or an error</td><td class="s">Per request</td><td class="s">1 to 10 ms</td><td class="s">Request, response</td><td class="s">Anywhere</td></tr>
<tr><td style="white-space:nowrap">Service proxy</td><td class="s">Yes, or an error</td><td class="s">Per call</td><td class="s">About 1 ms</td><td class="s">Method call (RPC)</td><td class="s">.NET mostly</td></tr>
<tr><td style="white-space:nowrap">MSMQ</td><td class="s">Yes, kept on disk</td><td class="s">Yes, per queue</td><td class="s">1 to 10 ms</td><td class="s">Queue, one taker</td><td class="s">Windows</td></tr>
<tr><td style="white-space:nowrap">Modbus</td><td class="s">Yes, or a timeout</td><td class="s">One at a time</td><td class="s">Poll cycle</td><td class="s">Client polls server</td><td class="s">Any PLC</td></tr>
<tr class="hl"><td style="white-space:nowrap">Intra-process</td><td>Yes, while running</td><td>Yes, per channel</td><td>Microseconds</td><td>Shared memory</td><td>One process</td></tr>
</tbody></table>
{F("summary of slides 3 to 14")}
<aside>## The idea in plain words
This table puts the behaviour of all six options next to each other. Read a column to compare one property; read a row to recall one option.

## Column by column
- **Delivered?**: does a message reliably arrive?
  - UDP: maybe. Nothing tells you if it was lost.
  - HTTPS, service proxy, Modbus: the sender always learns the result: success, an error, or a timeout. After a timeout you do not know whether the other side acted, so retries must be safe.
  - MSMQ: yes, and recoverable messages survive restarts.
  - Intra-process: yes, as long as the process keeps running.
- **In order?**: UDP can reorder. Request/response options are ordered because you wait for each answer (unless you send many in parallel). MSMQ keeps order per queue. A channel keeps order for one producer.
- **Typical time**: from the speed slide; orders of magnitude only.
- **Pattern**: fire and forget (send and move on), request/response (wait for an answer), RPC (a method call that hides request/response), queue (a message waits for one taker), polling (the client asks repeatedly), shared memory.
- **Runs on**: MSMQ ties you to Windows. UDP and HTTPS work everywhere. WCF proxies are mainly a .NET thing. Modbus works with almost any industrial device.

## The highlighted row
Intra-process is the default for parts of our own FMS that live together. The others are for links that leave the process.</aside>
</section>'''

S["fmsuse"] = rf'''<section>
<p class="eyebrow">Comparison · FMS links</p>
<h2 class="title">Which option fits which link in an AGV fleet manager</h2>
<table class="tt" style="margin-top:32px;font-size:26px" data-compact="1"><tbody>
<tr><th></th><th>WMS link</th><th>AGV link</th><th>Doors, chargers</th><th>FMS services</th><th>Inside a module</th></tr>
<tr><td style="white-space:nowrap">UDP socket</td><td class="no">No</td><td class="fit">Fits</td><td class="no">No</td><td class="no">No</td><td class="no">No</td></tr>
<tr><td style="white-space:nowrap">HTTPS</td><td class="fit">Fits</td><td class="s">Possible</td><td class="s">Rare</td><td class="s">Possible</td><td class="no">No</td></tr>
<tr><td style="white-space:nowrap">Service proxy</td><td class="s">Legacy</td><td class="no">No</td><td class="no">No</td><td class="s">Legacy</td><td class="no">No</td></tr>
<tr><td style="white-space:nowrap">MSMQ</td><td class="s">Possible</td><td class="no">No</td><td class="no">No</td><td class="fit">Fits</td><td class="no">No</td></tr>
<tr><td style="white-space:nowrap">Modbus</td><td class="no">No</td><td class="s">Rare</td><td class="fit">Fits</td><td class="no">No</td><td class="no">No</td></tr>
<tr><td style="white-space:nowrap">Intra-process</td><td class="no">No</td><td class="no">No</td><td class="no">No</td><td class="no">No</td><td class="fit">Fits</td></tr>
</tbody></table>
{F("typical use; your vendors may differ")}
<aside>## The idea in plain words
Each column is one kind of link in an FMS. "Fits" marks the usual choice among these six. "Possible" means it works and is sometimes used. "Legacy" means you meet it in existing systems but would not pick it for new work. "Rare" means it happens with some vendors.

## Column by column
- **WMS link**: orders in, status out. Usually another company's system. HTTPS (REST) is the norm today. Older systems may offer WCF/SOAP (use a proxy) or drop messages in an MSMQ queue.
- **AGV link**: commands out, status in, many times a second, over Wi-Fi. Vendor protocols are often UDP or TCP. Some vehicles offer an HTTP API. The standard alternative not in this list is **VDA 5050 over MQTT** (see the MSMQ deck, slides 23 to 24).
- **Doors, chargers**: PLC signals, so Modbus TCP (or Modbus RTU on a serial port). Some modern chargers have an HTTP API; others use OPC UA, another industrial protocol not in this list.
- **FMS services**: separate Windows services of the same system on one or more PCs. MSMQ is the classic Windows choice. HTTPS or gRPC work too. WCF is the legacy RPC choice.
- **Inside a module**: tasks within one process. Always in-process: channels, concurrent collections, events.

## How to use the table
Start from the link, not from the technology. Ask: who is on the other end, what do they support, how fast and how reliable must it be? Then pick the simplest option that meets that.</aside>
</section>'''

S["picks"] = rf'''<section>
<p class="eyebrow">Suggested picks for our FMS</p>
<h2 class="title">One process inside, standard protocols at the edges, adapters in between</h2>
<div class="cols3">
<div class="item"><h3>Inside: in-process</h3><p class="desc">Order intake, scheduler, traffic control and GUI feed share one process and talk through channels.</p><p class="kw">Channel&lt;T&gt; · ConcurrentDictionary · records</p></div>
<div class="item"><h3>Edges: HTTPS, Modbus</h3><p class="desc">REST over HTTPS for the WMS and GUI. Modbus TCP for doors and chargers on a closed network.</p><p class="kw">ASP.NET Core · SignalR · FluentModbus</p></div>
<div class="item"><h3>Adapters at every edge</h3><p class="desc">UDP for AGVs; WCF proxies and MSMQ only where another system needs them. Each sits behind one C# interface.</p><p class="kw">IAgvLink · IOrderSource · IDoor</p></div>
</div>
<div class="spacer"></div>
<p class="callout">A proposal for discussion, not a decision. The AGV link choice depends on the vehicles we use.</p>
{F("A recommendation for this project")}
<aside>## The idea in plain words
This is a suggestion, not a decision. The idea: keep the core of the FMS simple and fast by running it as one process, and put each outside connection behind a small **adapter** class. Then the core never knows whether orders arrive by HTTPS, WCF or MSMQ, or whether AGVs speak UDP or MQTT.

## Keywords
- **Adapter**: a class that translates between an outside protocol and our own interface. `IAgvLink` might have `SendRoute(agvId, nodes)` and an event `StatusReceived`. A `UdpAgvLink` and a `SimAgvLink` (for the simulator) both implement it.
- **Records**: C# `record` types are immutable by default, which makes them safe to pass between tasks.
- **SignalR**: ASP.NET Core library that pushes live updates (AGV positions) to the web GUI.
- **Closed network**: Modbus has no security, so the PLC network should not be reachable from the office network.

## Why this split
- **Testing**: with adapters, the simulator can replace real AGVs and doors without changing scheduling or traffic code.
- **Speed where it matters**: scheduler and traffic control exchange data every tick; in-process makes that free.
- **Standards where others connect**: a WMS team or a door vendor already knows HTTPS and Modbus.

## Open questions for later
- Which AGVs, and what protocol do they speak (vendor UDP, VDA 5050 over MQTT, something else)?
- Must accepted orders survive an FMS restart? If yes, store them in a database at intake.
- Is there an existing Windows system we must plug into (MSMQ queues, WCF services)?</aside>
</section>'''

S["sources"] = rf'''<section>
<p class="eyebrow">Sources</p>
<h2 class="title">Where to read more</h2>
<div class="links">
<a href="https://learn.microsoft.com/dotnet/api/system.net.sockets.udpclient" target="_blank">UdpClient class <span class="s">· Microsoft Learn</span></a>
<a href="https://learn.microsoft.com/aspnet/core/fundamentals/minimal-apis" target="_blank">Minimal APIs in ASP.NET Core <span class="s">· Microsoft Learn</span></a>
<a href="https://dotnet.microsoft.com/platform/support/policy/wcf-client" target="_blank">WCF client support policy <span class="s">· dotnet.microsoft.com</span></a>
<a href="https://dotnet.microsoft.com/platform/support/policy/corewcf" target="_blank">CoreWCF support policy <span class="s">· dotnet.microsoft.com</span></a>
<a href="../../40-windows/10-msmq-windows-services/deck.html" target="_blank">MSMQ and Windows services <span class="s">· our deck</span></a>
<a href="https://www.modbus.org/specs.php" target="_blank">Modbus specifications <span class="s">· modbus.org</span></a>
<a href="https://www.nuget.org/packages/FluentModbus" target="_blank">FluentModbus <span class="s">· NuGet</span></a>
<a href="https://learn.microsoft.com/dotnet/core/extensions/channels" target="_blank">System.Threading.Channels <span class="s">· Microsoft Learn</span></a>
</div>
{F("Microsoft Learn; dotnet.microsoft.com; modbus.org; NuGet")}
<aside>## How to use these
- Start with the Microsoft Learn pages for the .NET side of each option. They have short runnable examples.
- The WCF and CoreWCF support policy pages say which versions are supported and until when. Check them before relying on WCF in a new .NET version.
- The Modbus specification is short and readable; the "Application Protocol" document lists every function code.
- For MSMQ, read our own deck first; it covers the .NET options in detail.</aside>
</section>'''

for k, v in S.items():
    (D / f"{k}.html").write_text(v)
print(len(S))
