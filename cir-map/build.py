"""Build only BlueMap resources. Existing resource and model references resolve from installed mods."""
import sys,os,io,zipfile,json,shutil,hashlib,re
from pathlib import Path
here=Path(__file__).resolve().parent
os.chdir(here)
client=Path(os.environ['CIR_CLIENT'])
src=client/'mods'
def mod(glob):
    return zipfile.ZipFile(next(src.glob(glob)))
c=mod('create-1.21.1-6.0.10.jar')
p=mod('*createprism*.jar')
cli=zipfile.ZipFile('../bm57-cli.jar')
ext=zipfile.ZipFile(io.BytesIO(cli.read('de/bluecolored/bluemap/resourceExtensions.zip')))
content={}
def add(k,v):
    assert k not in content,k
    content[k]=json.dumps(v,ensure_ascii=False,separators=(',',':')).encode() if not isinstance(v,bytes) else v
def block(ns,k,m):
    add('assets/'+ns+'/blockstates/'+k+'.json',{'variants':{'':{'model':m}}})
def model(k,m):
    add('assets/cir/models/block/'+k+'.json',m)
def cube(k,texture):
    model(k,{'parent':'minecraft:block/cube_all','textures':{'all':texture}})
def box(a,b,t='#tex'):
    return {'from':a,'to':b,'faces':{f:{'texture':t} for f in ['up','down','north','south','west','east']}}
add('bluemap.addon.json',{'id':'BluemapCreate','version':'1.0.0','entrypoint':'cn.rit.cirmap.CirConnected'})
add('pack.mcmeta',{'pack':{'pack_format':34,'description':'CIR BlueMap 5.7 • Create CT and static models'}})
for f in Path('classes-r1').rglob('*.class'):add(f.relative_to('classes-r1').as_posix(),f.read_bytes())
assert 'cn/rit/cirmap/CirConnected.class' in content
glass=['framed_glass','horizontal_framed_glass','vertical_framed_glass']
casings=[Path(n).stem for n in p.namelist() if '/blockstates/' in n and n.endswith('glass_casing.json')]
for jar,ns,ids in [(c,'create',glass+['item_vault']),(p,'createprism',casings)]:
    for name in ids:
        key='assets/'+ns+'/blockstates/'+name+'.json'
        j=json.loads(jar.read(key))
        for v in j['variants'].values():v['renderer']='cir:connected'
        add(key,j)
        if name in glass or name in casings:
            # Keep CT sprites part of the normal texture gallery across reloads.
            tex=('create:block/palettes/' if ns=='create' else 'createprism:block/')+name+'_connected'
            assert 'assets/'+ns+'/textures/'+tex.split(':')[1]+'.png' in jar.namelist()
            cube('sheet_'+name,tex);block('cir','sheet_'+name,'cir:block/sheet_'+name)
for side in ['side','top','bottom','front']:
    for size in ['medium','large']:
        name='vault_'+side+'_'+size
        cube(name,'create:block/vault/'+name);block('cir',name,'cir:block/'+name)
# Keep only JSON models and blockstates from Uiniel's MIT-licensed Create geometry. No external scripts.
u=zipfile.ZipFile('uiniel-resources.zip')
assert hashlib.sha256(Path(u.filename).read_bytes()).hexdigest()=='64454bb257fa7e39aa96d5cd73a507322c332a5512ea3e977661e50c91c7a824'
add('LICENSE-Uiniel.txt',u.read(next(i for i in u.namelist() if i.endswith('/LICENSE'))))
for n in u.namelist():
    if '/assets/' not in n or not n.endswith('.json'):continue
    key='assets/'+n.split('/assets/')[1]
    if not re.fullmatch(r'assets/(create|bluemap_create)/(blockstates|models/block)/[a-z0-9_/]+\.json',key):continue
    if 'blockstates/' in key and (key not in c.namelist() or Path(n).stem not in {
        'belt','clutch','encased_chain_drive','gearbox','gearshift','deployer','hand_crank',
        'mechanical_drill','mechanical_pump','mechanical_press','mechanical_saw','millstone',
        'mechanical_bearing','encased_fan','windmill_bearing','speedometer','stressometer',
        'andesite_funnel','brass_funnel','andesite_belt_funnel','brass_belt_funnel',
        'weighted_ejector','portable_storage_interface','adjustable_chain_gearshift'}): continue
    add(key,json.loads(u.read(n).replace(b'bluemap_create:block/belt_casing/sideways_',b'create:block/belt_casing/sideways_')))
