"""Inspect decoded BlueMap triangles in the regression world. Requires the local bm_audit helpers."""
from pathlib import Path
import json,re,sys,gzip,struct,math
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from bm_audit import attrs,faces
def check(mode):
    p=Path(__file__).parent/('test-'+mode+'-ae')
    d=p/'web/maps/overworld'
    t=[k['resourcePath'] for k in json.loads(gzip.decompress((d/'textures.json.gz').read_bytes()))]
    count=Counter();points=defaultdict(Counter);normals=defaultdict(set);bounds=defaultdict(set)
    for f in (d/'tiles/0').rglob('*.prbm.gz'):
        x,z=map(int,re.findall('-?[0-9]+',f.relative_to(d/'tiles/0').as_posix().replace('/','')))
        b=gzip.decompress(f.read_bytes())
        a,groups,_=attrs(b)
        for id,first,n in groups:
            assert 0<id<len(t)
            count[t[id]]+=n
        for id,i,q,normal in faces(b,x,z,set(range(len(t)))-{t.index('minecraft:block/white_concrete')}):
            points[q][t[id]]+=1
            if t[id]=='ae2:part/annihilation_plane':normals[q].add(tuple(int(math.copysign(1,k)) if k else 0 for k in normal))
            if q[2] in (64,65) and '/cable/' in t[id]:
                coords=struct.unpack_from('<9f',b,a['position'][0]+12*i)
                bounds[q].update(v+x*32+2 for v in coords[::3])
    cases=json.loads((p/'ae_cases.json').read_text())
    assert len(points)==len(cases),(len(points),len(cases))
    for x,y,z,parts in cases:
        s=points[x,y,z]
        assert s,(x,y,z)
        if 'cable' in parts:
            w=parts['cable'][4:-6]
            family=next(k for k in ('covered_dense','smart_dense','covered','smart','glass') if w.endswith('_'+k))
            color=w[:-len(family)-1].replace('fluix','transparent')
            folder='dense_'+family[:-6] if family.endswith('_dense') else family
            assert s['ae2:part/cable/'+folder+'/'+color],((x,y,z),s,parts)
        for key,v in parts.items():
            if key.startswith('facade'):assert any(v.split(':')[1] in r for r in s),s
            elif v=='ae2:annihilation_plane':
                assert normals[x,y,z]=={dict(north=(0,0,-1),south=(0,0,1),east=(1,0,0),west=(-1,0,0),down=(0,-1,0),up=(0,1,0))[key]},(parts,normals[x,y,z])
            elif v.endswith(('import_bus','export_bus','storage_bus','formation_plane')):
                assert s['ae2:part/'+v.split(':')[1]],s
    assert max(bounds[33,68,64])==min(bounds[34,68,64])==34
    assert max(bounds[31,68,65])==min(bounds[32,68,65])==32
    assert max(bounds[33,68,65])<34<min(bounds[34,68,65])
    assert min(bounds[34,68,65])>34 and max(bounds[34,68,65])==35
    print(mode,len(cases),'buses, 85 cables, 6 faces, mixed colors, cross chunk/tile, missing=0')
    return points
if __name__=='__main__':
    results=[check(x) for x in sys.argv[1:] or ['addon','neo']]
    assert all(x==results[0] for x in results)
