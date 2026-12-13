# Practical UML and living design docs

Dec 12, 2026 · @Cylos

## The short version

Write your diagrams as text files in the same repository as your code, and change them in the same pull request as the code they describe. That one habit is what keeps UML useful a year from now.

- **Draw less, but draw the right things.** A C4 context and container view, a few sequence diagrams for tricky flows, a state diagram for anything with a lifecycle, and an ER diagram for the data. Skip exhaustive class diagrams; the code already is one.
- **Pick one text tool and stick to it.** Mermaid if you want zero setup and native rendering on GitHub and GitLab. PlantUML if you need full UML. Structurizr DSL or LikeC4 if architecture views are the main thing.
- **Keep a fixed folder layout:** `docs/architecture/`, `docs/adr/`, `docs/specs/`, each with an index file.
- **Let machines guard freshness:** CI renders and validates every diagram, CODEOWNERS routes doc changes to the right reviewer, a PR checklist asks "did the design change?", and a monthly job flags pages nobody has touched.

## Why diagrams as code beats a drawing tool

Diagrams drift from the code because they live somewhere else and nobody is forced to look at them when the code changes. Diagrams as code fixes the location problem, and docs as code fixes the review problem.

- **Diagrams as code:** you write a few lines of text (Mermaid, PlantUML, D2, Structurizr DSL) and a renderer does the layout. You never drag boxes, so editing takes seconds.
- **Docs as code:** design docs are Markdown files in the repo, versioned with Git, reviewed in pull requests, and checked by CI like any other code.
- **What you gain:** readable diffs in review, history and blame for every design change, search with grep, and one place to look. which makes first drafts nearly free.
- **What you give up:** pixel control. Accept automatic layout; if a diagram is too messy to lay out automatically, it is usually trying to say too much and should be split.

Keep free-form tools such as Excalidraw or a whiteboard for throwaway sketching in a design discussion. Once a design is agreed, write it down as text.

## Choosing a tool

Start with Mermaid; add PlantUML only when you hit a UML diagram Mermaid draws badly; switch architecture views to Structurizr DSL or LikeC4 once you have more than a handful of services.

