from harness import *; from dd import *
d=D(1664,280)
xs=[0,346,692,1038,1384]
for a,b in zip(xs,xs[1:]): d.arrow([(a+280,56),(b,56)])
d.arrow([(1524,112),(1524,208),(140,208),(140,112)])
d.label(832,252,'task done: completed tick saved, throughput +1',fill=MUTED)
for x,(n,s,k) in zip(xs,[('Idle','to parking','n'),('ToPickup','drives empty','n'),('Loading','waits 3 ticks','n'),('ToDrop','drives loaded','focal'),('Unloading','waits 3 ticks','n')]):
    d.node(x,0,280,112,n,s,{'n':'normal'}.get(k,k))
put_slide('sys','states',d.svg('AGV life cycle: Idle, ToPickup, Loading, ToDrop, Unloading, then back to Idle when the task is done',style='margin-top:72px'))
