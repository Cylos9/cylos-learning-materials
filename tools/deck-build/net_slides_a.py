"""Slides 1-11 for the networking basics deck."""
import pathlib, html
D = pathlib.Path(__file__).parent.parent / "net" / "slides"
D.mkdir(parents=True, exist_ok=True)
S = {}
def F(src): return f'<div class="footer"><span>Source: {src}</span><span>1 / 25</span></div>'
def C(code): return '<pre class="code sm">' + html.escape(code.strip("\n")) + '</pre>'
def items(cls, its):
    return f'<div class="{cls}">' + "".join(
        f'<div class="item"><h3>{h}</h3><p class="desc">{t}</p><p class="kw">{k}</p></div>' for h, t, k in its) + '</div>'
def stack(its):
    return '<div class="stack">' + "".join(
        f'<div class="item"><h3>{h}</h3><p class="desc">{t}</p></div>' for h, t in its) + '</div>'

S["cover"] = r'''<section class="cover">
<div class="cover-bar"></div>
<p class="eyebrow">Learning · AGV fleet management</p>
<h1 class="display">Networking basics for AGV systems</h1>
<p class="lead">IP addresses, ports, TCP and UDP, broadcast, firewalls and Wi-Fi: how a message finds the right AGV, and how to check it when it does not.</p>
<div class="spacer"></div>
<p class="meta">Cylos · December 2026 · Press N for detailed notes on every slide</p>
<aside>## What this deck is for
An FMS is a networked program. It takes orders from a WMS over the office network, talks to 10 to 20 AGVs over Wi-Fi, reads PLCs and I/O modules on an equipment network, and pushes live data to a display. When something "doesn't connect", the cause is almost always one of a few basic ideas: the wrong address, the wrong port, a firewall, or a lost packet. This deck explains those ideas from the ground up, with examples from an AGV system.

## The two questions that started it
- **If there are many AGVs on the network, how does a UDP packet reach the right one?** Short answer: every AGV has its own IP address, and the FMS sends to that address. Slides 4 to 10 build up to it, and slide 13 answers it directly.
- **What is a port?** A number that picks which program on a machine gets the packet. Slides 11 and 12.

## How the deck is organized
- **Slides 2 to 6**: machines and addresses. The network map, the layers of a packet, IP addresses, subnets and gateways, and MAC addresses with ARP.
- **Slides 7 to 10**: three worked examples of one packet's trip: inside the same machine, to another machine on the same network, and to a machine on another network, then a side-by-side summary.
- **Slides 11 to 16**: programs and delivery. Ports, a port table, one socket talking to many AGVs, TCP and UDP, byte streams and framing, and unicast, broadcast and multicast.
- **Slides 17 to 20**: running a real site. Fixed addresses and names, firewalls, separate networks, and Wi-Fi.
- **Slides 21 to 24**: putting it together. Every FMS link on the wire, MQTT brokers (VDA 5050), the six commands to check a network, and a troubleshooting order.

## How to use the notes
Each note starts with the idea in plain words, then explains every keyword on the slide, with the nearest C++ (Winsock or BSD sockets) idea where there is one, and an AGV example. The addresses used (192.168.10.x for AGVs and so on) are made-up examples, not a real site.

## Related deck
The protocol comparison deck explains each protocol in the FMS (UDP, HTTPS, WebSocket, MSMQ, Modbus, MC Protocol) one by one: ../20-comm-protocols/deck.html . This deck explains the network underneath all of them.</aside>
</section>'''

