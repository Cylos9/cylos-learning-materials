import pathlib
D = pathlib.Path(__file__).parent.parent / "msmq" / "slides"
S = {}
def F(src): return f'<div class="footer"><span>Source: {src}</span><span>1 / 24</span></div>'
LS = "Microsoft Learn, Windows services and .NET worker services"
LM = "Microsoft Learn, Message Queuing (MSMQ) and System.Messaging"

S["cover"] = rf'''<section class="cover">
<div class="cover-bar"></div>
<p class="eyebrow">Learning · for a C++ developer</p>
<h1 class="display">MSMQ and Windows services</h1>
<p class="lead">What they are, how to work with them from C#, and how they run underneath. This is the plumbing that lets a system's processes start on their own and pass messages to each other.</p>
<div class="spacer"></div>
<p class="meta">Cylos · December 2026 · Press N for detailed notes on every slide</p>
<aside>## What this deck is for
Many Windows systems, especially older industrial and business ones, are made of several programs that run in the background on Windows and pass work to each other. Two Microsoft technologies make that happen:
- **Windows services**: how a program runs in the background, starts at boot, and restarts if it crashes.
- **MSMQ (Microsoft Message Queuing)**: how one program hands a message to another without both having to be ready at the same moment.

## How the deck is organized
- **Part 1, Windows services** (slides 3 to 10): what a service is, its life cycle, who runs it, under which account, how to manage one, how to write one in C#.
- **Part 2, MSMQ in use** (slides 11 to 17): queues, queue names, messages, sending, receiving, transactions.
- **Part 3, MSMQ underneath** (slides 18 to 20): how a message really travels and where it is stored.
- **Part 4, Today** (slides 21 to 26): which .NET versions can use MSMQ, its legacy status and alternatives, how MSMQ compares with MQTT and ROS 2, and a small try-it.

## How to use the notes
Each note starts with the idea in plain words, then explains every keyword on the slide, with the nearest C++ or Linux idea where one exists. Code examples use `System.Messaging` because an existing system built on MSMQ is most likely a .NET Framework program.</aside>
</section>'''

S["bigpic"] = rf'''<section>
<p class="eyebrow">The big picture</p>
<h2 class="title">Services run the processes; MSMQ carries messages between them</h2>
<svg style="margin-top:48px"></svg>
{F("typical layout; names are examples")}
<aside>## The idea in plain words
This is what a typical MSMQ-based system looks like. Each program is a **Windows service**: Windows starts it at boot, it has no window, and it keeps running when nobody is logged in. The programs do not call each other's functions. Instead, one program drops a message into an **MSMQ queue**, and another program picks it up when it is ready.

## Key words on this slide
- **Service Control Manager (SCM)**: the part of Windows that starts, stops and watches services. It is the process `services.exe`. Linux comparison: `systemd`.
- **Windows service**: an ordinary `.exe` that follows a small contract with the SCM (it reports "I started", and listens for "please stop"). Linux comparison: a daemon with a systemd unit file.
- **MSMQ queue**: a named mailbox kept by Windows. The sender puts a message in; the receiver takes it out later. The queue survives if either program crashes or restarts.
- **`.\private$\agv.orders`**: the queue's name. `.` means "this computer", `private$` means a private queue, `agv.orders` is the name. Slide 13 explains names.
- **Send / Receive**: the only two operations most code needs.

## Why systems are built this way
- **Loose coupling**: the order gateway does not need the dispatcher to be running. Messages wait in the queue.
- **Crash safety**: a recoverable message is written to disk, so a reboot does not lose it.
- **Simple deployment**: each service can be stopped, updated and restarted alone.

## Nearest C++ idea
A thread-safe queue between two threads (producer and consumer), except the two ends are separate processes, possibly on separate PCs, and the queue lives on disk.</aside>
</section>'''