# Transparent glass must not hide terrain or darken the faces directly under it.
props={'create:'+k:{'occluding':False,'culling':False,'cullingIdentical':True} for k in glass}
for k in p.namelist():
    if '/blockstates/' in k and (k.endswith('glass_casing.json') or '_glass_encased_' in k):
        props['createprism:'+Path(k).stem]={'occluding':False,'culling':False,'cullingIdentical':True}
# Always on. Use the installed vanilla textures, without embedding a resource pack or loading Fusion.
dyes='white orange magenta light_blue yellow lime pink gray light_gray cyan purple blue brown green red black'.split()
for base in ['glass','tinted_glass']+[d+'_stained_glass' for d in dyes]:
    for pane in ([False] if base=='tinted_glass' else [False,True]):
        name=base+('_pane' if pane else '')
        props['minecraft:'+name]={'occluding':False,'culling':False,'cullingIdentical':not pane}
        variant={'model':'minecraft:block/'+name+('_post' if pane else ''),'renderer':'cir:glass'}
        add('assets/minecraft/blockstates/'+name+'.json',{'variants':{'':variant}})
props['deeperdarker:soundproof_glass']={'occluding':False,'culling':False,'cullingIdentical':True}
add('assets/deeperdarker/blockstates/soundproof_glass.json',{'variants':{'':{
    'model':'deeperdarker:block/soundproof_glass','renderer':'cir:glass'}}})
add('assets/cir/blockProperties.json',props)
for typ in ['honey','chocolate']:
    model(typ,{'parent':'minecraft:block/cube_all','textures':{'all':'create:fluid/'+typ+'_still'}})
    block('create',typ,'cir:block/'+typ)
for name in ['panel','step']:
    block('create','copycat_'+name,'create:block/copycat_base/'+name)
# Shaft and cogwheel are already in Create's ordinary models. Encased versions require a rotor.
for jar,ns in [(p,'createprism'),(c,'create')]:
    for n in jar.namelist():
        if '/blockstates/' not in n or not re.search(r'_(?:clear_)?(?:glass_)?encased_(?:large_)?(?:shaft|cogwheel)\.json$',n):continue
        j=json.loads(jar.read(n)); base=j.get('variants',{})
        if not base or not all('axis=' in k for k in base):continue
        parts=[{'when':dict(q.split('=') for q in k.split(',')),'apply':v} for k,v in base.items()]
        kind='shaft' if n.endswith('_shaft.json') else ('large_cogwheel' if 'large_' in n else 'cogwheel')
        if jar==p and '_glass_encased_' in n:
            for part in parts:
                a=part['apply']
                basekey=a['model'].split(':')[1]
                dst='assets/cir/models/'+basekey+'.json'
                if dst not in content:
                    data=json.loads(p.read('assets/createprism/models/'+basekey+'.json'))
                    parent=json.loads(p.read('assets/createprism/models/'+data.pop('parent').split(':')[1]+'.json'))
                    for el in parent['elements']:
                        el['faces']={d:f for d,f in el['faces'].items() if f['texture']!='#casing'}
                    data['elements']=[e for e in parent['elements'] if e['faces']]
                    data['textures']['particle']=data['textures']['casing']
                    add(dst,data)
                a['model']='cir:'+basekey
            parts.append({'apply':{'model':'create:block/belt/particle','renderer':'cir:connected'}})
        if kind!='shaft':
            for ax,pair in [('x',[(0,90),(0,270)]),('y',[(90,0),(270,0)]),('z',[(0,180),(0,0)])]:
                for part,(x,y) in zip(['bottom_shaft','top_shaft'],pair):
                    parts.append({'when':{'axis':ax,part:'true'},'apply':{'model':'create:block/shaft_half','x':x,'y':y}})
        for axis,v in json.loads(c.read(f'assets/create/blockstates/{kind}.json'))['variants'].items():
            opts={'axis':axis[-1]}
            if kind!='shaft':v['model']+='_shaftless'
            parts.append({'when':opts,'apply':v})
        add(n,{'multipart':parts})
