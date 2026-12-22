"""Second program for maker_close.py, written from plan.md by the same agent with no shared code.

    for s in 1 2; do for p in 0 1 2 3 4 5 6; do python recount.py clall.txt $s $p; done; done

Add up the columns over pairs p and seeds s: world (A0, A0.5, A1: percent of clicks missed; B: third whale),
tolerant rule or not, right, wrong or falsely named, no name. The total is in recount.txt. Prints no click times.
"""
import sys, math, random
from bisect import bisect_left as bl, bisect_right as br
from statistics import median
PAIRS=[("sw14_119a","sw14_119b",1870.17),("sw15_061b","sw15_061c",3833.84),("sw15_078c","sw15_078d",586.55),("sw15_090a","sw15_090b",1449.72),("sw15_091a","sw15_091b",2011.47),("sw18_140a","sw18_140b",2093.46),("sw21_215a","sw21_215b",13570.05)]
T={t:set() for p in PAIRS for t in p[:2]}
with open(sys.argv[1]) as f:
    next(f)
    for l in f:
        _,s,t,_z=l.replace('"','').split()
        if t in T: T[t].add(float(s))
T={t:sorted(v) for t,v in T.items()}
def stretches(a,b):
    """pairs (time on a, time on b) grouped into stretches"""
    hits=set()
    for i in range(len(a)-4):
        g=[a[i+k+1]-a[i+k] for k in range(4)]
        if min(g)<=.2: continue
        for j in range(bl(b,a[i]-3),br(b,a[i]+3)):
            if j+4<len(b) and all(abs(b[j+k+1]-b[j+k]-g[k])<.002 for k in range(4)):
                hits.update((a[i+k],b[j+k]) for k in range(5))
    groups=[]
    for x,y in sorted(hits):
        for g in reversed(groups):
            if x-g[-1][0]<=60 and abs((y-x)-(g[-1][1]-g[-1][0]))<.02: g.append((x,y)); break
        else: groups.append([(x,y)])
    return [g for g in groups if len(g)>=12]
def ratios(t,s,e):
    i,j=bl(t,s-1e-9),bl(t,e-1e-9); r=[None,None]
    if i>=1 and i+3<len(t): r[0]=(t[i]-t[i-1])/median(t[i+k+1]-t[i+k] for k in range(3))
    if j>=3 and j+1<len(t): r[1]=(t[j+1]-t[j])/median(t[j-k]-t[j-k-1] for k in range(3))
    return r
def name(a,b,g,fix):
    v=set()
    for p,q in zip(ratios(a,g[0][0],g[-1][0]),ratios(b,g[0][1],g[-1][1])):
        if p is None or q is None: continue
        far=lambda r:min(abs(math.log(r/k)) for k in ((1,2,3) if fix else (1,)))>.2
        if abs(math.log(p))<.1 and far(q): v.add(0)
        if abs(math.log(q))<.1 and far(p): v.add(1)
    return v.pop() if len(v)==1 else None
def starts(t,shared):
    return [(t,t[k],t[k]-t[k-1]) for k in range(1,len(t)) if t[k]-t[k-1]>=120 and bl(t,t[k]+60)-k>=20 and all(abs(t[k]-s)>600 for s in shared)]
rng=random.Random(int(sys.argv[2])*100+int(sys.argv[3]))
st={}
for a,b,o in PAIRS:
    g=stretches(T[a],[x+o for x in T[b]]); st[a]=starts(T[a],[p[0] for h in g for p in h]); st[b]=starts(T[b],[p[1]-o for h in g for p in h])
near=lambda o:[x-o[1] for x in o[0][bl(o[0],o[1]-400):br(o[0],o[1]+800)]]
lose=lambda t,q:[x for x in t if rng.random()>=q]
def copy(tr,lag):
    d=rng.uniform(-.15,.15); return [x+rng.gauss(0,1e-4)+d for x in tr if 0<=x<lag]
lagof=lambda o:rng.uniform(20,min(300,o[2]-5))
a,b,_=PAIRS[int(sys.argv[3])]; away=[o for t in st if t[:8]!=a[:8] for o in st[t]]
R={}
def add(key,A,B,truth):
    flip=rng.random()<.5
    if flip: A,B=B,A; truth=None if truth is None else 1-truth
    for g in stretches(A,B):
        for fix in (0,1):
            n=name(A,B,g,fix); c=R.setdefault((key,fix),[0,0,0]); c[2 if n is None else 0 if n==truth else 1]+=1
combos=[(x,y) for x in st[a] for y in st[b]]
for x,y in combos:
    for M,L in ((x,y),(y,x)):
        lag=lagof(L); tr=near(M); own=[t+lag for t in near(L)]; tw=copy(tr,lag)
        for q in (0,.005,.01): add("A%g"%(100*q),lose(tr,q),lose(sorted(own+tw),q),0)
    W=near(rng.choice(away)); ls=[]
    for o in (x,y):
        lag=lagof(o); ls.append(lose(sorted([t+lag for t in near(o)]+copy(W,lag)),.01))
    add("B",ls[0],ls[1],None)
for k,v in R.items(): print(*k,*v)
