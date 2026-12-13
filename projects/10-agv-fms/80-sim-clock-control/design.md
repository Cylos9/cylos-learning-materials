# Simulation clock control for a multi-process AGV simulator

December 2026. The illustrated version is the [deck](deck.html).

## Summary

Practitioners solve this one way: **one process owns simulated time, and every other process reads its time from that owner instead of from the OS.** ROS 2 does it with a single `/clock` publisher and a `use_sim_time` switch in each node ([ROS 2 design](https://design.ros2.org/articles/clock_and_time.html)). CARLA does it with one client that calls `world.tick()` ([CARLA docs](https://carla.readthedocs.io/en/latest/adv_synchrony_timestep/)). FMI does it with a master algorithm that calls `fmi3DoStep` on each model ([FMI 3.0.1](https://fmi-standard.org/docs/3.0.1/)). Vector SIL Kit advances virtual time only when every participant has finished its step ([SIL Kit](https://vectorgrp.github.io/sil-kit-docs/simulation/simulation.html)).

There are three ways to advance that time. **Real time** runs at 1x. **Scaled real time** runs at k times wall time. **Lockstep** advances one step only after everyone reports done. Only lockstep gives repeatable runs and true single-step, and it lets a run go as fast as the CPU allows.

The hard part is the unchanged C++ onboard software. It can follow sim time only if its clock reads, sleeps, timers and timeouts go through a seam you control. On Windows there is no ready-made tool for this; libfaketime is Linux and macOS only ([libfaketime](https://github.com/wolfcw/libfaketime)).

**Recommendation (my inference):** make AgvEmu the time master. Broadcast a small UDP `CLOCK` message every physics step. Add a thin clock/OS layer to the C++ build. Give the FMS a custom `TimeProvider` that follows the same message. Record all UDP traffic through a relay, stamped with sim time. Start at 1x and scaled time; add lockstep and re-simulation later.

## The setup

The numbers below come from the proposed AgvEmu design ([AGV emulator design](../70-agv-emulator/design.md)). They are not confirmed.

| Process | Language | Role | Proposed timing |
| --- | --- | --- | --- |
| FMS | C#, .NET 10, Windows | Dispatches orders, tracks AGVs | UDP port 41000; comm-lost timeout 1 s |
| AGV onboard control | C++, unchanged | Real vehicle software | UDP ports 41001+; status every 100 ms; watchdog 2 s |
| AgvEmu | Separate process | Vehicle physics and state | Physics step 20 ms; control API on HTTP :5090 |

All UDP messages share a 16-byte little-endian header: magic, version, type, agvId, seq, timeMs, length. A self-scaled `TimeProvider` up to about 10x was proposed for the FMS.

Three facts drive the design:

1. Every timeout above (100 ms, 1 s, 2 s) is a time value. If one process runs on sim time and another on wall time, those timeouts fire at the wrong moments.
2. The onboard code is real software with its own timers. A speed factor applied only in the emulator will not speed it up.
3. Everything is plain UDP, so no middleware provides time for you. DDS has no built-in sim time either; ROS 2 adds it as an ordinary `/clock` topic on top ([ROS 2 design](https://design.ros2.org/articles/clock_and_time.html)).

## Time models

Practitioners use four ways to advance time. Only lockstep is deterministic.

| Mode | How time moves | Deterministic? | Speed limit | Example |
| --- | --- | --- | --- | --- |
| Real time (1x) | Sim time = wall time | No | Fixed at 1x | HIL; Emulate3D "scheduled mode" ([Rockwell PDF](https://rockwellautomation.com/content/dam/rockwell-automation/documents/pdf/events/roklive-emea-2024/digital-engineering-summit/device-emulation.pdf)) |
| Scaled real time | Sim time = k × wall time, paced by sleeping | No | Falls behind if compute or timer resolution is too slow | ns-3 realtime scheduler ([ns-3](https://www.nsnam.org/docs/manual/html/realtime.html)); openTCS `simulationTimeFactor` ([openTCS](https://opentcs.org/docs/6/user/opentcs-users-guide.html)) |
| Free-running | No pacing; each process runs as fast as it can | No | None, but results depend on host load | CARLA asynchronous mode ([CARLA](https://carla.readthedocs.io/en/latest/adv_synchrony_timestep/)) |
| Lockstep | Advance one step only after all participants finish | Yes, if all time goes through it | Slowest participant | CARLA sync mode, FMI, SIL Kit ([SIL Kit](https://vectorgrp.github.io/sil-kit-docs/simulation/simulation.html)) |

**Real time** needs no clock changes. It is the only option once real hardware is in the loop: in HIL virtual commissioning the plant model runs in real time against a real PLC ([MathWorks](https://www.mathworks.com/discovery/virtual-commissioning.html)).

**Scaled real time** keeps OS threads and sleeps but stretches them. ns-3 shows the classic pacing loop: sleep until wall time catches up with the next event, freeze sim time while an event runs, and on lag either catch up (`BestEffort`) or abort (`HardLimit`, 0.1 s default) ([ns-3](https://www.nsnam.org/docs/manual/html/realtime.html)). The ROS 2 design notes that latency error grows with the real-time factor ([ROS 2 design](https://design.ros2.org/articles/clock_and_time.html)).

**Lockstep** is conservative synchronization. In SIL Kit, virtual time does not advance until all participants have completed their current step ([SIL Kit](https://vectorgrp.github.io/sil-kit-docs/simulation/simulation.html)). Pause and single-step come for free: stop granting steps, or grant one.

**Inference:** you need at least two modes. Real time or scaled for demos and operator interaction. Lockstep for tests, single-step debugging and re-simulation.

## Clock injection

Clock injection means code asks an object for the time instead of asking the OS. In C++ terms it is an abstract base class passed in by reference. Every source gives the same rule: one leftover wall-clock call breaks the model. Microsoft's guidance says to avoid mixing real and fake time ([MS Learn](https://learn.microsoft.com/en-us/dotnet/core/extensions/timeprovider-testing)).

### C#: TimeProvider

`System.TimeProvider` is the built-in injectable clock since .NET 8 ([MS Learn](https://learn.microsoft.com/en-us/dotnet/standard/datetime/timeprovider-overview)). It is an abstract class, not an interface, because abstract classes are easier to evolve ([dotnet/runtime #36617](https://github.com/dotnet/runtime/issues/36617)). Its key members are `GetUtcNow()`, `GetTimestamp()`, `GetElapsedTime()`, `TimestampFrequency` and `CreateTimer()`, which returns an `ITimer`.

Several built-in helpers take a provider: `Task.Delay(TimeSpan, TimeProvider)`, `Task.WaitAsync(TimeSpan, TimeProvider)`, `new CancellationTokenSource(TimeSpan, TimeProvider)` ([MS Learn](https://learn.microsoft.com/en-us/dotnet/standard/datetime/timeprovider-overview)) and `new PeriodicTimer(TimeSpan, TimeProvider)` ([MS Learn](https://learn.microsoft.com/en-us/dotnet/api/system.threading.periodictimer.-ctor)). `FakeTimeProvider` in `Microsoft.Extensions.TimeProvider.Testing` is a manual clock with `Advance()` and `SetUtcNow()` ([MS Learn](https://learn.microsoft.com/en-us/dotnet/api/microsoft.extensions.time.testing.faketimeprovider)). Its timers fire when you advance it, which shows the helpers are built on `CreateTimer`.

Many common APIs ignore the provider. Microsoft publishes no list; the table is my inference from which overloads exist.

| Ignores sim time | Replace with |
| --- | --- |
| `Thread.Sleep`, `Task.Delay(ms)` | `Task.Delay(ts, provider, ct)` |
| `System.Timers.Timer`, `new System.Threading.Timer` | `provider.CreateTimer(...)` or `PeriodicTimer(ts, provider)` |
| `DateTime.UtcNow`, `Stopwatch`, `Environment.TickCount64` | `provider.GetUtcNow()`, `GetTimestamp()`, `GetElapsedTime()` |
| `new CancellationTokenSource(ts)`, `CancelAfter` | `new CancellationTokenSource(ts, provider)` |
| `Socket.ReceiveTimeout`, `Socket.Poll(µs)` | `ReceiveAsync(ct)` with a provider-based token |
| `SemaphoreSlim.Wait(timeout)`, `WaitHandle.WaitOne(timeout)` | Async variants with a provider-based token |

One stray `Task.Delay(5000)` or `Thread.Sleep` brings back real sleeping, so grep for both ([dev.to](https://dev.to/ssukhpinder/the-test-that-slept-and-the-test-that-never-woke-up-1i6j)).

### C++: a clock interface

A custom `std::chrono` clock is easy: a type with `rep`, `period`, `duration`, `time_point`, `is_steady` and a static `now()`. The blocking calls are the problem. Real implementations of `condition_variable::wait_until` convert a custom-clock deadline to `system_clock`, so the wait follows the system clock, not yours ([cppreference](https://en.cppreference.com/w/cpp/thread/condition_variable/wait_until)). Passing a sim-clock time point to `std::this_thread::sleep_until` therefore waits in wall time. **Inference:** the C++ seam must own the sleep and wait functions, not just `now()`.

If the onboard code uses Asio, there is a clean hook. `asio::basic_waitable_timer<Clock, WaitTraits>` accepts a custom clock, and `WaitTraits::to_wait_duration` sets how long the reactor really sleeps before it checks the custom clock again ([Asio example](https://think-async.com/Asio/asio-1.30.2/src/examples/cpp11/timers/time_t_timer.cpp)).

ROS 2 is the production model to copy. Time reads zero until the first `/clock` message, and zero means "uninitialized". Time may jump backward, and jump callbacks run around the change ([ROS 2 design](https://design.ros2.org/articles/clock_and_time.html)).

### Hooking without source changes

| Approach | Platform | Offset or scale | Pause or step | Notes |
| --- | --- | --- | --- | --- |
| libfaketime (`LD_PRELOAD`) | Linux, macOS | Yes (`"+0 x2"`, `"x0,5"`) | Partly | Not for static binaries; Boost.Asio and .NET can bypass it ([libfaketime](https://github.com/wolfcw/libfaketime)) |
| Microsoft Detours | Windows | Yes, if you hook every time source | Very hard | Rewrites function entry in memory; `DetourCreateProcessWithDll` loads a hook DLL ([Detours wiki](https://github.com/microsoft/Detours/wiki)) |
| Sandbox (Synopsys Silver) | POSIX ECUs | Yes | Yes | Isolates code from host time and scheduling ([Synopsys blog](https://www.synopsys.com/blogs/chip-design/virtualizing-posix-style-ecus-deterministic-sil-simulation.html)) |
| Thin clock/OS seam in source | Any | Yes | Yes | Needs a rebuild; production stays unchanged with a link-time swap |

**Inference:** a Windows hook must cover `QueryPerformanceCounter`, `GetTickCount64`, `GetSystemTimePreciseAsFileTime`, `Sleep`, `WaitForSingleObject` timeouts, condition-variable timeouts, waitable timers and socket timeouts. Hooking time reads is easy. Making every blocking wait follow a paused clock means re-implementing each wait, which is why hooks usually reach only offset or scale. If you own the source, a link-time seam is the lower-risk path.

## How others do it

Each framework answers the same three questions: who owns time, how it advances, and how others follow.

| Framework | Time owner | How it advances | How others follow | Pause / step |
| --- | --- | --- | --- | --- |
| ROS 2 | One `/clock` publisher | Publisher decides | Nodes with `use_sim_time` take the last `/clock` value; no extrapolation ([ROS 2 design](https://design.ros2.org/articles/clock_and_time.html)) | Pause = stop publishing; no step in ROS itself |
| Gazebo (gz-sim) | Server | Fixed physics steps | `/stats` and `/clock` | `WorldControl` with `pause`, `step`, `multi_step`, `run_to_sim_time`, `reset`, `seed` ([gz-msgs](https://github.com/gazebosim/gz-msgs/blob/main/proto/gz/msgs/world_control.proto)) |
| CARLA sync mode | The one ticking client | `world.tick()` with `fixed_delta_seconds` | `wait_for_tick()`, `on_tick()` ([CARLA](https://carla.readthedocs.io/en/latest/adv_synchrony_timestep/)) | Stop ticking; tick once |
| FMI 3.0 co-simulation | Importer (master algorithm) | `fmi3DoStep(currentCommunicationPoint, communicationStepSize)` | Data exchanged only at communication points ([FMI 3.0.1](https://fmi-standard.org/docs/3.0.1/)) | Stop calling; call once |
| HLA (IEEE 1516) | RTI | Time Advance Request, then Time Advance Grant | Time-regulating and time-constrained federates; lookahead ([Fujimoto slides](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-21-HLATimeManagement.pdf)) | Withhold grants |
| Vector SIL Kit | Nobody (distributed) | Each participant steps by Δt when all others announced ≥ its next time | Step handler; `Now()` ([SIL Kit timesync](https://vectorgrp.github.io/sil-kit-docs/api/services/timesync.html)) | `Paused` state applies to the whole system ([SIL Kit](https://vectorgrp.github.io/sil-kit-docs/simulation/simulation.html)) |
| ns-3 realtime | Scheduler | Sleep until wall time catches up | Single process | Not applicable ([ns-3](https://www.nsnam.org/docs/manual/html/realtime.html)) |

**ROS 2 details that matter for you.** The clock publish rate is up to the application, and nothing interpolates between messages ([ROS 2 design](https://design.ros2.org/articles/clock_and_time.html)). Gazebo classic publishes `/clock` at only 10 Hz by default and sends nothing while paused ([gazebo\_ros\_pkgs wiki](https://github.com/ros-simulation/gazebo_ros_pkgs/wiki/ROS-2-Migration:-ROS-Clocks-and-sim-time)). **Inference:** a 100 Hz timer under a 10 Hz clock fires in bursts of about ten. Publish the clock at least as fast as the fastest timer, ideally once per physics step.

**CARLA's rules.** Only one client should tick; several ticking clients cause inconsistencies. Always use a fixed step in sync mode, since variable steps above about 0.1 s make physics unreliable ([CARLA](https://carla.readthedocs.io/en/latest/adv_synchrony_timestep/)).

**HLA's useful idea is lookahead.** A federate promises not to send messages stamped earlier than now plus L, which lets others advance in parallel ([Fujimoto slides](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-21-HLATimeManagement.pdf)).

**SIL Kit's useful idea is message timestamps.** Synchronized senders stamp messages with virtual send time. Once step T begins, no message stamped below T arrives. Messages sent outside a step handler can break this ([SIL Kit](https://vectorgrp.github.io/sil-kit-docs/simulation/simulation.html)).

**Inference:** for three processes, a central master (CARLA/FMI style) is simpler than SIL Kit's distributed rule, and equivalent when one process owns physics anyway. Gazebo's `WorldControl` is a good template for your control message: one message with pause, step, multi-step, run-to-time, reset and seed.

## Pause, step, speed up, slow down, stop

Every operation is something the time master does. Clients never advance time themselves.

| Operation | Lockstep | Scaled real time | Prior art |
| --- | --- | --- | --- |
| Pause | Stop issuing steps | Stop advancing; clients block in sim sleeps | Gazebo `pause: true` stops sim time and physics ([Gazebo](https://gazebosim.org/api/sim/9/pause_run_simulation.html)) |
| Single step | Issue one step | Not natural | Gazebo `step`, `multi_step` ([gz-msgs](https://github.com/gazebosim/gz-msgs/blob/main/proto/gz/msgs/world_control.proto)); one CARLA `tick()` |
| Run to time T | Step until T, then pause | Run, then pause at T | Gazebo `run_to_sim_time` ([gz-msgs](https://github.com/gazebosim/gz-msgs/blob/main/proto/gz/msgs/world_control.proto)) |
| Speed up | No sleep between steps | Raise k | openTCS factor applies instantly ([openTCS](https://opentcs.org/docs/6/user/opentcs-users-guide.html)) |
| Slow down | Sleep longer between steps | Lower k | libfaketime `"x0,5"` ([libfaketime](https://github.com/wolfcw/libfaketime)) |
| Stop | Stopping state, then shutdown | Same | SIL Kit `Stopping` → `Stop` → `Shutdown` ([SIL Kit](https://vectorgrp.github.io/sil-kit-docs/simulation/simulation.html)) |
| Reset | Time jumps back to 0 | Same | Gazebo `reset_simulation` resets time; `reset_world` does not ([gazebo\_ros\_pkgs wiki](https://github.com/ros-simulation/gazebo_ros_pkgs/wiki/ROS-2-Migration:-ROS-Clocks-and-sim-time)) |

**Pause pitfall.** Pausing the clock pauses only code that reads the sim clock. In ROS, anything on system or steady time keeps running and can time out ([ROS 2 design](https://design.ros2.org/articles/clock_and_time.html)). **Inference:** the FMS 1 s comm-lost timer and the AGV 2 s watchdog must both run on sim time. Otherwise every pause longer than 1 s marks all AGVs as lost.

**Speed-up pitfall.** Scaled mode needs short real sleeps: at 10x, a 20 ms physics step is 2 ms of wall time. Windows timer resolution makes this fragile. Since Windows 10 version 2004, `timeBeginPeriod` applies per process, not globally. On Windows 11, a window-owning process that is minimized or fully hidden gets no guarantee above the default resolution ([MS Learn](https://learn.microsoft.com/en-us/windows/win32/api/timeapi/nf-timeapi-timebeginperiod)). **Inference:** a minimized AgvEmu window can silently coarsen its pacing. Lockstep avoids this because it does not rely on short sleeps.

**One-sided speed-up pitfall.** openTCS scales time only inside its virtual vehicle; the kernel stays on wall time ([openTCS](https://opentcs.org/docs/6/user/opentcs-users-guide.html)). **Inference:** that works there because the vehicle is purely simulated. Your onboard C++ code is real. Scaling only AgvEmu, or only the FMS, makes the processes disagree about how long 1 s is.

**Reset pitfall.** A reset or backward seek makes time go backward. The ROS 2 design deliberately does not assume time always increases ([ROS 2 design](https://design.ros2.org/articles/clock_and_time.html)). **Inference:** code that computes `now - last` must handle negative values. For unchanged code, restarting the processes on reset is simpler.

## Record, playback and replay

### Two kinds of replay

Practitioners separate two jobs. **Visualization playback** redraws recorded data; nothing re-runs. **Re-simulation** feeds recorded inputs back into the software and expects the same outputs. Open-loop replay plays recorded data but cannot react to different behaviour; closed-loop re-simulation responds to the software's outputs ([Applied Intuition](https://www.appliedintuition.com/blog/closed-loop-log-replay)). The same source warns that software on slower hardware can fall behind the sim, which makes results nondeterministic.

| Kind | What is replayed | Needs determinism? | Seek | Use |
| --- | --- | --- | --- | --- |
| Visualization playback | Recorded messages and state | No | Instant, via index | See what happened |
| Open-loop input replay | Inputs to one process | Partly | From start or checkpoint | Test one component in a short window |
| Closed-loop re-simulation | External inputs only; all processes re-run | Yes | From start or checkpoint | Reproduce bugs; regression tests |

### Recorders and players

rosbag2 is the reference design, and MCAP is its default storage format ([rosbag2](https://github.com/ros2/rosbag2)). With `--use-sim-time` it stamps messages with the latest `/clock` value and writes nothing before the first one. Its player has services for pause, resume, `set_rate`, `play_next` (one message, only while paused), `burst`, `seek` and play-from-offset. With `--clock` it publishes `/clock` so consumers follow bag time.

rosbag2 playback is open-loop: it replays at a fixed rate and does not wait for consumers. Slow machines drop messages and results vary across hardware. The same discussion proposes a coordinator that advances only when all nodes report idle ([ROS Discourse](https://discourse.openrobotics.org/t/fast-accurate-robust-replay-in-ros2/30406)).

| Tool | Level | Timing basis | Speed / step / seek |
| --- | --- | --- | --- |
| rosbag2 + MCAP | Messages | Sim time possible | Rate, `play_next`, `seek` ([rosbag2](https://github.com/ros2/rosbag2)) |
| pcap + tcpreplay | Packets | Wall-clock capture time | `-x` multiplier, `-o` one packet per keypress, `-l` loop ([tcpreplay](https://man.archlinux.org/man/tcpreplay.1.en)) |
| LCM log | Messages | µs since Unix epoch | `lcm-logplayer -s` speed ([lcm-logplayer](https://manpages.debian.org/testing/liblcm-bin/lcm-logplayer.1)) |
| CARLA recorder | Simulator state | Sim time | `set_replayer_time_factor` ([CARLA recorder](https://carla.readthedocs.io/en/latest/adv_recorder/)) |

**MCAP for raw UDP.** An MCAP message record holds a channel id, a sequence number, and `log_time` and `publish_time` in nanoseconds since a user-defined epoch, so sim time is allowed. Channels carry a free-form metadata map, and metadata and attachment records can hold config and run info ([MCAP spec](https://mcap.dev/spec)). Official libraries exist for C++, Python, Go, Swift, TypeScript and Rust, but not C# ([MCAP](https://mcap.dev/guides/getting-started)). Foxglove plays MCAP with speed control and arrow-key seeking ([Foxglove](https://docs.foxglove.dev/docs/visualization/playback)). Without a converter extension it decodes only known encodings such as JSON, Protobuf, FlatBuffers and CDR ([Foxglove encodings](https://docs.foxglove.dev/docs/getting-started/custom/custom-schema-encodings)).

**Inference on pcap.** pcap needs no code changes, but its timestamps are wall-clock capture times and tcpreplay paces by wall clock. Once the sim scales or pauses, pcap timing means nothing unless every payload carries sim time (your header's `timeMs` can). Use pcap for Wireshark debugging, not as the main sim log.

### Relay or per-process logging

| Option | Changes needed | Ordering | Can inject on replay | Fits unchanged C++? |
| --- | --- | --- | --- | --- |
| Central UDP relay | Address config only | One total order, stamped with sim time | Yes | Yes |
| Per-process logging | Code in each process | Must be merged; clocks must agree | No | No |
| Passive pcap | None | Wall-clock order | No | Yes |

**Inference:** a relay sits between all senders and receivers. Each process sends to the relay, and the relay forwards, stamps each datagram with sim time and a sequence number, and writes it to MCAP. In replay mode it can suppress a live sender and inject recorded datagrams. It is also one place to enforce delivery order, which helps determinism. The cost is one extra hop and one more process.

**Size (my arithmetic):** 20 AGVs at 10 Hz is 200 status messages per second. Add a similar number of commands and acks at about 200 bytes each, and you get about 100 KB/s, roughly 360 MB per hour uncompressed. Storage is not a constraint.

## Determinism

A deterministic run gives the same outputs from the same inputs and seed. The main sources of nondeterminism are the system clock, thread scheduling, network timing and disk timing. The fixes are timeouts counted in logical ticks, a simulated clock the test advances, a seeded random generator, and a network that delivers only when ticked, so that nothing progresses on its own ([martinfowler.com](https://martinfowler.com/articles/deterministic-simulation-testing.html?from=bd_signal)). FoundationDB runs a whole cluster in one single-threaded deterministic process at about a 10:1 simulated-to-real factor ([FoundationDB](https://apple.github.io/foundationdb/testing.html)).

Those systems were built for it. Unmodified software needs a hypervisor that virtualizes time and scheduling, with Antithesis as the commercial example ([martinfowler.com](https://martinfowler.com/articles/deterministic-simulation-testing.html?from=bd_signal)). CARLA's recipe for repeatable runs is sync mode, a fixed delta, reloading the world before each run, and a seeded Traffic Manager ([CARLA](https://carla.readthedocs.io/en/latest/adv_synchrony_timestep/)).

Checklist for your system (inference):

| Source | Where | Fix |
| --- | --- | --- |
| Wall-clock reads | `DateTime.UtcNow`, `Stopwatch`, `steady_clock` | `TimeProvider` in C#; clock seam in C++ |
| Wall-clock sleeps and timeouts | `Task.Delay`, `sleep_for`, socket timeouts | Same |
| Thread scheduling | C# thread pool; C++ worker threads | Lockstep with DONE acks, so time moves only when all are idle |
| UDP timing and order | Interleaving of senders; loss even on loopback | Relay buffers per step and forwards in sorted order |
| Randomness | `new Random()`, `std::random_device` | Seed everything; record seeds |
| Collection order | `Dictionary`, `std::unordered_map` | Do not depend on iteration order |
| Floating point | Different compilers or flags | Same binary and flags for replay |
| Startup race | Who sends first | Coordinated start at t = 0, as with SIL Kit coordinated participants ([SIL Kit](https://vectorgrp.github.io/sil-kit-docs/simulation/simulation.html)) |

**Inference:** expect partial determinism with unmodified multi-threaded C++. Aim for "re-sim reproduces the bug most of the time". Add a first-divergence detector: hash each process's outgoing messages per step and compare across runs. For deep debugging of one process, the ROS community points to Mozilla `rr` for record and reverse execution ([ROS Discourse](https://discourse.openrobotics.org/t/fast-accurate-robust-replay-in-ros2/30406)); it is Linux only.

## How AGV and AMR vendors test fleets

Public vendor material says little about time handling. The pattern that does show is consistent: **fake vehicles scale time; real controllers run in real time unless their clock is virtualized.**

| Tool or product | Vehicle model | Time handling (as documented) |
| --- | --- | --- |
| openTCS loopback driver | Virtual vehicle inside the kernel's driver | `virtualvehicle.simulationTimeFactor`; 1.0 = real time; applied instantly ([openTCS](https://opentcs.org/docs/6/user/opentcs-users-guide.html)) |
| vda5050\_vehicle\_simulator (Rust) | N kinematic robots via `robot_count` | Fixed `speed`, `action_time`, `state_frequency`; no sim clock ([README mirror](https://github-users.yhajoa.workers.dev/bekirbostanci/vda5050_vehicle_simulator)) |
| gpue/vda5050-sim (Python) | Fleet roster from YAML | 0.2 s tick, state at 1 Hz; no speed multiplier ([GitHub](https://github.com/gpue/vda5050-sim)) |
| vda5050-testkit (Java) | `sim -n` vehicles | `--time-scale` option (meaning undocumented); `record` to JSON Lines; `check` with 15 conformance rules ([GitHub](https://github.com/ksshen0000/vda5050-testkit)) |
| Open-RMF `rmf_simulation` | Gazebo "slotcar" plugin as a simple navigation stack | Not stated in README ([GitHub](https://github.com/open-rmf/rmf_simulation)) |
| BlueBotics ANT server | Built-in mission and fleet simulation | Not stated ([BlueBotics](https://bluebotics.com/autonomous-navigation-technology/ant-server-fleet-software)) |
| Siemens SIMOVE Fleetmanager | Live instance connected to Plant Simulation | Not stated ([Siemens](https://www.siemens.com/en-gb/products/simove/fleetmanager/)) |
| Rockwell Emulate3D | Emulated plant with real or emulated PLC | Scheduled mode = real time; synchronized mode = virtual time tied to co-simulation partners ([Rockwell PDF](https://rockwellautomation.com/content/dam/rockwell-automation/documents/pdf/events/roklive-emea-2024/digital-engineering-summit/device-emulation.pdf)) |

Automotive SIL is the closest match to your case, since it runs real controller code on a PC. Synopsys Silver sandboxes POSIX ECU code from host time and scheduling and runs it in real time or faster ([Synopsys blog](https://www.synopsys.com/blogs/chip-design/virtualizing-posix-style-ecus-deterministic-sil-simulation.html)). Vector SIL Kit uses lockstep virtual time ([SIL Kit](https://vectorgrp.github.io/sil-kit-docs/simulation/simulation.html)).

Published fleet-scale numbers are scarce. Ocado says its control system talks to every bot 10 times per second, and that its simulations ran the equivalent of 270 years of warehouse operations in 12 months ([Ocado](https://www.ocadogroup.com/media/stories/digital-twins-and-simulations)). **Inference:** that is about 270x in aggregate, almost certainly many parallel runs with abstracted bots, not one run with real controllers. The source does not say.

**Inference:** VDA 5050 test benches usually run N lightweight fake vehicles against a broker at wall-clock ticks. Your setup is harder because it keeps the real onboard software. You have two honest choices: run at 1x and rely on recording, like HIL; or virtualize every participant's clock, like Emulate3D's synchronized mode or SIL Kit.

## Recommended architecture

AgvEmu owns time; the FMS and the onboard C++ code only follow it through one `CLOCK` message. Everything in this section is my recommendation, built on the sources above.

### Time master: AgvEmu

AgvEmu already owns the 20 ms physics step, so it should own time. This follows CARLA's single-ticker rule ([CARLA](https://carla.readthedocs.io/en/latest/adv_synchrony_timestep/)) and the ROS single-publisher rule ([ROS 2 design](https://design.ros2.org/articles/clock_and_time.html)). The FMS and the onboard code read time; they never advance it. Add Gazebo-style controls to the existing HTTP :5090 API: `pause`, `resume`, `step?n=`, `runTo?t=`, `rate?k=`, `mode=`, `reset?seed=` ([gz-msgs](https://github.com/gazebosim/gz-msgs/blob/main/proto/gz/msgs/world_control.proto)). A separate orchestrator process is only worth it if you add more simulators later.

```mermaid
flowchart LR
  subgraph EMU["AgvEmu (time master)"]
    CLK["Sim clock"] --- PHY["Physics loop, 20 ms steps"]
    API["Control API :5090"] --> CLK
  end
  CLK -- CLOCK --> FMS["FMS (SimTimeProvider)"]
  CLK -- CLOCK --> AGV["AGV control, C++ (SimClock)"]
  CLK -- CLOCK --> REL["SimRelay"]
  FMS <-- "orders, status via relay" --> REL
  REL <--> AGV
  REL --> FILE[("run.mcap")]
```

### The clock message

Add a message type, `CLOCK`, using the existing 16-byte header. Send it once per physics step (every 20 ms of sim time) and on every state change.

| Field | Type | Meaning |
| --- | --- | --- |
| `simTimeNs` | u64 | Sim time since run start; 0 = not started |
| `stepIndex` | u32 | Physics step counter |
| `runId` | u32 | Changes on reset, so receivers drop stale messages |
| `state` | u8 | Running, paused, stopping |
| `mode` | u8 | Real time, scaled, lockstep |
| `rateMilli` | u16 | Rate × 1000, for display only |
| `stepNs` | u32 | Step size, for lockstep acks |

Send `CLOCK` to a dedicated clock port on each host, not to the AGV protocol ports, so the onboard code's real message parser stays untouched. Put sim time, not wall time, in the header `timeMs` of every message from every process. A 32-bit millisecond `timeMs` wraps after about 49.7 days, so keep the u64 in `CLOCK` as the source of truth.

Clients set their clock to `simTimeNs` and do not extrapolate between messages, as in ROS 2 ([ROS 2 design](https://design.ros2.org/articles/clock_and_time.html)). Then pause is free: no new `CLOCK`, no time passes. Treat 0 as "not started" and block until the first message. A lost datagram costs one step of resolution; the next one carries absolute time, so errors do not add up.

### Modes

| Mode | AgvEmu loop | Deterministic | Single step | Best for |
| --- | --- | --- | --- | --- |
| Real time | Step every 20 ms wall | No | No | Demos, operator UI, future HIL |
| Scaled (k) | Step every 20/k ms wall | No | No | Watching long scenarios faster or slower |
| Lockstep | Step when all `DONE` acks arrive, optionally paced to k | Mostly | Yes | Tests, debugging, re-sim, maximum speed |

Scaled mode is lockstep's loop without the acks. Lockstep adds `DONE(stepIndex)` from each process, and AgvEmu waits for all acks before the next step. It keeps a wall-clock timeout only to detect a dead process. This is the FMI master pattern and HLA's request/grant pattern ([FMI 3.0.1](https://fmi-standard.org/docs/3.0.1/); [Fujimoto slides](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-21-HLATimeManagement.pdf)). Sim time stays exact even at high k, because no client measures time by sleeping.

Normal run (real time or scaled): one CLOCK per step, timers fire when sim time passes them.

```mermaid
sequenceDiagram
  participant E as AgvEmu
  participant F as FMS
  participant A as AGV control
  E->>F: CLOCK t=80 ms
  E->>A: CLOCK t=80 ms
  E->>F: CLOCK t=100 ms
  E->>A: CLOCK t=100 ms
  Note over A: status timer due at 100 ms fires
  A->>F: Status, timeMs=100
  Note over F: comm-lost timer restarts (1 s of sim time)
```

Lockstep: the next step waits for every DONE.

```mermaid
sequenceDiagram
  participant E as AgvEmu
  participant F as FMS
  participant A as AGV control
  E->>F: CLOCK step 7, t=140
  E->>A: CLOCK step 7, t=140
  F->>E: DONE 7
  Note over A: work due by 140 (slower)
  A->>E: DONE 7
  Note over E: all DONE in, physics step
  E->>F: CLOCK step 8, t=160
  E->>A: CLOCK step 8, t=160
```

### C++ control code: a thin clock/OS seam

Find every place the onboard code touches time: clock reads, sleeps, condition-variable waits, timers and socket timeouts. Route them through one small interface.

```cpp
struct IClock {
  virtual int64_t now_ns() = 0;                       // sim or steady
  virtual void sleep_until(int64_t t_ns) = 0;
  virtual bool wait_until(std::unique_lock<std::mutex>&, std::condition_variable_any&,
                          int64_t t_ns, std::function<bool()> pred) = 0;
};
```

`RealClock` wraps `steady_clock` and the normal waits. `SimClock` holds `simNow` behind a mutex. A small thread receives `CLOCK` datagrams, updates `simNow` and notifies a condition variable. `sleep_until(t)` waits on that condition variable until `simNow >= t`. It never passes a sim deadline to `std::this_thread::sleep_until`, which would wait in wall time ([cppreference](https://en.cppreference.com/w/cpp/thread/condition_variable/wait_until)). If the code uses Asio, swap the timer typedef to `basic_waitable_timer<sim_clock, sim_wait_traits>` ([Asio example](https://think-async.com/Asio/asio-1.30.2/src/examples/cpp11/timers/time_t_timer.cpp)). Pick the implementation at link time (`os_time_real.cpp` or `os_time_sim.cpp`), so the production build is unchanged.

For lockstep, `SimClock` also counts how many registered control threads are blocked on a deadline later than `simNow`. When all are, the step's work is done and it sends `DONE(stepIndex)`. Blocking socket receives need a timeout through the seam, or they hide work from this count. Move the 2 s watchdog onto `IClock`. Keep one separate wall-clock check only for "no `CLOCK` for 5 s of wall time: the simulator is dead".

If the onboard code cannot be rebuilt at all, a Detours hook DLL is the fallback ([Detours wiki](https://github.com/microsoft/Detours/wiki)). Expect it to support offset and scale reliably, not pause or lockstep.

### C# FMS: a custom TimeProvider

Write `SimTimeProvider : TimeProvider`. In C++ terms, you subclass an abstract base and override its virtual methods.

```csharp
sealed class SimTimeProvider : TimeProvider
{
    long _simNs;                                   // set only by OnClock
    public override long TimestampFrequency => 1_000_000_000;
    public override long GetTimestamp() => Volatile.Read(ref _simNs);
    public override DateTimeOffset GetUtcNow() => _epoch.AddTicks(GetTimestamp() / 100);
    public override ITimer CreateTimer(TimerCallback cb, object? state,
        TimeSpan due, TimeSpan period) => _queue.Add(cb, state, due, period);
    public void OnClock(long simNs) { Volatile.Write(ref _simNs, simNs); _queue.FireDue(simNs); }
}
```

`_queue` is a priority queue of `(dueSimNs, timer)`. `OnClock` fires every timer whose due time has passed, in order, then reschedules periodic ones. Because `Task.Delay(ts, provider)`, `PeriodicTimer(ts, provider)` and `new CancellationTokenSource(ts, provider)` are built on `CreateTimer`, they all follow sim time ([MS Learn](https://learn.microsoft.com/en-us/dotnet/standard/datetime/timeprovider-overview)). Register it once in DI as the `TimeProvider` singleton, then grep for the APIs in the Clock injection table and replace them. The 1 s comm-lost check becomes a provider-based timer or a `GetElapsedTime()` comparison.

For a first prototype, `FakeTimeProvider` with `Advance()` called from the clock handler works ([MS Learn](https://learn.microsoft.com/en-us/dotnet/api/microsoft.extensions.time.testing.faketimeprovider)). Serialize calls to it, since it was built for tests, and fire timer callbacks off the UDP receive thread, because `Advance` runs them synchronously.

On the proposed self-scaled TimeProvider up to about 10x: do not let the FMS scale its own `Stopwatch`. It would drift from AgvEmu and from the onboard code. Slave the FMS to `CLOCK` messages instead. Speed then comes from AgvEmu alone, and all three processes agree by construction.

### Recording: a relay first, per-process logs as a bonus

Add a `SimRelay` process and point the FMS and AGVs at it by address config. It forwards each datagram and writes it to MCAP with `log_time` = current sim time from `CLOCK` and `publish_time` = the sender's `timeMs` ([MCAP spec](https://mcap.dev/spec)). Use one channel per source, destination and message type, with endpoints in channel metadata. Also record `CLOCK` messages, HTTP control commands, seeds, config and component versions.

There is no C# MCAP library ([MCAP](https://mcap.dev/guides/getting-started)), so write the relay in C++ with the official library, or hand-write the simple unindexed format. Add a decoded JSON channel of poses for Foxglove ([Foxglove encodings](https://docs.foxglove.dev/docs/getting-started/custom/custom-schema-encodings)). Keep a rosbag2-style ring buffer so a bug trigger saves the last few minutes ([rosbag2](https://github.com/ros2/rosbag2)). FMS logs stamped with sim time are cheap and still useful.

### Playback and re-simulation

Playback reads the MCAP file and draws it. It needs no other process and gives instant speed, step and seek. Re-simulation restarts all three processes in lockstep and feeds only external inputs: orders, scenario events, faults and seeds. The relay compares regenerated traffic with the recording and reports the first step that differs. Seeking in re-sim means restarting from t = 0 at full lockstep speed, since the unchanged C++ code cannot checkpoint; lockstep makes that fast.

### Staged path

| Stage | Adds | Gains | Cost |
| --- | --- | --- | --- |
| 0 | 1x only; sim time in `timeMs`; SimRelay recording to MCAP; pcap for Wireshark | Playback; bug evidence | Little; no clock changes |
| 1 | `CLOCK` broadcast; FMS `SimTimeProvider`; C++ `IClock` seam; timeouts on sim time | Pause, scaled 0.1x to 10x, consistent timeouts | Find and replace every time call |
| 2 | `DONE` acks; lockstep mode; step and run-to-time | Single-step, as fast as possible, mostly repeatable | Busy-count logic in `SimClock`; ack handling over UDP |
| 3 | Seeds, sorted delivery in relay, per-step hashes, re-sim runner | Reproducible bugs; regression tests | Determinism work in all three processes |

Stage 1 is the big step; its main risk is a missed wall-clock call. Stage 2's main risk is detecting "done" reliably in unchanged multi-threaded code. If that proves too hard, scaled mode with sim-time timeouts is still a large improvement over 1x.

**Open gaps in the research:** some ROS 2 client API details could not be checked (docs.ros.org blocked the fetch), no measured speed-up limits on Windows were found, and vendor pages rarely describe how they handle time.

## Sources

Pages opened during research, December 2026.

- [ROS 2 design: Clock and Time](https://design.ros2.org/articles/clock_and_time.html)
- [gazebo\_ros\_pkgs wiki: ROS 2 clocks and sim time](https://github.com/ros-simulation/gazebo_ros_pkgs/wiki/ROS-2-Migration:-ROS-Clocks-and-sim-time)
- [Gazebo Sim 9: Pause and run simulation](https://gazebosim.org/api/sim/9/pause_run_simulation.html)
- [gz-msgs world\_control.proto](https://github.com/gazebosim/gz-msgs/blob/main/proto/gz/msgs/world_control.proto)
- [CARLA: Synchrony and time-step](https://carla.readthedocs.io/en/latest/adv_synchrony_timestep/)
- [CARLA recorder](https://carla.readthedocs.io/en/latest/adv_recorder/)
- [FMI 3.0.1 specification](https://fmi-standard.org/docs/3.0.1/)
- [Fujimoto: HLA time management slides](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-21-HLATimeManagement.pdf)
- [Vector SIL Kit: Simulation concepts](https://vectorgrp.github.io/sil-kit-docs/simulation/simulation.html)
- [Vector SIL Kit: Time synchronization service](https://vectorgrp.github.io/sil-kit-docs/api/services/timesync.html)
- [ns-3 manual: Real-time](https://www.nsnam.org/docs/manual/html/realtime.html)
- [MS Learn: What is TimeProvider?](https://learn.microsoft.com/en-us/dotnet/standard/datetime/timeprovider-overview)
- [MS Learn: PeriodicTimer constructor](https://learn.microsoft.com/en-us/dotnet/api/system.threading.periodictimer.-ctor)
- [MS Learn: FakeTimeProvider](https://learn.microsoft.com/en-us/dotnet/api/microsoft.extensions.time.testing.faketimeprovider)
- [MS Learn: Test with FakeTimeProvider](https://learn.microsoft.com/en-us/dotnet/core/extensions/timeprovider-testing)
- [MS Learn: timeBeginPeriod](https://learn.microsoft.com/en-us/windows/win32/api/timeapi/nf-timeapi-timebeginperiod)
- [dotnet/runtime issue 36617](https://github.com/dotnet/runtime/issues/36617)
- [dev.to: The test that slept and the test that never woke up](https://dev.to/ssukhpinder/the-test-that-slept-and-the-test-that-never-woke-up-1i6j)
- [cppreference: condition\_variable::wait\_until](https://en.cppreference.com/w/cpp/thread/condition_variable/wait_until)
- [Asio example: time\_t\_timer.cpp](https://think-async.com/Asio/asio-1.30.2/src/examples/cpp11/timers/time_t_timer.cpp)
- [libfaketime README](https://github.com/wolfcw/libfaketime)
- [Microsoft Detours wiki](https://github.com/microsoft/Detours/wiki)
- [Synopsys blog: Virtualizing POSIX-style ECUs](https://www.synopsys.com/blogs/chip-design/virtualizing-posix-style-ecus-deterministic-sil-simulation.html)
- [MathWorks: Virtual commissioning](https://www.mathworks.com/discovery/virtual-commissioning.html)
- [Rockwell: Device emulation (ROKLive EMEA 2024)](https://rockwellautomation.com/content/dam/rockwell-automation/documents/pdf/events/roklive-emea-2024/digital-engineering-summit/device-emulation.pdf)
- [rosbag2 README](https://github.com/ros2/rosbag2)
- [ROS Discourse: Fast, accurate, robust replay in ROS 2](https://discourse.openrobotics.org/t/fast-accurate-robust-replay-in-ros2/30406)
- [MCAP specification](https://mcap.dev/spec)
- [MCAP getting started](https://mcap.dev/guides/getting-started)
- [Foxglove: Playback](https://docs.foxglove.dev/docs/visualization/playback)
- [Foxglove: Custom schema encodings](https://docs.foxglove.dev/docs/getting-started/custom/custom-schema-encodings)
- [tcpreplay(1)](https://man.archlinux.org/man/tcpreplay.1.en)
- [lcm-logplayer(1)](https://manpages.debian.org/testing/liblcm-bin/lcm-logplayer.1)
- [Applied Intuition: Closed-loop log replay](https://www.appliedintuition.com/blog/closed-loop-log-replay)
- [martinfowler.com: Deterministic simulation testing](https://martinfowler.com/articles/deterministic-simulation-testing.html?from=bd_signal)
- [FoundationDB: Simulation and testing](https://apple.github.io/foundationdb/testing.html)
- [openTCS 6 user's guide](https://opentcs.org/docs/6/user/opentcs-users-guide.html)
- [vda5050\_vehicle\_simulator (README mirror)](https://github-users.yhajoa.workers.dev/bekirbostanci/vda5050_vehicle_simulator)
- [gpue/vda5050-sim](https://github.com/gpue/vda5050-sim)
- [ksshen0000/vda5050-testkit](https://github.com/ksshen0000/vda5050-testkit)
- [open-rmf/rmf\_simulation](https://github.com/open-rmf/rmf_simulation)
- [BlueBotics ANT server](https://bluebotics.com/autonomous-navigation-technology/ant-server-fleet-software)
- [Siemens SIMOVE Fleetmanager](https://www.siemens.com/en-gb/products/simove/fleetmanager/)
- [Ocado Group: Digital twins and simulations](https://www.ocadogroup.com/media/stories/digital-twins-and-simulations)
