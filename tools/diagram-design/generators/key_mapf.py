from harness import *; from dd import *
d=D(1664,456)
rows=[('Prioritized','one AGV at a time',[('Plan A first','shortest path'),('Reserve A','cells + times'),('Plan B around A','reservations'),('B waits','one step')]),
('CBS','plan, then fix clashes',[('Plan A, B alone','ignore others'),('Find clash','J at t=2'),('Branch','A or B yields'),('Keep cheapest','optimal')]),
('PIBT','decide each tick',[('Every tick','no full plan'),('Top priority','takes J'),('Others yield','or step aside'),('Raise waiter','priority')]),
('Time windows','prioritized, real time',[('A books J','8–11 s'),('B searches','free windows'),('J busy at 9 s','B waits'),('No clash','real durations')])]
xs=[366,704,1042,1380]; W=284
for i,(n,s,steps) in enumerate(rows):
    y=i*120
    d.T(0,y+42,n,30,INK,600,layer='zones'); d.T(0,y+76,s,24,SOFT,layer='zones')
    for a,b in zip(xs,xs[1:]): d.arrow([(a+W,y+48),(b,y+48)])
    for j,(x,(sn,ss)) in enumerate(zip(xs,steps)):
        d.node(x,y,W,96,sn,ss,'focal' if j==2 else 'normal',center=True,namesize=26)
put_slide('key','mapf',d.svg('Four methods side by side: prioritized planning, CBS, PIBT and time windows, each in four steps; the third step, where the clash is resolved, is highlighted',style='margin-top:40px;margin-bottom:16px'))
