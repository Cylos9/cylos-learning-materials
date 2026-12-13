import re, html, os
# Run from anywhere: python3 source/build.py
# 1. Render each sample: mmdc -c source/mermaid-config.json -b white -I mm-NAME -i samples/NAME.mmd -o source/rendered/NAME.svg
# 2. This script takes the deck chrome (CSS, controls, script) from the UML deck and writes deck.html.
HERE=os.path.dirname(os.path.abspath(__file__)); TOPIC=os.path.dirname(HERE)
OLD=os.path.join(TOPIC,'..','10-uml-editor-tools','deck.html')
SRC=os.path.join(TOPIC,'samples'); OUT=os.path.join(HERE,'rendered')
old=open(OLD).read()
head=old[:old.index('</style>')]
chrome=old[old.index('</main>'):]
head=head.replace('.label{margin:0 0 20px','p.label{margin:0 0 20px')
head=head.replace('<title>Practical UML and Living Design Docs</title>','<title>Mermaid by Example</title>')
head=re.sub(r'<meta name="claude:search" content="[^"]*">\n?','',head)
head=head.replace('</title>','</title>\n'+'<meta name="claude:search" content="A slide deck that teaches Mermaid diagram syntax by example: flowchart, component, container, deployment, sequence, class and state diagrams, each with sample code beside the exact rendered diagram, plus styling, common errors, and tips for writing Mermaid quickly with VS Code snippets.">',1)
EXTRA_CSS='''
.mmsplit{display:grid;grid-template-columns:auto minmax(0,1fr);gap:56px;margin-top:44px;align-items:start;flex:1;min-height:0}
.mmbox{display:flex;align-items:center;justify-content:center;height:600px}
.mmbox svg,.mmwide svg,.mmsmall svg{display:block;max-width:none;max-height:none}
.code.mm{font-size:18px;line-height:1.4;padding:22px 28px;white-space:pre}
.code.mm.xs{font-size:18px}
.mmtop{display:grid;grid-template-columns:780px minmax(0,1fr);gap:64px;margin-top:40px;align-items:start}
.mmwide{display:flex;justify-content:center;margin-top:28px;border-top:1px solid var(--rule-soft);padding-top:20px}
.rcol{display:flex;flex-direction:column;gap:28px}
.mmsmall{display:flex;justify-content:center;padding:12px 0 8px;border-top:1px solid var(--rule-soft)}
.side.tight{gap:22px}
.tt.mmref td{padding:14px 24px 14px 0}
.tt.mmref{font-size:26px;margin-top:44px}
.tt.mmref td.m{font-size:24px}
.tt td.m,code,.code{font-variant-ligatures:none}
.cols2.ref{gap:72px;margin-top:44px}
.cols2.ref .tt{width:100%;margin-top:0}
'''
CHROME_COUNT=None
def esc(s): return html.escape(s, quote=False)
def hl(code, toks):
    out=[]
    for line in code.rstrip('\n').split('\n'):
        if line.strip().startswith('%%'):
            out.append('<span class="c">'+esc(line)+'</span>'); continue
        if toks:
            pat='|'.join((r'\b'+re.escape(t)+r'\b') if re.match(r'\w.*\w$|\w$',t) else re.escape(t) for t in sorted(toks,key=len,reverse=True))
            parts=re.split('('+pat+')',line); s=''
            for i,p in enumerate(parts):
                s+= ('<span class="a">'+esc(p)+'</span>') if i%2 else esc(p)
            out.append(s)
        else: out.append(esc(line))
    return '\n'.join(out)
def svg(name, bw, bh, maxs=1.15):
    s=open(f'{OUT}/{name}.svg').read()
    s=re.sub(r'@font-face\s*\{[^}]*\}','',s)
    s=re.sub(r'@import[^;]*;','',s)
    vb=re.search(r'viewBox="([^"]*)"',s).group(1).split(); w,h=float(vb[2]),float(vb[3])
    k=min(bw/w,bh/h,maxs)
    s=re.sub(r'^<svg ([^>]*?)width="100%"',lambda m:'<svg '+m.group(1),s,count=1)
    s=re.sub(r'style="max-width:[^"]*"',f'width="{w*k:.0f}" height="{h*k:.0f}"',s,count=1)
    s=s.replace('<svg ','<svg role="img" ',1)
    print(f'  {name}: scale {k:.2f}')
    return s