| Tool | Best at | Renders natively on | Setup | Weak spots |
| --- | --- | --- | --- | --- |
| [Mermaid](https://mermaid.js.org) | Flowcharts, sequence, state, ER, class inside Markdown | GitHub, GitLab, Obsidian, Notion, VS Code preview | None | Layout gets messy past about 15 nodes; C4 support is still experimental |
| [PlantUML](https://plantuml.com) | Full UML: sequence, class, component, deployment, use case, activity; C4 via C4-PlantUML | GitLab, JetBrains IDEs, Confluence with a plugin | Java or Docker, or a render server | Dated default look; not rendered by GitHub, so commit SVGs or render in CI |
| [Structurizr DSL](https://docs.structurizr.com/dsl) | C4 architecture: one model, many generated views, plus linked docs and ADRs | Structurizr's own local or server tool | Docker or the Structurizr CLI | C4 only; not general UML |
| [LikeC4](https://github.com/likec4/likec4) | C4-style model with your own element types; live preview in VS Code | Its own web viewer and VS Code extension (`npx likec4 start`) | Node.js | Younger ecosystem; not general UML |
| [D2](https://d2lang.com) | Good-looking architecture and flow diagrams with modern layout engines | Nowhere natively; render to SVG | Single binary | Basic UML vocabulary; not rendered on GitHub |

A solid default for most projects:

1. **Mermaid** for everything embedded in Markdown: sequence, state, ER, small class diagrams, flowcharts.
2. **C4 views** for architecture: start in Mermaid or C4-PlantUML; move to Structurizr DSL or LikeC4 when the same component appears in many diagrams, because a model-based tool updates every view from one edit.
3. **PlantUML** only for the diagrams Mermaid can't do well, such as deployment or large class diagrams.

For editing: the VS Code extensions for Mermaid preview, PlantUML (jebbs.plantuml) and LikeC4 give live preview side by side with the text. [mermaid.live](https://mermaid.live) and the PlantUML online server are handy for quick experiments, but don't paste confidential designs into public renderers.

## Which diagrams are worth maintaining

Maintain only the diagrams someone will actually open to answer a question. Everything else is a one-off sketch: draw it, use it in the discussion, and let it go.

| Diagram | Answers | Keep it? | Update when |
| --- | --- | --- | --- |
| C4 level 1: System context | What does the system talk to, and who uses it? | Always, exactly one | A new external system or user type appears |
| C4 level 2: Container | Which apps, services and databases exist and how do they talk? | Always | A service, datastore or protocol is added or removed |
| C4 level 3: Component | What are the main modules inside one container? | Only for complex containers | A module boundary moves |
| Sequence | In what order do parts call each other in this flow? | For the 3 to 6 flows people ask about: login, checkout, sync, error paths | The flow's calls or order change |
| State machine | What states can this thing be in, and what moves it between them? | For every entity with a lifecycle (order, job, subscription) | A state or transition changes; ideally generated or tested against the enum |
| ER / data model | What tables or entities exist and how they relate | Yes, but generate it from the schema if you can | Every migration |
| Deployment | What runs where in production? | If you run your own infrastructure | Infra changes; better generated from infra code |
| Class | How do these types relate? | Rarely; only for a small, stable core domain model | The domain model changes |
| Use case, activity, package | Requirements and processes | Usually not; a user story or a numbered list does the job | n/a |

Two rules make this manageable:

- **One question per diagram.** Put the question in the title, for example "How a payment is retried". If you can't name the question, don't draw it.
- **Keep each diagram small.** Aim for under about 15 boxes. Split by zooming in (C4 levels) or by flow, not by squeezing.

## Naming and level of detail

These diagrams explain the system; they are not a blueprint to rebuild it from. Martin Fowler calls this "UML as sketch", as opposed to "UML as blueprint" (a complete spec) and "UML as programming language" (code generation). Only the sketch kind stays cheap enough to keep current.

- **What to call them:** "design overview diagrams" or "architecture overview diagrams": simplified UML views of structure and behaviour, with the code as the exact reference.
- **Use the real name** for anything a reader might search for: classes, endpoints, state or enum values, tables, queues and message types. Set these in `code font`.
- **Use a plain name** for a grouping that is not one thing in code, such as "Traffic control" for three classes.
- **One name per thing** inside a diagram; never "Planner" in one box and `PathPlannerService` in another.
- **Footnote each diagram:** "Simplified: helpers omitted; names in code font match the source."
- **Concept diagrams** stop being useful once the implementation is decided. Move their reasoning into an ADR and delete the picture.

## Documenting an existing system

Work from the outside in: first what runs and how the parts talk, then one component at a time, then the behaviour inside it.

| Question | Diagram | Notes |
| --- | --- | --- |
| What parts exist and how do they talk? | Container diagram (C4 level 2) plus a connections table | Label each arrow with protocol and sync or async, such as "MSMQ, async" |
| Same process, same machine, or distributed? | Deployment diagram | Boxes for machines and processes, containers placed inside them |
| Which class defines this method? | Class diagram of the inheritance chain only | Base and child classes, only virtual, abstract and overridden methods; no fields |
| What happens, in order, for one feature? | Sequence diagram | Parent and child classes may be split into separate participants (below) |
| How does this algorithm work? | Flowchart or activity diagram | Swimlanes when several threads or classes take part |
| What modes can it be in? | State diagram | Connection and job lifecycles are often hidden in flags |

A connections table is easier to check and update than arrows, so keep one next to the container diagram:

| From | To | Protocol | Message | Sync or async |
| --- | --- | --- | --- | --- |
| Example: Order app | Planner service | MSMQ | `PlanRequest` | Async |

### Showing which base class does what

In UML a sequence participant is one object, and a parent and child class are the same object at runtime. Splitting them into two participants is still a good teaching device for base-class-heavy code, as long as a note says so. If the base class holds a reference to another object, that object is a real separate participant and needs no note.

Base classes often follow the template method pattern: the base runs the flow and calls a virtual hook that the child overrides. Draw that hook as a message from the base to the child; it is usually the step that confuses readers. Class and method names below are illustrative.

```mermaid
sequenceDiagram
  participant Q as MSMQ queue
  participant B as CommBase (base class)
  participant A as OrderApp (child class)
  Note over B,A: One object at runtime, split to show where each method is defined
  Q->>B: message arrives
  B->>B: ReceiveLoop() reads and parses
  B->>A: OnMessage(msg), virtual, overridden here
  A->>A: HandleOrder(msg)
  A->>B: Send(reply), inherited
  B->>Q: enqueue reply
```

Draw only the inheritance chain and a few core domain objects as class diagrams; the code shows everything else better. Two shortcuts help with C#:

- **Generate, then trim:** [PlantUmlClassDiagramGenerator](https://www.nuget.org/packages/PlantUmlClassDiagramGenerator) (`puml-gen`), the Visual Studio Class Designer or Rider's type diagrams produce the raw hierarchy; delete what the reader doesn't need.
- **Verify a sequence with the debugger:** set a breakpoint in the deepest method and read the call stack; it shows which class each frame belongs to.

## Example diagrams for each use case

All six examples describe the same made-up order system, so you can see how the views connect: an operator UI, an order service and a planner service written in C#, a SQL Server database, and a device gateway that talks to PLCs. Names are illustrative; swap in your own.

### 1. What parts exist and how they talk: container diagram

Dashed arrows are asynchronous messages; solid arrows wait for an answer.

```mermaid
flowchart LR
  op([Operator])
  subgraph sys[Order system]
    ui[Operator UI<br/>WPF app]
    order[Order service<br/>C# Windows service]
    planner[Planner service<br/>C# Windows service]
    gw[Device gateway<br/>C# library]
    db[(Orders DB<br/>SQL Server)]
  end
  dev[Devices<br/>PLCs, external]
  op --> ui
  ui -->|HTTP/JSON, sync| order
  order -.->|MSMQ PlanRequest, async| planner
  planner -.->|MSMQ PlanResult, async| order
  order -->|SQL, sync| db
  planner -->|in-process call| gw
  gw -.->|TCP binary, async| dev
```

| From | To | Protocol | Message | Sync or async |
| --- | --- | --- | --- | --- |
| Operator UI | Order service | HTTP/JSON | `POST /orders` | Sync |
| Order service | Planner service | MSMQ | `PlanRequest` | Async |
| Planner service | Order service | MSMQ | `PlanResult` | Async |
| Order service | Orders DB | SQL (ADO.NET) | queries | Sync |
| Planner service | Device gateway | In-process call | `Dispatch()` | Sync |
| Device gateway | Devices | TCP, custom binary | `MoveCommand` | Async |

### 2. Same process or distributed: deployment diagram

Nested boxes read as machine, then process, then component. The planner and the device gateway share one process; everything else crosses a process or machine boundary.

```mermaid
flowchart TB
  subgraph pc[Operator PC]
    ui[OperatorUI.exe]
  end
  subgraph srvA[Server A]
    subgraph p1[Process: OrderService.exe]
      order[Order service]
    end
    subgraph p2[Process: PlannerHost.exe]
      planner[Planner service]
      gw[Device gateway]
    end
    mq[(MSMQ queues)]
  end
  subgraph srvB[Server B]
    db[(SQL Server: Orders DB)]
  end
  dev[Devices on factory network]
  ui -->|HTTP| order
  order <-->|MSMQ| mq
  planner <-->|MSMQ| mq
  order -->|SQL| db
  gw -->|TCP| dev
```

### 3. Which class defines what: inheritance chain only

Only hooks and the methods that override them; fields and helpers are left out. The `*--` line shows a contained object, which is a separate object at runtime.

```mermaid
classDiagram
  class AppBase {
    <<abstract>>
    +Start()
    +Stop()
    #OnStart() virtual
  }
  class CommBase {
    <<abstract>>
    #Send(msg)
    -ReceiveLoop()
    #OnMessage(msg) abstract
  }
  class OrderApp {
    #OnStart() override
    #OnMessage(msg) override
  }
  class PlannerApp {
    #OnMessage(msg) override
  }
  class MessageQueue {
    +Receive()
    +Send(msg)
  }
  AppBase <|-- CommBase
  CommBase <|-- OrderApp
  CommBase <|-- PlannerApp
  CommBase *-- MessageQueue : holds
```

### 4. What happens in order: sequence diagram

The base and child split example in "Showing which base class does what" above is the sequence example for this system.

### 5. How an algorithm works: flowchart

How the planner assigns orders to devices in one planning cycle.

```mermaid
flowchart LR
  start([Cycle starts]) --> load[Load pending orders]
  load --> more{More orders?}
  more -->|no| wait([Wait for next cycle])
  more -->|yes| find[Find idle devices]
  find --> idle{Any idle?}
  idle -->|no| keep[Keep order queued]
  idle -->|yes| pick[Pick nearest device]
  pick --> send[Reserve device, send PlanResult]
  keep --> more
  send --> more
```

### 6. What modes it can be in: state diagram

The device gateway's connection. Each state is a value of a `ConnectionState` enum, which is often where hidden states live.

```mermaid
stateDiagram-v2
  [*] --> Disconnected
  Disconnected --> Connecting: Start()
  Connecting --> Connected: handshake OK
  Connecting --> Faulted: 3 attempts failed
  Connected --> Faulted: timeout or socket error
  Faulted --> Connecting: retry after backoff
  Connected --> Disconnected: Stop()
  Faulted --> Disconnected: Stop()
```

## Which rules each diagram follows

Each of the six diagram kinds belongs to a standard. Knowing the standard tells you which symbols are fixed and which choices are yours. Only one of the six is not UML: the container diagram comes from the C4 model. The deployment diagram is real UML 2, and the flowchart is the older flowchart notation, whose UML version is the activity diagram.

| Diagram | Standard | Rules that matter most | Best tool |
| --- | --- | --- | --- |
| Container | C4 model (not UML) | Every box has a name, type, technology and purpose. Every arrow has a label and protocol. Title and key. | Mermaid, C4-PlantUML, Structurizr |
| Deployment | UML 2 deployment | Nodes, artifacts, «manifest», communication paths with protocol | PlantUML |
| Class | UML 2 class | Correct relationship arrows and visibility marks | Mermaid, PlantUML |
| Sequence | UML 2 sequence | Sync vs async arrowheads, dashed returns, fragments | Mermaid, PlantUML |
| Flowchart | Classic flowchart (ISO 5807), or UML activity | One start, labelled decision exits; activity adds forks and lanes | Mermaid, PlantUML |
| State | UML 2 state machine | Initial dot, rounded states, event \[guard\] / action | Mermaid, PlantUML |

### Container diagrams: the C4 checklist

C4 fixes very few shapes on purpose. Instead, every box and arrow has to explain itself. Check each container diagram against this list, which follows the review checklist on c4model.com.

- **Diagram:** it has a title that says the type and scope (for example "Order system, containers"), and a key that explains every colour, border and line style used.
- **Elements:** each box shows a name, a type (container, database, queue, external system), a technology (".NET 8 service", "SQL Server") and one sentence on what it does.
- **Arrows:** each arrow has a label that says what it is for ("sends orders to"), points in the direction of the call or data flow, and names the protocol ("HTTPS/JSON", "MSMQ", "TCP").
- **Scope:** one level only. Do not mix containers with classes or with machines on the same diagram.

### Deployment diagrams: strict UML 2

A UML deployment diagram shows where software runs. Draw it this way when your supervisors or another team need the formal version; the looser nested-box sketch in example 2 is fine for everyday reading.

- **Node:** a 3D box. Use «device» for a physical or virtual machine and «executionEnvironment» for a runtime inside it, such as SQL Server, IIS or MSMQ. Nodes can nest.
- **Artifact:** a rectangle with «artifact» and a page icon. It is a deployed file, such as `PlannerHost.exe` or a DLL. Put it inside the node it runs on.
- **Manifest:** a dashed arrow from an artifact to a component, labelled «manifest». It says that the file contains that component. Two components manifested by the same .exe share one process, which is how you show "same process" in strict UML.
- **Communication path:** a plain line between nodes, labelled with the protocol as a stereotype, such as «TCP», «HTTP» or «SQL».
- **Dependency:** a dashed open arrow labelled «use» between components, for example a service that uses a queue.

The same example as example 2, in PlantUML:

```plantuml
@startuml
node "Operator PC" <<device>> {
  artifact "OperatorUI.exe" as ui
}
node "Server A" <<device>> {
  artifact "OrderService.exe" as osExe
  artifact "PlannerHost.exe" as phExe
  component "Order service" as os
  component "Planner service" as ps
  component "Device gateway" as gw
  node "MSMQ" <<executionEnvironment>> as mq
}
node "Server B" <<device>> {
  node "SQL Server" <<executionEnvironment>> as sql
}
node "PLC" <<device>> as plc

osExe ..> os : <<manifest>>
phExe ..> ps : <<manifest>>
phExe ..> gw : <<manifest>>
os ..> mq : <<use>>
ps ..> mq : <<use>>

"Operator PC" -- "Server A" : <<HTTP>>
"Server A" -- sql : <<SQL>>
"Server A" -- plc : <<TCP>>
@enduml
```

Mermaid has no deployment diagram type. Use PlantUML when you need the strict notation, and Mermaid flowchart subgraphs for the sketch.

### UML symbols for the other four diagrams

**Class**

- `<|--` solid line, hollow triangle: inherits (is a).
- `<|..` dashed line, hollow triangle: implements an interface.
- `*--` filled diamond: composition, the part dies with the whole.
- `o--` hollow diamond: aggregation, the part lives on its own.
- `..>` dashed open arrow: uses (dependency).
- Visibility: `+` public, `#` protected, `-` private, `~` internal. Abstract classes and methods are in italics or marked «abstract»; in Mermaid an abstract method ends with `*`.

**Sequence**

- Solid line, filled arrowhead (`->>` in Mermaid): synchronous call, the caller waits.
- Solid line, open arrowhead (`-)` in Mermaid): asynchronous message.
- Dashed line (`-->>`): return, optional.
- A participant is `name : Class`, one object. Fragments `alt`, `opt`, `loop` and `par` take a `[condition]` guard.

**State machine**

- A filled dot is the start, a ringed dot is the end, and states have rounded corners.
- A transition label reads `event [guard] / action`. Each part is optional.
- A state is usually a mode, often an enum value in the code.

**Activity (the UML flowchart)**

- Rounded rectangle: one action. Diamond: a decision, with a `[guard]` on each exit.
- Thick bar: fork or join, for parallel paths.
- Swimlanes: one lane per actor or component, to show who does each step.

## Organizing it in the repo

Use one `docs/` folder at the repo root with three kinds of content, separated by how they change: architecture (current truth, edited in place), decisions (history, never edited after acceptance), and specs (per feature, frozen once shipped).

```text
docs/
  README.md                  # map of the docs: what lives where, who owns it
  architecture/
    README.md                # overview page: embeds the context and container diagrams
    workspace.dsl            # optional: Structurizr or LikeC4 model, if you use one
    01-context.md            # C4 level 1, Mermaid inline
    02-containers.md         # C4 level 2
    components/
      api-service.md         # C4 level 3, only for complex containers
    flows/
      checkout.md            # one sequence diagram + short explanation per flow
      login.md
    state/
      order-lifecycle.md
    data/
      er-model.md            # generated from the schema where possible
    _shared/
      theme.puml             # shared PlantUML skin and colours
  adr/
    README.md                # index of decisions (can be generated)
    0000-template.md
    0001-use-mermaid-for-diagrams.md
    0002-use-postgres.md
  specs/
    2026-12-payments-retry.md  # design spec per feature, links its ADRs
  glossary.md
.github/
  CODEOWNERS
  pull_request_template.md
  workflows/docs.yml
```

Conventions that keep it findable:

- **Diagram next to its words.** Put a Mermaid block inside the Markdown page that explains it, not in a separate image folder. For PlantUML or D2, keep the `.puml` or `.d2` source beside the page and commit or CI-render the SVG next to it.
- **Names say what, not when.** `flows/checkout.md`, not `diagram-v3-final.md`. Git holds the versions.
- **Number ADRs, never renumber.** `NNNN-kebab-title.md`, sequential, append-only.
- **Date-prefix specs** so the list sorts by time, and give each spec a `Status:` line (Draft, Accepted, Implemented, Superseded).
- **Shared style in one file.** A PlantUML `!include _shared/theme.puml` or a Mermaid `%%{init: ...}%%` snippet keeps colours consistent without repeating them.
- **Front matter on every page** with `owner`, `status` and `last_reviewed`, so scripts can find stale pages (see the maintenance section).
- **Link both ways.** Docs link to code paths; code READMEs and key modules link back to their doc page.

If you outgrow hand-written C4 pages, move the architecture into one model file (`workspace.dsl` or `*.c4` for LikeC4). You define each element once and declare views over it, so renaming a service updates every diagram at once.

## Starter examples to copy

Each example below is a complete file you can paste into the matching path and adjust. Replace the sample names with your own system.

### Container view (C4 level 2) in Mermaid

This uses a plain flowchart with C4 conventions, which renders reliably everywhere. Label every arrow with what flows and how.

```mermaid
flowchart LR
  user([Customer])
  subgraph sys[Shop system]
    web[Web app<br/>React]
    api[API service<br/>Node.js]
    db[(Orders DB<br/>PostgreSQL)]
    worker[Payment worker<br/>Node.js]
  end
  psp[Payment provider<br/>external]
  user -->|uses, HTTPS| web
  web -->|JSON/HTTPS| api
  api -->|reads/writes, SQL| db
  api -->|enqueues job| worker
  worker -->|charges card, HTTPS| psp
```

### Sequence diagram for one flow

```mermaid
sequenceDiagram
  autonumber
  actor C as Customer
  participant W as Web app
  participant A as API
  participant P as Payment provider
  C->>W: Click Pay
  W->>A: POST /orders/{id}/pay
  A->>P: Create charge
  alt charge succeeds
    P-->>A: 200 charge_id
    A-->>W: 200 paid
  else charge declined
    P-->>A: 402 declined
    A-->>W: 409 payment_failed
  end
```

### State machine for an entity with a lifecycle

```mermaid
stateDiagram-v2
  [*] --> Pending
  Pending --> Paid: payment succeeded
  Pending --> Cancelled: customer cancels
  Paid --> Shipped: label printed
  Shipped --> Delivered: carrier confirms
  Paid --> Refunded: refund issued
  Delivered --> [*]
```

### ER model

```mermaid
erDiagram
  CUSTOMER ||--o{ ORDER : places
  ORDER ||--|{ ORDER_LINE : contains
  PRODUCT ||--o{ ORDER_LINE : "appears in"
  ORDER {
    uuid id PK
    uuid customer_id FK
    string status
    timestamp created_at
  }
```

### Architecture model in Structurizr DSL (when you outgrow the above)

Define elements once, then ask for views; each view is generated.

```text
workspace "Shop" {
  model {
    customer = person "Customer"
    psp = softwareSystem "Payment provider" "External"
    shop = softwareSystem "Shop system" {
      web = container "Web app" "React"
      api = container "API service" "Node.js"
      db = container "Orders DB" "PostgreSQL" "Database"
    }
    customer -> web "Uses"
    web -> api "JSON/HTTPS"
    api -> db "Reads/writes"
    api -> psp "Charges cards"
  }
  views {
    systemContext shop "Context" { include * autolayout lr }
    container shop "Containers" { include * autolayout lr }
  }
}
```

### Doc page front matter

```markdown
---
title: Checkout flow
owner: "@your-github-handle"
status: current          # draft | current | deprecated
last_reviewed: 2026-12-12
code: [src/checkout/, src/payments/]
---
```

### ADR template (based on MADR)

```markdown
# NNNN: <short decision title>

- Status: proposed | accepted | superseded by NNNN
- Date: YYYY-MM-DD
- Deciders: <names>

## Context and problem
What forces us to decide, in 2 to 5 sentences.

## Options considered
1. Option A: one line on pros and cons
2. Option B: ...

## Decision
We chose <option> because <the deciding reason>.

## Consequences
What gets easier, what gets harder, what we must now do.
```

### Feature spec template

```markdown
# <Feature name>

Status: Draft | Accepted | Implemented | Superseded
Owner: @handle · Related ADRs: 0007, 0009

## Problem and goals
## Non-goals
## Design
(sequence or state diagram for the key flow goes here)
## Data changes
## Rollout and risks
## Open questions
```

## Keeping specs and docs maintained

Docs stay current when updating them is part of shipping code, not a separate chore. Six habits do it, from cheapest to strongest; a solo developer can start with the first three, and a team needs all six.

### 1. Same pull request rule

A code change that alters behaviour, a flow, a boundary or the data model updates the matching doc in the same PR. Put it in the PR template so it is asked every time:

```markdown
## Design docs
- [ ] No design impact
- [ ] Updated: docs/architecture/... (link)
- [ ] New ADR: docs/adr/NNNN-...
```

### 2. Decisions go in ADRs, current truth goes in architecture pages

These two are maintained differently, and mixing them is the most common reason docs rot.

- **ADRs are immutable.** Once accepted, never edit the reasoning. When you change your mind, write a new ADR and set the old one to `superseded by NNNN`. The log then tells the story of why things are the way they are.
- **Architecture pages are always edited in place** to describe the system as it is today. Link each page to the ADRs that shaped it.
- **Specs freeze when shipped.** Mark them `Implemented` and stop editing; fold anything lasting into the architecture pages, and leave the spec as a historical record.

### 3. CI renders and validates every diagram

A broken diagram should fail the build like a broken test. In a `docs.yml` workflow that runs on changes under `docs/`:

- Render Mermaid with [mermaid-cli](https://github.com/mermaid-js/mermaid-cli) (`mmdc`) and PlantUML with the official Docker image; a syntax error fails the job.
- Lint Markdown (markdownlint) and check links (lychee or markdown-link-check) so moved files don't leave dead links.
- Validate the Structurizr or LikeC4 model with its CLI if you use one.
- Optionally publish to a docs site (MkDocs Material, Docusaurus, Backstage TechDocs) so readers browse rendered pages instead of raw files.

### 4. Ownership routes review to the right person

In `.github/CODEOWNERS`, map code paths and their docs to the same owner, for example `src/payments/  docs/architecture/flows/checkout.md  @payments-owner`. Anyone touching payments code is then asked to review by someone who knows the doc exists. Even on a solo project, the `owner` front matter tells future you who to ask.

### 5. Staleness and drift checks catch what slipped through

- **Review date:** a scheduled CI job reads `last_reviewed` from front matter and opens an issue for pages older than 90 days (or a period you choose). Reviewing can be as small as reading the page and bumping the date.
- **Code-touch warning:** a PR check compares changed paths with the `code:` list in each page's front matter; if `src/payments/` changed but the checkout page didn't, it posts a reminder (warn, don't block, or people learn to ignore it).
- **Generate what you can:** ER diagrams from the database schema, deployment views from infrastructure code, API docs from OpenAPI. A generated diagram can't drift.
- **Fitness functions:** turn important rules from your diagrams into tests, such as ArchUnit (Java), dependency-cruiser (JS/TS), import-linter (Python) or go-arch-lint (Go). If the diagram says "web never talks to the database", a test enforces it.

### 6. A light review ritual

Once per release or month, spend 30 minutes walking the context and container diagrams against reality. Delete pages nobody uses; a short, true doc set is better than a long, half-true one. Mark anything you are unsure about with a visible `> Needs review` note rather than leaving it silently wrong.

## Step-by-step workflow

Set the structure up once in about an hour, then run the same short loop for every feature.

### Day one setup

1. Create the `docs/` layout from the organizing section, with a `README.md` map and empty `adr/`, `architecture/` and `specs/` folders.
2. Write ADR 0001 recording your tool choice (for example "Use Mermaid for diagrams, PlantUML only for deployment views"). This is also your first ADR practice.
3. Draw the two diagrams every project needs: system context and containers. Keep each under 15 boxes.
4. Draw sequence diagrams for the two or three flows you would explain to a new teammate first.
5. Add the PR template checklist, a `CODEOWNERS` file, and the `docs.yml` CI workflow (render, lint, link check).
6. Install editor preview extensions so you see diagrams while you type.

### The per-feature loop

*Diagram (per-feature loop · 6 steps, 1 decision, 1 retry): not included in this Markdown version.*

Start every non-trivial feature with a short spec and its diagrams; record any decision you would otherwise have to re-explain later as an ADR; then ship docs and code together so review and CI check both.

### Habits that make it stick

- Sketch in Mermaid first, even on a whiteboard day; text drafts take minutes and can be pasted straight into the spec.
- When a doc is wrong and you're in a hurry, fix the one wrong line now; don't open a ticket to "update docs later".

## Checklists and sources

### Weekly checklist

- [ ] Every merged PR with design impact touched a doc or added an ADR
- [ ] Docs CI is green; no broken diagrams or links
- [ ] Staleness issues from the scheduled job are triaged

### Release or monthly checklist

- [ ] Context and container diagrams match what is deployed
- [ ] Shipped specs are marked Implemented; lasting parts are folded into architecture pages
- [ ] Superseded ADRs point to their replacements
- [ ] Pages nobody uses are deleted

### Sources

- [Diagrams as code in 2026: Mermaid, PlantUML, D2, Excalidraw](https://dev.to/levi_liu/diagrams-as-code-in-2026-mermaid-plantuml-d2-excalidraw-when-to-use-what-4mo9) (written by a diagram tool vendor)
- [Mermaid vs PlantUML in 2026](https://dev.to/levi_liu/mermaid-vs-plantuml-in-2026-which-to-pick-for-engineering-docs-59dm) (same author)
- [Structurizr DSL documentation](https://docs.structurizr.com/dsl) and [why architecture as code](https://docs.structurizr.com/as-code)
- [LikeC4 on GitHub](https://github.com/likec4/likec4)
- [MADR: Markdown Architectural Decision Records](https://adr.github.io/madr)
- [Architecture drift detection](https://dev.to/eko/architecture-drift-detection-keep-your-code-aligned-with-design-kae) (vendor blog; the practices apply without its tool)
- [mermaid-cli](https://github.com/mermaid-js/mermaid-cli)
