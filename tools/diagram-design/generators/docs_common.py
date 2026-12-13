import re, sys, subprocess
sys.path.insert(0,'/tmp/gen')
from dd import *
MONO2="JetBrains Mono, Consolas, monospace"
def idmap_from(code):
    m={}
    for i,t in re.findall(r"data-text-id='([^']+)'[^>]*>([^<{]+)<",code):
        m.setdefault(t.strip(),i)
    return m
def finish(d, name, label, orig_code=''):
    d.idmap=idmap_from(orig_code)
    svg=d.svg(label,cls='x')
    html=f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{name}</title><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet"></head><body style="margin:0;background:#fff">{svg}</body></html>'
    open(f'/tmp/work/chk/doc-{name}.html','w').write(html)
    r=subprocess.run(['python3','/tmp/dd/scripts/verify_geometry.py',f'/tmp/work/chk/doc-{name}.html'],capture_output=True,text=True); print(r.stdout[-2500:])
    subprocess.run(['node','-e',f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:{d.w},height:{d.h}}},deviceScaleFactor:1.5}});await p.goto('file:///tmp/work/chk/doc-{name}.html',{{waitUntil:'networkidle'}});await p.screenshot({{path:'/tmp/work/png/doc-{name}.png'}});await b.close();}})()"""],cwd='/tmp/tools')
    code=d.jsx(label)
    open(f'/tmp/work/chk/doc-{name}.jsx','w').write(code); print(len(code),'chars')
def title(d,t,y=28): d.head.append(('text',dict(x=24,y=y,fill=INK,**{'font-size':15,'font-weight':600}),t))
def sub(d,t,y): d.head.append(('text',dict(x=24,y=y,fill=SOFT,**{'font-size':13}),t))
