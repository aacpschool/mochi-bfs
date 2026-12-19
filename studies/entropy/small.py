"""Regression test of all prefixes of BFS trees on every rooted 3 x 4 mask."""
from collections import deque
from itertools import product

def run(h,w):
    n=h*w
    adj = [[j for j in range(n) if abs(j//w-i//w)+abs(j%w-i%w)==1] for i in range(n)]
    masks=trees=layers=checks=0
    for s in range(n):
        for mask in range(1<<n):
            if not (mask>>s)&1:
                continue
            masks+=1
            d=[-1]*n
            d[s]=0
            q=deque([s])
            preds=[[] for _ in d]
            by_depth=[{s}]
            while q:
                v=q.popleft()
                for u in adj[v]:
                    if not (mask>>u)&1:
                        continue
                    if d[u]==-1:
                        d[u]=d[v]+1
                        if d[u]==len(by_depth):
                            by_depth.append(set())
                        by_depth[d[u]].add(u)
                        q.append(u)
                    if d[u]==d[v]+1:
                        preds[u].append(v)
            for parent in product(*(p or [None] for p in preds)):
                trees+=1
                for depth, layer in enumerate(by_depth):
                    layers+=1
                    T=len(layer)
                    current=layer
                    L=0
                    rhs=pow(T,6*T)
                    for t in range(depth+1):
                        if t:
                            up={parent[v] for v in current}
                            L+=(len(current)-len(up))*(t+1)**2
                            current=up
                        assert (pow(len(current),6*T) << (5*L))>=rhs
                        checks+=1
                    assert current=={s}
    print('shape',h,w,'rooted masks',masks,'BFS trees',trees,'layers',layers,'prefixes',checks)
    assert masks==n*2**(n-1)

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    run(3,4)
