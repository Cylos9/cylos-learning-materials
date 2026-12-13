import pathlib
D = pathlib.Path(__file__).parent.parent / "msmq" / "slides"
S = {}
def F(src): return f'<div class="footer"><span>Source: {src}</span><span>1 / 24</span></div>'
LM = "Microsoft Learn, Message Queuing (MSMQ) and System.Messaging"

S["flow"] = rf'''<section>
<p class="eyebrow">03 MSMQ · underneath</p>
<h2 class="title">Underneath, each PC's queue manager stores the message, then forwards it</h2>
<svg style="margin-top:24px"></svg>
{F("Microsoft Learn, Message Queuing architecture")}
<aside>## The idea in plain words
Your program never sends a message over the network itself. It hands the message to the **queue manager**, the MSMQ service running on its own PC. The queue manager saves it to disk first, and only then tries to deliver it. If the other PC is off, the message simply waits. This "save, then forward" approach is called **store and forward**, like a postal system with a post office in every town.

## The four steps
- 1. **Store**: `Send` calls the MSMQ runtime library (`mqrt.dll`) inside your process, which passes the message to the local queue manager over a local channel. For a remote queue, the queue manager puts it in an **outgoing queue** on disk, then `Send` returns. Your program can now exit.
- 2. **Forward**: the queue manager connects to the other PC's queue manager on **TCP port 1801** (MSMQ's own protocol) and sends the message. The receiver confirms with an acknowledgement at the session level. Without confirmation, it retries, with growing intervals, for as long as the message's time limit allows.
- 3. **Store at destination**: PC 2's queue manager writes the message into the destination queue on its disk. For transactional messages, extra acknowledgements and sequence numbers make sure each message is stored exactly once and in order.
- 4. **Receive**: the receiver's `Receive` asks its local queue manager for the next message.

## Same PC (the common IPC case)
If sender and receiver are on the same PC, there is no outgoing queue and no network: the queue manager writes straight into the local queue. Everything else (disk storage, transactions, waiting for the receiver) is the same.

## Key words
- **Queue manager (QM)**: the core of the MSMQ service `mqsvc.exe`. One per PC.
- **mqrt.dll**: the MSMQ runtime. `System.Messaging` is a .NET wrapper around it. C++ programs can call it directly (`MQSendMessage`, `MQReceiveMessage`).
- **Ports**: TCP 1801 for messages; RPC ports (135, 2101, 2103, 2105) for remote reads and admin; UDP 1801 and 3527 for some features. Firewalls must allow these between PCs.</aside>
</section>'''

S["storage"] = rf'''<section>
<p class="eyebrow">03 MSMQ · underneath</p>
<h2 class="title">Messages live in memory-mapped files in the MSMQ storage folder</h2>
<div class="cols2 top" style="margin-top:56px">
<div class="rows">
<div class="row"><span class="k">p0000001.mq</span><span class="v">Recoverable and transactional messages</span></div>
<div class="row"><span class="k">r0000001.mq</span><span class="v">Express messages that did not fit in memory</span></div>
<div class="row"><span class="k">j0000001.mq</span><span class="v">Journal copies</span></div>
<div class="row"><span class="k">l0000001.mq</span><span class="v">Index of free space in p and j files</span></div>
<div class="row"><span class="k">MQTrans.lg1/2</span><span class="v">State of open transactions</span></div>
</div>
<div class="item"><h3>C:\Windows\System32\msmq\storage</h3><p class="desc">Each .mq file is up to 4 MB and is mapped into the service's memory. The service, not your code, reads and writes them.</p><p class="kw">memory-mapped files · storage quota</p></div>
</div>
<div class="spacer"></div>
<p class="callout">A queue that nobody reads keeps growing until the quota is full. Then every Send on the PC fails.</p>
{F("Microsoft Learn, MSMQ Storage Folder Files")}
<aside>## The idea in plain words
MSMQ keeps messages in a set of files on disk, in a folder owned by the MSMQ service. These are not one file per queue; they are shared blocks of up to 4 MB each that hold messages from all queues. The service maps them into memory, so reading and writing is fast, and the disk copy makes them survive a restart.

## The files
- **p*.mq (persistent)**: recoverable messages, including all transactional ones.
- **r*.mq**: express (non-recoverable) messages normally stay in RAM; this file is only overflow when RAM is short. They are not kept across a restart.
- **j*.mq**: journal messages (copies of removed messages, if journaling is on).
- **l*.mq**: a bitmap index that tells the service which parts of the p and j files are in use.
- **MQTrans.lg1 / lg2, MQInSeqs.lg1 / lg2**: logs for open transactions and for the order of received transactional messages. Two files each, written alternately, so one is always intact.
- **QMLog**: a history of queue manager processing.

## Key words
- **Memory-mapped file**: a file the OS maps into a process's address space, so the process reads it like memory. C++: `CreateFileMapping` / `MapViewOfFile`, or `mmap` on Linux.
- **Storage quota**: a limit on total message storage for the PC (set in Message Queuing properties), plus optional per-queue limits. When it is full, sends fail with "insufficient resources".
- **Fragmentation**: MSMQ needs free space inside the 4 MB files; a few very old messages can keep whole files alive. That is why stuck queues should be purged.

## Practical rules
- Never edit or copy these files by hand while the service runs.
- Watch queue lengths. A dead receiver service shows up as a growing queue, not as an error.
- Turn journaling off unless someone reads the journal.</aside>
</section>'''

