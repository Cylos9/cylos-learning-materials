"""Slides 7-10 for the networking basics deck: worked examples of a packet's trip (added 2026-12-13)."""
import pathlib
D = pathlib.Path(__file__).parent.parent / "net" / "slides"
S = {}
def F(src): return f'<div class="footer"><span>Source: {src}</span><span>1 / 25</span></div>'

S["trip1"] = rf'''<section>
<p class="eyebrow">Worked example 1 of 3 · same machine</p>
<h2 class="title">Same machine: the packet never leaves the PC</h2>
<svg style="margin-top:44px"></svg>
{F("RFC 1122, section 3.2.1.3 (loopback); Microsoft Learn, IPAddress.Loopback")}
<aside>## The idea in plain words
The next three slides follow one UDP packet on three different trips, from the shortest to the longest. The first trip does not touch the network at all. The FMS and an AGV simulator run on the same PC, as they will during development. The FMS sends its command to `127.0.0.1`, port 5011. Windows sees that this address means "this PC", so it does not build a frame or pass it to a network card. It turns the packet around inside the network stack and puts it straight into the receive buffer of the program that owns UDP port 5011.

## Step by step
- 1. The FMS calls `SendAsync(bytes, new IPEndPoint(IPAddress.Loopback, 5011))`. `IPAddress.Loopback` is `127.0.0.1`.
- 2. Windows TCP/IP checks the destination. Any address that starts with 127 is a **loopback** address, so the packet goes to the internal loopback interface, not to a network card.
- 3. The stack reads the UDP header, finds the socket bound to port 5011 (the simulator), and delivers it. The simulator's `ReceiveAsync` returns with `RemoteEndPoint` = `127.0.0.1:5000`, so it knows where to reply.

## Key words on this slide
- **127.0.0.1 (loopback)**: an address every machine has, which always means "myself". The whole range 127.0.0.0/8 is reserved for this. The name `localhost` normally resolves to it.
- **Loopback interface**: a pretend network card inside the operating system. Packets sent to it come straight back in. `ipconfig` does not list it, but `route print` shows its routes.
- **Turns it around**: there is no MAC header, no ARP and no cable. The IP and UDP headers are still there, so ports work exactly as on a real network.
- **Network card: not used**: unplug the cable and this still works. That is why it is the right setup for the simulator.
- **Microseconds**: a loopback round trip is typically well under 0.1 ms, because only memory is copied.

## Things that catch people out
- **Ports must differ**: on one PC, only one program can own UDP port 5000. So the FMS and the simulator, or 20 simulated AGVs, each need their own port (5011, 5012 ...). That is the simulator setup from slide 13.
- **Own address works too**: sending to the PC's own address `192.168.10.5` also stays inside the PC. Windows notices it is its own address and loops it back, without sending it on the wire.
- **Bound to the wrong address**: a program bound only to `127.0.0.1` cannot be reached from other machines. Bind to `IPAddress.Any` (0.0.0.0) to accept packets on every interface, or to one card's address to accept only there.

## Nearest C++ idea
The same: `inet_pton(AF_INET, "127.0.0.1", &addr.sin_addr)` and `sendto()`. The `INADDR_LOOPBACK` constant is 127.0.0.1, and `INADDR_ANY` is 0.0.0.0.</aside>
</section>'''

