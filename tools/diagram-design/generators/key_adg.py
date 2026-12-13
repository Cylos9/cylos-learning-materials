from harness import *; from dd import *
d=D(1664,440)
d.zone(0,8,1664,152); d.zone(0,280,1664,152)
d.T(32,96,'AGV A',30,INK,600,layer='zones'); d.T(32,368,'AGV B',30,INK,600,layer='zones')
xs=[200,580,960,1340]; W=300
for y in (36,308):
    for a,b in zip(xs,xs[1:]): d.arrow([(a+W,y+48),(b,y+48)])
d.arrow([(1110,132),(1110,308)],'accent')
d.label(1126,228,'B enters J only after A has left it','start',fill=ACC)
for y,names in ((36,['go to n1','cross J','leave J','go to n3']),(308,['go to m1','wait','enter J','go to m3'])):
    for x,n in zip(xs,names): d.node(x,y,W,96,n,kind='focal' if 'J' in n and n!='cross J' else 'normal',center=True)
put_slide('key','adg',d.svg('Action dependency graph: AGV A goes to n1, crosses J, leaves J, goes to n3; AGV B goes to m1, waits, and may enter J only after A has left it',style='margin-top:56px'))