S["map"] = rf'''<section>
<p class="eyebrow">The big picture</p>
<h2 class="title">Every machine in an AGV system has an address</h2>
<svg style="margin-top:44px"></svg>
{F("example layout; all addresses are made up")}
<aside>## The idea in plain words
Before talking about protocols, picture the machines and the cables (or radio) between them. A typical AGV site has three small networks joined by a router:
- The **office network**, where the WMS and people's PCs live.
- The **AGV network**, where the FMS PC sits and where AGVs join over Wi-Fi through **access points**.
- The **equipment network**, with PLCs and I/O modules (doors, lamps, conveyors).

Every box in the drawing has an **IP address**, such as 192.168.10.5. To send anything to a machine, you need its address. That is the whole point of this slide.

## Key words on this slide
- **Network (subnet)**: a group of machines that can reach each other directly, without a router in between. The text after each zone name, like `192.168.10.0/24`, names the group. Slide 5 explains how to read it.
- **IP address**: the number that identifies one machine (more exactly, one network card) on an IP network. Written as four numbers from 0 to 255, for example `192.168.10.12`. Slide 4.
- **.11, .12, .13**: shorthand for `192.168.10.11` and so on. Inside one network, only the last number changes from machine to machine.
- **Router**: a box that joins networks and passes packets between them. It usually also contains a **firewall**, which decides which packets may pass (slide 18).
- **Wi-Fi access point (AP)**: a radio base station. It turns Wi-Fi frames from the AGVs into normal wired network frames. To the FMS, an AGV on Wi-Fi looks like any other machine on the network. The dashed lines are radio links.
- **Switch** (not drawn): the box that the cables in one network plug into. It forwards each frame to the right cable using MAC addresses (slide 6). The solid lines inside a zone stand for a switch.
- **PLC (programmable logic controller)** and **I/O module**: industrial controllers wired to motors, sensors, door drives and lamps. The FMS talks to them with Modbus or MC Protocol.

## Why the networks are separated
Safety and calm. The office network is busy and full of PCs that get viruses. AGVs and PLCs need short, steady delays, and old industrial protocols have no passwords, so anyone who can reach a PLC can command it. Slide 19 covers this.

## Nearest C++ idea
None needed yet. Everything later in the deck (sockets, `sendto`, `connect`) needs one of these addresses as its first argument.</aside>
</section>'''

S["layers"] = rf'''<section>
<p class="eyebrow">Layers</p>
<h2 class="title">Each packet is wrapped in layers: MAC, IP, port</h2>
<svg style="margin-top:44px"></svg>
{F("RFC 1122, Requirements for Internet Hosts; RFC 768, UDP")}
<aside>## The idea in plain words
When the FMS sends "GOTO N42" to AGV 2, the operating system does not send just those bytes. It wraps them like a letter in several envelopes:
- 1. The **UDP header** says which **program** (port) on the AGV should get it.
- 2. The **IP header** says which **machine** (IP address) it is for and where it came from.
- 3. The **Ethernet or Wi-Fi header** says which **network card** on this cable or radio channel should pick it up (MAC address), and a check value at the end (FCS) catches damaged frames.

Each layer only reads its own envelope. The switch reads the MAC header, the router reads the IP header, and the AGV's operating system reads the UDP header to find the program. Your C# code only ever sees the data.

## Key words on this slide
- **Layer**: one job in the chain of delivering data. The common four-layer picture (the "TCP/IP model"): link, network, transport, application. You may also hear the seven-layer **OSI model**; "layer 2" means link (MAC, switches) and "layer 3" means network (IP, routers), "layer 4" means TCP or UDP. Those numbers come up a lot in network talk.
- **Header**: a small block of fixed fields in front of the data. The IPv4 header is usually 20 bytes, the UDP header 8 bytes, the TCP header at least 20 bytes, the Ethernet header 14 bytes.
- **Encapsulation**: putting one layer's whole packet inside the next layer's data field. The receiver removes the headers in reverse order.
- **Application layer**: your own message format, or a standard one such as HTTP, Modbus or MC Protocol.
- **Transport layer (UDP or TCP)**: carries the **port numbers**. TCP also carries sequence numbers and acknowledgements (slide 14).
- **Network layer (IP)**: carries the source and destination **IP addresses**. Routers look only at this.
- **Link layer (Ethernet, Wi-Fi)**: carries the source and destination **MAC addresses**, which only matter on the local network.
- **FCS (frame check sequence)**: a CRC checksum at the end of each frame. A frame with a bad FCS is thrown away silently. That is one way a UDP packet can simply vanish.
- **MTU (maximum transmission unit)**: the biggest packet one frame can carry, usually 1500 bytes on Ethernet. Keep AGV messages well under that (about 1400 bytes of data) so they are never split.

## Nearest C++ idea
Like nested structs: `struct Frame {{ MacHeader mac; struct {{ IpHeader ip; struct {{ UdpHeader udp; uint8_t data[]; }}; }}; uint32_t fcs; }}`. With a normal socket, the operating system builds every header for you; you pass only `data`. Wireshark (slide 23) shows all the layers of a real packet.</aside>
</section>'''

