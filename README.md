# Learning materials

Decks and docs from my learning path, kept in one place.

Browse everything as a website: https://cylos9.github.io/cylos-learning-materials/ (the start page is `index.html`).

- `general/`: topics that are useful in any project.
- `projects/`: topics that belong to one project.
- `tools/`: the scripts used to build the decks and draw the diagrams.

Folder numbers go in steps of 10 and give the reading order inside each group. A new topic gets the next number, or a number in between (for example 15) if it belongs earlier.

Each topic folder has a `README.md`, the built deck (`deck.html`, open it in a browser), its sources in `source/`, and any docs as Markdown.

## General

| # | Topic | Folder | Docs |
|---|---|---|---|
| 10.10 | C# for a C++ developer | [general/10-programming/10-csharp-for-cpp](general/10-programming/10-csharp-for-cpp) | |
| 20.10 | Practical UML and living design docs | [general/20-software-design/10-uml-editor-tools](general/20-software-design/10-uml-editor-tools) | practical-uml.md |
| 20.20 | Mermaid by example | [general/20-software-design/20-mermaid-by-example](general/20-software-design/20-mermaid-by-example) | samples/, mermaid.code-snippets |
| 30.10 | Networking basics for AGV systems | [general/30-networking/10-networking-basics](general/30-networking/10-networking-basics) | |
| 30.20 | FMS protocols, layer by layer | [general/30-networking/20-comm-protocols](general/30-networking/20-comm-protocols) | |
| 40.10 | MSMQ and Windows services | [general/40-windows/10-msmq-windows-services](general/40-windows/10-msmq-windows-services) | |
| 50.10 | Web GUI basics | [general/50-web/10-web-gui-basics](general/50-web/10-web-gui-basics) | |

## Projects

### 10 AGV fleet management system

| # | Topic | Folder | Docs |
|---|---|---|---|
| 10 | Key ideas | [10-key-ideas](projects/10-agv-fms/10-key-ideas) | primer.md |
| 20 | Simulator: how the system works | [20-system-explainer](projects/10-agv-fms/20-system-explainer) | |
| 30 | Path-planning simulator plan | [30-simulator-plan](projects/10-agv-fms/30-simulator-plan) | plan.md |
| 40 | Traffic control layers | [40-traffic-control](projects/10-agv-fms/40-traffic-control) | layers.md, research.md |
| 50 | Parking locations | [50-parking](projects/10-agv-fms/50-parking) | reference.md, research.md, sim/ |
| 60 | PC setup | [60-pc-setup](projects/10-agv-fms/60-pc-setup) | runbook.md |
| 70 | AGV emulator: simulated AGVs as a separate process | [70-agv-emulator](projects/10-agv-fms/70-agv-emulator) | design.md |
| 80 | Simulation clock control: pause, step, speed, record and replay | [80-sim-clock-control](projects/10-agv-fms/80-sim-clock-control) | design.md |

## Tools

- [tools/deck-build](tools/deck-build): builds a deck from a `source/` folder.
- [tools/diagram-design](tools/diagram-design): diagram style profile and diagram generators.