S["trip2"] = rf'''<section>
<p class="eyebrow">Worked example 2 of 3 · same network</p>
<h2 class="title">Same network: straight to the machine, by its MAC</h2>
<svg style="margin-top:44px"></svg>
{F("RFC 1122; RFC 826, ARP; IEEE 802.1D, MAC bridges")}
<aside>## The idea in plain words
Now the FMS on 192.168.10.5 sends a command to the real AGV 2 on 192.168.10.12. Both are on the same network, so no router is needed. The FMS PC finds AGV 2's MAC address with ARP and sends a frame addressed to that MAC. The switch, and the Wi-Fi access point after it, read only the MAC address and pass the frame towards AGV 2. They do not change anything in it: the IP addresses and the MAC addresses are the same at both ends.

## Step by step
- 1. **Same network?** Windows applies the mask /24 to both addresses: 192.168.10.5 and 192.168.10.12 both give 192.168.10. Same network, so send directly (slide 5).
- 2. **Find the MAC.** Windows looks for 192.168.10.12 in its ARP cache. If it is not there, it broadcasts "who has 192.168.10.12?" and AGV 2 answers with its MAC (slide 6). The answer is cached, so this happens only now and then.
- 3. **Build the frame.** MAC header: from the FMS PC's card to AGV 2's MAC. IP header: from .5 to .12. UDP header: port 5000 to 5000. Then the data.
- 4. **The switch forwards it.** The switch has learned on which of its ports AGV 2's MAC was seen (behind the access point) and sends the frame only there. The access point sends it over the radio to AGV 2, which acknowledges it at the radio level.
- 5. **AGV 2 takes it in.** Its card accepts the frame because the MAC matches. Its IP layer sees its own address. Its UDP layer hands the data to the program on port 5000.

## Key words on this slide
- **Switch**: works at layer 2. It reads only the destination MAC address and never changes the frame.
- **AP (access point)**: a bridge between the cable and Wi-Fi. It changes the frame's format from Ethernet to Wi-Fi and back, but the MAC addresses and everything inside stay the same.
- **Reads the MAC, changes nothing**: this is the main difference from the next slide. Inside one network, nobody rewrites the headers.
- **Typical time**: well under 1 ms on a cable; a few milliseconds over Wi-Fi, more during roaming (slide 20).

## What can go wrong here
- **Wrong mask** on one side: the FMS thinks the AGV is on another network and sends it to the gateway instead.
- **Duplicate IP**: two devices answer the ARP question, and frames go to the wrong one now and then.
- **AGV out of Wi-Fi coverage**: ARP gets no answer, so the packet is dropped before it is even sent. `arp -a` shows no entry for .12.

## Nearest C++ idea
Nothing changes in your code compared with the first example, except the address: `sendto()` to 192.168.10.12. All of steps 1 to 4 are done by the operating system and the network devices.</aside>
</section>'''

S["trip3"] = rf'''<section>
<p class="eyebrow">Worked example 3 of 3 · other network</p>
<h2 class="title">Other network: via the router, with new MACs at each hop</h2>
<svg style="margin-top:44px"></svg>
{F("RFC 1122; RFC 1812, Requirements for IP Version 4 Routers")}
<aside>## The idea in plain words
Last trip: the FMS on 192.168.10.5 sends a request to the PLC on 192.168.20.10, which is on the equipment network. The FMS PC cannot reach it directly, so it sends the frame to its **default gateway**, the router. The trick to remember: **the IP addresses stay the same for the whole trip, but the MAC addresses are new on every hop.** The IP header says where the packet is finally going; the MAC header only says who the next stop is.

## Step by step
- 1. **Same network?** 192.168.20.10 with mask /24 gives 192.168.20, which is not the FMS PC's network. So the packet must go to the gateway, 192.168.10.1 (slide 5).
- 2. **Find the gateway's MAC.** Windows runs ARP for **192.168.10.1**, the router, not for the PLC. The PLC is on another network, so it would never hear the ARP broadcast.
- 3. **Hop 1.** The frame goes out with MAC header "FMS PC to router" and IP header "192.168.10.5 to 192.168.20.10".
- 4. **The router decides.** It removes the MAC header, reads the destination IP, finds in its routing table that 192.168.20.0/24 is on its other port, and lowers the packet's **TTL** by one. If a firewall is built in, it checks its rules here (slide 18).
- 5. **Hop 2.** The router runs ARP on the equipment network for 192.168.20.10, then sends a new frame: MAC header "router to PLC", the same IP header "192.168.10.5 to 192.168.20.10".
- 6. **The PLC takes it in** and sees the sender as 192.168.10.5. Its reply goes the same way back: to its own gateway, 192.168.20.1, then to the FMS PC.

## Key words on this slide
- **Hop**: one link between two devices that read the IP header. This trip has two hops; a trip across the internet often has 10 to 20. `tracert 192.168.20.10` lists them.
- **Router**: works at layer 3. It has one address and one MAC on each network it joins.
- **IP kept, MAC new**: the routers on the way rewrite the MAC header at every hop and leave the IP addresses alone. (NAT, slide 18, is the exception: it also rewrites the IP address and port.)
- **TTL (time to live)**: a counter in the IP header, lowered by one at each router. When it reaches 0 the packet is dropped. It stops packets circling forever if routes form a loop. `tracert` uses it to find each hop.
- **Both sides need a gateway**: the reply must find its way back. If the PLC has no gateway set, or the wrong one, the FMS's request arrives but the reply never leaves the equipment network. This "one way works" fault is very common with PLCs and I/O modules.

## Typical time
Each router adds a little, usually well under a millisecond on a local site. A firewall that inspects every packet can add more.

## Nearest C++ idea
Again, nothing in your code changes: `sendto()` to 192.168.20.10. Whether the packet goes direct or through a router is decided by the routing table, not by the program.</aside>
</section>'''

