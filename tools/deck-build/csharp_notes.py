"""Extended speaker notes for the C#-for-C++ deck. Markup: '## ' heading, '- ' bullet, **bold**, `code`."""
import html, re, sys
N = {}

N["cover"] = """
## What this deck is for
You already read C# without trouble, because the syntax is close to C++. What is new is everything around the code: how files become a program, who frees memory, and where a program starts. This deck explains that machinery, one idea per slide.

## How to use the notes
- Each note starts with the idea in plain words.
- Then every keyword on the slide is explained: what it is, why it exists, the nearest C++ idea, and where you can see it in AgvSim.
- Open the file named on the slide in VS Code while you read.

## The four parts
- **Organization**: solution, project, references, namespaces, access, partial classes.
- **Build and run**: what `dotnet build` and `dotnet run` really do.
- **Entry points**: where a C# program starts, and how the web server hands control to a framework.
- **Runtime model**: value vs reference types, garbage collection, async/await, and small surprises.
"""

N["questions"] = """
## The idea in plain words
This slide is the map of the deck. Questions 1 to 3 are the ones you asked. The note under them lists topics that usually confuse C++ developers in their first months of C#.

## Key words on this slide
- **.slnx**: the solution file. It only lists which projects belong together. Slide 3.
- **.csproj**: the project file. One project makes one output file. Slide 4.
- **namespace**: a name prefix for types, like `AgvSim.Core`. Slide 6.
- **partial**: lets one class be written in several files. Slide 8.
- **MSBuild**: the build engine behind `dotnet build`. It plays the role of CMake and make together. Slide 9.
- **IL (Intermediate Language)**: what the C# compiler produces instead of machine code. A portable bytecode. Slide 9.
- **CLR (Common Language Runtime)**: the program that loads and runs IL. Slide 11.
- **JIT (just-in-time compiler)**: turns IL into machine code while the program runs. Slide 11.
- **bin / obj**: the output folder and the scratch folder of a build. Slide 10.
- **Main / top-level statements**: the entry point, and a shorter way to write it. Slide 13.
- **host / DI**: how the web server starts and creates objects for you. Slides 14 and 15.

## Why the extra topics
In C++ you decide memory and lifetime per variable. In C# the language and the runtime decide a lot for you. Knowing these rules early saves many surprises when reading the AgvSim code.
"""

N["solution"] = """
## The idea in plain words
C# code is organized in three levels: a **solution** lists projects, each **project** builds one output file, and the project compiles every `.cs` file in its folder.

## Key words on this slide
- **Solution (AgvSim.slnx)**: a short XML list of projects. It exists so the editor can open everything at once and so one command can build everything. It holds no compiler settings. C++: a Visual Studio `.sln`, or a top-level `CMakeLists.txt` that only calls `add_subdirectory`. Open `AgvSim.slnx`: it just names the four projects under `src/` and the one under `tests/`.
- **Project (.csproj)**: the real build unit. It names the output type (library or app), the .NET version, and what it depends on. One project always makes exactly one file: a `.dll` library or an app. C++: one CMake target, like `add_library` or `add_executable`. AgvSim has five: Core, Algorithms, Cli, Server, Tests.
- **Source files**: every `.cs` file under the project folder is compiled automatically, in any sub-folder. You never list files. C++: like `file(GLOB_RECURSE ...)`, but it is the standard behaviour. Example: `src/AgvSim.Core/Model/Cell.cs` and `Engine/Simulation.cs` are both part of AgvSim.Core simply because they sit in that folder.

## What this means in practice
- `dotnet build` at the repo root finds the `.slnx` and builds all five projects in the right order.
- `dotnet build src/AgvSim.Cli` builds only the CLI and the projects it needs.
- To add a new library, add a new folder with a new `.csproj`, then `dotnet sln add` it.
- There are no headers and no include order. File order does not matter.
"""