S["ip"] = rf'''<section>
<p class="eyebrow">IP addresses</p>
<h2 class="title">An IP address names one machine on a network</h2>
{items("cols3", [
 ("IPv4 address", "Four numbers from 0 to 255, one per byte: 32 bits that name one network card. Each AGV gets its own.", "192.168.10.12 · unique per network"),
 ("Subnet mask", "Splits the address into a network part and a machine part. /24 means the first 24 bits, three numbers, name the network.", "/24 = 255.255.255.0 · 254 machines"),
 ("Private ranges", "Addresses reserved for inside a site, never used on the internet. Factories use them for AGVs and PLCs.", "10.x · 172.16-31.x · 192.168.x")])}
<div class="spacer"></div>
<p class="callout">In 192.168.10.12/24 the network is 192.168.10, the machine is 12. Two special addresses: .0 names the network, .255 means everyone.</p>
{F("RFC 791, Internet Protocol; RFC 1918, private address ranges")}
<aside>## The idea in plain words
An IP address is like a street address for a network card. It has two parts: the street (the network) and the house number (the machine). The subnet mask tells you where the street ends and the house number starts. Machines on the same street can talk directly. To reach another street you go through a router (next slide).

## Key words on this slide
- **IPv4**: version 4 of the Internet Protocol, still the normal one in factories. An address is 32 bits, written as four decimal bytes separated by dots ("dotted decimal"). `192.168.10.12` is the bytes `C0 A8 0A 0C`.
- **Unique per network**: two machines with the same IP address on one network is an **IP conflict**. Both become unreliable, and Windows shows a warning. With 20 AGVs configured by hand, this is a real risk: keep an address list.
- **Subnet mask**: a 32-bit pattern of ones then zeros. `255.255.255.0` is 24 ones then 8 zeros. Ones mark the network part.
- **/24 (CIDR notation)**: short for "the first 24 bits are the network". `/16` = `255.255.0.0`: the first two numbers are the network, which allows 65,534 machines. `/24` allows 254 machines (.1 to .254), plenty for one AGV network.
- **Network address (.0)** and **broadcast address (.255)**: in a /24, the first and last addresses are special and are not given to machines. Sending to `.255` reaches every machine on the network (slide 16).
- **Private ranges (RFC 1918)**: `10.0.0.0/8`, `172.16.0.0/12` (172.16 to 172.31) and `192.168.0.0/16`. Routers on the internet drop them, so any site can reuse them. That is why so many factories use 192.168.x.x.
- **Loopback 127.0.0.1**: "this machine itself". The simulator and the FMS on one PC can talk over `127.0.0.1` with no network card involved.
- **IPv6**: the newer version with 128-bit addresses like `fe80::1`. Windows has it turned on, and you will see it in `ipconfig`, but AGVs and PLCs almost always use IPv4. Ignore it until a device needs it.

## How to see it
On Windows, `ipconfig` shows each network card's IPv4 address, subnet mask and default gateway.

## Nearest C++ idea
In Winsock an address is a `sockaddr_in` with `sin_addr` (the 32-bit address, in network byte order) and `sin_port`. In C# it is `IPAddress.Parse("192.168.10.12")`, and the pair of address and port is an `IPEndPoint`.</aside>
</section>'''