S["tripsum"] = rf'''<section>
<p class="eyebrow">Worked examples · summary</p>
<h2 class="title">The three trips side by side</h2>
<table class="tt" style="margin-top:36px;font-size:26px"><tbody>
<tr><th></th><th>Same machine</th><th>Same network</th><th>Other network</th></tr>
<tr><td>Example</td><td class="s">FMS to simulator</td><td class="s">FMS to AGV 2</td><td class="s">FMS to PLC</td></tr>
<tr><td>Destination IP</td><td class="m">127.0.0.1</td><td class="m">192.168.10.12</td><td class="m">192.168.20.10</td></tr>
<tr><td>ARP asks for</td><td class="s">Nothing</td><td class="s">The AGV's MAC</td><td class="s">The router's MAC</td></tr>
<tr><td>MAC header</td><td class="s">None</td><td class="s">FMS to AGV, unchanged</td><td class="s">New at each hop</td></tr>
<tr class="hl"><td>IP header</td><td>Unchanged</td><td>Unchanged</td><td>Unchanged</td></tr>
<tr><td>Devices on the way</td><td class="s">None</td><td class="s">Switch, access point</td><td class="s">Switch, router, switch</td></tr>
<tr><td>Typical time</td><td class="s">Microseconds</td><td class="s">Under 1 ms wired, ms on Wi-Fi</td><td class="s">Same, plus a little per router</td></tr>
</tbody></table>
{F("summary of slides 7 to 9")}
<aside>## The idea in plain words
One table to remember the three trips. Read a column to recall one trip; read a row to see how one thing changes with distance.

## Row by row
- **Destination IP**: the only thing your program chooses. Everything else in the table follows from it and from the PC's address, mask and gateway.
- **ARP asks for**: nothing on the same machine; the destination itself on the same network; the **gateway** when the destination is on another network. A common surprise: `arp -a` on the FMS PC never shows the PLC's MAC, only the router's.
- **MAC header**: none for loopback; the same from end to end inside one network; rewritten by every router.
- **IP header**: always unchanged from sender to receiver (except through NAT, slide 18). That is why the PLC sees the FMS PC's real address and can reply to it.
- **Devices on the way**: switches and access points work on MAC addresses (layer 2), routers on IP addresses (layer 3).
- **Typical time**: orders of magnitude on a local site. Wi-Fi to an AGV is usually the slowest and least steady part of any trip (slide 20).

## How to use this when something fails
- Loopback works but the real AGV does not: the problem is outside the PC (address, Wi-Fi, firewall for traffic from outside).
- AGVs on the same network work but the PLC on another network does not: check the gateway on **both** ends, then the router's firewall rules. `tracert` shows how far the packet gets.

## Try it
On a Windows PC: `ping 127.0.0.1`, then `ping` a machine on your own network, then `ping` one on another network. Compare the times. Then run `arp -a`: you will find the MAC of the machine on your network and of your gateway, but not of the machine on the other network.</aside>
</section>'''

for k, v in S.items():
    (D / f"{k}.html").write_text(v)
print(len(S))
