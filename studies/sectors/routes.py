"""Build the base routes independently of the module fitter. Python 3.10+."""
from collections import Counter, deque
from itertools import product
from pathlib import Path


def xy(i,j):
    assert (i+j)%2==0
    return (i+j)//2,(i-j)//2

def ij(x,y):
    return x+y,x-y

def near(x,y):
    return ((x-1,y),(x+1,y),(x,y-1),(x,y+1))

def bfs(V):
    assert (0,0) in V
    d={(0,0):0}
    q=deque(d)
    while q:
        z=q.popleft()
        for w in near(*z):
            if w in V and w not in d:
                d[w]=d[z]+1
                q.append(w)
    assert len(V)==len(d)
    return d

target=sorted((14*i,10*j) for i,j in product(range(-7,8,2),repeat=2))
goals={xy(*p) for p in target}

def sketch(first):
    # Alternate i and j at each level. 'nodes' keeps both the actual
    # fork and the centre of the rectangle filled by its descendants.
    V={(0,0)}
    nodes=[(0,0,0,0)]
    for level,(size,travel) in enumerate(zip([56,40,28,20,14,10],[first,28,12,16,4,10])):
        new=[]
        for x,y,i,j in nodes:
            assert x==i and abs(y-j)<=travel
            for sign in (-1,1):
                for t in range(1,travel+1):
                    z=y+(1 if y<j else -1)*t if t<=abs(y-j) else j+t%2
                    a=x+sign*t
                    V.add(xy(z,a) if level%2 else xy(a,z))
                new.append((j,x+sign*travel,j,i+sign*size))
        nodes=new
    assert {xy(x,y) for x,y,_,_ in nodes}==goals
    return V

def route(u,b,delay=0):
    V=sketch(28)
    for a,s in product((-1,1),repeat=2):
        for t in range(1,11):
            if t!=8: # (40,12) is part of the main diagonal.
                V.remove(xy(a*(32+t),s*(20-t)))
            V.add(xy(a*max(u-t,32+t),s*t))
    for a in (-1,1):
        for j in range(30):
            V.add(xy(a*min(88-j,b+j%2,u+j),j))
    if delay:
        V={z for z in V if abs(ij(*z)[0])>10 or abs(ij(*z)[1])>1}
        V.update(xy(k%2,k) for k in range(delay+1))
        for s in (-1,1):
            for i in range(1,11):
                V.add(xy(s*i,max(i%2,min(delay+i,delay+4-i))))
    return V

def verify(V,D,size):
    d=bfs(V)
    assert len(V)==size and max(d.values())==D
    assert {z for z in d if d[z]==D}==goals
    assert max(Counter(d.values()).values())==64
    assert sorted(t for t,n in Counter(d.values()).items() if n==64)==list(range(D-9,D+1))
    assert sum(w in V for v in V for w in near(*v))==2*(len(V)-1)
    assert all(x in range(-84,85) and y in range(-84,85) for x,y in V)
    assert all(any(d.get(w)==d[z]+1 for w in near(*z)) for z in V-goals)
    print('distance',D,'cells',len(V),'peak 64')

def board(V):
    X,Y=zip(*V)
    lo,hi=min(X),max(X)
    rows=[''.join('S' if x==y==0 else '#' if (x,y) in V else '.'
                  for x in range(lo,hi+1)) for y in range(min(Y),max(Y)+1)]
    return f'{len(rows)} {len(rows[0])}\n'+'\n'.join(rows)+'\n'

def variants():
    return [(52,62),(44,60),(46,60)]

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    out=Path('boards')
    out.mkdir(exist_ok=True)
    with open('routes.dat','w') as f:
        for u,b in variants():
            v=route(u,b)
            print('u',u,'b',b,end='  ')
            verify(v,98,1349)
            print(u,b,len(v),file=f)
            for z in sorted(v):
                print(*ij(*z),file=f)
    for D in range(98,107,2):
        V=sketch(36) if D==106 else route(44,60,D-98)
        verify(V,D,1305 if D==106 else 1251+D)
        (out/f'{D}.txt').write_text(board(V),encoding='ascii')
