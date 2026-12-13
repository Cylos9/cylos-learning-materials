from docs_common import *
d=D(760,568,'doc','wg')
title(d,'The page comes from Vite; all simulation data comes from the C# server')
X=[120,380,640]
for x in X: d.line([(x,104),(x,508)],'#B5B5B3',1.5,'4,4')
def req(y,a,b,t):
    d.arrow([(X[a],y),(X[b]-4,y)]); d.label((X[a]+X[b])/2,y-9,t,fill=INK,wt=500)
def res(y,a,b,t=None,hot=False,ty=None):
    d.arrow([(X[a],y),(X[b]+4,y)],'accent' if hot else 'muted',dash='5,4')
    if t: d.label((X[a]+X[b])/2,ty or y+21,t,fill=ACC if hot else SOFT,wt=400)
req(152,0,1,'1. GET /  (open the page)'); res(176,1,0,'HTML + JavaScript translated from .tsx')
req(244,0,2,'2. GET /api/options, /api/scenario, /api/map'); res(268,2,0,'JSON: algorithm names, settings, the grid')
req(336,0,2,'3. GET /api/stream  (stays open)'); res(360,2,0,hot=True); res(378,2,0,hot=True); res(396,2,0,'data: snapshot, pushed on every tick or change',hot=True)
req(460,0,2,'4. POST /api/play, /pause, /step, /speed/n, /reset'); d.label(380,482,'the server changes the run; the new state arrives through step 3',fill=SOFT,wt=400)
d.node(20,48,200,56,'Browser tab','React GUI, localhost:5173',center=True)
d.node(280,48,200,56,'Vite on Node.js','dev server, port 5173',center=True)
d.node(540,48,200,56,'AgvSim.Server (C#)','simulation, port 5080','focal',center=True)
d.T(388,532,'Vite forwards every /api request',13,SOFT); d.T(388,550,'to port 5080 (web/vite.config.ts)',13,SOFT)
finish(d,'webgui','The page comes from Vite; all simulation data comes from the C# server')