N["csproj"] = """
## The idea in plain words
A `.csproj` file is short because most build rules come from the **SDK**, a large set of default rules shipped with .NET. You only write what differs from the defaults.

## Key words on this slide
- **MSBuild file**: a `.csproj` is read by MSBuild, the .NET build engine. It has properties (settings, in `PropertyGroup`) and items (lists, in `ItemGroup`).
- **Sdk="Microsoft.NET.Sdk"**: imports thousands of lines of ready-made rules: compile all `.cs` files, put output in `bin/Debug/net10.0`, offer Debug and Release builds. AgvSim.Server uses `Microsoft.NET.Sdk.Web`, which adds the ASP.NET Core web framework. C++: as if CMake came with a complete preset that already did `add_executable` for you.
- **ProjectReference**: "this project uses that project". Explained on the next slide.
- **OutputType Exe**: makes an app with an entry point. Leave it out and you get a library. AgvSim.Cli has it; AgvSim.Core does not.
- **TargetFramework net10.0**: which .NET runtime and which set of library APIs to build against. C++: roughly choosing the standard library version and platform at once.
- **ImplicitUsings**: the build adds common `using` lines (`System`, `System.IO`, LINQ) to every file. That is why `Program.cs` can call `Console.WriteLine` with no `using` at the top. The generated file is `obj/Debug/net10.0/AgvSim.Cli.GlobalUsings.g.cs`.
- **Nullable**: turns on compiler warnings about null. With it, `string` means "never null" and `string?` means "may be null". Only warnings; nothing is checked at run time. Slide 19.

## Debug and Release
`dotnet build` builds Debug by default. `dotnet build -c Release` turns on optimization. There is no per-file `-O2`.

## In AgvSim
Open `src/AgvSim.Cli/AgvSim.Cli.csproj`: about ten lines, two references, four settings.
"""

N["references"] = """
## The idea in plain words
In C++ you share code with headers at compile time and the linker at link time. In C# a **reference** does both jobs: the compiler reads type information straight from the other project's compiled `.dll`.

## Key words on this slide
- **ProjectReference**: "use another project from this solution". When you build, MSBuild builds that project first, gives its `.dll` to the compiler, and copies it next to your output. C++: `target_link_libraries(cli core)`. Example: AgvSim.Cli references Core and Algorithms.
- **PackageReference**: "use a library from NuGet", the public package feed. You write a name and a version; the build downloads it. C++: like vcpkg or Conan, but built into the tool. Example: AgvSim.Tests uses `xunit 2.9.3`. Downloaded packages go to a shared cache (`%USERPROFILE%\\.nuget\\packages`), not into the repo.
- **Metadata**: every compiled `.dll` contains a full description of its types: classes, methods, parameter types. The compiler reads this instead of headers. This is also what lets IntelliSense, the JSON serializer and the test runner understand code without its source.
- **No headers**: so there are no forward declarations, no include guards, no one-definition-rule problems, and the order of classes in a file does not matter.

## Why the arrows only point one way
References cannot form a cycle. AgvSim.Core references nothing, so code in Core cannot even name an algorithm class. The engine only knows the interfaces `IPathPlanner`, `ITrafficPlanner` and `IExecutor`, which live in Core. The project structure enforces the architecture for you.

## Good to know
References pass through: if Tests referenced only Algorithms, it could still use Core types. AgvSim lists both anyway, for clarity.
"""

N["namespaces"] = """
## The idea in plain words
A **namespace** is only a name prefix for types, such as `AgvSim.Core.Cell`. The folder a file sits in does not matter to the compiler. Matching folders to namespaces is just a habit.

## Key words on this slide
- **namespace**: groups type names so they do not clash. Same idea as a C++ `namespace`. The full name of a type is namespace + type name.
- **namespace X;** (with a semicolon): a file-scoped namespace. Everything in the file belongs to X, with no extra braces or indentation. The older form `namespace X { ... }` still works.
- **using X;**: lets you write `Cell` instead of `AgvSim.Core.Cell` in this file. Like C++ `using namespace`, but it only affects this one file, so it can never leak the way a `using` in a header can.
- **global using X;**: the same, for every file in the project. ImplicitUsings (slide 4) generates some of these.
- **Folder**: where the file sits. Only for humans.
- **Assembly**: the `.dll` a type is compiled into. A third, separate idea: one namespace can span several assemblies, and one assembly can hold many namespaces.

## In AgvSim
- **AgvSim.Core** breaks the habit on purpose: its folders `Model`, `Engine` and `Interfaces` all say `namespace AgvSim.Core;`. Other code then needs one `using` line to see all Core types.
- **AgvSim.Algorithms** follows the habit: `PathPlanners/AStar.cs` is in `AgvSim.Algorithms.PathPlanners`. `Registry.cs` adds `using` lines for the namespaces it needs.
- Both styles are legal. The editor may show a style hint about the mismatch; it is not an error.
"""