S["svcwhat"] = rf'''<section>
<p class="eyebrow">01 Windows services</p>
<h2 class="title">A service is a normal .exe that Windows starts and watches for you</h2>
<div class="cols3">
<div class="item"><h3>No window, no user</h3><p class="desc">It runs in the background, even before anyone logs in and after they log off.</p><p class="kw">background process · daemon</p></div>
<div class="item"><h3>Started by Windows</h3><p class="desc">The Service Control Manager starts it at boot or on demand, and can restart it after a crash.</p><p class="kw">SCM · start type · recovery</p></div>
<div class="item"><h3>Follows a contract</h3><p class="desc">It tells the SCM when it has started, and stops cleanly when asked.</p><p class="kw">ServiceMain · control handler</p></div>
</div>
<div class="spacer"></div>
<p class="callout">Linux comparison: a daemon with a systemd unit. "Microsoft service" usually means exactly this.</p>
{F(LS)}
<aside>## The idea in plain words
A **Windows service** is a program that runs in the background and is managed by Windows itself rather than by a user. You do not double-click it. Windows starts it, keeps an eye on it, and stops it at shutdown.

## Key words on this slide
- **Background process**: a process with no window and no console. It cannot show a message box to the user (slide 6 explains why).
- **Service Control Manager (SCM)**: the Windows component (`services.exe`) that owns the list of services and starts and stops them. It starts very early at boot.
- **Start type**: when the SCM starts the service. **Automatic** (at boot), **Automatic (Delayed Start)** (shortly after boot, so boot is faster), **Manual** (only when asked), **Disabled** (never).
- **Recovery**: what the SCM does if the process dies: restart it, run a program, or reboot the PC. You configure it per service.
- **ServiceMain**: the function the SCM calls to start your service's work. In C# you never write it by hand; `OnStart` or `ExecuteAsync` is called for you.
- **Control handler**: a callback that receives commands such as Stop, Pause or Shutdown. In C# this becomes `OnStop` or the cancellation of `ExecuteAsync`.

## Nearest C++ / Linux idea
If you have written a Linux daemon: the unit file is the registry entry, `systemctl` is `sc.exe`, and `SIGTERM` is the Stop control code. If you wrote a Win32 service in C++, you called `StartServiceCtrlDispatcher` and `RegisterServiceCtrlHandlerEx` yourself; .NET wraps those calls.

## Try it
Press Win+R, type `services.msc`, and look at the list. Sort by Status. Find "Message Queuing" if MSMQ is installed: MSMQ itself is a Windows service.</aside>
</section>'''

S["states"] = rf'''<section>
<p class="eyebrow">01 Windows services</p>
<h2 class="title">A service moves through a few states, and reports each one</h2>
<svg style="margin-top:56px"></svg>
<div class="spacer"></div>
<p class="callout">If OnStart takes too long (about 30 seconds by default), the SCM gives up and reports the service as failed to start.</p>
{F(LS)}
<aside>## The idea in plain words
The SCM always knows which state each service is in, because the service tells it. "Start pending" means "I am getting ready", "Running" means "I am working". When you click Stop, the service goes to "Stop pending" while it finishes, then "Stopped".

## The states
- **Stopped**: not running. Usually the process does not exist.
- **Start pending**: the SCM launched the process and called your start code. In C#: `OnStart` (.NET Framework) or `StartAsync` of the host (modern .NET).
- **Running**: your code reported that start-up is done. This is where the real work happens: reading queues, processing orders.
- **Stop pending**: the SCM asked you to stop. In C#: `OnStop`, or the cancellation token of `ExecuteAsync` fires. Finish the current message, close queues, then return.
- **Paused**: optional. Most services do not support pause. You will rarely see it.

## Key words
- **Report status**: a Win32 call, `SetServiceStatus`. .NET calls it for you when `OnStart` returns.
- **Start timeout**: the SCM waits about 30 seconds (registry value `ServicesPipeTimeout`) for the service to reach Running. So `OnStart` must start a worker thread and return quickly, not do the work itself. This is the most common beginner bug.
- **Shutdown**: when Windows shuts down, services get a short time to stop. Do not rely on long clean-up.

## Nearest C++ idea
A state machine with the SCM as the observer. Similar to a thread you start with `std::thread` and stop with a `std::stop_token`.</aside>
</section>'''