S["subnet"] = rf'''<section>
<p class="eyebrow">Subnets and gateways</p>
<h2 class="title">Same network: direct. Other network: via gateway</h2>
<svg style="margin-top:44px"></svg>
{F("RFC 1122, Requirements for Internet Hosts")}
<aside>## The idea in plain words
Every time the FMS PC sends a packet, Windows asks one question: **is the destination on my own network?** It answers by applying the subnet mask to both addresses and comparing.
- `192.168.10.11` with mask /24 gives network `192.168.10`, the same as the FMS PC. So Windows sends the packet **directly** to AGV 1.
- `192.168.20.10` gives network `192.168.20`, a different one. So Windows sends the packet to its **default gateway**, the router at `192.168.10.1`, and the router forwards it to the PLC's network.

## Key words on this slide
- **Default gateway**: the router address a machine sends to when the destination is not on its own network. It is set with the IP address and mask, by hand or by DHCP. A wrong or missing gateway is a classic fault: the FMS can reach the AGVs but not the PLCs or the WMS.
- **Router**: a device with one address in each network it joins. Here `192.168.10.1` on the AGV side and `192.168.20.1` on the equipment side. It looks at the destination IP address and forwards the packet to the right side.
- **Forwards**: the router does not change the IP addresses (unless it does NAT, slide 18). It does change the MAC addresses, because each hop is a separate link.
- **Routing table**: the list Windows uses for this decision. `route print` shows it. A PC with two network cards (one on the AGV network, one on the office network) has two "own networks" and does not need the router to reach either.
- **Mask mismatch**: if one machine has /24 and another /16, they may disagree about who is "local", and packets go one way but not the other. Always set the same mask on every machine of one network.

## AGV example
An AGV is often given an address, a mask and a gateway in its own setup tool. If the AGV's gateway is wrong but the FMS is on the same network, everything still works, because no router is involved. It only breaks when someone moves the FMS to another network. Write all three settings down for every vehicle.

## Nearest C++ idea
You never pick the route in code. `sendto()` in C++ or `SendAsync()` in C# just names the destination; the operating system does the "same network?" test and picks the gateway.</aside>
</section>'''

S["arp"] = rf'''<section>
<p class="eyebrow">MAC addresses and ARP</p>
<h2 class="title">ARP turns an IP address into a MAC address</h2>
<svg style="margin-top:44px"></svg>
{F("RFC 826, Address Resolution Protocol")}
<aside>## The idea in plain words
The IP address names the machine, but on a cable or a Wi-Fi channel, frames are delivered by **MAC address**, the hardware address burned into each network card. So before the first packet to `192.168.10.12`, the FMS PC must learn AGV 2's MAC address. It asks everyone on the network, "who has 192.168.10.12?". Only AGV 2 answers. Windows remembers the answer in its **ARP cache** and uses it for the following packets.

This is the lowest-level part of the answer to "how does the packet reach the right AGV": the switch and access point deliver the frame only to the card whose MAC address is written on it.

## Key words on this slide
- **MAC address**: 48 bits, written as six hex bytes like `3c:71:bf:0a:12:7a`. The first three bytes name the maker of the card. It only matters inside one network; routers replace it at every hop.
- **ARP (Address Resolution Protocol)**: the question-and-answer protocol that maps an IPv4 address to a MAC address on the local network.
- **ARP request (broadcast)**: sent to MAC `ff:ff:ff:ff:ff:ff`, which every card on the network accepts. AGV 1 reads it, sees it is not its address, and ignores it.
- **ARP reply**: sent straight back to the asker, carrying the MAC address.
- **ARP cache**: the table of recent answers. On Windows, entries expire after a short time (tens of seconds to a few minutes) and are refreshed as needed. `arp -a` lists it.
- **Switch learning**: a switch remembers which MAC address it has seen on which port (cable), so it can send each frame only to that cable.

## Why it matters for AGVs
- **The first packet can be slow**: if the AGV's MAC is not cached, the packet waits for the ARP answer.
- **Swapped hardware**: if an AGV's Wi-Fi module is replaced, its MAC changes. The FMS PC keeps the old entry until it expires, so the AGV seems dead for a short time.
- **Duplicate IP addresses** show up here: `arp -a` shows the IP with a MAC you don't expect, or it keeps changing.
- **Wi-Fi bridges on AGVs**: some vehicles have a Wi-Fi "client bridge" in front of an onboard PC. Then the MAC you see may belong to the bridge, not the PC.

## Nearest C++ idea
None in your code: ARP is done by the operating system, below the socket. You can see the result with `arp -a` or in Wireshark (filter `arp`).</aside>
</section>'''

