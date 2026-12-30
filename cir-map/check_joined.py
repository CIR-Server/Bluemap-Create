"""Validate material use and UV continuity on the final, decoded BlueMap high resolution tiles."""
from pathlib import Path
import re,json,hashlib,os
os.chdir(Path(__file__).resolve().parent)
import sys,struct,gzip,collections
sys.path.insert(0,'..')
import bm_audit as bm
p=Path('test-addon-joined/web/maps/overworld')
table=[x['resourcePath'] for x in json.load(gzip.open(p/'textures.json.gz'))]
counts=collections.Counter()
pieces=collections.defaultdict(list)
for f in (p/'tiles/0').rglob('*.prbm.gz'):
 tx,tz=map(int,re.findall('-?[0-9]+',f.relative_to(p/'tiles/0').as_posix().replace('/','')))
 d=gzip.open(f).read();attrs,groups,_=bm.attrs(d)
 for t,i,n in groups:counts[table[t]]+=n
 for tex,i,pos,normal in bm.faces(d,tx,tz,set(range(len(table)))):
    uv=struct.unpack_from('<6f',d,attrs['uv'][0]+8*i)
    pieces[pos].append((table[tex],normal,uv))

assert not counts[table[0]],counts[table[0]]
expected=['create:block/'+m+'_casing_connected' for m in ('andesite','brass','copper','railway','refined_radiance','shadow_steel','creative')]
expected+=['create:block/palettes/weathered_iron_window_'+str(i)+'_connected' for i in range(1,5)]
expected+=[
'create:block/crafter_side_connected','create:block/fluid_tank_connected','create:block/fluid_tank_top_connected',
'create:block/boiler_gauge','create:block/fluid_tank_window',
'createaddition:block/modular_accumulator/block_connected','createaddition:block/modular_accumulator/block_top_connected','createaddition:block/modular_accumulator/gauge',
'createdieselgenerators:block/bulk_fermenter/top_connected','createdieselgenerators:block/bulk_fermenter/side_connected',
'createdieselgenerators:block/distillation_tower/distillation_tank_connected','createdieselgenerators:block/distillation_tower/distillation_tank_pipes_connected',
'createdieselgenerators:block/diesel_engine_big_connected',
'advanced_ae:block/crafting/quantum_structure_powered_sides','advanced_ae:block/crafting/quantum_internal_powered_sides',
'ae2lt:block/tianshu/tianshu_supercomputer_casing_ctm','ae2lt:block/tianshu/tianshu_supercomputer_glass_ctm',
'ae2lt:block/matter_warping_matrix/matter_warping_matrix_glass_ctm','ae2lt:block/matter_warping_matrix/matter_warping_matrix_constraint_frame_ctm',
'aeronautics:block/levitite_connected','aeronautics:block/pearlescent_levitite_connected',
'createdeco:block/palettes/shipping_containers/red/vault_front_large','twilightforest:block/coronation_carpet_ctm']
expected+=['ae2:block/crafting/light_base','extendedae_plus:block/crafting/light_base','create:block/palettes/oak_window_connected','create:block/palettes/industrial_iron_window_connected']
# Top of the creative tank is a 4x4 rectangle sheet. Sample every quadrant, not just the texture name.
for dx in range(3):
    for dz in range(3):
        uvlist=[uv for key,n,uv in pieces[40+dx,68,16+dz] if n[1]>0 and key.endswith('/creative_casing_connected')]
        assert len(uvlist)==2
        assert all((int(sum(u[::2])*4/3),int(sum(u[1::2])*4/3))==(1+dx,dz) for u in uvlist)
        assert all(.249 < max(u[::2])-min(u[::2]) < .251 for u in uvlist)
for x in (37,41):
    front=pieces[x,66,36]
    assert len(front)==4 and all(n[2] for _,n,_ in front),front
cpu=[k for k,n,_ in pieces[13,66,37] if n[2]>0]
assert set(cpu)=={'ae2:block/crafting/light_base','ae2:block/crafting/accelerator_light'}
outer=[uv for k,n,uv in pieces[12,66,37] if n[2]>0 and k.endswith('/ring_side_ver')]
assert len(outer)==2 and max(max(uv[::2]) for uv in outer)==3/16
absent=[s for s in expected if counts[s]<=0]
assert not absent,absent
def frames(xs,suffix,size):
    ret=[]
    for x in xs:
        f={(int(sum(uv[::2])/3*size),int(sum(uv[1::2])/3*size)) for key,normal,uv in pieces[x,67,18] if normal[2]>0 and key.endswith(suffix)}
        assert len(f)==1,(x,f)
        ret.append(f.pop())
    return ret
tanks=frames(range(19,25),'fluid_tank_connected',4)
assert tanks==[(1,1),(2,1),(3,1)]*2,tanks
inputs=frames(range(14,18),'brass_casing_connected',8)
assert inputs==[(5,2),(2,7),(5,1),(2,0)],inputs
def digest(root):
    # A previously rendered map may have a different order of texture IDs.
    # Preserve actual texture data, UVs, lighting, normals and geometry.
    tex=[hashlib.sha256(json.dumps(e,sort_keys=True).encode()).digest() for e in json.load(gzip.open(root/'textures.json.gz'))]
    out={}
    for f in (root/'tiles/0').rglob('*.prbm.gz'):
        data=gzip.open(f).read()
        attr,groups,_=bm.attrs(data)
        parts=[]
        for t,start,num in groups:
            assert t!=0
            h=hashlib.sha256(tex[t])
            for key,(pos,width) in sorted(attr.items()):
                h.update(key.encode())
                h.update(data[pos+start*width:pos+(start+num)*width])
            parts.append(h.digest())
        out[f.relative_to(root).as_posix()]=hashlib.sha256(b''.join(sorted(parts))).hexdigest()
    return out
a=digest(p)
other=Path('test-neo-joined/web/maps/overworld')
b=digest(other)
assert a==b and len(a)==4, (a,b)

out={'verified':{s:counts[s]//3 for s in expected},'crafterFrames':inputs,'tankFrames':tanks,'tiles':a,'missing':counts[table[0]]}
Path('research').mkdir(exist_ok=True)
Path('research/joined.json').write_text(json.dumps(out,indent=2),'utf8')
print('Matching tiles:',len(a),'asserted sprites:',len(expected),'tank/crafter frames:',tanks,inputs)