for kind in ['copper_glass_encased_fluid_pipe','copper_clear_glass_encased_fluid_pipe']:
    key='assets/createprism/blockstates/'+kind+'.json'
    j=json.loads(p.read(key))
    for part in j['multipart']:
        if part['apply']['model'].endswith('/'+kind):part['apply']={'model':'create:block/belt/particle','renderer':'cir:connected'}
    add(key,j)

# Convert the exact OBJ triangles used by this Create JAR, including the slope and angled crossings.
import struct
def applications(j):
    for v in list(j.get('variants',{}).values())+[x['apply'] for x in j.get('multipart',[])]:
        yield from v if isinstance(v,list) else [v]
def modeldata(k):
    j=json.loads(c.read('assets/create/models/'+k+'.json'))
    if j.get('parent','').startswith('create:'):
        parent=modeldata(j['parent'].split(':')[1])
        for field in ('loader','model','flip_v','children'):
            if field not in j and field in parent:j[field]=parent[field]
        j['textures']={**parent.get('textures',{}),**j.get('textures',{})}
    return j
def flatten(key,model):
    out={'textures':model.get('textures',{}),'elements':[]}
    for part,child in model['children'].items():
        for t,path in child.get('textures',{}).items():out['textures'][part+'_'+t]=path
        for boxdata in child.get('elements',[]):
            for face in boxdata['faces'].values():
                t=face['texture']
                if t[1:] in child.get('textures',{}):face['texture']='#'+part+'_'+t[1:]
            out['elements'].append(boxdata)
    assert out['elements'];add('assets/create/models/'+key+'.json',out)
meshes={};material_ids={};flattened=set()
def mesh(k,srcmodel,jar=c):
    if k in meshes:return
    textures=srcmodel['textures']
    obj='assets/'+srcmodel['model'].replace(':','/')
    commands=jar.read(obj).decode().splitlines()
    mtl=next(l.split()[1] for l in commands if l.startswith('mtllib '))
    mat={};verts=[];uv=[];tri=[]
    for line in jar.read(obj.rsplit('/',1)[0]+'/'+mtl).decode().splitlines():
        if line.startswith('newmtl '):name=line.split()[1]
        if line.startswith('map_Kd '):
            tex=textures[line.split('#')[-1].strip()]
            if ':' not in tex:tex='minecraft:'+tex
            mat[name]=material_ids.setdefault(tex,len(material_ids))
    for line in commands:
        items=line.split()
        if not items:continue
        a,*items=items
        if a=='v':verts.append(list(map(float,items[:3])))
        elif a=='vt':
            v,w=map(float,items[:2]);uv.append([v,1-w if srcmodel.get('flip_v',False) else w])
        elif a=='usemtl':selected=mat[items[0]]
        elif a=='f':
            face=[]
            for ix in items:
                i,j=map(int,ix.split('/')[:2]);assert i>0 and j>0
                face.append(verts[i-1]+uv[j-1])
            assert selected<255
            for i in range(1,len(face)-1):tri.append(struct.pack('>B15f',selected,*(face[0]+face[i]+face[i+1])))
    assert tri
    meshes[k]=struct.pack('>H',len(k))+k.encode()+struct.pack('>H',len(tri))+b''.join(tri)