S["ports"] = rf'''<section>
<p class="eyebrow">Ports</p>
<h2 class="title">A port picks the program on that machine</h2>
<svg style="margin-top:44px"></svg>
{F("RFC 768, UDP; RFC 9293, TCP; Microsoft Learn, Socket.Bind")}
<aside>## The idea in plain words
An IP address gets the packet to the right **machine**. But the FMS PC runs many programs that use the network at once: a web API for orders, the AGV link, MSMQ, SQL Server. The **port number** in the UDP or TCP header says which **program** should get it. Think of the IP address as a building and the port as the apartment number.

Each program asks the operating system for a port when it starts. This is called **binding** (or **listening** for TCP). From then on, Windows hands every packet for that port to that program.

## Key words on this slide
- **Port**: a 16-bit number, 0 to 65535, in the transport header. TCP ports and UDP ports are separate sets: TCP 5000 and UDP 5000 can belong to two different programs.
- **Bind**: tell the operating system "give me packets for port 5000". In C#, `new UdpClient(5000)` binds. A TCP server calls `Listen` after binding; ASP.NET Core does this for you on its configured port (443 here).
- **Endpoint**: an IP address plus a port, like `192.168.10.5:5000`. In C#, `IPEndPoint`.
- **Socket**: the operating system object your program uses to send and receive on an endpoint. `UdpClient` and `TcpClient` wrap a `Socket`.
- **Windows TCP/IP (the network stack)**: the part of Windows that reads the headers, checks the port, and puts the data into the right socket's receive buffer. If no program has bound that port, a UDP packet is dropped (and Windows may send back an "ICMP port unreachable"), and a TCP connection attempt is refused.
- **"Address already in use"**: only one program can bind a port (unless both ask for sharing). If you start the FMS twice, the second copy fails with `SocketException` 10048. `netstat -ano` shows who owns the port (slide 23).
- **TCP 443, UDP 5000, TCP 1801, TCP 1433**: the usual port for HTTPS, an example port for the AGV protocol, the MSMQ port and the SQL Server port. The next slide lists more.

## Two sides of every connection
The **server side** uses a fixed, known port, so others can find it. The **client side** usually gets a random free port from Windows, called an **ephemeral port**. When the FMS connects to a Modbus device on port 502, the FMS end might be port 51234. You rarely see or care about this number, but a firewall does.

## Nearest C++ idea
Exactly `bind(sock, (sockaddr*)&addr, sizeof addr)` with `addr.sin_port = htons(5000)`. For TCP servers, `listen()` then `accept()`. `SO_REUSEADDR` is the "allow sharing" option.</aside>
</section>'''