S["svcint"] = rf'''<section>
<p class="eyebrow">01 Windows services · underneath</p>
<h2 class="title">The SCM reads settings from the registry and launches your exe</h2>
<svg style="margin-top:48px"></svg>
<div class="spacer"></div>
<p class="callout">One process can host several services, but .NET services almost always host one.</p>
{F(LS + "; Win32 Services docs")}
<aside>## The idea in plain words
Every installed service is just a set of values in the registry: which `.exe` to run, under which account, and when to start it. At boot, the SCM reads that list and starts the services marked Automatic. When it starts yours, it runs the `.exe`, waits for it to connect back, and from then on sends it commands.

## Step by step
- 1. **Install**: `sc.exe create` (or an installer) writes a key under `HKLM\SYSTEM\CurrentControlSet\Services\<name>`. Values include `ImagePath` (the exe), `ObjectName` (the account) and `Start` (2 = automatic, 3 = manual, 4 = disabled).
- 2. **Start**: the SCM creates the process, logged on as the service account.
- 3. **Connect**: your `Main` calls `StartServiceCtrlDispatcher`. This connects the process to the SCM over a pipe. The main thread then waits inside this call for the whole life of the service.
- 4. **ServiceMain**: the SCM asks the dispatcher to start `ServiceMain` on a new thread. ServiceMain registers a control handler and reports "Running".
- 5. **Control**: when you click Stop, the SCM sends the Stop code to the handler. Your code stops its work and reports "Stopped".

## Key words
- **SCM (services.exe)**: started by `wininit.exe` during boot. It is the parent of every service process.
- **Registry**: the Windows configuration database. Linux comparison: `/etc/systemd/system/*.service` files.
- **StartServiceCtrlDispatcher**: the Win32 call that turns a normal exe into a service. If you run a service exe by double-clicking, this call fails, because no SCM is waiting. That is why service exes "do nothing" when run by hand, unless written to also run as a console app.
- **svchost.exe**: many Windows built-in services share one process called svchost. Your services each get their own process.

## In .NET
`ServiceBase.Run` (.NET Framework) and `UseWindowsService` / `AddWindowsService` (modern .NET) make these calls for you.</aside>
</section>'''

S["accounts"] = rf'''<section>
<p class="eyebrow">01 Windows services · underneath</p>
<h2 class="title">Each service runs as an account, in a session with no desktop</h2>
<div class="cols2">
<div class="item"><h3>Service accounts</h3><p class="desc">The account decides what files, queues and network the service may use. Pick the least powerful one that works.</p><p class="kw mono">LocalSystem · LocalService · NetworkService · NT SERVICE\&lt;name&gt;</p></div>
<div class="item"><h3>Session 0</h3><p class="desc">Services live in session 0, separate from logged-in users. They cannot show windows or message boxes.</p><p class="kw">session 0 isolation · since Windows Vista</p></div>
</div>
<div class="spacer"></div>
<p class="callout">Two surprises: the working folder is C:\Windows\System32, and a queue created by you may deny access to the service account.</p>
{F(LS)}
<aside>## The idea in plain words
A service is not "you". It runs under its own Windows account, which may have more or fewer rights than you. And it runs in a separate, invisible session, so it cannot interact with the desktop.

## Service accounts
- **LocalSystem**: the most powerful account on the PC (more than an administrator). Simple, but a bug or attack in the service can do anything. Many older services use it.
- **LocalService**: few rights; appears as an anonymous user on the network.
- **NetworkService**: few rights locally; appears as the computer's account (`DOMAIN\PCNAME$`) on the network.
- **Virtual account `NT SERVICE\<name>`**: an account created automatically for one service. A good default for new services.
- **Domain account / gMSA**: a real domain user, or a "group managed service account" whose password Windows rotates. Used when the service needs network rights.

## Session 0
- **Session**: Windows gives each logged-in user a session with its own desktop. Services run in **session 0**, which has no visible desktop.
- **Why**: before Vista, services shared the first user's desktop, and a malicious window could attack a powerful service (a "shatter attack"). Microsoft isolated them.
- **Effect**: no message boxes, no GUI. A service logs to a file or the **Event Log** instead.

## The two surprises
- **Working folder**: a service starts in `C:\Windows\System32`. Relative paths like `config.json` point there. Use `AppContext.BaseDirectory` to find files next to your exe.
- **Permissions**: MSMQ queues have their own access lists. If you create a queue as yourself, the service account may get "Access denied". Grant it Send/Receive rights in the queue's properties.

## Nearest Linux idea
`User=` in a systemd unit, and daemons having no controlling terminal.</aside>
</section>'''