for statepath in c.namelist():
    if not (statepath.startswith('assets/create/blockstates/') and statepath.endswith('.json')):continue
    state=json.loads(content[statepath]) if statepath in content else json.loads(c.read(statepath))
    changed=False
    for var in applications(state):
        if not var.get('model','').startswith('create:'):continue
        k=var['model'].split(':')[1]
        if k=='block/water_wheel/block':
            k='block/water_wheel/wheel';var['model']='create:'+k;changed=True
        if k=='block/factory_gauge/block':
            var['model']='create:block/factory_gauge/panel';changed=True;continue
        if 'assets/create/models/'+k+'.json' not in c.namelist():continue
        sm=modeldata(k)
        if sm.get('loader')=='neoforge:composite' and k not in flattened:
            flatten(k,sm);flattened.add(k)
        if sm.get('loader')!='neoforge:obj':continue
        var['renderer']='cir:mesh'
        mesh(k,sm);changed=True
    if changed:
        content.pop(statepath,None);add(statepath,state)
for component in ['tie','segment_left','segment_right']:
    k='block/track/'+component
    mesh(k,modeldata(k))
key='assets/create/blockstates/track.json'
states=json.loads(content[key])
for state,v in states['variants'].items():
    if 'turn=true' in state:v['renderer']='cir:mesh'
content[key]=json.dumps(states,separators=(',',':')).encode()
# Optional station-clock mesh. Activates only when the extensions pack supplies the state.
clock=mod('*createrailwaysnavigator*.jar')
for component in ['train_station_clock','double_train_station_clock']:
    k='block/'+component
    mesh(k,json.loads(clock.read('assets/createrailwaysnavigator/models/'+k+'.json')),clock)
def utf(x):return struct.pack('>H',len(x))+x.encode('ascii')
for mat,i in material_ids.items():
    cube('material_'+str(i),mat);block('cir','material_'+str(i),'cir:block/material_'+str(i))
add('cn/rit/cirmap/models.bin',bytes([len(material_ids)])+b''.join(utf(x) for x in material_ids)+bytes([len(meshes)])+b''.join(meshes.values()))
print('OBJ',len(meshes),'composite',len(flattened),'materials',len(material_ids))

# Use a static, built-in Steve even for wall heads. No skin lookups.
for typ in ['player_head','player_wall_head']:
    key='assets/minecraft/blockstates/'+typ+'.json'
    j=json.loads(ext.read(key))
    for v in j['variants'].values():v['model']='cir:block/'+typ
    add(key,j)
    model(typ,{'parent':'minecraft:entity/'+('wall_' if 'wall' in typ else '')+'skull_64',
               'textures':{'entity':'minecraft:entity/player/wide/steve'}})
# Mod Java block entity models and missing texture variables on generated faces.
for wall in ('','wall_'):
    j=json.loads(ext.read('assets/minecraft/blockstates/oak_'+wall+'sign.json'))
    for v in j['variants'].values():v['model']='cir:block/'+wall+'sign'
    model(wall+'sign',{'parent':'minecraft:entity/signs/'+wall+'sign','textures':{'sign':'twilightforest:entity/signs/twilight_oak'}})
    for wood in ('twilight','twilight_oak'): add('assets/twilightforest/blockstates/'+wood+'_'+wall+'sign.json',j)
model('firefly',{'textures':{'tex':'twilightforest:block/firefly','light':'minecraft:block/glowstone'},
    'elements':[box([6,5,12],[10,11,16]),box([6.5,5,11.9],[9.5,7,12],'#light')]})
add('assets/twilightforest/blockstates/firefly.json',{'variants':{'facing='+k:{'model':'cir:block/firefly','x':x,'y':y} for k,x,y in [('north',0,0),('east',0,90),('south',0,180),('west',0,270),('up',270,0),('down',90,0)]}})
for glob,pat,tex in [('*ppliedenergistics2-*.jar','quartz_fixture','quartz'),('*dvancedAE-*.jar','reaction_chamber','5'),
                      ('*xtendedAE-*.jar','crystal_assembler','side'),('*xtendedAE-*.jar','circuit_cutter','base')]:
    j=mod(glob)
    for n in j.namelist():
        if not (('/models/block/'+pat) in n and n.endswith('.json') and b'#missing' in j.read(n)):continue
        data=json.loads(j.read(n));t=data['textures'];t['missing']=t.get(tex,t['particle'])
        add(n,data)
