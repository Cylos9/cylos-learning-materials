# builds architecture-swiss.html
INK="#111111"; MUTED="#3D3D3D"; SOFT="#6E6E6E"; ACC="#C8241B"; P2="#F4F4F2"
def node(x,y,w,name,sub,focal=False,h=88):
    fill = "rgba(200,36,27,0.08)" if focal else "#FFFFFF"
    st = ACC if focal else INK; sw = 3 if focal else 2
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{st}" stroke-width="{sw}"/>'
            f'<text x="{x+24}" y="{y+38}" class="nn">{name}</text>'
            f'<text x="{x+24}" y="{y+66}" class="sl">{sub}</text>')
def vline(x,y1,y2,acc=False):
    return f'<path d="M{x} {y1}V{y2}" fill="none" stroke="{ACC if acc else MUTED}" stroke-width="3" marker-end="url(#{"arrow-accent" if acc else "arrow"})"/>'
def label(x,y,t,anchor="start",w=None):
    w = w or int(len(t)*15*0.56)+12
    rx = x-6 if anchor=="start" else (x-w if anchor=="end" else x-w//2)
    return (f'<rect x="{rx}" y="{y-16}" width="{w}" height="22" fill="#FFFFFF"/>'
            f'<text x="{x}" y="{y}" class="al" text-anchor="{anchor}">{t}</text>')
parts=[]
# zone first
parts.append(f'<rect x="24" y="392" width="1232" height="184" fill="{P2}"/>')
parts.append(f'<text x="44" y="552" class="zt"><tspan class="zl">AgvSim.Core</tspan> · the simulation engine: owns time, AGVs and safety</text>')
# arrows
parts.append(f'<path d="M280 68H416" fill="none" stroke="{MUTED}" stroke-width="3" marker-start="url(#arrow)" marker-end="url(#arrow)"/>')
parts.append(label(348,52,"REST + SSE","middle"))
parts.append(vline(1108,112,208)); parts.append(label(1124,166,"controls"))
parts.append(vline(172,296,392)); parts.append(label(188,350,"runs N ticks"))
parts.append(vline(1108,296,392)); parts.append(label(1124,350,"calls Step()"))
parts.append(vline(484,296,416,True)); parts.append(vline(796,296,416,True))
parts.append(label(640,350,"plugs in","middle").replace('class="al"','class="al" style="fill:#C8241B"'))
# nodes
parts.append(node(44,24,232,"Browser","React GUI, draws the map"))
parts.append(node(420,24,816,"AgvSim.Server","ASP.NET Core on :5080, REST /api/* and SSE /api/stream"))
parts.append(node(44,208,256,"AgvSim.Cli","headless run, prints table"))
parts.append(node(356,208,568,"AgvSim.Algorithms","Registry: AStar, Independent, PlanFollower"))
parts.append(node(980,208,256,"SimulationHost","clock, 1 to 60 ticks/s"))
parts.append(node(44,416,256,"Tasks","generator + assigner"))
parts.append(node(356,416,256,"ITrafficPlanner","slot: proposes routes",True))
parts.append(node(668,416,256,"IExecutor","slot: approves steps",True))
parts.append(node(980,416,256,"Referee","collisions + metrics"))
svg_body="\n".join(parts)
SVG=f'''<svg viewBox="0 0 1280 600" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="architecture-swiss-title architecture-swiss-desc">
<title id="architecture-swiss-title">AGV simulator architecture: four layers</title>
<desc id="architecture-swiss-desc">The browser calls the ASP.NET server, which controls SimulationHost; SimulationHost and the CLI both run the Core engine, and algorithms plug into its two slots, ITrafficPlanner and IExecutor.</desc>
<defs>
<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="4" markerHeight="4" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{MUTED}"/></marker>
<marker id="arrow-accent" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="4" markerHeight="4" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{ACC}"/></marker>
<style>
.nn{{font-family:Inter,system-ui,sans-serif;font-size:20px;font-weight:600;fill:{INK}}}
.sl{{font-family:Inter,system-ui,sans-serif;font-size:15px;font-weight:400;fill:{SOFT}}}
.al{{font-family:Inter,system-ui,sans-serif;font-size:15px;font-weight:500;fill:{MUTED}}}
.zl{{font-family:"Inter Tight",Inter,system-ui,sans-serif;font-size:15px;font-weight:700;fill:{INK}}}
.zt{{font-family:Inter,system-ui,sans-serif;font-size:15px;font-weight:400;fill:{MUTED}}}
</style>
</defs>
<rect width="100%" height="100%" fill="#FFFFFF"/>
{svg_body}
</svg>'''
open("svg.frag","w").write(SVG)
HTML=f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Four layers: browser, web server, plug-ins, engine</title>
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:Inter,system-ui,sans-serif;background:#FFFFFF;color:#111111;padding:72px 80px}}
.frame{{max-width:1280px;margin:0 auto}}
.eyebrow{{font-size:13px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#C8241B;margin-bottom:8px}}
h1{{font-family:"Inter Tight",Inter,system-ui,sans-serif;font-size:40px;line-height:46px;font-weight:700;margin-bottom:32px}}
.diagram-container{{width:100%;overflow-x:auto}}
svg{{width:100%;min-width:1280px;display:block}}
.note{{font-size:15px;color:#3D3D3D;margin-top:24px;padding-top:16px;border-top:1px solid #111111}}
.src{{font-size:13px;color:#6E6E6E;margin-top:8px}}
@media print{{.diagram-container{{overflow-x:visible}}svg{{min-width:0}}}}
</style>
</head>
<body>
<div class="frame">
<p class="eyebrow">03 Architecture</p>
<h1>Four layers: browser, web server, plug-ins, engine</h1>
<div class="diagram-container">
{SVG}
</div>
<p class="note">Red: the slots where algorithms plug in. Arrows mean “calls”. The CLI and the server are two front doors to the same engine. In development the browser reaches the server through the Vite dev server (:5173).</p>
<p class="src">Source: AGV-FMS repo, branch milestone-1-skeleton</p>
</div>
</body>
</html>'''
open("architecture-swiss.html","w").write(HTML)