N["internal"] = """
## The idea in plain words
C# has one more access level than C++: **internal**, which means "visible only inside this project". AgvSim uses it so that everyone can read an AGV's position, but only the engine can change it.

## Key words on this slide
- **public**: usable by any project that references this one.
- **internal**: usable only by code in the same project (the same `.dll`). This is the default for a class with no modifier. C++ has no exact match; it is like declaring the whole library a `friend`.
- **private**: usable only inside this type. The default for members.
- **sealed**: nobody may inherit from this class. Same as C++ `final`. It tells readers "not designed for inheritance" and lets the runtime make calls faster.
- **Property { get; internal set; }**: looks like a field but is really a getter and a setter method. Here the getter is public and the setter is internal. The compiler creates the hidden field for you. C++: a private member with a public `get()` and a restricted `set()`.

## In AgvSim
`src/AgvSim.Core/Model/Agent.cs`: `Position` and `Status` have a public get and an internal set. Code in AgvSim.Algorithms or AgvSim.Server can read them. If a planner tries `agent.Position = ...`, the build fails, because only code inside AgvSim.Core may set it. So a buggy algorithm cannot teleport an AGV.

## Also exists
`protected` (subclasses), `protected internal` (subclass or same project), `private protected` (subclass and same project). Tests can be given access to internal members with `InternalsVisibleTo`; AgvSim does not need that yet.
"""

N["partial"] = """
## The idea in plain words
A **partial class** is one class whose code is spread over several files. The compiler joins the parts into one class. It exists mainly so that a code-generating tool can own one file while you own another.

## Key words on this slide
- **partial**: written on every part. All parts must be in the same project and namespace. At run time there is no trace of the split.
- **Partial method**: a method declared without a body in one part (like a C++ prototype) and given a body in another part, usually generated.
- **Generator / generated file (.g.cs)**: a tool that writes C# code during the build, into the `obj/` folder. Your file stays untouched, so the tool can regenerate its part at any time.
- **[GeneratedRegex(...)]**: an attribute (a label in square brackets) that asks a generator to write a fast regular-expression matcher for you. Attributes are metadata that tools read; they are not C++ macros.

## Why it exists
C++ handles generated code with separate files and `#include` (Qt moc, protobuf). C# has no include, so partial classes fill that role. Common uses:
- Visual designers: `Form1.cs` (yours) and `Form1.Designer.cs` (rewritten by the designer).
- Source generators: regex, JSON serialization, logging.
- Top-level programs: the hidden `Program` class is partial (slide 13).

## In AgvSim
The example on the slide is an illustration; AgvSim has no partial classes yet. To see generated code, build the Server and look for `*.g.cs` files under `obj/Debug/net10.0/`.
"""

N["build"] = """
## The idea in plain words
`dotnet build` turns your `.cs` files into a `.dll` that contains **IL**, not machine code. It does this in one compiler call per project, with no separate link step.

## The steps on the diagram
- **Restore**: reads every PackageReference and ProjectReference, downloads missing NuGet packages, and writes the result to `obj/project.assets.json`. It runs automatically and needs the network only the first time.
- **Generate**: writes small helper files into `obj/`, such as the global `using` lines.
- **Compile**: MSBuild calls **Roslyn**, the C# compiler, once per project with all `.cs` files and the referenced `.dll` files. Out comes one assembly.
- **Copy**: the new `.dll`, its `.pdb` debug symbols, referenced `.dll` files and config files go into `bin/Debug/net10.0/`.

## Key words
- **IL (Intermediate Language)**: a bytecode that is the same on every CPU. A program called the JIT turns it into machine code later, while the program runs (slide 11). Because IL is high-level, tools like ILSpy can turn a `.dll` back into readable C#. Never put secrets in a `.dll`.
- **Roslyn**: the name of the C# compiler (`csc`). Your editor uses the same engine for errors and IntelliSense.
- **Assembly (.dll)**: the compiled output of one project: IL plus metadata. Slide 12.
- **obj/** and **bin/**: scratch space and final output. Next slide.

## Compared with C++
C++: preprocess (`#include` pastes text), compile each `.cpp` to an object file, then link. C#: no preprocessor pass, no object files, no linker. Errors are reported for the whole project at once, and a project whose files did not change is skipped.
"""