S["inspect"] = rf'''<section>
<p class="eyebrow">03 MSMQ · inspecting</p>
<h2 class="title">You can look inside queues without writing code</h2>
<table class="tt" style="margin-top:40px" data-compact="1"><tbody>
<tr><th>Task</th><th>Where or command</th></tr>
<tr><td>Browse queues and messages</td><td class="m">compmgmt.msc → Services and Applications → Message Queuing</td></tr>
<tr><td>Is MSMQ running?</td><td class="m">Get-Service MSMQ</td></tr>
<tr class="hl"><td>Queue lengths</td><td class="m">Get-MsmqQueue -QueueType Private | ft QueueName, MessageCount</td></tr>
<tr><td>Read one message</td><td class="m">Get-MsmqQueue -Name agv.orders | Receive-MsmqQueue -Peek -RetrieveBody</td></tr>
<tr><td>Empty a queue</td><td class="m">Get-MsmqQueue -Name agv.orders | Clear-MsmqQueue</td></tr>
<tr><td>Dead letters</td><td class="m">System Queues → Transactional dead-letter messages</td></tr>
</tbody></table>
{F("Microsoft Learn, MSMQ PowerShell module")}
<aside>## The idea in plain words
When the system misbehaves, the first question is usually "are messages piling up somewhere?" You can answer it with the Computer Management window or a few PowerShell commands, without touching the code.

## Each row
- **Computer Management (compmgmt.msc)**: expand Services and Applications, then Message Queuing. You see Outgoing Queues, Private Queues, System Queues. Open a queue to see its messages with label, priority, size and arrival time. Right-click a queue for Properties (including **Security**, where you grant a service account Send/Receive rights), and All Tasks, Purge.
- **Get-Service MSMQ**: the MSMQ service status. If it is stopped, every send and receive fails.
- **Get-MsmqQueue**: lists queues with `MessageCount`. `ft` is short for `Format-Table`. A count that keeps rising means the receiver is down or too slow.
- **Receive-MsmqQueue -Peek -RetrieveBody**: shows the next message, including its body, without removing it. Without `-Peek` it removes the message, so be careful on a real system.
- **Clear-MsmqQueue**: deletes all messages. Only on test machines, or when you are sure.
- **Dead-letter queues**: under System Queues. If messages "disappear", look here first; the message's class property says why it failed (for example, sent to a transactional queue without a transaction).
- **Outgoing queues**: messages waiting for another PC. Their state shows "Connected", "Waiting to connect" or "Inactive". Stuck outgoing queues usually mean a firewall or name problem.

## Key words
- **Purge**: delete all messages in a queue.
- **MSMQ PowerShell module**: installed with MSMQ on Windows 8 / Server 2012 and later. Also `New-MsmqQueue`, `Send-MsmqQueue`, `Set-MsmqQueueAcl`.</aside>
</section>'''