S["manage"] = rf'''<section>
<p class="eyebrow">01 Windows services · managing</p>
<h2 class="title">Manage services with services.msc, sc.exe or PowerShell</h2>
<table class="tt" style="margin-top:40px" data-compact="1"><tbody>
<tr><th>Task</th><th>Command (admin terminal)</th></tr>
<tr><td>Install</td><td class="m">sc.exe create AgvDispatch binPath= "C:\agv\Dispatch.exe" start= auto</td></tr>
<tr><td>Start, stop, status</td><td class="m">sc.exe start AgvDispatch · sc.exe stop AgvDispatch · sc.exe query AgvDispatch</td></tr>
<tr><td>Show settings</td><td class="m">sc.exe qc AgvDispatch</td></tr>
<tr><td>Restart on crash</td><td class="m">sc.exe failure AgvDispatch reset= 0 actions= restart/60000</td></tr>
<tr><td>Uninstall</td><td class="m">sc.exe delete AgvDispatch</td></tr>
<tr><td>PowerShell</td><td class="m">Get-Service Agv* · Restart-Service AgvDispatch</td></tr>
<tr class="hl"><td>GUI and logs</td><td class="m">services.msc · eventvwr.msc</td></tr>
</tbody></table>
{F(LS)}
<aside>## The idea in plain words
There are three ways to control services: a window (`services.msc`), a command (`sc.exe`), and PowerShell. They all talk to the same SCM, so use whichever is handy. Installing and changing services needs an administrator terminal.

## Each row
- **sc.exe create**: writes the registry entry from slide 5. `binPath=` is the full path to the exe. `start= auto` makes it start at boot. **Note the space after every `=`**: `binPath= "..."`. Without the space sc.exe fails. It is an old tool with odd syntax. Add `obj= "NT AUTHORITY\LocalService"` to choose the account.
- **start / stop / query**: change or show the state. `query` prints STATE: 4 RUNNING, for example.
- **qc** ("query config"): shows exe path, start type and account.
- **failure**: recovery actions. `actions= restart/60000` means restart after 60,000 ms. `reset= 0` sets when the failure count resets.
- **delete**: removes the registry entry. If the service is running, it is removed once it stops.
- **PowerShell**: `Get-Service`, `Start-Service`, `Stop-Service`, `Restart-Service`, `New-Service`. Friendlier syntax.
- **services.msc**: the Services window. Double-click a service to see its account (Log On tab) and recovery settings.
- **eventvwr.msc**: the Event Viewer. Under Windows Logs, System shows SCM messages like "service terminated unexpectedly". Application shows messages the service writes.

## Why "sc.exe" and not "sc"
In PowerShell, `sc` is an alias for `Set-Content`. Always type `sc.exe` there.

## Nearest Linux idea
`systemctl start/stop/status/enable`, and `journalctl` for logs.</aside>
</section>'''

S["fwsvc"] = rf'''<section>
<p class="eyebrow">01 Windows services · in C#</p>
<h2 class="title">.NET Framework: derive from ServiceBase, start a thread in OnStart</h2>
<pre class="code sm" style="margin-top:32px"><span class="c">// .NET Framework 4.x, the style most older services use</span>
<span class="a">public class DispatchService : ServiceBase</span>
{{
    private Thread _worker; private volatile bool _stop;

    protected override void OnStart(string[] args)
    {{
        _worker = new Thread(Work) {{ IsBackground = true }};
        _worker.Start();                   <span class="c">// return quickly: the SCM is waiting</span>
    }}
    protected override void OnStop() {{ _stop = true; _worker.Join(10000); }}
    private void Work() {{ while (!_stop) {{ /* read a queue, handle one message */ }} }}
}}

static void Main() =&gt; ServiceBase.Run(new DispatchService());</pre>
{F("Microsoft Learn, System.ServiceProcess.ServiceBase")}
<aside>## The idea in plain words
In .NET Framework, a service is a class that inherits from `ServiceBase` and overrides two methods: `OnStart` and `OnStop`. `Main` hands an instance to `ServiceBase.Run`, which does all the SCM work from slide 5. Look for this pattern when you open an older service's code.

## Key words on this slide
- **ServiceBase** (namespace `System.ServiceProcess`): the base class that wraps the Win32 service API. C++ comparison: a framework base class with virtual hooks.
- **OnStart(string[] args)**: called during "Start pending". It must return fast, so it only starts a worker thread. The args come from the Start parameters box in services.msc, rarely used.
- **OnStop()**: called during "Stop pending". It sets a flag and waits (`Join`) up to 10 seconds for the worker to finish its current message.
- **Thread, IsBackground**: a background thread does not keep the process alive. C++: `std::thread`, but you are not forced to join it.
- **volatile bool**: makes the flag change visible to the other thread. A `CancellationToken` is the more modern way.
- **ServiceBase.Run**: calls `StartServiceCtrlDispatcher` and blocks until the service stops.

## Installing it
Older projects also contain a **ProjectInstaller** class (with `ServiceProcessInstaller` and `ServiceInstaller`) and are installed with `installutil.exe Dispatch.exe`. `sc.exe create` does the same job without that class.

## Debugging tip
You cannot press F5 on a service. Common tricks: a command-line switch such as `--console` that calls `OnStart` directly; or start the service, then in Visual Studio use Debug, Attach to Process (needs admin).</aside>
</section>'''