S["porttable"] = rf'''<section>
<p class="eyebrow">Ports</p>
<h2 class="title">Ports you will meet around an AGV system</h2>
<table class="tt" style="margin-top:36px;font-size:26px" data-compact="1"><tbody>
<tr><th>Port</th><th>Protocol</th><th>Used for</th><th>Note</th></tr>
<tr><td class="m">TCP 443</td><td>HTTPS, WebSocket (wss)</td><td class="s">WMS orders, display UI</td><td class="s">80 for plain HTTP or ws</td></tr>
<tr class="hl"><td class="m">UDP 5000</td><td>Vendor AGV protocol</td><td>Commands and status</td><td>Example only: set by the AGV maker</td></tr>
<tr><td class="m">TCP 502</td><td>Modbus TCP</td><td class="s">Doors, lamps, I/O modules</td><td class="s">802 with TLS</td></tr>
<tr><td class="m">set in PLC</td><td>MC Protocol (SLMP)</td><td class="s">Mitsubishi PLCs</td><td class="s">No fixed port: set in the PLC</td></tr>
<tr><td class="m">TCP 1801</td><td>MSMQ</td><td class="s">Queues between PCs</td><td class="s">Plus RPC ports 135, 2101-2105</td></tr>
<tr><td class="m">TCP 1433</td><td>SQL Server</td><td class="s">Log and order database</td><td class="s">Named instances may differ</td></tr>
<tr><td class="m">TCP 1883</td><td>MQTT</td><td class="s">VDA 5050 vehicles</td><td class="s">8883 with TLS</td></tr>
<tr><td class="m">TCP 4840</td><td>OPC UA</td><td class="s">Modern PLCs and machines</td><td class="s">Common in new equipment</td></tr>
<tr><td class="m">49152-65535</td><td>Ephemeral</td><td class="s">Client end of connections</td><td class="s">Picked by Windows</td></tr>
</tbody></table>
{F("IANA port registry; Microsoft Learn, MSMQ and SQL Server ports; modbus.org; VDA 5050")}
<aside>## The idea in plain words
Most protocols have a **well-known port**, so a client can find the server without asking. Knowing the common ones lets you read a firewall rule or a Wireshark trace at a glance, and spot quickly when something listens on the wrong one.

## Row by row
- **TCP 443**: HTTPS. WebSocket starts as an HTTP request and then "upgrades" the same connection, so it uses the web server's port too: `wss://` on 443, `ws://` on 80. In development, ASP.NET Core often uses 5000 and 5001 instead, which can clash with an AGV port of 5000 on TCP (not on UDP).
- **UDP 5000**: the number used in our examples. A real AGV maker documents its own ports. Some use one port for commands and another for status.
- **TCP 502**: Modbus TCP. The FMS is the client and connects to port 502 on each I/O device. **802** is the official port for Modbus over TLS, which few devices support.
- **MC Protocol (SLMP)**: Mitsubishi PLCs have no fixed port. You open a port in the PLC's Ethernet settings (in GX Works), choose TCP or UDP and binary or ASCII, and the FMS must use the same. Write the settings down.
- **TCP 1801**: MSMQ between computers. Remote reads and some management also use RPC: port 135 and 2101, 2103 and 2105, and UDP 1801 and 3527 for other features. Sending to a private queue on the same PC does not use the network at all.
- **TCP 1433**: the default SQL Server instance. A **named instance** (like `PC\SQLEXPRESS`) uses a dynamic port found through the SQL Browser service on UDP 1434.
- **TCP 1883 / 8883**: MQTT, plain and TLS. VDA 5050 AGVs connect to an MQTT broker (slide 22).
- **TCP 4840**: OPC UA, the modern industrial standard. Not in our reference FMS, but you will meet it on new PLCs and machines.
- **49152 to 65535**: the default **ephemeral** (dynamic) range on Windows. The client end of each outgoing connection gets one of these.

## The three ranges
- **0 to 1023**: well-known ports (HTTP, HTTPS, Modbus).
- **1024 to 49151**: registered ports (SQL Server 1433, MQTT 1883, MSMQ 1801).
- **49152 to 65535**: dynamic or private ports.
IANA keeps the official registry. Registration is a convention, not a rule: nothing stops a device from using any port.

## How to check
`netstat -ano` lists every port in use and the process ID that owns it. In PowerShell, `Get-NetTCPConnection -State Listen` and `Get-NetUDPEndpoint` do the same with nicer output.</aside>
</section>'''