S["dotnet"] = rf'''<section>
<p class="eyebrow">04 Today · .NET versions</p>
<h2 class="title">System.Messaging exists only on .NET Framework</h2>
<div class="cols3">
<div class="item"><h3>Stay on .NET Framework</h3><p class="desc">System.Messaging keeps working on 4.8. The usual choice for an existing system.</p><p class="kw mono">System.Messaging.dll · .NET Framework 4.8</p></div>
<div class="item"><h3>Community port</h3><p class="desc">A copy of System.Messaging for modern .NET, same API, different namespace. Not supported by Microsoft.</p><p class="kw mono">MSMQ.Messaging · Experimental.System.Messaging</p></div>
<div class="item"><h3>Through a framework</h3><p class="desc">Libraries that wrap MSMQ for modern .NET, often as one transport among others.</p><p class="kw mono">CoreWCF.MSMQ · NServiceBus MSMQ transport</p></div>
</div>
<div class="spacer"></div>
<p class="callout">Microsoft closed the request to port System.Messaging to .NET Core in October 2019.</p>
{F("Particular Software blog, MSMQ is dead (2020); NuGet package pages")}
<aside>## The idea in plain words
If a codebase uses `System.Messaging`, it targets **.NET Framework** (the old, Windows-only .NET, last version 4.8). Microsoft decided not to bring `System.Messaging` to modern .NET (.NET Core, .NET 5 to 10). So a project that wants both MSMQ and modern .NET must use a third-party package.

## The three options
- **Stay on .NET Framework 4.8**: still supported as part of Windows, gets security fixes, but no new features. Our AGV-FMS project uses .NET 10, so this code could not be dropped into it directly.
- **Community ports**:
  - `MSMQ.Messaging` (MIT licence, github.com/weloytty/MSMQ.Messaging): a port of the original code to .NET Standard 2.0, which modern .NET can use. Change `using System.Messaging;` to `using MSMQ.Messaging;` and most code compiles. Last updated in 2022.
  - `Experimental.System.Messaging`: a similar port.
  - Risk: no Microsoft support; it still needs MSMQ installed on Windows.
- **Frameworks**:
  - `CoreWCF.MSMQ`: MSMQ binding for CoreWCF, the community port of WCF server to modern .NET. Useful if an existing system uses WCF with `netMsmqBinding`.
  - **NServiceBus** (Particular Software, commercial) has an MSMQ transport and lets you switch later to RabbitMQ or Azure Service Bus with little code change.

## Key words
- **.NET Framework vs .NET**: two runtimes. Framework is built into Windows, version 4.x. ".NET" (Core) is cross-platform, version 5+. The C# deck covers the modern one.
- **.NET Standard 2.0**: an API set that both runtimes implement, so one library can serve both.

## How to check a codebase
Open a `.csproj`: `<TargetFrameworkVersion>v4.8</TargetFrameworkVersion>` or a reference to `System.Messaging` means .NET Framework.</aside>
</section>'''

