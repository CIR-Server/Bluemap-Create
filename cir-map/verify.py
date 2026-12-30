"""Check BlueMap 5.7 output, including normalized geometry and missing materials."""
from pathlib import Path
from collections import Counter
from bm_audit import attrs
import gzip,json,hashlib,zipfile,io
root=Path(__file__).resolve().parent
def tiles(folder):
    m=root/('test-'+folder)/'web/maps/overworld'
    return {f.relative_to(m).as_posix():gzip.open(f).read() for f in (m/'tiles/0').rglob('*.prbm.gz')}
base=tiles('addon')
alt=tiles('neo')
assert len(base)==140 and base==alt, 'The installation modes produced different base geometry'
res={}
reports={}
for mode in ('addon','neo','addon-extensions'):
    d=json.loads((root/('test-'+mode)/'coverage.json').read_text())
    assert not any(row['missing'] for row in d)
    for ns in sorted({row['block'].split(':')[0] for row in d}):
        sample=[row for row in d if row['block'].startswith(ns+':')]
        stats={'ids':len({row['block'] for row in sample}),'cases':len(sample),
               'visible':sum(row['geometry'] for row in sample),'missing':sum(row['missing'] for row in sample)}
        if ns in res: assert stats==res[ns]
        res[ns]=stats
    reports[mode]=d
assert reports['addon']==reports['neo']
assert res['create']=={'ids':643,'cases':7890,'visible':7884,'missing':0}
assert res['createprism']['visible']==279
for row in reports['addon']+reports['addon-extensions']:
    if row['geometry']:continue
    state=row['state'];k=row['block']
    assert k in {'create:fake_track','create:crushing_wheel_controller','create:water_wheel_structure',
                 'copycats:copycat_ghost_block','createoreexcavation:multiblock','create_flight_control:smart_vector_engine_extension'} or (
                 k=='create:track' and state.get('shape')=='none') or (
                 k.startswith('create_flight_control:') and state.get('cluster')=='member'),row
m=root/'test-addon-scene/web/maps/overworld'
textures=[t['resourcePath'] for t in json.load(gzip.open(m/'textures.json.gz'))]
scene=tiles('addon-scene')
count=Counter()
for path,data in scene.items():
    at,groups,_=attrs(data)
    for t,i,n in groups:
        assert t>0
        count[textures[t]]+=n
        if textures[t]=='minecraft:block/white_concrete':
            assert set(data[at['ao'][0]+i:at['ao'][0]+i+n])=={255}
        if path=='tiles/0/x1/z0.prbm.gz' and textures[t]=='create:block/standard_track':
            assert n>4000
assert count['minecraft:block/white_concrete']==4*12288
assert count['create:block/vault/vault_front_large']==108
assert count['create:block/vault/vault_side_large']==180
assert count['create:block/standard_track']>5500
assert not count['create:block/palettes/framed_glass']
for key in ('create:block/belt','create:block/cogwheel','create:block/large_cogwheel','minecraft:entity/player/wide/steve','createprism:block/brass_glass_casing_connected'):
    assert count[key]>0,key
for file in (root/'dist').glob('bluemap-create-*.jar'):
    with zipfile.ZipFile(file) as z:
        assert z.testzip()==None
        assert z.read('icon.png')==(root/'bluemap-create.png').read_bytes()
        assert bool('bluemap.addon.json' in z.namelist())!=bool('META-INF/neoforge.mods.toml' in z.namelist())
        assert not any(n.endswith('.jar') for n in z.namelist())
        assert 'cn/rit/cirmap/TrackCurves.class' in z.namelist()
stats={k:sum(r[k] for r in res.values()) for k in ('ids','cases','visible','missing')}
print(len(res),'namespaces',stats,'identical base tiles:',len(base))
(root/'dist/coverage.json').write_text(json.dumps({'totals':stats,'namespaces':res,'identical_tiles':len(base),'scene_vertices':count},indent=2),encoding='utf-8')
with zipfile.ZipFile(root/'dist/coverage-details.zip','w',compression=zipfile.ZIP_DEFLATED) as archive:
    for mode in ['addon','addon-extensions']:
        archive.writestr(mode+'.json',json.dumps(reports[mode],indent=1))
