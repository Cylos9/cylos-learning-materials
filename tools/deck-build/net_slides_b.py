"""Slides 12-21 for the networking basics deck."""
import pathlib, html
D = pathlib.Path(__file__).parent.parent / "net" / "slides"
S = {}
def F(src): return f'<div class="footer"><span>Source: {src}</span><span>1 / 25</span></div>'
def C(code): return '<pre class="code sm">' + html.escape(code.strip("\n")) + '</pre>'
def items(cls, its):
    return f'<div class="{cls}">' + "".join(
        f'<div class="item"><h3>{h}</h3><p class="desc">{t}</p><p class="kw">{k}</p></div>' for h, t, k in its) + '</div>'
def stack(its):
    return '<div class="stack">' + "".join(
        f'<div class="item"><h3>{h}</h3><p class="desc">{t}</p></div>' for h, t in its) + '</div>'

S["casts"] = rf'''<section>
<p class="eyebrow">Who receives it</p>
<h2 class="title">Send to one machine, to all, or to a group</h2>
<svg style="margin-top:56px"></svg>
{F("RFC 919, broadcasting; RFC 1112, IP multicast; Microsoft Learn, UdpClient.JoinMulticastGroup")}
<aside>## The idea in plain words
So far every packet went to one address: that is **unicast**, and it is what the FMS uses for commands. UDP can also send one packet to many machines at once:
- **Broadcast**: to every machine on the local network. The packet is copied to every cable and every Wi-Fi client.
- **Multicast**: to a **group address**. Only machines that **joined** the group take it in.

TCP can only do unicast, because a connection is always between exactly two endpoints.

## Key words on this slide
- **Unicast** `192.168.10.12`: one sender, one receiver. Normal for commands, status, Modbus, HTTPS, everything with a reply.
- **Broadcast** `192.168.10.255`: the last address of a /24 network. `255.255.255.255` also means "everyone on this network". Routers do **not** forward broadcasts, so a broadcast never leaves its own network. In C#, set `udp.EnableBroadcast = true` before sending one.
- **Multicast** `239.1.1.1`: addresses 224.0.0.0 to 239.255.255.255 are group addresses; 239.x.x.x is for use inside a site. A receiver calls `udp.JoinMulticastGroup(IPAddress.Parse("239.1.1.1"))`. Switches that support **IGMP snooping** send the packets only to cables with a member.
- **Join**: the receiver tells its network card and the switch "I want this group".
- **The dashed AGVs**: machines that do not get the packet (unicast) or do not take it in (multicast).

## Where they show up around AGVs
- **Discovery**: a setup tool broadcasts "who is out there?" and every AGV or device answers with its address and type. Many vendor tools and some PLCs work this way. ARP itself is a broadcast (slide 6).
- **Fleet-wide messages**: an emergency "all stop" or a time sync could go to a multicast group in one packet, though most systems still send it to each AGV in turn with an ack, because a lost multicast is lost for that AGV.
- **Why not on Wi-Fi**: on Wi-Fi, broadcast and multicast frames are sent at the lowest data rate and are **not acknowledged** by the radio, unlike unicast. So they are slow and lost more often. Prefer unicast to AGVs.
- **Broadcast storms**: a network loop (two cables between the same switches) makes broadcasts circle forever and can stop a whole network. Managed switches protect against it with spanning tree.

## Nearest C++ idea
`setsockopt(sock, SOL_SOCKET, SO_BROADCAST, ...)` and `IP_ADD_MEMBERSHIP`. The C# properties wrap the same options.</aside>
</section>'''

