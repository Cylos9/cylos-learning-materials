from harness import *; from dd import *
d=D(1664,448)
xs=[0,436,872,1308]
for a,b in zip(xs,xs[1:]): d.arrow([(a+356,56),(b,56)])
d.arrow([(614,112),(614,208)]); d.arrow([(1050,112),(1050,208)]); d.arrow([(1486,112),(1486,208)])
for x,(n,s,k) in zip(xs,[('Your code','.cs files + .csproj','normal'),('Restore','NuGet packages, lock','normal'),('Compile','MSBuild runs Roslyn','normal'),('Assembly (.dll)','IL + metadata','focal')]):
    d.node(x,0,356,112,n,s,k)
d.node(436,208,792,112,'obj/','restore results, generated .g.cs, half-built files','store')
d.node(1308,208,356,112,'bin/','what you run','store')
d.T(0,400,'C++: preprocess, compile to machine code, link.  C#: no preprocessor pass, no link step.',24,INK,600)
d.T(0,440,'The output is still IL, a portable bytecode. Machine code is made later, at run time.',24,SOFT)
put_slide('cs','build',d.svg('dotnet build: your code is restored, compiled by Roslyn into an IL assembly; intermediate files go to obj/ and the result is copied to bin/',style='margin-top:48px'))
