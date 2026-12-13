# FMS protocols, layer by layer

Part 2 of the networking series, after [Networking basics](../10-networking-basics). Every link in a C# fleet management system, explained with the four-layer model (link, network, transport, application): UDP to AGVs, Modbus TCP, MC Protocol, HTTPS, WebSocket, WCF service proxies, MSMQ and in-process threads.

For each protocol the deck shows its layer stack, a short message sequence, and five answers on how it talks: connection, pattern, framing, reliability, and port and who opens it. It ends with all stacks side by side, a comparison table and a bottom-up troubleshooting checklist.

## Files

- `deck.html`: the built deck. Open it in a browser. Arrow keys move, N shows notes, T shows the slide list.
- `source/`: slide sources (`slides/`, `dia/`, `deck.css`, `deck.json`). Build with `tools/deck-build/build.py`. The scripts that wrote them are `tools/deck-build/comms_figs.py` (diagrams) and `comms_slides.py` (slides).