for typ in ('blockstates','models/block','textures/block'):
    key='assets/kubejs/'+typ+'/superblock.'+('png' if typ=='textures/block' else 'json')
    if not (client/'kubejs'/key).is_file():continue
    data=(client/'kubejs'/key).read_bytes()
    if typ=='models/block':
        data=json.loads(data);data.pop('parent',None)
    add(key,data)
model('cicada',{'textures':{'tex':'twilightforest:block/cicada'},'elements':[box([5,4,12],[11,12,16])]})
add('assets/twilightforest/blockstates/cicada.json',json.loads(content['assets/twilightforest/blockstates/firefly.json'].replace(b'cir:block/firefly',b'cir:block/cicada')))
cei=mod('*nchantment*ndustry*.jar');key='assets/create_enchantment_industry/models/block/brass_bookshelf.json'
book=json.loads(cei.read(key));book['textures']['missing']=book['textures']['0'];add(key,book)
block('netmusic','music_player','minecraft:block/jukebox')
model('laser_pointer',{'textures':{'tex':'minecraft:block/iron_block','red':'minecraft:block/redstone_block'},
  'elements':[box([3,0,3],[13,4,13]),box([6,4,6],[10,10,10]),box([6,10,6],[10,11,10],'#red')]})
block('simulated','laser_pointer','cir:block/laser_pointer')
deco=mod('*createdeco-2.1.3.jar')
deco_key='assets/createdeco/models/block/catwalk_bottom.json'
add(deco_key,json.loads(deco.read(deco_key).replace(b'"east:"',b'"east"')))
add('icon.png',Path('bluemap-create.png').read_bytes())
for wood in ('twilight_oak','canopy','dark','mining','sorting','transformation','time','mangrove'):
    for suffix in ('sign','wall_sign','hanging_sign','wall_hanging_sign'):
        b=wood+'_'+suffix
        key='assets/twilightforest/blockstates/'+b+'.json'
        if key in content:continue
        j=json.loads(ext.read('assets/minecraft/blockstates/oak_'+suffix+'.json'))
        for v in j['variants'].values():v['model']='cir:block/tf/'+b
        t='twilightforest:entity/signs/'+('hanging/' if 'hanging' in suffix else '')+wood
        # 5.7 has a dangling reference to entity/signs/hanging_sign.
        parent='wall_hanging_sign' if suffix=='hanging_sign' else suffix
        model('tf/'+b,{'parent':'minecraft:entity/signs/'+parent,'textures':{'wood' if 'hanging' in suffix else 'sign':t}})
        add(key,j)
# Unused ore registrations can outlive their models. Keep the original local sprite.
for host in ('sculk_stone','gloomslate'):
    for metal in ('lead','tin','osmium','uranium','fluorite'):
        name=host+'_'+metal+'_ore'
        srcasset=client/'kubejs/assets/kubejs'
        if not (srcasset/('textures/block/'+name+'.png')).is_file() or (srcasset/('models/block/'+name+'.json')).is_file():continue
        add('assets/kubejs/models/block/'+name+'.json',{'parent':'minecraft:block/cube_all','textures':{'all':'kubejs:block/'+name}})
# The stock blockstate points only to the plinth. The moving pieces are model references.
add('assets/create/blockstates/package_frogport.json',{'multipart':[
    {'apply':{'model':'create:block/package_frogport/block'}},
    *[{'apply':{'model':'create:block/package_frogport/'+part,'renderer':'cir:frogport'}}
      for part in ('body','head','head_goggles')]]})
from connected import generate
generate(content,mod)
with zipfile.ZipFile('cir-visuals-5.7.jar','w',compression=zipfile.ZIP_DEFLATED) as dst:
    for k,v in sorted(content.items()):dst.writestr(k,v)
print('Resources:',len(content), 'CT casings:',len(casings),'Belt:', 'assets/create/blockstates/belt.json' in content)