S["multi"] = rf'''<section>
<p class="eyebrow">Your question · many AGVs</p>
<h2 class="title">One UDP socket, 20 AGVs: the IP picks the AGV</h2>
<svg style="margin-top:44px"></svg>
{F("Microsoft Learn, UdpClient.SendAsync and ReceiveAsync")}
<aside>## The idea in plain words
This is the direct answer to "if there are many AGVs on the network, how does UDP send to the right one?"
- Every AGV has its **own IP address** (192.168.10.11, .12, .13 and so on). That is what makes it unique.
- All AGVs can use the **same port** (5000 here), because the port only has to be unique inside one machine, and each AGV is a different machine.
- The FMS keeps an **AGV table**: AGV number to IP address and port, usually loaded from a config file.
- To command AGV 2, the FMS looks up its endpoint and calls `SendAsync(bytes, 192.168.10.12:5000)`. The packet's IP header carries `.12`, ARP finds AGV 2's MAC (slide 6), and the switch and access point deliver it only to AGV 2.
- In the other direction, every status packet arrives at the FMS's one socket with a **sender address**. `ReceiveAsync` gives it to you as `RemoteEndPoint`. Look it up in the reverse table to know which AGV sent it.

## Key words on this slide
- **AGV table**: a `Dictionary<int, IPEndPoint>` plus the reverse `Dictionary<IPEndPoint, int>`. `IPEndPoint` compares by value, so it works as a key.
- **One socket**: a single `UdpClient` bound to local port 5000 can send to any number of endpoints. You do not need one socket per AGV (you can, but you then need 20 receive loops).
- **lookup**: done once per send. Cheap: a dictionary read.
- **RemoteEndPoint (sender address)**: the source IP and port from the packet's headers, filled in by Windows.
- **Status from .13**: dashed because any single UDP packet can be lost; the next status replaces it.

## Two good habits
- **Also put the AGV ID inside the message.** The source address can lie in odd setups (NAT, a Wi-Fi bridge, a simulator running all AGVs on 127.0.0.1 with different ports). Checking that the ID in the data matches the table catches configuration mistakes fast.
- **The AGV's reply port**: the AGV sends status to the FMS's IP and port, which it must know. Usually it is set in the AGV's config, or the AGV simply replies to whatever address and port the last command came from.

## In a simulator
Twenty simulated AGVs on one PC cannot all use port 5000 on 127.0.0.1, because a port is unique per machine. Give each one its own port (5011, 5012 ...) and store those in the AGV table. Nothing else in the FMS changes, which is a good reason to keep the table in config.

## Nearest C++ idea
`sendto(sock, buf, len, 0, (sockaddr*)&agv[2], sizeof(sockaddr_in))` and `recvfrom(sock, buf, len, 0, (sockaddr*)&from, &fromlen)`. Same one socket, different `sockaddr_in` per AGV.</aside>
</section>'''

S["tcpudp"] = rf'''<section>
<p class="eyebrow">TCP and UDP</p>
<h2 class="title">TCP confirms delivery; UDP just sends</h2>
<svg style="margin-top:44px"></svg>
{F("RFC 9293, TCP; RFC 768, UDP")}
<aside>## The idea in plain words
Both TCP and UDP carry port numbers and run on top of IP. They differ in how much they promise.
- **TCP** first opens a **connection** with a three-step **handshake**. Then every byte is numbered, the receiver confirms what it got, and the sender resends whatever was not confirmed. Data arrives complete and in order, or the connection reports an error.
- **UDP** just sends one **datagram** at a time. No setup, no confirmation, no resend, no order. Each datagram arrives whole, or not at all.

## Key words on this slide
- **Connection**: shared state on both machines (sequence numbers, buffers, timers) for one pair of endpoints. It exists until one side closes it or it times out.
- **SYN, SYN-ACK, ACK**: the **three-way handshake**. SYN = "synchronize, here is my starting sequence number". SYN-ACK = "got it, here is mine". ACK = "got yours". It costs one round trip before any data moves.
- **ACK (acknowledgement)**: "I have received all bytes up to number N". If the sender gets no ACK in time, it **retransmits**.
- **Datagram**: one self-contained UDP packet, up to about 64 KB in theory, but keep it under the MTU (about 1400 bytes of data) in practice.
- **No resend**: if a UDP packet is lost, nothing in the network notices. Your own code must add sequence numbers, acks and timeouts where they matter.

## Which one for what (AGV examples)
- **TCP**: HTTPS (WMS orders), WebSocket (display), Modbus TCP, MSMQ, SQL Server, MQTT. Anything where losing or reordering data would be a bug.
- **UDP**: many vendor AGV protocols, because status every 100 ms is newer than any resend, and a Wi-Fi gap does not leave a broken connection behind. Also used for discovery (broadcast) and some MC Protocol setups.
- **Head-of-line blocking**: if one TCP segment is lost, everything after it waits until the resend arrives, maybe hundreds of milliseconds on bad Wi-Fi. For fresh-only status data, UDP avoids that wait.
- **Detecting a dead peer**: with TCP, a silent peer is not noticed until you send and time out, or a **keepalive** fires. With UDP you notice it by missing heartbeats. Either way, the FMS needs its own "AGV silent for 1 s" timer.

## Nearest C++ idea
`SOCK_STREAM` (TCP: `connect`, `send`, `recv`) versus `SOCK_DGRAM` (UDP: `sendto`, `recvfrom`). In C#: `TcpClient` / `NetworkStream` versus `UdpClient`.</aside>
</section>'''

