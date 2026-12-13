from harness import *; from dd import *
d=D(1664,252)
xs=[0,342,684,1026,1368]
for a,b in zip(xs,xs[1:]): d.arrow([(a+296,70),(b,70)])
d.arrow([(1516,140),(1516,196),(1174,196),(1174,140)],'accent',dash='12,8')
d.label(1345,240,'each new method is compiled on its first call',fill=ACC)
for x,(n,s) in zip(xs,[('Launcher',['AgvSim.Cli.exe','or dotnet x.dll']),('Host',['reads','runtimeconfig.json']),('CLR starts',['GC, type loader,','loads your .dll']),('JIT',['IL to x64 code,','per method']),('Main runs',['hot methods are','re-JITted faster'])]):
    d.node(x,0,296,140,n,s,'focal' if n=='JIT' else 'normal')
put_slide('cs','run',d.svg('dotnet run: the launcher starts the host, which reads runtimeconfig.json and starts the CLR; the JIT turns IL into x64 code method by method as Main runs',style='margin-top:40px'))