S["legacy"] = rf'''<section>
<p class="eyebrow">04 Today · status</p>
<h2 class="title">MSMQ still ships with Windows, but nothing new is built on it</h2>
<div class="cols2">
<div class="item"><h3>Legacy, still maintained</h3><p class="desc">It is an optional Windows feature that still gets security fixes, but no new features or modern .NET support.</p><p class="kw">Dec 2025: a security update broke MSMQ and needed an urgent fix</p></div>
<div class="item"><h3>Modern alternatives</h3><p class="desc">Same PC: named pipes or gRPC. Across PCs: a message broker such as RabbitMQ or Azure Service Bus.</p><p class="kw">named pipes · gRPC · RabbitMQ · Azure Service Bus · Kafka</p></div>
</div>
<div class="spacer"></div>
<p class="callout">Security: keep TCP 1801 closed to untrusted networks. A 2023 flaw (QueueJumper) allowed remote code execution through it.</p>
{F("Microsoft 365 message center MC1199746; MSRC CVE-2023-21554; Particular Software blog")}
<aside>## The idea in plain words
MSMQ is **legacy**: it works, Microsoft still includes it in Windows and fixes security problems, but it is not being developed, and modern .NET does not support it out of the box. Existing systems keep it because it works and replacing it is costly. New systems use other tools.

## Status, with evidence
- **Still in Windows**: MSMQ is an optional feature in Windows 10/11 and Windows Server. In December 2025 a Windows security update broke MSMQ on several Windows Server versions, and Microsoft shipped an out-of-band fix on 18 December 2025 (message center MC1199746). So it is still in use and still patched.
- **Not in modern .NET**: the `System.Messaging` port request was closed in 2019 (slide 21). Particular Software, a big MSMQ user, wrote in 2020 that "for all practical purposes, MSMQ is dead" for new systems.
- **Security**: **CVE-2023-21554 "QueueJumper"** (April 2023) was a critical flaw: anyone who could reach TCP port 1801 could run code on the PC. Patched, but it shows why port 1801 should never be open to the internet.

## Alternatives, by need
- **Same PC, request/response**: **named pipes** (fast, built into Windows and .NET: `NamedPipeServerStream`) or **gRPC** over named pipes or Unix domain sockets. Both ends must be running.
- **Same process**: `System.Threading.Channels`, a fast in-memory producer/consumer queue.
- **Durable queue across PCs, on premises**: **RabbitMQ** (a broker server; queues, acknowledgements, priorities), or **ActiveMQ**.
- **Cloud**: **Azure Service Bus**, the closest Microsoft equivalent, with queues, topics, transactions and dead-lettering, very similar ideas to MSMQ.
- **Event streams and replay**: **Kafka**.

## Key words
- **Message broker**: a central server that holds the queues. MSMQ is different: every PC runs its own queue manager, with no central server.

## For our AGV FMS
No decision needed now. When we design the WMS link and the AGV link, we can choose between these, and the MSMQ ideas (durable queue, transactions, dead letters) carry over.</aside>
</section>'''

S["tryit"] = rf'''<section>
<p class="eyebrow">Try it</p>
<h2 class="title">A small exercise, on a test PC only</h2>
<div class="cols3">
<div class="item"><span class="num">1</span><h3>Turn MSMQ on</h3><p class="desc">Windows Features → Microsoft Message Queue (MSMQ) Server. It is part of Windows; nothing is downloaded.</p></div>
<div class="item"><span class="num">2</span><h3>Send and peek</h3><p class="desc">Create a private queue in PowerShell, send a message, then look at it in Computer Management.</p></div>
<div class="item"><span class="num">3</span><h3>Stop and restart</h3><p class="desc">Restart the MSMQ service. Recoverable messages are still there; express ones are gone.</p></div>
</div>
<div class="spacer"></div>
<p class="callout">On a shared or production system, first ask which queues and services are safe to touch. Never purge a production queue.</p>
{F("Microsoft Learn, Install Message Queuing; MSMQ PowerShell module")}
<aside>## The idea in plain words
The fastest way to understand MSMQ is to watch a message sit in a queue. You can do this on any Windows 10/11 Pro PC in about ten minutes, with no code. It changes your PC's settings (adds a Windows feature and a service), so do it on a test PC or a VM if you prefer, and you can turn it off again the same way.

## Step 1: turn MSMQ on
- Start menu, "Turn Windows features on or off", tick **Microsoft Message Queue (MSMQ) Server**, and keep only "MSMQ Server Core". OK.
- Or, in an admin PowerShell: `Enable-WindowsOptionalFeature -Online -FeatureName MSMQ-Server -All`.
- This installs from Windows itself, not from the internet. Check: `Get-Service MSMQ` shows Running.

## Step 2: send and peek
In an admin PowerShell:
- `New-MsmqQueue -Name test.orders -QueueType Private`
- `$q = Get-MsmqQueue -Name test.orders`
- `Send-MsmqQueue -InputObject $q -Body "order 42" -Label "test" -Recoverable`
- `Send-MsmqQueue -InputObject $q -Body "express one" -Label "express"`
- `Get-MsmqQueue -Name test.orders | ft QueueName, MessageCount` shows 2.
- Open `compmgmt.msc`, Message Queuing, Private Queues, test.orders, Queue messages. You see both labels.

## Step 3: restart
- `Restart-Service MSMQ`, then count again: 1. The recoverable message survived on disk; the express one was in memory only. This is slide 19 in action.
- `Get-MsmqQueue -Name test.orders | Receive-MsmqQueue` removes it.

## Clean up
`Remove-MsmqQueue -Name test.orders`, and untick the Windows feature if you do not want MSMQ any more.

## Next step with code
Write a .NET Framework 4.8 console app (or a .NET 10 app with the `MSMQ.Messaging` package) using slide 15's code. Adding a NuGet package downloads it from nuget.org.</aside>
</section>'''

