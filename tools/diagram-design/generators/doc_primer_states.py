from docs_common import *
d=D(760,620,'doc','ps')
title(d,'Each AGV state brings its own sub-problems; allocation decides at the transitions')
sub(d,'Red arrows: decisions made by the task allocator',48)
d.zone(24,64,712,172,'Order execution',lx=40,ly=86)
xs=[40,214,388,562]; W=154
for a,b in zip(xs,xs[1:]): d.arrow([(a+W,144),(b,144)])
d.arrow([(110,300),(110,188)],'accent'); d.label(102,272,'assigned','end',fill=ACC,wt=400)
d.arrow([(639,188),(639,212),(150,212),(150,188)],'accent'); d.label(395,230,'next order queued',fill=ACC,wt=400)
d.arrow([(180,236),(180,300)]); d.label(188,272,'delivered','start',fill=SOFT,wt=400)
d.arrow([(240,332),(280,332)],'accent'); d.label(260,292,'battery low',fill=ACC,wt=400)
d.arrow([(280,356),(240,356)]); d.label(260,408,'charged',fill=SOFT,wt=400)
for x,(n,s) in zip(xs,[('To pickup',['routing, MAPF','traffic release','deadlocks, delays']),('Loading',['device handshake','lifts, conveyors']),('Carrying',['routing, MAPF','traffic release','deadlocks, delays']),('Unloading',['device handshake','drop confirmation'])]):
    d.node(x,100,W,88,n,s)
d.node(40,300,200,88,'Idle / parked',['task allocation','where to park','idle AGVs block traffic'])
d.node(280,300,200,88,'Charging',['when to charge','which charger','chargers are a resource'])
d.node(536,300,184,88,'Fault',['from any state','recovery, reassign','replan around it'],'optional')
d.T(24,452,'Order lifecycle',15,INK,600)
ox=[24,146,268,390,512,634]
for a,b in zip(ox,ox[1:]): d.arrow([(a+100,496),(b,496)])
d.arrow([(318,468),(318,456),(196,456),(196,468)]); d.label(257,449,'reassigned',fill=SOFT,wt=400)
d.arrow([(440,524),(440,556)])
d.arrow([(306,524),(306,576),(366,576)])
for x,(n,s) in zip(ox,[('Received','from WMS'),('Queued','awaiting AGV'),('Assigned','AGV to pickup'),('Picked up','AGV carrying'),('Delivered','AGV unloaded'),('Reported','status to WMS')]):
    d.node(x,468,100,56,n,s,center=True,namesize=14)
d.node(366,556,150,40,'Failed / cancelled',center=True,namesize=13)
finish(d,'pstates','Each AGV state brings its own sub-problems; allocation decides at the transitions')