N["binobj"] = """
## The idea in plain words
Every project gets two folders next to its `.csproj`: **bin** holds what you run, and **obj** holds the build's working files. Both can be deleted at any time; the next build recreates them. Neither belongs in git.

## The files in the table
- **AgvSim.Cli.dll**: your program, as IL plus metadata. All your code is in here.
- **AgvSim.Cli.exe**: a small native launcher (the apphost). It finds the installed .NET runtime and asks it to load the `.dll`. Running the `.exe` and running `dotnet AgvSim.Cli.dll` do the same thing.
- **AgvSim.Core.dll, AgvSim.Algorithms.dll**: the referenced projects, copied next to the app so they are found at run time.
- **runtimeconfig.json**: tells the launcher which runtime to start, here `Microsoft.NETCore.App 10.0`.
- **deps.json**: the list of `.dll` files the app needs and where to find them.
- **.pdb**: debug symbols, so the debugger can map machine code back to your source lines. Same idea as a C++ `.pdb`.
- **project.assets.json** (obj): the result of restore: every package and version.
- **GlobalUsings.g.cs** (obj): the generated `using` lines.

## Folder layout
`bin/<Configuration>/<TargetFramework>/`, for example `bin/Debug/net10.0/`. C++: like a CMake build directory, but one per project, inside the source tree.

## When something is strange
After switching branches or changing packages, delete `bin` and `obj` in that project and build again. `dotnet publish -c Release` makes a folder you can copy to another computer.

## In AgvSim
`.vscode/launch.json` points the debugger at `AgvSim.Cli.dll`, not the `.exe`, because the debugger starts the runtime itself.
"""

N["run"] = """
## The idea in plain words
When you start a C# program, a native launcher starts the .NET runtime (the **CLR**), the CLR loads your `.dll`, and the **JIT** compiles each method to machine code the first time it is called. Machine code is made at run time, not at build time.

## The steps on the diagram
- **Launcher**: `AgvSim.Cli.exe` or the `dotnet` command. Native code.
- **Host**: reads `runtimeconfig.json`, finds the installed .NET 10 runtime, and loads it.
- **CLR starts**: sets up the garbage collector, the type loader and the thread pool, then loads your `.dll` and finds `Main`.
- **JIT**: compiles `Main` to x64 code, then every other method on its first call.
- **Main runs**: other `.dll` files (like AgvSim.Core) load only when one of their types is first used.

## Key words
- **CLR (Common Language Runtime)**: the engine that runs .NET programs. It loads assemblies, checks types, manages memory with the garbage collector, and handles exceptions and threads. C++: like the C runtime, the OS loader and a memory manager combined.
- **JIT (just-in-time compiler)**: turns one method's IL into machine code the first time it runs. Methods that run often are compiled again later with stronger optimization (tiered compilation). C++: all of this happened at compile time.
- **Red dashed loop**: shows that the JIT keeps working while the program runs.

## Why it matters for AgvSim
The first call to a planner includes JIT time, so the first measured planning time is slower. Compare averages over many calls, not the first one.

## Closer to C++ if you need it
Native AOT (`<PublishAot>true</PublishAot>`) compiles everything to one native `.exe` ahead of time, with no JIT at run time.
"""

N["assemblies"] = """
## The idea in plain words
An **assembly** is the compiled output of one project. It is like a C++ `.dll` that also carries its own header inside: code, a full description of its types, and a list of what it needs.

## Key words on this slide
- **Assembly**: one per project. Contains IL, metadata and a **manifest** (its name, version, and the other assemblies it depends on). Example: `AgvSim.Core.dll`.
- **Metadata**: the type descriptions inside the assembly. Other projects compile against it, and **reflection** lets code inspect it at run time.
- **Reflection**: code that looks at types while the program runs: list properties, read attributes, create objects by name. In AgvSim, the JSON serializer uses it to turn snapshots into JSON in the Server, and xUnit uses it to find test methods marked `[Fact]`.
- **Loaded by name, lazily**: there is no static linking. The runtime loads an assembly the first time one of its types is used, using `deps.json` to find it. C++: like `dlopen`, done for you.
- **Exe or library is a flag**: both are `.dll` files of IL. An app simply has an entry point (`Main`) and a `runtimeconfig.json`.
- **NuGet package**: a zip file that contains one or more assemblies plus a list of dependencies.

## C++ problems that disappear
- No `__declspec(dllexport)`: every public type can be used.
- Fewer binary compatibility (ABI) breaks: field layouts are resolved by the runtime, so adding a field in Core usually does not force Algorithms to rebuild. Changing a public method signature still breaks callers.
- No choice between static and shared linking.

## What you trade
The .NET runtime must be installed (or bundled with the app), and startup includes loading and JIT.
"""

