"""Decode BlueMap output to check stair footprints, CT seams, casing UV direction and idle frogports."""
from pathlib import Path
import sys,json,math,re,gzip,struct
from collections import defaultdict,Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from bm_audit import attrs,faces

def read(d):
    t=[k['resourcePath'] for k in json.loads(gzip.decompress((d/'textures.json.gz').read_bytes()))]
    keep={i for i,v in enumerate(t) if v in {'create:block/port','create:block/port2','create:block/froggles','create:block/brass_casing_connected','create:block/brass_casing'}}
    for f in (d/'tiles/0').rglob('*.prbm.gz'):
        tx,tz=map(int,re.findall('-?[0-9]+',f.relative_to(d/'tiles/0').as_posix().replace('/','')))
        data=gzip.decompress(f.read_bytes())
        a,groups,_=attrs(data)
        assert all(0<i<len(t) for i,_,_ in groups)
        for id,i,(x,y,z),normal in faces(data,tx,tz,keep):
            uv=struct.unpack_from('<6f',data,a['uv'][0]+8*i)
            p=struct.unpack_from('<9f',data,a['position'][0]+12*i)
            verts=[(tx*32+2+p[k],p[k+1],tz*32+2+p[k+2]) for k in (0,3,6)]
            yield (x,y,z),normal,t[id].split('/')[-1],verts,uv

def check(mode):
    d=Path(__file__).parent/('test-'+mode+'-mimic/web/maps/overworld')
    steps=defaultdict(float)
    seams=defaultdict(Counter)
    eye=defaultdict(list)
    goggles=set()
    caps=Counter()
    for (x,y,z),normal,name,v,uv in read(d):
        if name in {'port','port2','froggles'}:
            # Feet and eyes can extend into a neighbouring block when the head turns.
            cx=23+round((sum(p[0] for p in v)/3-23.5)/3)*3
            if name=='froggles':goggles.add(cx)
            if name=='port':eye[cx].extend((a-cx-.5,c-23.5) for a,b,c in v if b>68.88)
            continue
        u0=int(sum(uv[::2])*8/3)
        v0=int(sum(uv[1::2])*8/3)
        if x in (22,26,30) and z==18:
            axis=(x-22)//4
            if not normal[axis]:continue
            assert name=='brass_casing_connected'
            sign=1 if normal[axis]>0 else -1
            caps[axis,sign]+=1
            for (a,b,c),u,w in zip(v,uv[::2],uv[1::2]):
                a-=x;b-=y;c-=z
                eu= a if axis!=0 else 1-c
                if sign<0 and axis!=1:eu=1-eu
                ev=(c if sign>0 else 1-c) if axis==1 else 1-b
                assert abs(u*8-u0-eu)<.003 and abs(w*8-v0-ev)<.003,(x,y,z,normal,v,uv)
            if axis!=1:assert (u0,v0)==({68:1,69:3,70:2}[y],0),(x,y,z,u0,v0)
            continue
        if not normal[1]:continue
        sx=sum(p[0] for p in v)/3-x>.5
        sz=sum(p[2] for p in v)/3-z>.5
        h=round((v[0][1]-68)*16)
        if x in (33,34) and normal[1]>0:
            assert h==(16 if z==10 else 3)
            if sx==(x==33):seams[x,z][u0,v0]+=1
            continue
        if not (5<=x<=17 and 5<=z<=29):continue
        upper=z>=20
        if upper!=(normal[1]<0):continue
        assert name=='brass_casing_connected'
        i=(z-5-15*upper)//3;j=(x-5)//3
        directions=(not sz,sx,sz,not sx)
        front=directions[i]; turn=directions[(i+(1 if j in (1,4) else -1))%4]
        raised=(front and turn) if j<2 else ((front or turn) if j>2 else front)
        assert h==((0 if upper else 16) if raised else 8),(x,z,sx,sz,h)
        a,b,c=v
        steps[x,z,sx,sz]+=abs((b[0]-a[0])*(c[2]-a[2])-(c[0]-a[0])*(b[2]-a[2]))*128
    assert len(steps)==160 and set(steps.values())=={64},(len(steps),Counter(steps.values()))
    for x in (33,34):
        assert seams[x,6]=={(6,6):4},seams
        assert seams[x,5]=={(2,7):2,(6,6):2} and seams[x,7]=={(2,6):2,(6,6):2}
        assert seams[x,10]=={(2,7):2,(2,6):2}
        side=x-32
        assert seams[x,13]=={(5,side):2,(4,side):2}
    assert len(caps)==6 and all(v>=2 for v in caps.values()),caps
    assert goggles=={32},goggles
    offset=.875*math.sqrt(.5)
    for n,(dx,dz) in enumerate(((0,-1),(-1,0),(0,1),(1,0),(-2+offset,-offset),(-2,-3+.875))):
        pts=eye[23+3*n]
        assert pts,n
        ex=sum(p[0] for p in pts);ez=sum(p[1] for p in pts)
        cosine=(dx*ex+dz*ez)/(math.hypot(dx,dz)*math.hypot(ex,ez))
        assert cosine>.99999,(n,dx,dz,ex,ez,cosine)
    print(mode,'40 stair states, 160 tread quadrants, 10 seam samples, 6 casing normals, 6 frogports OK')
if __name__=='__main__':
    for mode in ('addon','neo'):check(mode)
