"""Create an offline viewer and cross-check the featured row with Python BFS."""
import csv, json, hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'sectors'))
import routes as r

def decode(line):
    w,b,c,hexnum=line.split()
    v=set()
    t=int(hexnum,16)
    for i in range(int(w)-1,0,-1):
        for j in range(int(c)-1,-int(b),-1):
            if (i+j)%2: continue
            if t&1:v.add((i,j))
            t>>=1
    assert t==0
    return v

def assemble(V,module,h,order):
    sites={(x*h,y*h) for x,y in V}
    for x,y in V:
        for a,b in [(0,1),(1,0)]:
            if (x+a,y+b) in V:
                sites.update((h*x+a*t,h*y+b*t) for t in range(1,h))
    for (i,j),s in zip(r.target,map(int,order),strict=True):
        body=set()
        for a,b in module:
            if s&1:a=-a
            if s&2:b=-b
            if s&4:a,b=b,a
            body.add(r.xy(i*h+a,j*h+b))
        gate=r.xy(i*h,j*h)
        assert body.isdisjoint(sites)
        assert {p for z in body for p in r.near(*z) if p in sites}=={gate}
        sites.update(body)
    return sites

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    assert hashlib.sha256(Path('library.txt').read_bytes()).hexdigest()=='c034bda5c4623d505371fcf4e80c141397241b384e2272e7aebb6eabdf1e880e'
    data=Path('library.txt').read_text().splitlines()
    rows=list(csv.DictReader(open('results.csv')))
    assert len(data)==len(rows)==4371
    for n in [1,222,722,2614]:
        z=rows[n-1]
        mod=decode(data[n-1])
        for old in [True,False]:
            t='old_' if old else ''
            u,b=(52,62) if old else (int(z['u']),int(z['b']))
            h=int(z[t+'h'])
            full=assemble(r.route(u,b),mod,h,z[t+'orientations'])
            d=r.bfs(full)
            assert max(d.values())==98*h+int(z['D'])
            assert max(r.Counter(d.values()).values())==int(z['F'])*64
            assert r.Counter(d.values())[max(d.values())]==64*int(z['F'])
            board=r.board(full)
            assert board.splitlines()[0]==z[t+'height']+' '+z[t+'width']
            print('line',n,'u',u,'scale',h,'D',max(d.values()),'T',int(z['F'])*64,board.splitlines()[0])
            if n==2614 and not old:
                (Path('boards')/'best.txt').write_text(board,encoding='ascii')
            if n==222:
                (Path('boards')/('222-old.txt' if old else '222-new.txt')).write_text(board,encoding='ascii')
    w=[{k:(v if k.endswith('orientations') else int(v)) for k,v in rec.items()} for rec in rows]
    paths={str(u):sorted(r.ij(*z) for z in r.route(u,b)) for u,b in r.variants()}
    doc=(HERE / 'view.template').read_text()
    for key,obj in [('LIBRARY',data),('RESULTS',[list(z.values()) for z in w]),('PATHS',paths)]:
        doc=doc.replace('@@'+key+'@@',json.dumps(obj,separators=(',',':')))
    Path('explore.html').write_text(doc)