N["main"] = """
## The idea in plain words
Every C# app starts in one method called **Main**. With **top-level statements** you write only the body, and the compiler wraps it in a hidden class and method for you.

## Key words on this slide
- **Main**: the entry point, like C++ `main`. The classic form is `static int Main(string[] args) { ... }` inside any class. It may return `void`, `int`, `Task` or `Task<int>`.
- **Top-level statements**: plain statements at the top of one file, outside any class. The compiler generates `class Program` with a method called `<Main>$`. The odd name is on purpose, so you cannot call it yourself.
- **args**: the command-line words after `--` in `dotnet run -- ...`. Unlike C++ `argv`, it does not include the program name.
- **return int**: the process exit code. AgvSim.Cli returns 1 when no scenario file is given and 0 on success.
- **internal partial class Program**: the generated class is partial, so another file could add members to it (slide 8).

## How the compiler picks the signature
It looks at what you use: you read `args`, so it takes `string[] args`; you `return 1`, so it returns `int`; if you used `await`, it would become `async Task<int>`.

## In AgvSim
- `src/AgvSim.Cli/Program.cs`: checks `args`, loads a scenario with `Scenario.Load(args[0])`, runs the simulation, prints a table.
- `src/AgvSim.Server/Program.cs`: also top-level statements (next slide).
- Core and Algorithms are libraries: no entry point at all. The Tests project has none either; the test runner is the host.

## Compared with C++
No global constructor order problem: static fields are set up the first time their class is used, not before `main`.
"""

N["host"] = """
## The idea in plain words
The server's `Main` does very little itself. It configures a **host** (a ready-made application frame from ASP.NET Core), then calls `Run()`, which hands control to the framework. From then on your code runs only when something calls it: an HTTP request, or the background clock.

## Key words on this slide
- **WebApplication.CreateBuilder(args)**: starts the setup. It reads configuration (`appsettings.json`, environment variables, command-line args), sets up logging to the console, and prepares **Kestrel**, the built-in web server.
- **builder.Services**: the list of objects the framework may create for you. This is dependency injection (next slide). AgvSim registers `SimulationHost` here.
- **AddHostedService**: registers a background service, code that keeps running while the app is up. AgvSim's simulation clock is one.
- **Build()**: freezes the setup and creates the app object.
- **MapGroup / MapGet / MapPost**: connect a URL and an HTTP method to a function. `app.MapGroup("/api")` puts every route under `/api`. `api.MapGet("/state", ...)` answers `GET /api/state`. This style is called a "minimal API".
- **Lambda** `(SimulationHost host) => host.Snapshot()`: an inline function, like a C++ lambda. The framework fills in its parameters for you.
- **Run()**: starts the background services, listens on port 5080, and blocks until you press Ctrl+C.

## Compared with C++
Like a framework that owns the event loop (Qt's `app.exec()`, or a Boost.Asio `io_context.run()`): you register handlers first, then give up control.

## In AgvSim
`src/AgvSim.Server/Program.cs` shows all five steps, in this order.
"""

N["di"] = """
## The idea in plain words
**Dependency injection (DI)** means: you do not create shared objects yourself. You register a class once, and whenever an endpoint or constructor asks for it as a parameter, the framework hands you the instance.

## Key words on this slide
- **Container**: the framework's table of "type to create, and how long it lives". `builder.Services` is how you fill it.
- **Register**: `builder.Services.AddSingleton<SimulationHost>()` says "make one SimulationHost and reuse it".
- **Receive**: name the type as a parameter, for example `(SimulationHost host) => host.Snapshot()`. The framework looks it up and passes it in. Constructors work the same way.
- **Lifetime**: how long one instance lives.
- **Singleton**: one instance for the whole app.
- **Scoped**: one instance per web request.
- **Transient**: a new instance every time it is asked for.

## Why it exists
Without DI you pass shared objects by hand through every constructor, or use globals. DI keeps classes free of "who creates what", and tests can register a fake instead of the real class.

## Compared with C++
Like creating one `std::shared_ptr<SimulationHost>` in `main` and passing it into every handler, except a factory table does the passing for you.

## In AgvSim
One `SimulationHost` singleton is shared by every HTTP request and by the background clock. That is also why it needs a lock (slide 17): several threads use the same object.
"""

