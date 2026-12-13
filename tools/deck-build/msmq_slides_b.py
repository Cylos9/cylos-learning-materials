import pathlib
D = pathlib.Path(__file__).parent.parent / "msmq" / "slides"
S = {}
def F(src): return f'<div class="footer"><span>Source: {src}</span><span>1 / 24</span></div>'
LM = "Microsoft Learn, Message Queuing (MSMQ) and System.Messaging"

S["mqwhat"] = rf'''<section>
<p class="eyebrow">02 MSMQ</p>
<h2 class="title">MSMQ is a mailbox between programs, kept safe by Windows</h2>
<div class="cols3">
<div class="item"><h3>Fire and forget</h3><p class="desc">The sender puts a message in a queue and moves on. It does not wait for the receiver.</p><p class="kw">asynchronous · decoupled</p></div>
<div class="item"><h3>Survives restarts</h3><p class="desc">Recoverable messages are written to disk, so a crash or reboot does not lose them.</p><p class="kw">recoverable · persistent</p></div>
<div class="item"><h3>Works across PCs</h3><p class="desc">If the other PC is offline, Windows keeps the message and delivers it later.</p><p class="kw">store and forward</p></div>
</div>
<div class="spacer"></div>
<p class="callout">MSMQ is a Windows feature, not a library. A Windows service named Message Queuing does the work.</p>
{F(LM)}
<aside>## The idea in plain words
**MSMQ (Microsoft Message Queuing)** lets one program leave a message for another program. The message waits in a **queue** until the receiver asks for it. Neither program needs the other to be running at the same moment. Windows itself stores the messages, so they are safe even if the programs crash.

## Key words on this slide
- **Queue**: an ordered list of messages with a name. First in, first out (with a priority option, slide 14).
- **Asynchronous**: the sender does not wait for an answer. If you need a reply, the receiver sends one back to a second queue.
- **Decoupled**: sender and receiver know only the queue name, not each other.
- **Recoverable**: a message flag. Recoverable messages are written to disk before `Send` returns. Non-recoverable ("express") messages stay in memory: faster, but lost on restart.
- **Store and forward**: if the receiving PC is unreachable, the sender's PC keeps the message and retries. Slide 18 shows how.
- **Message Queuing service**: the Windows service `MSMQ`, program `mqsvc.exe`. It owns all queues on the PC. Your program talks to it; it never reads queue files itself.

## History, briefly
MSMQ appeared in 1997 (Windows NT 4) and is still an optional Windows feature. It was widely used in .NET Framework and WCF systems in the 2000s and 2010s, which is why many existing systems still use it.

## Nearest C++ idea
A `std::queue` protected by a mutex, between producer and consumer threads. MSMQ is that, but across processes and computers, and stored on disk. Compared with other IPC you may know: a **named pipe** or **socket** needs both ends connected at the same time; a queue does not.</aside>
</section>'''