S["names"] = rf'''<section>
<p class="eyebrow">Addresses on a real site</p>
<h2 class="title">Fix the addresses of machines others must find</h2>
{items("cols3", [
 ("Static addresses", "AGVs, PLCs, I/O modules and the FMS PC get fixed addresses, set by hand or reserved, and kept in one list.", "set on the device · address list"),
 ("DHCP", "A server hands out addresses automatically. Fine for office PCs. For devices, only with a reservation tied to the MAC address.", "lease · reservation by MAC"),
 ("Names and DNS", "DNS turns a name into an address. Use names for the WMS and HTTPS; use plain addresses for AGVs and PLCs.", "fms.site.local · hosts file")])}
<div class="spacer"></div>
<p class="callout">The FMS stores each AGV's and PLC's address in its config, so an address change never needs a code change.</p>
{F("RFC 2131, DHCP; RFC 1034, DNS")}
<aside>## The idea in plain words
The FMS has to find each AGV, PLC and I/O module by address, every time, for years. If a device's address changed on its own, the FMS would lose it. So devices that others look up get **fixed** addresses. PCs that only connect out (office laptops) can get whatever address is free. Names are a convenience on top, for things people type.

## Key words on this slide
- **Static address**: typed into the device's settings (the AGV's setup tool, the PLC's parameters in GX Works, the I/O module's web page) together with the mask and gateway.
- **Address list**: one spreadsheet with every device: name, IP address, mask, gateway, MAC address, ports. On a site with 20 AGVs and a dozen PLCs, this list prevents IP conflicts and saves hours of searching.
- **DHCP (Dynamic Host Configuration Protocol)**: a DHCP server (often the router) gives a device an address, mask, gateway and DNS server when it starts. The address is a **lease** that can change after it expires or after a long power-off.
- **Reservation by MAC**: a DHCP setting that always gives the same address to one MAC address. Central management and fixed addresses together. Note: replacing an AGV's Wi-Fi card changes its MAC, so the reservation must be updated.
- **DNS (Domain Name System)**: turns a name like `wms.site.local` into an IP address. Windows asks the DNS server from its network settings.
- **hosts file**: `C:\Windows\System32\drivers\etc\hosts`, a local list of name to address pairs that Windows checks first. Useful on an isolated AGV network with no DNS server.
- **Config, not code**: keep the AGV table and PLC addresses in `appsettings.json` (or a database), never as constants in C#.

## Why names for HTTPS
An HTTPS certificate is issued for a **name**. If the WMS calls `https://192.168.10.5/orders`, certificate checks fail unless the certificate lists that IP. Using a name such as `fms.site.local` keeps HTTPS clean and lets you move the FMS to a new PC by changing one DNS entry.

## Nearest C++ idea
`getaddrinfo("wms.site.local", ...)` resolves a name. In C#, `Dns.GetHostAddressesAsync`, or just pass the name to `HttpClient`, which resolves it for you.</aside>
</section>'''