N["valueref"] = """
## The idea in plain words
In C++ you choose per variable: `T`, `T*`, `T&` or a smart pointer. In C# the **type** decides once: a `class` is always used by reference, a `struct` is always used by value.

## Key words on this slide
- **class**: a reference type. Objects live on the managed heap (memory the garbage collector looks after). A variable holds a reference to the object. Copying the variable copies the reference, so both variables point at the same object. C++: like always holding a `shared_ptr<T>`, but without a reference count.
- **struct**: a value type. Stored inline: in a local variable, or inside another object or array. Assignment copies all the fields. C++: a plain `T` held by value.
- **record struct**: a struct where the compiler also writes equality, hashing and `ToString` for you. `record struct Cell(int X, int Y)` declares the two fields in one line.
- **readonly**: the fields can never change after creation. Safer to copy and to use as a dictionary key.
- **Dictionary<Cell, ...>**: a hash map, like `std::unordered_map`. Because `Cell` is a small struct, the X and Y values sit directly in the map, with no extra heap objects.

## In AgvSim
- **Classes**: `Agent`, `Simulation`, `GridMap`. They have identity: there is one AGV object that many parts of the code refer to.
- **Struct**: `Cell` (`src/AgvSim.Core/Model/Cell.cs`). A position is just a value; two equal positions are interchangeable.

## Rule of thumb
Small data with no identity (a position, a time window): struct. Things with identity or a lifetime: class.
"""

N["gc"] = """
## The idea in plain words
In C#, the **garbage collector (GC)** frees memory for you, some time after an object is no longer used. But files, sockets and locks still need to be released at a known moment, so C# gives you `using` and `lock` blocks for those.

## Key words on this slide
- **Garbage collector**: part of the CLR. It finds objects that nothing refers to any more and frees them. There is no `delete`, and no destructor runs when a variable goes out of scope.
- **Generations**: the GC sorts objects by age. New objects are checked often and cheaply; long-lived ones rarely. Most objects die young, so this is fast.
- **new without delete**: you create objects with `new` and simply stop using them.
- **IDisposable / Dispose()**: an interface for types that hold something other than memory, like an open file. `Dispose()` releases it.
- **using**: calls `Dispose()` automatically when the block or the method ends, even if an exception is thrown. `using var f = File.OpenRead(p);` closes the file at the end of the enclosing block. C++: this is RAII, but you must opt in by writing `using`.
- **lock (obj) { ... }**: only one thread at a time may run code locked on the same object. The lock is released when the block ends, even after an exception. C++: `std::lock_guard<std::mutex>`.

## In AgvSim
`src/AgvSim.Server/SimulationHost.cs` uses `lock (_lock)` around every change to the simulation, because the background clock and HTTP requests run on different threads.

## The rule
If a type has `Dispose()`, put it in a `using`. For everything else, just stop using it and let the GC clean up.
"""

N["async"] = """
## The idea in plain words
`async` and `await` let a method wait for something (a timer, a network reply) without blocking a thread. While it waits, the thread goes off to do other work, and the method continues later where it left off.

## Key words on this slide
- **Task**: an object that represents work that finishes later, possibly with a result (`Task<T>`). C++: like `std::future`, but you can attach "what to do next" to it.
- **await**: "pause this method here until the task is done, and free the thread meanwhile". When the task completes, the rest of the method continues, usually on a thread-pool thread.
- **async**: marks a method that uses `await`. The compiler rewrites it into a small state machine that can stop and resume. C++: the same idea as C++20 coroutines (`co_await`), but the thread pool and scheduler are already built in.
- **CancellationToken**: a polite stop signal. The caller can request a stop; the method checks `IsCancellationRequested`, or passes the token to calls like `Task.Delay`, which then end early.
- **protected override**: this method replaces a virtual method from the base class `BackgroundService`. Same idea as C++ `override`.
- **ExecuteAsync**: the method a background service must provide. The host calls it once at startup and stops it at shutdown.

## In AgvSim
`src/AgvSim.Server/SimulationHost.cs`: `ExecuteAsync` loops until the server stops. Each loop it steps the simulation inside a `lock` (if it is running), then `await Task.Delay(...)` waits until the next tick without holding a thread. That delay sets the speed (1 to 60 ticks per second).
"""

