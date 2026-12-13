from harness import *; from dd import *
d=D(1664,176)
for a,b,t1,t2 in ((380,642,'transport orders','status'),(1022,1284,'vehicle orders','state')):
    d.arrow([(a,64),(b,64)]); d.label((a+b)/2,48,t1)
    d.arrow([(b,112),(a,112)]); d.label((a+b)/2,152,t2)
d.node(0,32,380,112,'WMS','owns orders, inventory','external')
d.node(642,32,380,112,'FMS','owns vehicles and space','focal')
d.node(1284,32,380,112,'AGV','owns motion, safety','external')
put_slide('key','role',d.svg('The WMS sends transport orders to the FMS and gets status back; the FMS sends vehicle orders to the AGVs and gets their state back',style='margin-top:48px;margin-bottom:0'))