S["queues"] = rf'''<section>
<p class="eyebrow">02 MSMQ · queues</p>
<h2 class="title">Queues are private or public, and transactional or not</h2>
<table class="tt" style="margin-top:40px"><tbody>
<tr><th>Kind</th><th>What it means</th><th>When to use</th></tr>
<tr class="hl"><td style="white-space:nowrap">Private</td><td class="s">Known only to its own PC. No Active Directory needed.</td><td class="s">Most systems, and all same-PC IPC</td></tr>
<tr><td style="white-space:nowrap">Public</td><td class="s">Registered in Active Directory, so other PCs can look it up.</td><td class="s">Large domain networks</td></tr>
<tr class="hl"><td style="white-space:nowrap">Transactional</td><td class="s">Each message arrives exactly once, in order. Chosen when the queue is created.</td><td class="s">Orders, anything you must not lose</td></tr>
<tr><td style="white-space:nowrap">Non-transactional</td><td class="s">Faster, but no exactly-once or order guarantee.</td><td class="s">Status updates, telemetry</td></tr>
<tr><td style="white-space:nowrap">System queues</td><td class="s">Made by Windows: dead-letter, journal, outgoing.</td><td class="s">Where problem messages end up</td></tr>
</tbody></table>
{F(LM)}
<aside>## The idea in plain words
When a queue is created, two choices are fixed forever: **private or public** (who can find it), and **transactional or not** (how strict delivery is). IPC systems almost always use private queues; important messages use transactional ones.

## Each row
- **Private queue**: listed only in the local PC's storage. Other PCs can still send to it if they know the PC name (slide 13), but cannot search for it. Needs no domain, so it works on a standalone PC or a factory network.
- **Public queue**: published in **Active Directory** (an organization's network directory of users and computers). Needs MSMQ's "Directory Service Integration" feature and a domain. Less common.
- **Transactional queue**: guarantees **exactly once** (no duplicates, no loss) and **in order** (per sender). You must send and receive inside a transaction (slide 16). Sending to a transactional queue without a transaction fails silently: the message goes to the dead-letter queue. A classic bug.
- **Non-transactional queue**: messages may be lost (express) or, across networks, arrive out of order or twice. Fine when the next message makes the old one useless, like AGV position updates.
- **System queues**:
  - **Dead-letter queue**: where undeliverable messages go if the sender asked for it (expired, wrong queue type, no permission). There is one for transactional and one for non-transactional messages.
  - **Journal**: an optional copy of every message removed from a queue, for auditing. It grows forever unless purged.
  - **Outgoing queues**: temporary queues holding messages waiting to go to another PC.

## For an AGV system
Orders from the WMS: transactional. AGV position updates: non-transactional, or not via MSMQ at all.</aside>
</section>'''

S["names"] = rf'''<section>
<p class="eyebrow">02 MSMQ · naming</p>
<h2 class="title">A queue has a path name for humans and a format name for the wire</h2>
<div class="rows" style="margin-top:56px">
<div class="row" style="grid-template-columns:720px 1fr"><span class="k">.\private$\agv.orders</span><span class="v">Path name. Local private queue. The dot means "this PC".</span></div>
<div class="row" style="grid-template-columns:720px 1fr"><span class="k">FormatName:DIRECT=OS:PC01\private$\agv.orders</span><span class="v">Private queue on PC01, found by computer name.</span></div>
<div class="row" style="grid-template-columns:720px 1fr"><span class="k">FormatName:DIRECT=TCP:10.0.0.5\private$\agv.orders</span><span class="v">Same, by IP address. Works without name lookup.</span></div>
<div class="row" style="grid-template-columns:720px 1fr"><span class="k">PC01\agv.orders</span><span class="v">Path name of a public queue. Looked up in Active Directory.</span></div>
</div>
<div class="spacer"></div>
<p class="callout">Rule of thumb: path names to create and open local queues; DIRECT format names to send to another PC.</p>
{F(LM)}
<aside>## The idea in plain words
You can name a queue in two ways. A **path name** is the friendly form (`.\private$\agv.orders`). MSMQ must translate it, which for remote or public queues needs a lookup. A **format name** says exactly how to reach the queue, so no lookup is needed. In real code you will see both, usually in a config file.

## Each row
- **`.\private$\agv.orders`**: `.` = this PC, `private$` = the private queue folder, `agv.orders` = queue name. Names are not case-sensitive. Use this with `MessageQueue.Create` and `MessageQueue.Exists`, which only work with path names.
- **`FormatName:DIRECT=OS:PC01\...`**: DIRECT means "go straight there, do not ask Active Directory". `OS:` means the computer name is resolved by the operating system (DNS or NetBIOS).
- **`FormatName:DIRECT=TCP:10.0.0.5\...`**: the same, with an IP address. Also `HTTP:` and `HTTPS:` exist (MSMQ over IIS) but are rare.
- **`PC01\agv.orders`**: a public queue's path name. MSMQ asks Active Directory for its ID, then uses a `PUBLIC=<guid>` format name internally.

## Key words
- **Path name**: human-readable; translated before use.
- **Format name**: the "address" MSMQ really uses.
- **Remote reading**: sending to a remote queue is normal and reliable (store and forward). Receiving from a remote queue works but is slower and fragile; the usual design is "send remote, read local": each service reads only queues on its own PC.

## Nearest C++ idea
A path name is like a hostname, a format name like a resolved IP address and port.</aside>
</section>'''