S["stream"] = rf'''<section>
<p class="eyebrow">TCP in practice</p>
<h2 class="title">TCP is a stream: you must mark message ends</h2>
<div class="cols2 code-left">
{C('''
// length-prefixed messages over TCP
var s = tcp.GetStream();
var head = new byte[4];
await s.ReadExactlyAsync(head, ct);
int len = BinaryPrimitives
    .ReadInt32BigEndian(head);
var body = new byte[len];
await s.ReadExactlyAsync(body, ct);
Handle(body);

tcp.NoDelay = true; // send small msgs now
''')}
{stack([("Framing", "One send can arrive as two reads, or two sends as one. Every TCP protocol carries a length or an end marker. Modbus and MC Protocol both have length fields."),
        ("Byte order", "Numbers bigger than a byte can be sent high byte first or low byte first. Modbus is big-endian; MC Protocol binary is little-endian."),
        ("Small delays", "TCP may hold small sends to group them (Nagle). Set NoDelay for request and reply traffic.")])}
</div>
{F("Microsoft Learn, NetworkStream and BinaryPrimitives; modbus.org; MELSEC communication protocol manual")}
<aside>## The idea in plain words
UDP keeps message borders: one `SendAsync` is one datagram is one `ReceiveAsync`. **TCP does not.** It delivers a continuous stream of bytes, like reading a file that keeps growing. If the FMS sends two 10-byte messages, the other side may read 20 bytes at once, or 7 and then 13. So every protocol on TCP must say where a message ends. This is called **framing**, and getting it wrong is the most common bug in hand-written TCP code.

## The code, line by line
- `tcp.GetStream()`: the `NetworkStream` of a connected `TcpClient`.
- `ReadExactlyAsync(head, ct)`: keeps reading until exactly 4 bytes have arrived (available since .NET 7). A plain `ReadAsync` may return fewer bytes than you asked for.
- `ReadInt32BigEndian(head)`: turns the 4 bytes into the message length, high byte first.
- Then read exactly that many bytes: one whole message.
- `tcp.NoDelay = true`: turns off the Nagle algorithm, so a small request goes out at once instead of waiting up to about 200 ms for more data.

## Keywords in the three points
- **Framing**: the two common ways are a **length prefix** (as in the code) and an **end marker** (like a newline, used by text protocols). The **Modbus TCP** header (MBAP) has a length field. The **MC Protocol 3E frame** has a "request data length" field. Libraries for both do the framing for you.
- **Byte order (endianness)**: **big-endian** = most significant byte first, also called **network byte order**; IP, TCP and UDP headers use it. **Little-endian** = least significant byte first, which is how x86 PCs store numbers in memory. **Modbus** sends 16-bit registers big-endian. **MC Protocol** in binary mode sends values low byte first. Mixing them up gives numbers like 0x3412 instead of 0x1234, a bug that is easy to see in Wireshark. Your own AGV protocol: pick one and write it down.
- **Nagle algorithm**: TCP's trick of holding back small sends until earlier data is acknowledged, to save packets. Good for bulk transfers, bad for request and reply traffic.
- **Partial reads and writes**: a read returning 0 bytes means the other side closed the connection.

## Nearest C++ idea
Exactly the C++ problem: `recv()` on a `SOCK_STREAM` socket may return fewer bytes than asked, so you loop until you have the whole message. `htonl()` / `ntohl()` convert between host and network byte order, and `TCP_NODELAY` is the Nagle switch. In C#, `BinaryPrimitives` replaces `htonl`.</aside>
</section>'''

for k, v in S.items():
    (D / f"{k}.html").write_text(v)
print(len(S))