S["modsvc"] = rf'''<section>
<p class="eyebrow">01 Windows services · in C#</p>
<h2 class="title">Modern .NET: a worker app plus one line, AddWindowsService</h2>
<pre class="code sm" style="margin-top:32px"><span class="c">// .NET 8 / 10, package Microsoft.Extensions.Hosting.WindowsServices</span>
var builder = Host.CreateApplicationBuilder(args);
<span class="a">builder.Services.AddWindowsService(o =&gt; o.ServiceName = "AgvDispatch");</span>
builder.Services.AddHostedService&lt;QueueWorker&gt;();
builder.Build().Run();
<span class="c">// ...</span>
public sealed class QueueWorker : BackgroundService
{{
    protected override async Task ExecuteAsync(CancellationToken stop)
    {{
        while (!stop.IsCancellationRequested)
        {{   <span class="c">/* handle one message */</span>   await Task.Delay(100, stop); }}
    }}
}}</pre>
<div class="spacer"></div>
<p class="callout">The same exe runs as a console app when started by hand, and as a service when the SCM starts it.</p>
{F("Microsoft Learn, Create Windows Service using BackgroundService")}
<aside>## The idea in plain words
Modern .NET does not have `ServiceBase` style code in the template. Instead you write a normal **worker app** (a background program using the Generic Host, the same host AgvSim's web server uses) and add one line, `AddWindowsService`. When the SCM starts the exe, it behaves as a service; when you run it from a terminal or press F5, it behaves as a console app. Debugging becomes easy.

## Key words on this slide
- **Host.CreateApplicationBuilder**: creates the Generic Host: dependency injection, configuration, logging. Explained in the C# deck.
- **AddWindowsService**: from NuGet package `Microsoft.Extensions.Hosting.WindowsServices`. It detects if the SCM started the process. If so, it connects to the SCM, reports status, logs to the Event Log, and sets the working folder to the exe's folder (fixing the System32 surprise).
- **AddHostedService&lt;T&gt;**: registers a class that the host starts and stops.
- **BackgroundService**: base class with one method, `ExecuteAsync`. Put your loop there.
- **CancellationToken stop**: fires when the SCM sends Stop. Pass it to every wait so the loop ends quickly. C++20: `std::stop_token`.
- **Task.Delay**: an asynchronous sleep that does not block a thread.

## Install
Publish (`dotnet publish -c Release`), then `sc.exe create AgvDispatch binPath= "C:\agv\Dispatch.exe"`. Same as slide 7.

## Watch out
On .NET Framework, `ServiceBase` is the way. On modern .NET, `ServiceBase` also exists (package `System.ServiceProcess.ServiceController`), but the worker template is the recommended path.</aside>
</section>'''

S["svcgotchas"] = rf'''<section>
<p class="eyebrow">01 Windows services · summary</p>
<h2 class="title">Four rules that prevent most service bugs</h2>
<div class="grid3x2" style="grid-template-columns:repeat(2,minmax(0,1fr))">
<div class="item"><h3>Return from start quickly</h3><p class="desc">Start a thread or task, then return. Slow start-up hits the 30-second timeout.</p></div>
<div class="item"><h3>Stop when asked</h3><p class="desc">Check the stop flag or token often, and finish the current message before exiting.</p></div>
<div class="item"><h3>Use full paths</h3><p class="desc">The working folder is System32. Build paths from the exe's own folder.</p></div>
<div class="item"><h3>Log, do not show</h3><p class="desc">No windows in session 0. Write to a log file or the Event Log.</p></div>
</div>
{F(LS)}
<aside>## The idea in plain words
Almost every "my service does not work" problem comes from one of these four rules. Check them first when reading or debugging service code.

## Each rule
- **Return from start quickly**: `OnStart` or the host start must finish within about 30 seconds. Opening a database or waiting for another service inside `OnStart` can exceed it. Symptom: Error 1053, "The service did not respond to the start or control request in a timely fashion".
- **Stop when asked**: if the service ignores Stop, the SCM waits, then the user sees "service could not be stopped", and at shutdown Windows kills it. If it was in the middle of a message without a transaction, that message can be lost. Transactions (slide 16) fix that.
- **Use full paths**: `File.ReadAllText("config.json")` looks in `C:\Windows\System32`. Use `Path.Combine(AppContext.BaseDirectory, "config.json")`.
- **Log, do not show**: `MessageBox.Show` in a service either does nothing or hangs. Write logs instead. The Event Log is under eventvwr.msc; .NET's `ILogger` can write there.

## A fifth rule for MSMQ services
Make the service depend on MSMQ, so the SCM starts MSMQ first: `sc.exe config AgvDispatch depend= MSMQ`. Otherwise your service may start before the queue manager and fail to open its queue.</aside>
</section>'''

for k, v in S.items():
    (D / f"{k}.html").write_text(v)
print(len(S))