def code(name): return open(f'{SRC}/{name}.mmd').read()
def item(h,d,kw=None,cls='item'):
    return f'<div class="{cls}"><h3>{h}</h3><p class="desc">{d}</p>'+(f'<p class="kw">{kw}</p>' if kw else '')+'</div>'
slides=[]
def add(sid,body,notes,footer):
    slides.append((sid,body,notes,footer))
def frame(eyebrow,title,inner): return f'<p class="reveal r1 eyebrow">{eyebrow}</p>\n<h2 class="reveal r2 title">{title}</h2>\n{inner}'
def cw(name): return max(len(l) for l in code(name).rstrip().split('\n'))*10.8+56
def side_slide(sid,eyebrow,title,name,toks,notes,src,xs=False,maxs=1.15):
    inner=f'<div class="reveal r3 mmsplit"><pre class="code mm">{hl(code(name),toks)}</pre><div class="mmbox">{svg(name,1664-cw(name)-60,600,maxs)}</div></div>'
    add(sid,frame(eyebrow,title,inner),notes,src)
C=lambda s:f'<code>{esc(s)}</code>'
# 1 cover
add('cover','''<div class="reveal r1 cover-bar"></div>
<p class="reveal r2 eyebrow">Guide · Mermaid</p>
<h1 class="reveal r3 display">Mermaid by example</h1>
<p class="reveal r4 lead">Sample code beside the exact diagram it draws, for the seven diagrams we use to document a system. Copy a sample, change the names, done.</p>
<div class="reveal r5 spacer"></div>
<p class="reveal r6 meta">Cylos · December 2026 · Every diagram is real Mermaid 12.4 output · Example: the made-up order system from “Practical UML and Living Design Docs”</p>''',
'''## What this deck is
A copy-and-edit reference for Mermaid. Each diagram slide shows the code on the left and what Mermaid draws from it on the right, rendered by Mermaid itself, not redrawn.
## How to use it
- Find the slide for the diagram you need, copy the code, rename the boxes.
- The red parts of the code are the syntax that slide teaches.
- The VS Code snippets file that goes with this deck inserts every sample as a skeleton.
## The example system
The same made-up order system as the UML deck: an Operator UI, an Order service and a Planner service talking over HTTP and MSMQ, a Device gateway that talks TCP to PLCs, and apps that inherit a CommBase class for messaging.''','cover')
# 2 basics
inner=f'''<div class="reveal r3 mmsplit" style="flex:none;align-items:center"><pre class="code mm" style="font-size:22px">{hl("```mermaid\n"+code("hello")+"```\n",["```mermaid","```","flowchart LR"])}</pre>
<div class="mmsmall" style="border-top:0">{svg("hello",1000,230,1.15)}</div></div>
<div class="reveal r4 cols3" style="margin-top:56px">
{item("First line names the type", "Everything after it follows that type's rules. Indentation is only for you.", "flowchart · sequenceDiagram · classDiagram")}
{item("An ID, then a label", f"In {C('A[Order arrives]')}, {C('A')} is the name arrows use; the bracket text is what readers see.", "IDs: no spaces")}
{item("Renders where you read Markdown", "GitHub, GitLab, VS Code 1.121+ preview and mermaid.live draw the block.", "```mermaid … ```")}
</div>'''
add('basics',frame('01 Basics','A diagram is a code block whose first line names the type',inner),
'''## The three rules that cover most of Mermaid
- Put the diagram in a fenced block that starts with ```` ```mermaid ```` and ends with ```` ``` ````.
- The first line inside picks the diagram type. A typo there gives "No diagram type detected".
- Give each box a short ID and a readable label. Arrows use the IDs.
## Comments
A line starting with `%%` is a comment. Use it for TODOs or to say which code a box maps to.
## Where it renders
GitHub and GitLab render Mermaid in Markdown files, issues and PRs. VS Code draws it in the built-in Markdown preview since version 1.121 (May 2026); older versions need the "Markdown Preview Mermaid Support" extension. GitHub may run an older Mermaid than this deck, so very new syntax can fail there.''','Source: mermaid.js.org, “Syntax reference”; code.visualstudio.com release notes 1.121')
# 3 overview table
rows=[('Flowchart','flowchart TD','One algorithm inside one process','4–5'),
('Component','flowchart LR + subgraph','Which parts share a process','6'),
('Container (C4 style)','flowchart LR + subgraph','The whole system and its protocols','7–8'),
('Deployment','flowchart LR + nested subgraph','Machines, processes, components','9'),
('Sequence','sequenceDiagram','Who calls whom, in what order','10–11'),
('Class','classDiagram','Inheritance chain and hooks','12–13'),
('State','stateDiagram-v2','Modes, faults and recoveries','14')]
tr=''.join(f'<tr><td>{a}</td><td class="m">{esc(b)}</td><td class="s">{c}</td><td class="s">{d}</td></tr>' for a,b,c,d in rows)
add('types',frame('01 Basics','Seven diagrams, four first lines',f'<table class="reveal r3 tt mmref"><thead><tr><th>Diagram</th><th>First line</th><th>Answers</th><th>Slides</th></tr></thead><tbody>{tr}</tbody></table>'),
'''## Why only four first lines
Mermaid has no real UML component or deployment diagram, and its C4 type is still marked experimental. A flowchart with subgraphs draws all three well enough for design overview diagrams, and it renders everywhere.
## When to switch tools
If a reviewer needs strict UML 2 notation (deployment nodes, artifacts, component ports), use PlantUML for that one diagram, as the UML deck recommends.''','Source: mermaid.js.org, “Diagram syntax” pages')
# 4 flowchart shapes
side_slide('flow-basics','02 Flowchart · shapes and arrows','Brackets pick the shape, the arrow picks the line','flow-basics',['([',']])','[[',']]','{','}','[(',')]','>Log entry]','-.->','==>','-- yes -->','-- no -->'],
'''## Shapes
- `[text]` step, `([text])` start or end, `{text}` decision
- `[[text]]` subroutine (a call into another flowchart), `[(text)]` database, `>text]` flag, used here for a log entry
## Arrows
- `-->` normal, `-.->` dotted (we use it for async), `==>` thick
- `-- label -->` or `-->|label|` puts text on the arrow
## Direction
`flowchart LR` goes left to right, `TD` top down. Pick whichever makes the diagram closer to the slide or page shape.''','Source: mermaid.js.org/syntax/flowchart')
# 5 algorithm
side_slide('flow-alg','02 Flowchart · an algorithm','A loop is just an arrow back to the decision','flow-algorithm',['{More orders?}','{Idle device<br/>found?}','keep --> more','send --> more','<br/>'],
'''## How to write one
1. Start and end as rounded `([ ])` boxes.
2. One box per step, one diamond per question, answers on the arrows.
3. A loop is an arrow back to the decision: `keep --> more`.
## Tips
- `<br/>` breaks a long label onto two lines.
- Keep it to one method or one cycle. If it grows past about 12 boxes, split out a subroutine `[[ ]]`.
- Use real method names in labels when a reader should grep for them.''','Source: mermaid.js.org/syntax/flowchart; example algorithm is made up')
# 6 component
side_slide('component','03 Component','A subgraph is one process; arrows crossing it are protocols','component',['subgraph','end','-->|method call|','-. "PlanResult" .->'],
'''## The idea
Mermaid has no component diagram, so draw the process as a `subgraph` and the components as boxes inside it.
- Arrow inside the subgraph: plain method call.
- Arrow crossing the border: inter-process communication, labelled with the protocol or message.
## Syntax
- `subgraph id["Label"]` … `end`
- Dotted `-. text .->` for async messages, solid for calls that wait.
## Watch out
Never name a node `end` in lowercase: it closes the subgraph. Write `End` or `finish`.''','Source: mermaid.js.org/syntax/flowchart, “Subgraphs”')
# 7 container (pair)
inner=f'''<div class="reveal r3 mmsplit"><pre class="code mm">{hl(code("container"),['subgraph','end','<br/>','(["Operator"])','[("Orders DB<br/>SQL Server")]','-. "MSMQ" .->'])}</pre>
<div class="side">{item("Boxes first, arrows after","Define every box with its label, then list the arrows. Each part of the code stays short and easy to scan.")}
{item("Name and technology","Every box: what it is, a line break, then its technology. People are rounded, stores are cylinders.","Order service&lt;br/&gt;C# service")}
{item("Label every arrow","Each arrow names its protocol; dotted means async. The subgraph is the system boundary.","HTTP · SQL · MSMQ · TCP")}</div></div>'''
add('container',frame('04 Container · the code','A container view is a flowchart with a system boundary',inner),
'''## C4 rules in Mermaid
- Every box: name, type or technology. Every arrow: a label and protocol.
- People are rounded `([ ])`, data stores are cylinders `[( )]`.
- The system boundary is a subgraph; anything outside it is external.
## Why not Mermaid's C4Container type
It exists but is still marked experimental, its layout is hard to control and older renderers may not draw it. The flowchart version renders everywhere.
## Next slide
The diagram is wide, so it gets its own slide.''','Source: mermaid.js.org/syntax/flowchart; c4model.com; example system is made up')
inner=f'''<div class="reveal r3 mmwide" style="border-top:0;margin-top:72px">{svg("container",1664,520,1.1)}</div>
<p class="reveal r4 callout" style="margin-top:56px">Left to right follows the request: <b>operator, UI, service, planner, gateway, devices</b>. The grey area is the subgraph <code>sys</code>.</p>'''
add('container-out',frame('04 Container · what it draws','The code on the previous slide draws this',inner),
'''## Reading it
Every arrow carries its protocol, so a reviewer can see where processes talk over the network (HTTP, MSMQ, SQL, TCP) and where it is a plain call (in-process).
## Layout tips
- `flowchart LR` suits a request that flows across the system; try `TB` when the diagram becomes too wide.
- Mermaid places boxes by itself. Changing the order of lines can change the layout.''','Source: rendered with Mermaid 12.4 from the code on slide 7')
# 8 deployment
side_slide('deploy','05 Deployment','Nest subgraphs: machine, then process, then component','deployment',['subgraph a["Server A"]','subgraph ph["PlannerHost.exe"]','subgraph b["Server B"]','end'],
'''## How to read the code
The outer subgraph is the machine, the inner one the `.exe`, the boxes inside are components. Nesting in code is nesting in the picture.
## What it answers
Which components share a process (planner and gateway) and which talk across machines.
## Limits
Mermaid will not draw UML node boxes or artifacts. If the diagram must follow strict UML 2, use PlantUML for this one.''','Source: mermaid.js.org/syntax/flowchart, “Subgraphs”; example system is made up')
# 9 sequence basics
side_slide('seq-basics','06 Sequence · the arrows','Four arrows cover almost every message','seq-basics',['->>+','-->>-','-)','-x','actor','Note right of'],
'''## Arrows
- `->>` call (solid, arrowhead)
- `-->>` reply (dashed)
- `-)` async message, no reply expected
- `-x` message that is lost or fails
## Activation
`+` after the arrow starts the activation bar on the receiver, `-` ends it: `UI->>+OS` … `OS-->>-UI`.
## Participants
`participant OS as Order service` gives a short ID and a readable name. `actor` draws a person. Participants appear in the order you declare them.''','Source: mermaid.js.org/syntax/sequenceDiagram')
# 10 sequence base/child
side_slide('seq-base','06 Sequence · base and child class','loop and alt show retries and error paths','seq-base',['loop','alt','else','end','Note over B,A'],
'''## The pattern for base-class messaging
CommBase and OrderApp are one object at runtime, split into two participants to show where each method is defined. The `Note over B,A` keeps the diagram honest.
## Blocks
- `loop text` … `end` repeats
- `alt text` … `else text` … `end` branches; show the error path, that is what people look up
- `opt text` … `end` optional step, `par` … `and` … `end` parallel
## Self call
`A->>A: Handle order` is a call to itself.''','Source: mermaid.js.org/syntax/sequenceDiagram; names are illustrative')
# 11 class
side_slide('class','07 Class','Show only the inheritance chain and the hooks','class',['<<abstract>>','<|--','o--','*','OrderApp :','PlannerApp :','direction LR'],
'''## Two ways to add members
- In a block: `class CommBase { ... }`, one member per line.
- One line: `OrderApp : #OnMessage(msg)`.
## Marks
- `+` public, `-` private, `#` protected, `~` internal
- `*` after a method: abstract; `$`: static
- `<<abstract>>` or `<<interface>>` on its own line inside the block
## C# generics
Write `List~Order~` for `List<Order>`; angle brackets break the parser.''','Source: mermaid.js.org/syntax/classDiagram; names are illustrative')
# 12 class + seq reference
rel=[('A <|-- B','B inherits A'),('A <|.. B','B implements interface A'),('A *-- B','A owns B (dies with A)'),('A o-- B','A holds B (shared)'),('A --> B','A uses or knows B'),('A ..> B','A depends on B')]
mark=[('+ - # ~','public, private, protected, internal'),('Method()*','abstract'),('Method()$','static'),('&lt;&lt;interface&gt;&gt;','stereotype line'),('List~Order~','generic List&lt;Order&gt;'),('A "1" --> "*" B','multiplicity')]
t1=''.join(f'<tr><td class="m">{esc(a) if "&" not in a else a}</td><td class="s">{b}</td></tr>' for a,b in rel)
t2=''.join(f'<tr><td class="m">{a if "&" in a else esc(a)}</td><td class="s">{b}</td></tr>' for a,b in mark)
add('class-ref',frame('07 Class · reference','Six arrows and six marks are all the class syntax you need',f'<div class="reveal r3 cols2 ref"><table class="tt mmref"><thead><tr><th>Arrow</th><th>Means</th></tr></thead><tbody>{t1}</tbody></table><table class="tt mmref"><thead><tr><th>Mark</th><th>Means</th></tr></thead><tbody>{t2}</tbody></table></div>'),
'''## Reading direction
The arrowhead sits on the left side of the code: in `A <|-- B` the triangle points at A, the parent.
## What to leave out
Fields, private helpers and getters. A class diagram here answers "which class does what", not "what is in the file".''','Source: mermaid.js.org/syntax/classDiagram')
# 13 state
side_slide('state','08 State','A state diagram makes faults and recoveries visible','state',['[*]','state Connected {','}','direction LR','direction TB',': timeout',': retry after 5 s'],
'''## Syntax
- `[*]` is the start, or the end when it is the target.
- `A --> B : event` is a transition with its trigger.
- `state Name { ... }` nests sub-states; here Idle and Busy only exist while Connected.
## Use it when
A component has modes the code hides in flags: connection handling, device protocols, retries. Draw every fault arrow and its recovery; that is the value.''','Source: mermaid.js.org/syntax/stateDiagram; example is made up')
# 14 style
inner=f'''<div class="reveal r3 mmsplit"><pre class="code mm">{hl(code("style"),['classDef','focus','ext',':::focus','class dev ext','linkStyle 0'])}</pre>
<div class="rcol"><div class="mmsmall">{svg("style",1000,160,1.1)}</div><div class="side tight">
{item("classDef, then apply it", f"Define a style once, then add {C(':::focus')} to a node or list nodes with {C('class dev ext')}.")}
{item("linkStyle by number", "Arrows are numbered from 0 in the order they appear in the code.")}
{item("Use it sparingly", "One highlight per diagram, for the part the page is about. Leave the rest plain.")}
</div></div></div>'''
add('style',frame('09 Styling','Highlight one thing with classDef, leave the rest plain',inner),
'''## Colours
Use the house accent `#C8241B` for the one thing that matters; dashed borders for external or optional parts.
## Theme for a whole file
An init line at the top changes every diagram style, but GitHub and VS Code may ignore or override it. Prefer `classDef`, which works everywhere.''','Source: mermaid.js.org/syntax/flowchart, “Styling and classes”')
# 15 errors
err=[('A[Start()] fails','Brackets inside a label','Quote it: A["Start()"]'),
('Diagram ends early','A node called end','Write End or finish'),
('A---oB draws a circle','o or x right after the arrow','Add a space: A--- oB'),
('List&lt;Order&gt; breaks a class','Angle brackets','Use List~Order~'),
('; or # cuts a message','Special characters in sequence text','Use #59; for ; and #35; for #'),
('No diagram type detected','Typo in the first line','flowchart, sequenceDiagram, classDiagram, stateDiagram-v2')]
tr=''.join(f'<tr><td class="m">{a}</td><td class="s">{b}</td><td class="m">{esc(c)}</td></tr>' for a,b,c in err)
add('errors',frame('10 When it breaks','Six mistakes cause most broken diagrams',f'<table class="reveal r3 tt mmref"><thead><tr><th>Symptom</th><th>Cause</th><th>Fix</th></tr></thead><tbody>{tr}</tbody></table>'),
'''## How to debug
Paste the block into mermaid.live (with made-up names if the design is confidential): it shows the line where parsing failed. Then delete lines from the bottom until it renders; the last line you removed is the problem.
## Quoting
When in doubt, put the label in double quotes. Quotes make almost any text safe.''','Source: mermaid.js.org/syntax/flowchart (“end”, “o and x”), classDiagram (generics), sequenceDiagram (entity codes)')
# 16 write fast
inner='<div class="reveal r3 cols3">'+item('Start from a sample','Open this deck or mermaid.live, copy the closest diagram and rename the boxes. Never start from an empty block.','mermaid.live · Samples menu','item hl')+item('Type a snippet','The snippets file inserts each skeleton from a short prefix; Tab jumps between the names to fill in.','mflow · mcomp · mcont · mdep · mseq · mclass · mstate')+item('Describe it in words','Tell Claude what calls what, in what order, and what can fail. Then check every name against the code.','“Planner sends PlanRequest, retries on timeout”')+'</div><p class="reveal r4 callout" style="margin-top:64px"><b>Company rules first.</b> Pasting real class names into a website or AI tool may be against policy. The snippets and VS Code preview work offline; use made-up names on public sites.</p>'
add('fast',frame('11 Writing it fast','Copy, snippet or describe; never write from memory',inner),
'''## Order of preference
1. Copy a sample from this deck: fastest and already in our style.
2. Snippet: when you are in VS Code and know which type you want.
3. Describe it: best for sequence diagrams of a flow you just traced in the code.
## Checking a generated diagram
Every participant, class and message name must exist in the code. Fix names, not the layout.''','Source: mermaid.live; VS Code docs “Snippets in Visual Studio Code”')
# 17 snippets setup
rows=[('1','Put the file in the repo','Save mermaid.code-snippets in the repo\'s .vscode folder so the whole team gets it.'),
('2','Turn on suggestions in Markdown','VS Code hides them in Markdown by default; add the setting in the notes, or press Ctrl+Space.'),
('3','Type the prefix, press Tab','For example mseq inserts a sequence skeleton; Tab moves to the next name.'),
('4','Preview','Ctrl+Shift+V opens the Markdown preview and draws the diagram.')]
rr=''.join(f'<div class="row"><span class="n">{a}</span><span class="k">{b}</span><span class="v">{c}</span></div>' for a,b,c in rows)
add('snippets',frame('11 Writing it fast · setup','Set up the snippets once in about five minutes',f'<div class="reveal r3 rows">{rr}</div>'),
'''## The setting for step 2
Add to `.vscode/settings.json`:
`"[markdown]": { "editor.quickSuggestions": { "other": "on", "comments": "off", "strings": "off" } }`
## Prefixes
- `mflow` flowchart, `mcomp` component, `mcont` container, `mdep` deployment
- `mseq` sequence, `mclass` class, `mstate` state
## Files
The snippets file sits next to this deck in the project files, ready to copy into the learning-materials repo.''','Source: code.visualstudio.com/docs/editing/userdefinedsnippets')
# 18 sources
add('sources',frame('Sources','Where the syntax comes from','''<div class="reveal r3 src">
<p><b>Mermaid syntax reference</b> · mermaid.js.org/intro/syntax-reference</p>
<p><b>Flowchart</b> · mermaid.js.org/syntax/flowchart</p>
<p><b>Sequence diagram</b> · mermaid.js.org/syntax/sequenceDiagram</p>
<p><b>Class diagram</b> · mermaid.js.org/syntax/classDiagram</p>
<p><b>State diagram</b> · mermaid.js.org/syntax/stateDiagram</p>
<p><b>Mermaid live editor</b> · mermaid.live</p>
<p><b>mermaid-cli 12.2</b> · github.com/mermaid-js/mermaid-cli (rendered this deck)</p>
<p><b>VS Code 1.121 release</b> · built-in Mermaid preview, May 2026</p>
<p><b>VS Code snippets</b> · code.visualstudio.com/docs/editing/userdefinedsnippets</p>
<p><b>The C4 model</b> · c4model.com</p>
</div>'''),
'''## Version note
The diagrams were rendered with Mermaid 12.4.1 using the house colours. GitHub and VS Code use their own Mermaid version and theme, so your diagrams will look a little different but read the same.''','Source: links as listed')
N=len(slides)
parts=[]
for i,(sid,body,notes,src) in enumerate(slides,1):
    cls=' active visible' if i==1 else ''
    fcls='frame cover' if sid=='cover' else 'frame'
    foot='' if sid=='cover' else f'<div class="footer"><span>{src}</span><span>{i} / {N}</span></div>'
    parts.append(f'<section class="slide{cls}" id="s-{sid}" data-id="{sid}" aria-label="Slide {i}">\n<div class="{fcls}">\n{body}\n{foot}\n</div>\n<aside class="notes">{esc(notes)}</aside>\n</section>\n')
doc=head+EXTRA_CSS+'</style>\n</head>\n<body>\n<div class="deck-viewport">\n<main class="deck-stage" id="deckStage">\n'+''.join(parts)+chrome.replace('<span id="counter">1 / 28</span>',f'<span id="counter">1 / {N}</span>')
open(os.path.join(TOPIC,'deck.html'),'w').write(doc)
print(N,'slides',len(doc))