S["message"] = rf'''<section>
<p class="eyebrow">02 MSMQ · messages</p>
<h2 class="title">A message is a body plus a few useful properties</h2>
<div class="cols2 wide-left top">
<table class="tt half" data-compact="1"><tbody>
<tr><th>Property</th><th>Use</th></tr>
<tr class="hl"><td class="m">Body</td><td class="s">Your object, turned into bytes by a formatter</td></tr>
<tr><td class="m">Label</td><td class="s">Short text you can read in the admin tools</td></tr>
<tr><td class="m">Priority</td><td class="s">0 to 7; higher is received first</td></tr>
<tr><td class="m">Recoverable</td><td class="s">Write to disk, survive restarts</td></tr>
<tr><td class="m">TimeToBeReceived</td><td class="s">Expire if nobody reads it in time</td></tr>
<tr><td class="m">CorrelationId</td><td class="s">Link a reply to its request</td></tr>
</tbody></table>
<div class="item"><h3>Formatter</h3><p class="desc">Turns your object into the body bytes and back. Sender and receiver must use the same one.</p><p class="kw mono">XmlMessageFormatter · BinaryMessageFormatter</p><p class="desc" style="margin-top:24px">Limit: 4 MB per message. Send a file path, not the file.</p></div>
</div>
{F(LM)}
<aside>## The idea in plain words
A message is not just your data. It is your data (the **body**) plus a small header of properties that MSMQ understands: how important it is, whether to keep it on disk, how long it may wait, and so on.

## The properties
- **Body**: the payload. In `System.Messaging` you assign any object; the formatter serializes it.
- **Label**: a free text up to 250 characters. Handy for debugging, because admin tools show it without decoding the body. Example: "order 42".
- **Priority**: `MessagePriority.Lowest` (0) to `Highest` (7), default Normal (3). Higher priority messages jump ahead in the queue. **Important: transactional queues ignore priority.** Every transactional message is treated as priority 0. If a design relies on MSMQ priority (for example, urgent orders first), check that the queue is not transactional.
- **Recoverable**: false by default in `System.Messaging` for non-transactional queues. Messages sent in a transaction are always recoverable.
- **TimeToBeReceived / TimeToReachQueue**: time limits. An expired message is discarded, or moved to the dead-letter queue if `UseDeadLetterQueue` is true.
- **CorrelationId** and **ResponseQueue**: for request and reply. The receiver sends the answer to `ResponseQueue`, setting `CorrelationId` to the request's `Id`.

## Formatters
- **XmlMessageFormatter** (default): XML text. You must tell the receiver which types to expect: `new XmlMessageFormatter(new[] {{ typeof(Order) }})`. Readable and portable.
- **BinaryMessageFormatter**: .NET binary serialization. Compact, but uses `BinaryFormatter`, which is insecure and removed in modern .NET. Avoid for new code.
- **ActiveXMessageFormatter**: for C++/COM programs that also use the queue.
- Many teams send JSON text instead (body as a string or bytes), so non-.NET programs can read it.

## Limit
A message body plus properties cannot exceed **4 MB**.</aside>
</section>'''

