# FMS protocols, layer by layer

Part 2 of the networking series, after [Networking basics](../10-networking-basics). Every link in a C# fleet management system, explained with the four-layer model (link, network, transport, application), plus MQTT for comparison.

It starts with the terms used to sort protocols: direct (point-to-point) or brokered and what decoupling means; unicast, broadcast and multicast; queue versus publish/subscribe with competing consumers; and request/response, one-way and streaming.

The protocols are then grouped by those terms:

- Direct, request/response: HTTPS, WCF service proxies, Modbus TCP, MC Protocol
- Direct, one-way or streaming: UDP to AGVs, WebSocket
- Brokered: MSMQ (queue), MQTT (publish/subscribe)
- No network: in-process threads

Each protocol gets an ID card (path, fan-out, pattern), its layer stack, a short message sequence, and five answers on how it talks: connection, pattern, framing, reliability, and port and who opens it. It ends with a summary grid, all nine stacks side by side, a comparison table and a bottom-up troubleshooting checklist.

## Files

- `deck.html`: the built deck. Open it in a browser. Arrow keys move, N shows notes, T shows the slide list.
- `source/`: slide sources (`slides/`, `dia/`, `deck.css`, `deck.json`). Build with `tools/deck-build/build.py`. The scripts that wrote them are `tools/deck-build/comms_figs.py` (diagrams) and `comms_slides.py` (slides).
