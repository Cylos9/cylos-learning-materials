from docs_common import *
d=D(760,484,'doc','sp')
title(d,'Every tick, the engine runs three swappable slots in turn')
d.zone(24,120,712,240,'Simulation engine · one tick',lx=40,ly=142)
d.arrow([(380,88),(380,120)])
xs=[40,216,392,568]; W=152; y1=160; y2=276
for a,b in zip(xs,xs[1:]): d.arrow([(a+W,y1+36),(b,y1+36)])
d.arrow([(292,y1+72),(292,y2)]); d.label(300,256,'calls','start',fill=SOFT,wt=400)
d.arrow([(644,y1+72),(644,y2)]); d.label(652,256,'records','start',fill=SOFT,wt=400)
d.arrow([(240,360),(240,404)]); d.arrow([(520,360),(520,404)]); d.label(380,388,'state and metrics',fill=SOFT,wt=400)
d.node(224,48,312,40,'Scenario file: map, seed, algorithm names',center=True,namesize=13)
for x,n,s,k in [(40,'Task source',['Assignment rule:','fixed for now'],'normal'),(216,'Traffic planner',['Prioritized, RHCR,','CBS, PIBT'],'focal'),(392,'Executor',['Plan follower, node','reservation, ADG'],'focal'),(568,'World update',['Moves AGVs, checks','safety, deadlocks'],'normal')]:
    d.node(x,y1,W,72,n,s,k)
d.node(216,y2,W,72,'Path planner',['A*, space-time A*,','SIPP'],'focal')
d.node(568,y2,W,72,'Metrics',['Throughput, waits,','planning time'])
d.node(140,404,200,40,'Web GUI: watch a run live',center=True,namesize=13)
d.node(420,404,200,40,'Batch runner: CSV results',center=True,namesize=13)
d.R(24,462,14,14,fill=ACC,op=0.08,stroke=ACC,sw=2.5,layer='top'); d.T(46,474,'Swappable slot, picked by name in the scenario file',13,SOFT)
finish(d,'simplan','Every tick, the engine runs three swappable slots in turn')
