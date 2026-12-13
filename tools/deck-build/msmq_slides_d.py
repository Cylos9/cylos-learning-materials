import pathlib
D = pathlib.Path(__file__).parent.parent / "msmq" / "slides"
S = {}
def F(src): return f'<div class="footer"><span>Source: {src}</span><span>1 / 26</span></div>'

S["three"] = rf'''<section>
<p class="eyebrow">04 Today · related ideas</p>
<h2 class="title">MSMQ, MQTT and ROS 2 share one idea: talk through a name, not a call</h2>
<svg style="margin-top:40px"></svg>
<div class="spacer"></div>
<p class="callout">Queue: one taker per message. Broker: every subscriber gets a copy. Peers: the same, with no server.</p>
{F("Microsoft Learn (MSMQ); OASIS MQTT 5.0; ROS 2 documentation")}
<aside>## The idea in plain words
All three are **messaging middleware**: software that carries messages between programs so the programs never call each other's functions. The sender only knows a **name** (a queue name or a topic name). It does not know who, or how many, will read the message, or whether they are running right now. That is the shared idea. The difference is what sits in the middle and who gets each message.

## The three pictures
- **MSMQ (queue)**: the message goes into a queue and waits there, on disk, until **one** receiver takes it. If three receivers read the same queue, each message still goes to only one of them, so they share the work. Nobody waiting? The message just waits.
- **MQTT (broker)**: a publisher sends to a **topic**, such as `agv/7/state`. A central server, the **broker** (for example Mosquitto, HiveMQ or EMQX), sends a copy to **every** client that subscribed to that topic. Topics can use wildcards: `agv/+/state` means "state of every AGV".
- **ROS 2 (peers)**: nodes publish and subscribe to topics too, such as `/agv_state`, but there is **no broker**. Nodes find each other automatically on the network (discovery) and send data directly. By default this uses **DDS**, an industry standard for this kind of peer-to-peer data sharing.

## Key words
- **Middleware**: the layer between your program and the network that moves messages for you.
- **Queue**: point to point. One message, one consumer.
- **Topic / publish-subscribe (pub/sub)**: one message, many consumers. Publishers and subscribers do not know about each other.
- **Broker**: a central server that receives every message and forwards it. Simple to reason about, but it is one more thing to run and it can be a bottleneck or single point of failure.
- **DDS (Data Distribution Service)**: the standard ROS 2 uses by default (implementations such as Fast DDS and Cyclone DDS). Since the 2025 release, ROS 2 also offers **Zenoh** as a fully supported alternative, but DDS is still the default.

## Nearest C++ idea
A queue is a `std::queue` shared by worker threads: each item is popped once. Pub/sub is the observer pattern, like a signal with many connected slots: every slot is called.</aside>
</section>'''

S["compare"] = rf'''<section>
<p class="eyebrow">04 Today · related ideas</p>
<h2 class="title">Side by side: who gets the message, what sits in the middle</h2>
<table class="tt" style="margin-top:32px;font-size:26px" data-compact="1"><tbody>
<tr><th></th><th>MSMQ</th><th>MQTT</th><th>ROS 2</th></tr>
<tr><td style="white-space:nowrap">Pattern</td><td class="s">Queue: one receiver per message</td><td class="s">Pub/sub on topics</td><td class="s">Pub/sub, plus services and actions</td></tr>
<tr><td style="white-space:nowrap">In the middle</td><td class="s">A queue manager on every PC</td><td class="s">One central broker</td><td class="s">Nothing: peers find each other</td></tr>
<tr><td style="white-space:nowrap">Keeps messages</td><td class="s">On disk until taken</td><td class="s">If asked: QoS 1 or 2, retained messages</td><td class="s">A short history, set by QoS</td></tr>
<tr><td style="white-space:nowrap">Runs on</td><td class="s">Windows only</td><td class="s">Anything, even microcontrollers</td><td class="s">Linux first; also Windows, macOS</td></tr>
<tr class="hl"><td style="white-space:nowrap">Typical use</td><td>Between Windows services</td><td>IoT; FMS to AGV links (VDA 5050)</td><td>Inside a robot, robot to robot</td></tr>
</tbody></table>
{F("OASIS MQTT 5.0; VDA 5050; ROS 2 documentation")}
<aside>## The idea in plain words
The same job, three designs. Pick by asking: should each message reach **one** worker or **everyone** interested? Must it survive a crash? Is there a server in the middle? Which operating systems are involved?

## Row by row
- **Pattern**: MSMQ is a queue. MQTT and ROS 2 are publish/subscribe. ROS 2 also has **services** (request and reply, like a function call over the network) and **actions** (long tasks such as "drive to B" with progress feedback and cancel).
- **In the middle**: MSMQ has no central server, but every PC runs its own queue manager (slide 18). MQTT needs one broker that all clients connect to over TCP (port 1883, or 8883 with TLS). ROS 2 nodes discover each other, by default with DDS multicast on the local network.
- **Keeps messages**:
  - MSMQ stores recoverable messages on disk until a receiver takes them.
  - MQTT has three **QoS levels**: 0 = at most once (may be lost), 1 = at least once (may duplicate), 2 = exactly once. A **retained message** is the last value kept by the broker for new subscribers. A **persistent session** keeps messages for a client that is offline for a while. It is not built for long-term storage.
  - ROS 2 **QoS** settings choose reliable or best-effort delivery and how many past messages to keep (`depth`). With `transient_local` durability, a late subscriber still gets the latest messages. Data is not stored on disk.
- **Runs on**: MSMQ is a Windows feature. MQTT clients exist for nearly every language and device. ROS 2 targets Ubuntu Linux first, with Windows and macOS also supported.
- **Typical use**:
  - MSMQ: reliable work hand-off between processes on Windows servers.
  - MQTT: sensors, machines and vehicles reporting to a server. **VDA 5050**, the German standard interface between a fleet manager and AGVs, uses MQTT: the fleet manager publishes `order` messages, each AGV publishes `state`.
  - ROS 2: the software inside a robot (sensors, planning, motor control as separate nodes).

## Can they be mixed?
Yes, and often are. An AGV may run ROS 2 inside, talk VDA 5050 over MQTT to the fleet manager, while the fleet manager's own Windows services hand jobs to each other over MSMQ. Bridges exist between ROS 2 and MQTT.

## For our AGV FMS
The FMS-to-AGV link is the place where MQTT and VDA 5050 matter most. That is a separate design decision for later.</aside>
</section>'''

for k, v in S.items():
    (D / f"{k}.html").write_text(v)
print(len(S))
