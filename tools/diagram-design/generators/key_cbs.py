from harness import *; from dd import *
d=D(1664,480)
d.arrow([(772,140),(772,204),(400,204),(400,300)]); d.label(586,188,'option 1')
d.arrow([(892,140),(892,204),(1264,204),(1264,300)]); d.label(1078,188,'option 2')
d.node(532,0,600,140,'Root: plan A and B alone',['cost 6 (3 + 3)',('clash: both at J at t=2',ACC)])
d.node(40,300,720,172,'Constraint: A not at J, t=2',['replan A only: A waits 1 step','cost 7, no clash',('solution',ACC)],'focal')
d.node(904,300,720,172,'Constraint: B not at J, t=2',['replan B only: B waits 1 step','cost 7, no clash','equally good; either works'])
put_slide('key','cbs',d.svg('CBS tree: the root plans A and B alone and finds a clash at J at t=2; it branches into two constraints, each costing 7 with no clash',style='margin-top:40px;margin-bottom:16px'))
