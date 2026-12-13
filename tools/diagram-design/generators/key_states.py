from harness import *; from dd import *
d=D(1664,452)
d.zone(0,0,1664,176,'Order execution',lx=24,ly=32)
xs=[24,444,864,1284]
for a,b in zip(xs,xs[1:]): d.arrow([(a+356,100),(b,100)])
d.arrow([(120,320),(120,152)],'accent'); d.label(136,244,'assign','start',fill=ACC)
d.arrow([(1462,152),(1462,236),(300,236),(300,320)]); d.label(880,220,'delivered')
d.arrow([(380,352),(600,352)],'accent'); d.label(490,336,'battery low',fill=ACC)
d.arrow([(600,396),(380,396)]); d.label(490,436,'charged')
for x,(n,s) in zip(xs,[('To pickup','routing, MAPF, delays'),('Loading','device handshake'),('Carrying','routing, MAPF, delays'),('Unloading','drop confirmation')]):
    d.node(x,48,356,104,n,s)
d.node(24,320,356,104,'Idle / parked','allocation, where to park')
d.node(600,320,356,104,'Charging','when, which charger')
d.node(1284,320,356,104,'Fault','from any state: recover','optional')
put_slide('key','states',d.svg('AGV states: order execution runs To pickup, Loading, Carrying, Unloading; delivered returns to Idle; the allocator assigns Idle AGVs and sends them to charge when the battery is low; Fault can occur from any state',style='margin-top:40px'))
