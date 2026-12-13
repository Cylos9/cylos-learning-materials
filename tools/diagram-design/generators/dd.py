# Diagram-design Swiss primitives -> SVG (slides) or JSX (doc widgets)
import re, html
INK="#111111"; MUTED="#3D3D3D"; SOFT="#6E6E6E"; ACC="#C8241B"; P2="#F4F4F2"; RULE="#E2E2E0"; LINK="#1F4E8C"; PAPER="#FFFFFF"
SANS="Inter, Arial, sans-serif"; DISP="'Inter Tight', Inter, Arial, sans-serif"; MONO="'JetBrains Mono', Consolas, monospace"
PRESETS={
 # slide: drawn 1:1 on the 1920x1080 slide
 'slide': dict(name=30, sub=24, lab=24, eye=20, node=3, focal=4, arrow=4, farrow=5, pad=28, r=12, lh=32, cw=0.56),
 # doc: 760-wide doc widget
 'doc':   dict(name=16, sub=13, lab=13, eye=12, node=1.5, focal=2.5, arrow=2, farrow=2.5, pad=14, r=6, lh=17, cw=0.56),
}
def slug(s):
    s=re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-'); return s[:40] or 't'
class D:
    def __init__(s, w, h, preset='slide', idp=''):
        s.w=w; s.h=h; s.P=PRESETS[preset]; s.preset=preset; s.zones=[]; s.arrows=[]; s.labels=[]; s.nodes=[]; s.top=[]; s.head=[]; s.idmap={}; s.ids=set(); s.idp=idp
    def tid(s, t):
        if t in s.idmap and s.idmap[t] not in s.ids:
            s.ids.add(s.idmap[t]); return s.idmap[t]
        b=slug(t); i=b; n=2
        while i in s.ids: i=f"{b}-{n}"; n+=1
        s.ids.add(i); return i
    def tw(s, t, size, wt=400):
        return len(t)*size*(0.60 if wt>=600 else 0.56)
    # ---- elements: (tag, attrs, text)
    def T(s, x, y, t, size, fill=INK, wt=400, anchor='start', fam=None, ls=None, layer='top', upper=False):
        a=dict(x=x,y=y,fill=fill,**{'font-size':size})
        if wt!=400: a['font-weight']=wt
        if anchor!='start': a['text-anchor']=anchor
        if fam: a['font-family']=fam
        if ls: a['letter-spacing']=ls
        getattr(s,layer).append(('text',a,t.upper() if upper else t))
    def R(s, x,y,w,h, fill='none', stroke=None, sw=None, dash=None, op=None, layer='nodes'):
        a=dict(x=x,y=y,width=w,height=h,fill=fill)
        if stroke: a['stroke']=stroke; a['stroke-width']=sw
        if dash: a['stroke-dasharray']=dash
        if op is not None: a['fill-opacity']=op
        getattr(s,layer).append(('rect',a,None))
    def zone(s, x,y,w,h, label=None, lx=None, ly=None):
        s.R(x,y,w,h,fill=P2,layer='zones')
        if label: s.T(lx if lx is not None else x+s.P['pad']*0.7, ly if ly is not None else y+s.P['eye']+s.P['pad']*0.5, label, s.P['eye'], SOFT, 600, ls='0.08em', layer='zones', upper=True)
    def node(s, x,y,w,h, name, sub=(), kind='normal', tag=None, center=False, namesize=None, subfill=None):
        P=s.P; fill=PAPER; st=INK; sw=P['node']; dash=None; op=None
        if kind=='focal': fill=ACC; op=0.08; st=ACC; sw=P['focal']
        elif kind=='store': fill=P2
        elif kind=='external': st=SOFT
        elif kind=='optional': st=SOFT; dash='6,4' if s.preset=='doc' else '10,6'
        s.R(x,y,w,h,fill=PAPER)
        s.R(x,y,w,h,fill=fill,stroke=st,sw=sw,dash=dash,op=op)
        ns=namesize or P['name']; sub=[sub] if isinstance(sub,str) else list(sub)
        cy=y; tx=x+(w/2 if center else P['pad']); an='middle' if center else 'start'
        blockh=ns+len(sub)*P['lh']+(P['eye']+P['pad']*0.4 if tag else 0)
        yy=y+(h-blockh)/2
        if tag:
            s.T(tx, yy+P['eye']*0.85, tag, P['eye'], ACC if kind=='focal' else SOFT, 600, an, ls='0.08em', layer='nodes', upper=True)
            yy+=P['eye']+P['pad']*0.4
        s.T(tx, yy+ns*0.82, name, ns, INK, 600, an, layer='nodes')
        for i,l in enumerate(sub):
            c=subfill or SOFT; w=400
            if isinstance(l,tuple): l,c=l[0],l[1]; w=600 if c==ACC else 400
            s.T(tx, yy+ns*0.82+(i+1)*P['lh'], l, P['sub'], c, w, an, layer='nodes')
        s.nodes_bbox=getattr(s,'nodes_bbox',[])+[(x,y,w,h,name)]
    def arrow(s, pts, style='muted', start=False, end=True, dash=None, sw=None):
        P=s.P; col={'muted':MUTED,'accent':ACC,'soft':SOFT,'link':LINK}[style]
        w=sw or (P['farrow'] if style=='accent' else P['arrow'])
        d=path_round(pts, P['r'])
        a=dict(d=d,fill='none',stroke=col,**{'stroke-width':w})
        mid={'muted':'m','accent':'ma','soft':'ms','link':'ml'}[style]
        if end: a['marker-end']=f'url(#{s.idp}{mid})'
        if start: a['marker-start']=f'url(#{s.idp}{mid})'
        if dash: a['stroke-dasharray']=dash
        s.arrows.append(('path',a,None))
    def label(s, x, y, t, anchor='middle', fill=MUTED, size=None, wt=500, fam=None, mask=True):
        """y = text baseline; mask rect drawn behind"""
        sz=size or s.P['lab']; w=s.tw(t,sz,wt)*(1.05 if fam==MONO else 1)+sz*0.6
        rx={'start':x-sz*0.3,'middle':x-w/2,'end':x-w+sz*0.3}[anchor]
        if mask: s.labels.append(('rect',dict(x=round(rx,1),y=round(y-sz*0.95,1),width=round(w,1),height=round(sz*1.3,1),fill=PAPER),None))
        a=dict(x=x,y=y,fill=fill,**{'font-size':sz}); 
        if wt!=400: a['font-weight']=wt
        if anchor!='start': a['text-anchor']=anchor
        if fam: a['font-family']=fam
        s.labels.append(('text',a,t))
    def defs(s):
        out=[]
        for mid,c in (('m',MUTED),('ma',ACC),('ms',SOFT),('ml',LINK)):
            out.append(f"<marker id='{s.idp}{mid}' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='4' markerHeight='4' orient='auto-start-reverse'><path d='M0 0L10 5L0 10z' fill='{c}'/></marker>")
        return out
    def els(s): return s.head+s.zones+s.arrows+s.labels+s.nodes+s.top
    # ---- serializers
    def svg(s, label, width=None, style=None, cls='fig'):
        parts=[]
        for tag,a,t in s.els():
            at=' '.join(f'{k}="{fmt(v)}"' for k,v in a.items())
            parts.append(f'<{tag} {at}>{html.escape(t)}</{tag}>' if t is not None else f'<{tag} {at}/>')
        wd=width or s.w; ht=round(s.h*wd/s.w)
        st=f' style="{style}"' if style else ''
        return (f'<svg class="{cls}" role="img" width="{wd}" height="{ht}" viewBox="0 0 {s.w} {s.h}"{st} aria-label="{html.escape(label)}">'
                f'<defs>{"".join(s.defs())}</defs><g font-family="{SANS}">'+''.join(parts)+'</g></svg>')
    def jsx(s, label):
        parts=[]
        for tag,a,t in s.els():
            at=' '.join(f"{camel(k)}='{fmt(v)}'" for k,v in a.items())
            if t is not None:
                parts.append(f"<{tag} data-text-id='{s.tid(t)}' {at}>{jsxtext(t)}</{tag}>")
            else: parts.append(f"<{tag} {at}/>")
        dd=''.join(d.replace('viewBox','viewBox').replace("refX","refX") for d in s.defs())
        return (f"export default () => <svg viewBox='0 0 {s.w} {s.h}' role='img' aria-label='{label}' fontFamily='Inter, Arial, sans-serif'>"
                f"<defs>{dd}</defs><rect x='0' y='0' width='{s.w}' height='{s.h}' fill='#FFFFFF'/>"+''.join(parts)+"</svg>;")
