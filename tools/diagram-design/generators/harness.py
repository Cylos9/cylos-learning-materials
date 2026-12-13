import re, sys, subprocess, os
sys.path.insert(0,'/tmp/gen')
def put_slide(deck, sid, svg):
    p=f'/tmp/work/{deck}/project/slides/{sid}.html'
    s=open(p).read()
    if not os.path.exists(p+'.orig'): open(p+'.orig','w').write(s)
    s2=re.sub(r'<svg.*?</svg>', lambda m: svg, s, count=1, flags=re.S)
    open(p,'w').write(s2)
    # standalone for checks
    os.makedirs('/tmp/work/chk',exist_ok=True)
    open(f'/tmp/work/chk/{deck}-{sid}.html','w').write(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{sid}</title></head><body>{svg}</body></html>')
    print(len(svg.encode()),'bytes')
    r=subprocess.run(['python3','/tmp/dd/scripts/verify_geometry.py',f'/tmp/work/chk/{deck}-{sid}.html'],capture_output=True,text=True)
    print(r.stdout[-3000:], r.stderr[-1000:])
    subprocess.run(['node','/tmp/tools/render.js',f'/tmp/work/{deck}',sid,f'/tmp/work/png/{deck}-{sid}-new.png'],cwd='/tmp/tools')