S["firewall"] = rf'''<section>
<p class="eyebrow">Firewalls</p>
<h2 class="title">A firewall lets packets in by port and address</h2>
<div class="cols2 code-left">
{C('''
# PowerShell, run as administrator
New-NetFirewallRule `
  -DisplayName "FMS AGV link" `
  -Direction Inbound -Protocol UDP `
  -LocalPort 5000 `
  -RemoteAddress 192.168.10.0/24 `
  -Action Allow

# check what is allowed
Get-NetFirewallRule -DisplayName "FMS*"
''')}
{stack([("Blocks new incoming", "Windows Firewall drops incoming packets unless a rule allows their port. Outgoing traffic is allowed by default."),
        ("Replies are allowed", "It remembers what you sent, so the answer gets in. UDP status that arrives on its own needs a rule."),
        ("Keep NAT out", "NAT rewrites addresses at a router. Between the FMS and its AGVs it breaks sender lookups, so avoid it there.")])}
</div>
{F("Microsoft Learn, Windows Firewall and New-NetFirewallRule; RFC 3022, NAT")}
<aside>## The idea in plain words
A **firewall** is a filter that looks at each packet's addresses and ports and decides: let it in, or drop it. Windows has one built in, and routers usually have one too. The typical symptom of a missing rule: the FMS can send commands to the AGVs (outgoing is allowed), but the status packets they send never reach the program (incoming is blocked). Nothing logs an error; the packets just vanish.

## The code, line by line
- `New-NetFirewallRule`: adds a Windows Firewall rule. Needs an administrator PowerShell. The backtick at a line end continues the line.
- `-Direction Inbound -Protocol UDP -LocalPort 5000`: packets coming in to UDP port 5000 on this PC.
- `-RemoteAddress 192.168.10.0/24`: only from the AGV network. Never open more than needed.
- `-Action Allow`: let them in.
- `Get-NetFirewallRule`: lists rules, to check what exists. The GUI is "Windows Defender Firewall with Advanced Security" (`wf.msc`).

## Keywords in the three points
- **Inbound and outbound**: direction as seen from this PC. Windows allows all outbound and blocks unsolicited inbound by default.
- **Profiles (Domain, Private, Public)**: Windows applies different rules per network type. An isolated AGV network often gets classed as **Public**, the strictest profile. A rule made for "Private" then does not apply. Check the network's profile in Settings, or add the rule for all profiles.
- **Stateful**: the firewall remembers outgoing flows. A reply to a request you sent is let in, even for UDP (it remembers the address and port pair for a short time, often around 30 s or more). But AGV status sent every 100 ms after a long silence, or from a different port, does not count as a reply. Add an explicit rule.
- **Program rules**: the first time an .exe listens, Windows may pop up "allow access?". A Windows service has no desktop, so that popup never appears and the traffic is silently blocked. Add rules in the installer.
- **NAT (network address translation)**: a router replaces private addresses with its own address and port. It lets many PCs share one internet address. Between the FMS and AGVs it would make every AGV appear to come from the router, breaking the sender lookup of slide 13. Keep the FMS and AGVs routed, not NATed.

## Nearest C++ idea
None in code: the firewall sits below the socket, and a blocked packet looks exactly like a lost one. That is why Wireshark on the receiving PC is the fastest check: if the packet shows in Wireshark but not in your program, suspect the firewall or the port.</aside>
</section>'''

S["segment"] = rf'''<section>
<p class="eyebrow">Network design</p>
<h2 class="title">Keep AGVs and PLCs away from the office network</h2>
{items("cols3", [
 ("Separate networks", "Put AGVs, equipment and office traffic in different networks, by separate switches or by VLANs on one switch.", "VLAN · subnet per role"),
 ("Allow only what is needed", "The router between them lets through only the listed ports: for example the WMS to the FMS on TCP 443.", "allow list · default deny"),
 ("Old protocols trust everyone", "Plain UDP, Modbus and MC Protocol have no password. Anyone who can reach the device can command it.", "no authentication · isolate")])}
<div class="spacer"></div>
<p class="callout">A good rule: the WMS may reach the FMS, the FMS may reach AGVs and PLCs, and nothing in the office reaches an AGV or PLC directly.</p>
{F("IEC 62443 zones and conduits (summary); IEEE 802.1Q, VLANs")}
<aside>## The idea in plain words
An AGV network should be small, quiet and private. Small and quiet, because AGVs need steady delays, and a busy office network (backups, video calls, Windows updates, broadcast chatter) adds random delays. Private, because the protocols AGVs and PLCs use were made for closed networks: a packet that looks right is obeyed, no matter who sent it. So the usual design is one network per role, with a firewall between them that lets through only the few flows the system needs.

## Key words on this slide
- **Separate networks**: each its own subnet (slide 5), for example 192.168.10.0/24 for AGVs and 192.168.20.0/24 for equipment.
- **VLAN (virtual LAN, IEEE 802.1Q)**: a way to split one physical switch into several separate networks. Each switch port is assigned a VLAN number; frames are only delivered within the same VLAN. Cheaper than separate switches. Traffic between VLANs must pass a router or firewall.
- **Allow list / default deny**: the firewall drops everything, then allows named flows: WMS to FMS on TCP 443; FMS to AGVs on UDP 5000; FMS to PLCs on the MC Protocol port; FMS to I/O modules on TCP 502; engineering PC to PLCs only during maintenance.
- **No authentication**: Modbus, MC Protocol and most vendor UDP protocols carry no user name, password or encryption. A laptop on the AGV network with a Modbus tool can open a door. Isolation is the main protection.
- **Zones and conduits (IEC 62443)**: the industrial security standard's words for the same idea: group devices into zones by trust level, and control every connection (conduit) between zones.

## For the FMS PC
The FMS often sits on the border: it needs the WMS (office) and the AGVs (floor). Two common setups:
- One network card on the AGV network, and the router lets the WMS reach it on 443 only.
- **Two network cards**, one on each network, with routing between them turned off on the PC. Then the FMS PC itself is the only bridge, and it must be kept patched.

## Remote access
Vendors often want to reach AGVs for support. Give them a controlled path (a VPN to a jump PC, turned on when needed), never a direct way into the AGV network.</aside>
</section>'''

S["wifi"] = rf'''<section>
<p class="eyebrow">Wi-Fi</p>
<h2 class="title">Wi-Fi is the weakest link: plan for gaps</h2>
{items("cols3", [
 ("Roaming", "As an AGV drives, it hands over from one access point to the next. During the handover, packets are delayed or lost.", "handover · tens to hundreds of ms"),
 ("Delay and loss", "Radio noise, metal racks and busy channels cause retries. Delay jumps from 2 ms to 200 ms and back.", "jitter · retries · 5 GHz"),
 ("Design for it", "Small messages, sequence numbers, acks with resend, a heartbeat timeout, and a safe stop on the AGV if the FMS goes quiet.", "heartbeat · timeout · fail-safe")])}
<div class="spacer"></div>
<p class="callout">Measure on the real floor: ping each AGV for an hour while it drives, and look at the worst delays, not the average.</p>
{F("IEEE 802.11r fast roaming; typical vendor guidance for AGV Wi-Fi")}
<aside>## The idea in plain words
On a cable, packet loss is close to zero and delay is steady. On Wi-Fi in a warehouse, neither is true. Steel racks reflect radio, forklifts and other Wi-Fi networks share the channels, and AGVs keep moving between access points. Most "the AGV stopped for no reason" problems turn out to be Wi-Fi. The FMS and the AGV protocol must expect short gaps and not panic, and must also notice long gaps and act safely.

## Key words on this slide
- **Access point (AP)**: one Wi-Fi base station; a warehouse needs many to cover the floor.
- **Roaming (handover)**: the AGV's Wi-Fi client leaves one AP and joins the next one, on the same network name (SSID). A basic handover with WPA2-Enterprise login can take hundreds of milliseconds; with **802.11r fast roaming** or a simple pre-shared key, tens of milliseconds. Packets in that window are delayed or lost.
- **Jitter**: variation in delay. An average of 5 ms means little if some packets take 300 ms.
- **Retries**: the radio itself resends a unicast frame several times before giving up. So Wi-Fi loss shows up first as delay, then as loss.
- **5 GHz**: less crowded than 2.4 GHz, with more channels, but shorter range. Many sites run AGVs on a dedicated 5 GHz SSID.
- **Heartbeat**: a message sent at a fixed rate (for example the AGV status every 100 ms). Missing several in a row means the link is down.
- **Timeout**: the time after which the FMS stops trusting an AGV's last known position, for example 1 s. For traffic control, a silent AGV keeps its reserved nodes until it reports again.
- **Fail-safe**: the AGV itself must stop if it hears nothing from the FMS for a set time, because the FMS cannot command a vehicle it cannot reach.

## For the FMS code
- Never block a thread waiting for one AGV; one bad link must not slow the others.
- Log every timeout with the AGV ID, the time and the position. A map of where timeouts happen points straight to the dead spots in Wi-Fi coverage.
- In the simulator, add **artificial loss and delay** to the fake AGV link, so the FMS logic is tested against the real-world worst case.</aside>
</section>'''

S["links"] = rf'''<section>
<p class="eyebrow">Putting it together</p>
<h2 class="title">Every FMS link: transport, port, who connects</h2>
<table class="tt" style="margin-top:36px;font-size:26px" data-compact="1"><tbody>
<tr><th>Link</th><th>Protocol</th><th>Transport</th><th>Port (example)</th><th>Who opens it</th></tr>
<tr><td>WMS to FMS</td><td>HTTPS</td><td class="s">TCP</td><td class="m">443</td><td class="s">WMS connects to FMS</td></tr>
<tr><td>FMS to display UI</td><td>WebSocket</td><td class="s">TCP</td><td class="m">443</td><td class="s">Browser connects to FMS</td></tr>
<tr class="hl"><td>FMS to AGVs</td><td>Vendor protocol</td><td>UDP</td><td class="m">5000</td><td>Either sends any time</td></tr>
<tr><td>FMS to I/O modules</td><td>Modbus TCP</td><td class="s">TCP</td><td class="m">502</td><td class="s">FMS connects to device</td></tr>
<tr><td>FMS to PLCs</td><td>MC Protocol</td><td class="s">TCP or UDP</td><td class="m">set in PLC</td><td class="s">FMS connects to PLC</td></tr>
<tr><td>Service to service</td><td>MSMQ</td><td class="s">local, or TCP</td><td class="m">1801</td><td class="s">Sender's queue manager</td></tr>
<tr><td>Logger to database</td><td>SQL Server (TDS)</td><td class="s">TCP</td><td class="m">1433</td><td class="s">Logger connects to SQL</td></tr>
</tbody></table>
<p class="callout" style="margin-top:40px">"Who opens it" tells you which side needs an inbound firewall rule: the side that is connected to.</p>
{F("summary of slides 11 to 18; details per protocol in the comms deck")}
<aside>## The idea in plain words
This table applies the whole deck to the reference FMS. For each link, it says which protocol is used, what carries it (TCP or UDP), which port the server side listens on, and which side starts the conversation. With these four facts you can write the firewall rules, set up a test, and know what to look for in Wireshark.

## Row by row
- **WMS to FMS, HTTPS**: the FMS runs a web server (ASP.NET Core, Kestrel) on TCP 443. The WMS connects in, so the FMS PC needs an inbound rule for 443 from the WMS's address. A name and a certificate for the FMS are needed (slide 17).
- **Display UI, WebSocket**: the browser loads the page, then opens a WebSocket to the same server and port. After that, the FMS can push data at any time over that one connection.
- **AGVs, UDP 5000**: no connection; either side sends whenever it wants. The FMS PC needs an inbound rule for UDP 5000 from the AGV network, because status packets arrive on their own. The AGV maker's documentation gives the real ports.
- **I/O modules, Modbus TCP 502**: the FMS is the Modbus client and connects out to each module. No inbound rule on the FMS PC. The module only answers; it never starts a message, so the FMS polls.
- **PLCs, MC Protocol**: the port and TCP or UDP choice are set in the PLC's Ethernet parameters. The FMS connects out. Mitsubishi calls the binary frame format **3E** or **4E**; the newer name for the protocol is **SLMP**.
- **MSMQ**: between services on the same PC, MSMQ uses no network at all. Between PCs, the sending PC's MSMQ service connects to TCP 1801 on the receiver (plus RPC ports for remote reads and management).
- **SQL Server**: the logger connects out to TCP 1433 on the database server. **TDS** (Tabular Data Stream) is the SQL Server wire protocol.

## Why "who opens it" matters
A firewall rule is needed only on the side that is **connected to** (the server), for its listening port. The side that connects out uses an ephemeral port and is allowed by default. UDP links where both sides send on their own need rules on both sides.

## More detail
Each protocol is explained on its own slides, with C# examples, in the communication deck: ../20-comm-protocols/deck.html</aside>
</section>'''

S["broker"] = rf'''<section>
<p class="eyebrow">Another design · MQTT and VDA 5050</p>
<h2 class="title">With MQTT, devices find each other by topic</h2>
<svg style="margin-top:44px"></svg>
{F("VDA 5050 (github.com/VDA5050/VDA5050); MQTT 3.1.1 and 5.0, OASIS")}
<aside>## The idea in plain words
In the UDP design, the FMS must know every AGV's IP address and both sides send directly. **VDA 5050**, the German standard interface between a fleet manager ("master control") and AGVs, uses a different pattern: **publish and subscribe** through an **MQTT broker**. Every party opens one TCP connection **out** to the broker. The FMS publishes an order on a **topic** that names one AGV; the broker passes it to whoever subscribed to that topic. AGVs publish their state the same way, and the FMS subscribes to all of them.

## Key words on this slide
- **MQTT**: a light publish and subscribe protocol on TCP (port 1883, or 8883 with TLS). Common in IoT and in AGV fleets that follow VDA 5050.
- **Broker**: the server in the middle (for example Mosquitto, EMQX or HiveMQ). It keeps the connections and routes messages by topic. It is now a critical part: if it stops, nothing moves, so it needs monitoring.
- **Topic**: a text path like `uagv/v2/Maker/0002/order`: interface name, major version, manufacturer, serial number, message type. VDA 5050 topics include `order`, `instantActions`, `state`, `visualization`, `connection` and `factsheet`.
- **Publish / subscribe**: the sender does not know who receives; receivers say what they want. Adding a dashboard that also listens to `state` needs no change in the FMS.
- **Connects out**: AGVs start the connection to the broker, so they need no inbound firewall rule and no fixed IP address known to the FMS. Only the broker's address must be known.
- **QoS (quality of service)**: MQTT can deliver at most once (0), at least once (1) or exactly once (2). VDA 5050 uses mostly QoS 0 for orders and state, and handles order updates with its own IDs.
- **Last will**: a message the broker publishes for a client if its connection drops. VDA 5050 uses it on the `connection` topic, so the FMS learns quickly that an AGV went offline.

## Compared with the UDP design
- Addressing by name (topic) instead of by IP address, and one TCP connection per device instead of loose datagrams.
- TCP over Wi-Fi brings head-of-line blocking and reconnects after roaming; the broker adds one hop of delay. In exchange you get a public standard, JSON messages, and mixed fleets from several makers.
- Our reference FMS uses vendor UDP. The MSMQ deck (slides 23 and 24) compares MSMQ, MQTT and ROS 2 in more depth.

## Nearest C++ idea
Like an observer pattern across machines, with the broker as the event bus. In C#, the MQTTnet library is the usual client.</aside>
</section>'''

S["tools"] = rf'''<section>
<p class="eyebrow">Tools</p>
<h2 class="title">Six commands answer most network questions on Windows</h2>
<table class="tt" style="margin-top:36px;font-size:26px" data-compact="1"><tbody>
<tr><th>Question</th><th>Command</th><th>What to look for</th></tr>
<tr><td>What is my address?</td><td class="m">ipconfig /all</td><td class="s">IPv4 address, mask, gateway, MAC per card</td></tr>
<tr><td>Can I reach it at all?</td><td class="m">ping -t 192.168.10.12</td><td class="s">Replies and time; lost ones show as timeouts</td></tr>
<tr><td>Who answers for that IP?</td><td class="m">arp -a</td><td class="s">The MAC address next to the IP</td></tr>
<tr><td>Who owns this port?</td><td class="m">netstat -ano | findstr 5000</td><td class="s">The process ID listening on the port</td></tr>
<tr><td>Is a TCP port open?</td><td class="m">Test-NetConnection plc1 -Port 502</td><td class="s">TcpTestSucceeded: True or False</td></tr>
<tr class="hl"><td>What is really on the wire?</td><td class="m">Wireshark: udp.port == 5000</td><td>Every packet, with all its layers</td></tr>
</tbody></table>
{F("Microsoft Learn, ipconfig, ping, arp, netstat, Test-NetConnection; wireshark.org")}
<aside>## The idea in plain words
Most network problems can be narrowed down in a few minutes by asking questions from the bottom layer up, each with one command. These all come with Windows, except Wireshark, which is a free download (ask before installing it on a site PC).

## Row by row
- **ipconfig /all**: lists every network card with its IPv4 address, subnet mask, default gateway, DNS servers, DHCP on or off, and its MAC address ("Physical Address"). First check: is the FMS PC really on the network you think?
- **ping -t 192.168.10.12**: sends ICMP echo requests until you press Ctrl+C. Shows round-trip time per reply. `-t` keeps going, which is what you want to watch Wi-Fi while an AGV drives. Note: some devices and firewalls block ping, so "no reply" does not always mean "unreachable".
- **arp -a**: the ARP cache (slide 6). If the AGV's IP shows a MAC address, layer 2 works. A MAC you don't expect means an IP conflict or a swapped device.
- **netstat -ano | findstr 5000**: `-a` all sockets, `-n` numbers instead of names, `-o` owning process ID. Then `tasklist /fi "PID eq 1234"` names the program. Use it for "address already in use" and to check that the FMS is actually listening.
- **Test-NetConnection plc1 -Port 502** (PowerShell; short form `tnc`): tries a TCP connection and reports success. It only works for TCP; UDP has no handshake to test, so use Wireshark or the application's own reply.
- **Wireshark**: captures every packet on a network card and shows each layer (MAC, IP, UDP or TCP, data). The display filter `udp.port == 5000` shows only the AGV traffic; `ip.addr == 192.168.10.12` shows one AGV; `modbus` and `arp` are built-in filters. It also decodes Modbus and (with plugins) SLMP.

## Two more worth knowing
- `tracert 192.168.20.10`: shows each router on the way. If it stops at the first hop, the gateway or a firewall is the problem.
- `route print`: the routing table (slide 5).

## Nearest C++ idea
Wireshark is to networking what a debugger is to code: it shows what really happened instead of what you assumed.</aside>
</section>'''

S["trouble"] = rf'''<section>
<p class="eyebrow">Troubleshooting</p>
<h2 class="title">AGV not answering? Check from the bottom up</h2>
{items("cols3", [
 ("1. Can I reach it?", "Ping the AGV and check arp -a. No reply: Wi-Fi, address, mask or gateway. Wrong MAC: an IP conflict.", "ping · arp -a · ipconfig"),
 ("2. Does the packet arrive?", "Capture on the FMS PC. Packets in Wireshark but not in the FMS: firewall or wrong port. No packets: the AGV side.", "Wireshark · firewall · port"),
 ("3. Is the message right?", "Compare the bytes with the protocol document: AGV ID, sequence number, length, byte order.", "framing · endianness · ID")])}
<div class="spacer"></div>
<p class="callout">Change one thing at a time, and write down what you saw at each step. Most faults are found at step 1 or 2.</p>
{F("summary of slides 4 to 23")}
<aside>## The idea in plain words
Network faults feel mysterious because a lost packet leaves no trace. The cure is to test one layer at a time, from the bottom up, so each step rules out a whole group of causes. If step 1 fails, nothing above it can work, so there is no point reading the FMS's logs yet.

## Step by step
- **1. Can I reach it?** (layers 1 to 3: radio, MAC, IP)
  - `ping 192.168.10.12`. Replies with steady times: the path is fine. Timeouts: the AGV is off, out of Wi-Fi coverage, or has a wrong address, mask or gateway.
  - `arp -a`: is there a MAC address for that IP, and is it the right one (compare with your address list)? A changing or unexpected MAC means two devices share the IP.
  - `ipconfig`: is the FMS PC itself on the AGV network with the right mask?
- **2. Does the packet arrive?** (layer 4: ports, firewall)
  - Run Wireshark on the FMS PC with `ip.addr == 192.168.10.12`.
  - Status packets visible in Wireshark but the FMS sees nothing: the Windows Firewall is dropping them (Wireshark sees packets before the firewall does), or the FMS is bound to another port, or another program owns the port (`netstat -ano`).
  - Commands visible leaving but no status coming back: the problem is on the AGV side or the Wi-Fi. Check the AGV's own log or its setup tool.
- **3. Is the message right?** (application layer)
  - Compare the captured bytes with the protocol document. Typical bugs: wrong AGV ID, a reused or reset sequence number the AGV ignores, a length field that does not match, or byte order swapped (slide 15).

## Habits that save time
- Keep the **address list** (slide 17) at hand; half of all faults are a mismatch with it.
- Make the FMS log, per AGV, the time of the last status packet and the last ack. "Last heard 12 s ago" points to the network; "heard but no ack" points to the protocol.
- Save a Wireshark capture of a **good** day. Comparing a bad capture with a good one is often the fastest way to see what changed.</aside>
</section>'''

S["sources"] = rf'''<section>
<p class="eyebrow">Sources</p>
<h2 class="title">Where to read more</h2>
<div class="links">
<a href="https://www.rfc-editor.org/rfc/rfc1122" target="_blank">RFC 1122, Requirements for Internet Hosts (layers, IP, routing) <span class="s">· IETF</span></a>
<a href="https://www.rfc-editor.org/rfc/rfc1918" target="_blank">RFC 1918, Address Allocation for Private Internets <span class="s">· IETF</span></a>
<a href="https://www.rfc-editor.org/rfc/rfc826" target="_blank">RFC 826, Address Resolution Protocol <span class="s">· IETF</span></a>
<a href="https://www.rfc-editor.org/rfc/rfc1812" target="_blank">RFC 1812, Requirements for IP Version 4 Routers (forwarding, TTL) <span class="s">· IETF</span></a>
<a href="https://www.rfc-editor.org/rfc/rfc768" target="_blank">RFC 768, User Datagram Protocol; RFC 9293, TCP <span class="s">· IETF</span></a>
<a href="https://www.iana.org/assignments/service-names-port-numbers/service-names-port-numbers.xhtml" target="_blank">Service name and port number registry <span class="s">· IANA</span></a>
<a href="https://learn.microsoft.com/dotnet/fundamentals/networking/sockets/socket-services" target="_blank">Use Sockets to send and receive data over TCP and UDP <span class="s">· Microsoft Learn</span></a>
<a href="https://learn.microsoft.com/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements" target="_blank">Service overview and network port requirements for Windows <span class="s">· Microsoft Learn</span></a>
<a href="https://learn.microsoft.com/powershell/module/netsecurity/new-netfirewallrule" target="_blank">New-NetFirewallRule <span class="s">· Microsoft Learn</span></a>
<a href="https://github.com/VDA5050/VDA5050" target="_blank">VDA 5050 interface specification <span class="s">· GitHub, VDA</span></a>
<a href="https://www.wireshark.org/docs/wsug_html_chunked/" target="_blank">Wireshark User's Guide <span class="s">· wireshark.org</span></a>
<a href="../20-comm-protocols/deck.html" target="_blank">How the parts of an AGV FMS talk (protocol by protocol) <span class="s">· our deck</span></a>
</div>
{F("IETF; IANA; Microsoft Learn; VDA; wireshark.org")}
<aside>## How to use these
- The RFCs are the official definitions. They are long, but the first pages of each explain the purpose in plain words. RFC 1122 is a good overview of how a host uses IP, TCP and UDP, including loopback and the choice between sending direct or to the gateway. RFC 1812 describes what a router does with each packet (the third worked example).
- The IANA registry lists the official port for every registered protocol; search it by name or number.
- Microsoft's "Service overview and network port requirements" lists the ports of every Windows service, including MSMQ and SQL Server. Use it when writing firewall rules.
- The Microsoft Learn sockets page shows complete C# examples for TCP and UDP.
- The VDA 5050 GitHub repository has the full specification, JSON schemas and example messages.
- The Wireshark User's Guide explains captures and display filters.
- Our protocol deck explains each protocol in the reference FMS with C# examples.</aside>
</section>'''

for k, v in S.items():
    (D / f"{k}.html").write_text(v)
print(len(S))