N["smaller"] = """
## The idea in plain words
Three things look familiar but behave differently from C++: generics, null handling and exceptions.

## Generics are not templates
- **Generic type**, like `PriorityQueue<Cell, (int F, int H)>`: a type with a type parameter. C# checks the generic code once, when it is written, and keeps it as a real generic type in the `.dll`. C++ templates are checked only when you use them, separately for each type.
- **No duck typing**: inside a generic method you can only call what you have promised exists. You promise with `where`, for example `where T : IComparable<T>`. C++: like concepts, without template metaprogramming.
- **(int F, int H)**: a tuple with named fields, a quick unnamed struct. Used here as the A* priority (F = total estimate, H = remaining estimate).

## Nullable annotations
- With **Nullable** on (slide 4), `Route?` may be null and `Route` may not. The compiler warns when you use a maybe-null value without checking. The runtime does not check anything. C++: like the difference between a pointer and a reference, but only as warnings.
- Example: `Route? FindPath(PathRequest r)` returns null when no path exists.

## Exceptions everywhere
- Errors are reported with exceptions, not return codes. They cost almost nothing until one is thrown.
- `catch (Exception ex) when (...)`: the `when` filter decides whether this catch block handles the exception at all.

## Also worth a look in the repo
- **Properties**: getter and setter that look like a field (slide 7).
- **LINQ**: query methods on collections, like `.Where(...)` and `.Select(...)`, close to C++20 ranges.
- **yield return**: in `Cell.Neighbours4()` it produces the four neighbours one at a time, like a simple generator.
"""

N["cheatsheet"] = """
## How to read this table
Each row is a C++ idea, its closest C# equivalent, and where it appears in AgvSim. The match is never exact; the slide number tells you where the differences are explained.

## Row by row
- **CMakeLists target → .csproj**: one build unit, one output (slides 3 and 4).
- **#include + link → ProjectReference**: the compiler reads the other project's metadata, so no headers (slide 5).
- **vcpkg / Conan → PackageReference**: libraries from NuGet, downloaded by restore (slide 5).
- **.so / .dll + .h → assembly**: one `.dll` holds code and its own description (slide 12).
- **Machine code at build → IL, JIT at run**: the build makes bytecode; the JIT makes machine code on each method's first call (slides 9 and 11).
- **int main() → top-level statements**: the compiler writes Main for you (slide 13).
- **friend (library-wide) → internal**: visible inside one project only (slide 7).
- **destructor / RAII → IDisposable, using**: memory is the GC's job; other resources use `using` and `lock` (slide 17).
- **std::future, co_await → Task, async/await**: wait without blocking a thread (slide 18).

## Tip
When C# code puzzles you, ask "what would the C++ version be?", then check this table for where the analogy breaks.
"""

N["tryit"] = """
## Why these three experiments
Each one makes an idea from the deck visible on your own PC in a few minutes, with nothing to install.

## 1. Look inside obj and bin
- Run `dotnet build` in the repo folder.
- Open `src/AgvSim.Cli/obj/Debug/net10.0/AgvSim.Cli.GlobalUsings.g.cs`: these are the `using` lines ImplicitUsings adds (slide 4).
- Open `src/AgvSim.Cli/bin/Debug/net10.0/`: find the `.dll`, the `.exe` launcher, `runtimeconfig.json` and the copied Core and Algorithms `.dll` files (slide 10).

## 2. Break the layering
- In any file in `src/AgvSim.Core`, add `using AgvSim.Algorithms;` at the top and build.
- The build fails: Core has no reference to Algorithms, so that namespace does not exist for it. This is the one-way arrow from slide 5 at work.
- Undo the change afterwards.

## 3. Move a file
- Move `src/AgvSim.Core/Model/Cell.cs` into the `Engine` folder and build.
- It still builds, because the file still says `namespace AgvSim.Core;`. Folders are only for humans (slide 6).
- Move it back afterwards.

## Questions
Write down your questions as you go, and look them up in the official C# docs.
"""

def apply(slides_dir):
    for sid, text in N.items():
        p = f"{slides_dir}/{sid}.html"
        s = open(p).read()
        body = html.escape(text.strip("\n"), quote=False)
        s2, k = re.subn(r"<aside>.*?</aside>", lambda m: f"<aside>{body}</aside>", s, flags=re.S)
        assert k == 1, sid
        open(p, "w").write(s2)
    print("notes written:", len(N))

if __name__ == "__main__":
    apply(sys.argv[1])
