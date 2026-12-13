from harness import *; from dd import *
d=D(1664,560)
X=[150,640,1110,1514]
for x in X: d.line([(x,84),(x,560)],'#B5B5B3',2,'8,8')
d.R(40,368,1600,184,fill='none',stroke=SOFT,sw=2,layer='zones')
d.label(60,400,'LOOP · EVERY 1/SPEED S',anchor='start',fill=SOFT,size=20,wt=600)
def msg(y,a,b,t,style='muted',dash=None):
    d.arrow([(X[a],y),(X[b] + (-6 if b>a else 6),y)],style,dash=dash)
    d.label((X[a]+X[b])/2,y-14,t,fam=MONO,size=22,wt=400,fill=ACC if style=='accent' else INK)
msg(150,0,1,'POST /api/reset'); msg(150,1,2,'Reset(scenario)'); msg(150,2,3,'new (Registry)')
msg(240,0,1,'GET /api/stream'); d.label(395,274,'stays open',fill=SOFT,size=22,wt=400)
msg(340,0,1,'POST /api/play'); msg(340,1,2,'Play()')
msg(450,2,3,'Step()')
msg(520,2,1,'changed'); msg(520,1,0,'data: {Snapshot}','accent','12,8')
for x,n in zip(X,['Browser','Server endpoints','SimulationHost','Simulation']):
    d.node(x-150,0,300,84,n,center=True)
put_slide('sys','flow',d.svg('Sequence: the browser posts reset and play to the server endpoints, which call SimulationHost; SimulationHost steps the Simulation in a loop and each change is pushed back to the browser as a snapshot over the open stream',style='margin-top:40px'))
