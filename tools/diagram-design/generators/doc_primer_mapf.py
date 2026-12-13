from docs_common import *
d=D(760,400,'doc','pm')
title(d,'Same two AGVs, same junction: four ways to avoid the collision')
sub(d,'Example: AGV A and AGV B both want junction J at time step 2',50)
rows=[('Prioritized planning','one agent at a time',[('Plan A first','(shortest path)'),("Reserve A's",'cells and times'),('Plan B around',"A's reservations"),('Done: B waits','one step at J')]),
('Conflict-Based Search','plan, then fix clashes',[('Plan A and B','alone'),('Find clash:','both at J, t=2'),('Branch: forbid','A or forbid B'),('Repeat; keep','cheapest plan')]),
('PIBT (rule-based)','decide each tick',[('Every tick','(no full plan)'),('Top priority','takes J'),('Others yield','or step aside'),("Raise waiter's",'priority, repeat')]),
('Time-window routing','prioritized, real time',[('Plan A, book J','8 to 11 s'),('Plan B through','free windows'),('J busy at 9 s?','B waits to 11 s'),('Done: no clash,','real durations')])]
xs=[184,327,470,613]; W=123
for i,(n,s,cs) in enumerate(rows):
    y=80+i*72
    d.T(24,y+20,n,13,INK,600,layer='zones'); d.T(24,y+37,s,13,SOFT,layer='zones')
    for a,b in zip(xs,xs[1:]): d.arrow([(a+W,y+24),(b,y+24)])
    for j,(x,(cn,cs2)) in enumerate(zip(xs,cs)): d.node(x,y,W,48,cn,cs2,'focal' if j==2 else 'normal',center=True,namesize=13)
d.T(24,384,'Highlighted: the step where each method avoids the collision',13,SOFT)
finish(d,'pmapf','Same two AGVs, same junction: four ways to avoid the collision')