def camel(k):
    if k.startswith('data-'): return k
    p=k.split('-'); return p[0]+''.join(x.title() for x in p[1:])
def jsxtext(t): return t.replace('{','&#123;').replace('}','&#125;').replace('<','&lt;').replace('>','&gt;')
def fmt(v):
    if isinstance(v,float): v=round(v,1); return str(int(v)) if v==int(v) else str(v)
    return str(v)
def path_round(pts, r):
    if len(pts)==2: return f"M{fmt(pts[0][0])} {fmt(pts[0][1])}L{fmt(pts[1][0])} {fmt(pts[1][1])}"
    d=f"M{fmt(pts[0][0])} {fmt(pts[0][1])}"
    for i in range(1,len(pts)-1):
        (x0,y0),(x1,y1),(x2,y2)=pts[i-1],pts[i],pts[i+1]
        import math
        l1=math.hypot(x1-x0,y1-y0); l2=math.hypot(x2-x1,y2-y1); rr=min(r,l1/2,l2/2)
        ax=x1-(x1-x0)/l1*rr; ay=y1-(y1-y0)/l1*rr; bx=x1+(x2-x1)/l2*rr; by=y1+(y2-y1)/l2*rr
        d+=f"L{fmt(ax)} {fmt(ay)}Q{fmt(x1)} {fmt(y1)} {fmt(bx)} {fmt(by)}"
    d+=f"L{fmt(pts[-1][0])} {fmt(pts[-1][1])}"; return d
def _line(s, pts, col=SOFT, w=2, dash=None, layer='zones'):
    a=dict(d=path_round(pts,0),fill='none',stroke=col,**{'stroke-width':w})
    if dash: a['stroke-dasharray']=dash
    getattr(s,layer).append(('path',a,None))
D.line=_line
