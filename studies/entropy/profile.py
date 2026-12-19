"""Integer test of the two fork costs on the 557 records of study 091.
Run from the repository root: python3 -B studies/entropy/profile.py
Only the standard library and study 091 are needed.
"""
from collections import deque
from importlib.util import spec_from_file_location, module_from_spec
from math import log2, sqrt
from pathlib import Path


HERE = Path(__file__).resolve().parent
repo = HERE.parents[1]
folder = repo/'studies'/'crest'
spec = spec_from_file_location('crest',folder/'verify.py')
crest = module_from_spec(spec)
spec.loader.exec_module(crest)

def bfs(points, depth):
    sites = {crest.cart(i,j) for i,j in points}
    q = deque([((0,0),0)])
    I, J = [], []
    sizes = [0]*(depth+1)
    while q:
        (x,y),d = q.popleft()
        assert d<=depth
        sizes[depth-d]+=1
        if d==depth:
            I.append(x+y)
            J.append(x-y)
        for a in crest.adjacent((x,y)):
            if a in sites:
                sites.remove(a)
                q.append((a,d+1))
    assert not sites
    # This telescoping statistic works even if some seed vertices are dead ends.
    moment = sum((sizes[t-1]-sizes[t])*(t+1)**2 for t in range(1,depth+1))
    return (min(I),max(I),min(J),max(J)), moment, sizes[0]

def main():
    lines = (folder/'tree.txt').read_text().splitlines()
    n,k = map(int,lines[0].split())
    state, height, boxes, geometry, clock, seed_terms = [], [], [], [], [], []
    boards = {}
    for i,row in enumerate(lines[1+n:]):
        if row.endswith(' +'):
            x,y,l,r = map(int,row.split()[:-1])
            left,right = state[x],state[y]
            s,t = left[1]+2,right[1]
            a,b = s+l,t+r
            h = height[x]+1
            assert h==height[y]+1
            parts = (boards[x],boards[y]) if h<=6 else None
            v,P = crest.combine(left,right,l,r,parts)
            D = v[3]
            assert D==a+left[3]==b+right[3]
            A,B = boxes[x],boxes[y]
            assert left[3]>2 and right[3]>2  # The only relocated points are the entry pair.
            box = (min(s+A[2],t+B[2]),max(s+A[3],t+B[3]),-A[1],B[1])
            d = max(box[1]-box[0],box[3]-box[2])
            assert d%2==0
            side = d//2+1
            split = min(a,b)+int(a!=b)
            age = D-split
            assert side <= age+1
            g = geometry[x]+geometry[y]+side**2
            cost = clock[x]+clock[y]+(age+1)**2
            seed = seed_terms[x]+seed_terms[y]
        else:
            v,P = crest.decode(row)
            box,seed,_ = bfs(P,v[3])
            h = g = cost = 0
        if P is not None:
            boards[i] = P
            assert bfs(P,v[3])==(box,cost+seed,v[4]),i
        state.append(v)
        height.append(h)
        boxes.append(box)
        geometry.append(g)
        clock.append(cost)
        seed_terms.append(seed)
    assert k==len(state)
    print('nodes',k,'direct BFS matches',len(boards))
    print('record height geometry clock clock/geometry (forks only)')
    for i,row in enumerate(lines[1:n+1],1):
        h,W,B,*roots = map(int,row.split())
        D = state[roots[0]][3]
        scale = 8*W*B*(log2(W*B)/2)
        assert len(roots)==8
        for j,t in enumerate(roots):
            assert height[t]==h
            assert state[t][:4]==(W-2*(j%2),B-2*(j//2%2),B-2*(j//4),D)
        g = sum(geometry[t] for t in roots)
        cost = sum(clock[t] for t in roots)
        assert g<=cost
        if i in [1,n] or (h in [128,192,256,320] and h!=last):
            print(i,h,round(g/scale,9),round(cost/scale,9),round(cost/g,9))
        last=h
    r = W/B
    alpha = 1/r+r/2
    beta = 2+1.5*alpha
    print('last W/B',round(r,12))
    print('limit under repeated standard doubling',round(alpha,12),round(beta,12),round(beta/alpha,12))
    print('at aspect sqrt(2)',sqrt(2),2+1.5*sqrt(2))

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    main()