S["sources"] = rf'''<section>
<p class="eyebrow">Sources</p>
<h2 class="title">Where to read more</h2>
<div class="links" style="margin-top:32px;gap:10px;font-size:22px">
<a href="https://learn.microsoft.com/en-us/dotnet/core/extensions/windows-service" target="_blank">Create a Windows Service using BackgroundService <span class="s">· Microsoft Learn</span></a>
<a href="https://learn.microsoft.com/en-us/windows/win32/services/services" target="_blank">Services (Win32): SCM, ServiceMain, accounts <span class="s">· Microsoft Learn</span></a>
<a href="https://learn.microsoft.com/en-us/dotnet/api/system.messaging.messagequeue" target="_blank">System.Messaging.MessageQueue class <span class="s">· Microsoft Learn</span></a>
<a href="https://learn.microsoft.com/en-us/previous-versions/windows/desktop/legacy/ms711436(v=vs.85)" target="_blank">Message Queuing messages (MSMQ reference) <span class="s">· Microsoft Learn</span></a>
<a href="https://learn.microsoft.com/en-us/previous-versions/windows/desktop/legacy/ms704178(v=vs.85)" target="_blank">MSMQ storage folder files <span class="s">· Microsoft Learn</span></a>
<a href="https://particular.net/blog/msmq-is-dead" target="_blank">MSMQ is dead (2020) <span class="s">· Particular Software</span></a>
<a href="https://www.nuget.org/packages/MSMQ.Messaging" target="_blank">MSMQ.Messaging and CoreWCF.MSMQ packages <span class="s">· NuGet</span></a>
<a href="https://mc.merill.net/message/MC1199746" target="_blank">MC1199746: MSMQ issue after the December 2025 update <span class="s">· Microsoft 365 message center</span></a>
<a href="https://msrc.microsoft.com/update-guide/vulnerability/CVE-2023-21554" target="_blank">CVE-2023-21554, MSMQ remote code execution <span class="s">· Microsoft Security Response Center</span></a>
<a href="https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html" target="_blank">MQTT Version 5.0 specification <span class="s">· OASIS</span></a>
<a href="https://www.vda.de/dam/jcr%3A09f03b91-13e2-4db3-bf30-4f221710071b/VDA5050-V3.0.0-2025-03.pdf" target="_blank">VDA 5050 interface (version 3.0, 2025) <span class="s">· VDA</span></a>
<a href="https://discourse.openrobotics.org/t/ros-2-kilted-kaiju-release/43902" target="_blank">ROS 2 Kilted Kaiju release: Zenoh Tier 1, DDS still default <span class="s">· Open Robotics</span></a>
</div>
{F("as listed")}
<aside>## How to use these
- Start with the **BackgroundService** page if you want to write a service in modern .NET; it has a full sample with install commands.
- The **Win32 Services** pages explain what happens underneath, in C and C++ terms, which should feel natural to you.
- The **MessageQueue class** page lists every method used in this deck, with examples.
- The **MSMQ reference** is the old but complete description of queues, messages, transactions and the C API (`MQSendMessage` and friends).
- The **Particular Software** post is a clear, opinionated explanation of why MSMQ is legacy.

Other NuGet package: https://www.nuget.org/packages/CoreWCF.MSMQ</aside>
</section>'''

for k, v in S.items():
    (D / f"{k}.html").write_text(v)
print(len(S))