S["send"] = rf'''<section>
<p class="eyebrow">02 MSMQ · in C#</p>
<h2 class="title">Sending and receiving take a few lines with System.Messaging</h2>
<div class="cols2 top">
<div><p class="label">Sender</p><pre class="code sm">const string Q = @".\private$\agv.orders";
if (!MessageQueue.Exists(Q))
    MessageQueue.Create(Q, true); <span class="c">// transactional</span>

using (var q = new MessageQueue(Q))
{{
    var order = new Order {{ Id = 42, To = "B7" }};
    q.Send(order, "order 42",
        <span class="a">MessageQueueTransactionType.Single</span>);
}}</pre></div>
<div><p class="label">Receiver</p><pre class="code sm">using (var q = new MessageQueue(Q))
{{
    q.Formatter = new XmlMessageFormatter(
        new[] {{ typeof(Order) }});
    Message m = q.Receive(
        TimeSpan.FromSeconds(5),
        <span class="a">MessageQueueTransactionType.Single</span>);
    var order = (Order)m.Body;
}}</pre></div>
</div>
<div class="spacer"></div>
<p class="callout">Receive blocks until a message arrives or the timeout passes, then throws a MessageQueueException.</p>
{F("Microsoft Learn, System.Messaging.MessageQueue")}
<aside>## The idea in plain words
`MessageQueue` is one object per queue. The sender calls `Send(object)`. The receiver calls `Receive()`, which waits for the next message, removes it from the queue, and gives it back. That is all the basic API.

## Key words, sender
- **System.Messaging**: the .NET Framework assembly for MSMQ. Add a reference to `System.Messaging.dll`. Not available on modern .NET (slide 21).
- **MessageQueue.Exists / Create**: check and create a local queue by path name. `Create(path, true)` makes it transactional. Creating needs admin rights; production code usually creates queues in the installer, not at run time.
- **using (var q = ...)**: `MessageQueue` holds a native handle, so dispose it. C++: RAII.
- **Send(body, label, transactionType)**: the body is serialized by `q.Formatter` (XML by default). The label is "order 42".
- **MessageQueueTransactionType.Single**: "wrap just this one call in its own transaction". Needed for transactional queues. Use `None` for non-transactional ones. Getting this wrong is the dead-letter bug from slide 12.

## Key words, receiver
- **Formatter**: the receiver must set a formatter that knows the body type, or `m.Body` throws.
- **Receive(timeout, transactionType)**: blocks the thread. If nothing arrives in 5 seconds it throws `MessageQueueException` with `MessageQueueErrorCode.IOTimeout`. Catch that specific code and loop; it is normal, not an error.
- **Peek()**: like Receive, but leaves the message in the queue.
- **m.Body**: deserializes and returns the object; cast it to your type.

## Nearest C++ idea
`Send` is `queue.push(x)`, `Receive` is a blocking `pop` with `condition_variable::wait_for`.</aside>
</section>'''

S["tx"] = rf'''<section>
<p class="eyebrow">02 MSMQ · transactions</p>
<h2 class="title">A transaction makes receive, work and send happen together, or not at all</h2>
<pre class="code" style="margin-top:40px">using (var tx = new MessageQueueTransaction())
{{
    tx.Begin();
    Message m = ordersQ.Receive(TimeSpan.FromSeconds(5), tx);   <span class="c">// taken, but only tentatively</span>
    var order = (Order)m.Body;

    int agv = ChooseAgv(order);                                  <span class="c">// your logic</span>
    assignQ.Send(new Assignment(order.Id, agv), tx);             <span class="c">// not visible yet</span>

    <span class="a">tx.Commit();</span>   <span class="c">// now both happen</span>
}}  <span class="c">// no Commit (exception, crash)? Abort: the order goes back into ordersQ</span></pre>
<div class="spacer"></div>
<p class="callout">Exactly-once means MSMQ will not lose or duplicate the message. Your own code must still avoid doing outside work twice.</p>
{F("Microsoft Learn, System.Messaging.MessageQueueTransaction")}
<aside>## The idea in plain words
Imagine the dispatcher takes an order out of the queue and then crashes before it sends the AGV assignment. Without a transaction, the order is gone. With a transaction, the receive is only tentative: if the code does not reach `Commit`, MSMQ puts the order back as if nothing happened. Receive, send and commit form one unit: all or nothing.

## Key words on this slide
- **MessageQueueTransaction**: an MSMQ-only ("internal") transaction. It can include several queues on the same PC.
- **Begin / Commit / Abort**: start, make permanent, cancel. `Dispose` without `Commit` aborts.
- **Tentative receive**: during the transaction the message is hidden from other receivers but not deleted.
- **Send inside the transaction**: the assignment is not delivered until commit. If the transaction aborts, it is never sent.
- **Poison message**: a message that always makes your code throw. It returns to the queue, is received again, throws again, forever. Protect against it: count retries (e.g. by keeping a counter keyed by message `Id`) and move the message to an "error" queue after a few tries.

## External transactions
- To include a database update in the same unit, use `TransactionScope` with `MessageQueueTransactionType.Automatic`. This uses the **Distributed Transaction Coordinator (MSDTC)**, which is slower and harder to set up. Modern .NET has limited distributed transaction support, so this is one more reason MSMQ code stays on .NET Framework.

## Exactly once, honestly
MSMQ guarantees the message is delivered once. If your code moves an AGV and then the transaction aborts, the message comes back and the AGV could be told twice. Design handlers to be **idempotent**: doing the same message twice has the same effect as once (for example, check whether order 42 is already assigned).

## Nearest C++ idea
A database transaction, or RAII guard whose destructor rolls back unless `commit()` was called.</aside>
</section>'''

S["loop"] = rf'''<section>
<p class="eyebrow">02 MSMQ · in a service</p>
<h2 class="title">A service usually runs one receive loop per queue</h2>
<pre class="code" style="margin-top:40px"><span class="c">// inside ExecuteAsync or the worker thread from slide 8</span>
while (!stop.IsCancellationRequested)
{{
    try
    {{
        using (var tx = new MessageQueueTransaction())
        {{
            tx.Begin();
            var m = q.Receive(TimeSpan.FromSeconds(1), tx);   <span class="c">// short timeout: check stop often</span>
            Handle((Order)m.Body);
            tx.Commit();
        }}
    }}
    catch (MessageQueueException e) <span class="a">when (e.MessageQueueErrorCode == MessageQueueErrorCode.IOTimeout)</span>
    {{ <span class="c">/* queue was empty: loop and check stop again */</span> }}
}}</pre>
{F("Microsoft Learn, System.Messaging.MessageQueue.Receive")}
<aside>## The idea in plain words
This is the pattern you will most likely find in existing MSMQ code: a loop that waits a short time for a message, handles it, commits, and repeats until the service is asked to stop. The short timeout is what lets the service stop quickly.

## Key words on this slide
- **Receive loop**: one thread per queue that pulls messages one at a time. Simple and keeps order.
- **Short timeout (1 second)**: `Receive` cannot be cancelled by a token, so the loop wakes every second to check `stop`. This links slide 10's "stop when asked" rule to MSMQ.
- **catch ... when (...)**: an **exception filter**. It catches only the timeout error; other errors (queue deleted, access denied) still go up. C++ has no direct equivalent; you would catch and rethrow.
- **IOTimeout**: the error code for "nothing arrived in time". In this loop it is normal, not an error.

## Other receive styles you may see
- **BeginReceive / ReceiveCompleted**: an event-based, asynchronous style: `q.ReceiveCompleted += handler; q.BeginReceive();` and in the handler call `EndReceive`, then `BeginReceive` again. It does not support transactional receives directly, so code that uses it on transactional queues often uses `BeginPeek` and then a transactional `Receive`.
- **Several threads on one queue**: faster, but messages may be processed out of order.
- **Peek then Receive by Id**: look at the next message without removing it, decide, then `ReceiveById`.

## Nearest C++ idea
A consumer thread with `while (!stop_requested) {{ if (queue.wait_pop_for(item, 1s)) handle(item); }}`.</aside>
</section>'''

for k, v in S.items():
    (D / f"{k}.html").write_text(v)
print(len(S))
