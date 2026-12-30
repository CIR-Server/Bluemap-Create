"""Optional BlueMap resources built from the installed CIR add-ons. No JAR code is run."""
from package_map import archive,out
import zipfile,json,os,io,re
from pathlib import Path
src=Path(os.environ['CIR_CLIENT'])/'mods'
mods={}
for p in sorted(src.glob('*.jar')):
    if 'create' not in p.name.lower() and 'copycat' not in p.name.lower() and 'twilightforest' not in p.name.lower():continue
    jar=zipfile.ZipFile(p)
    for ns in {n.split('/')[1] for n in jar.namelist() if n.startswith('assets/') and '/blockstates/' in n}:
        mods[ns]=jar
res={}
def paths(ns,folder):
    prefix='assets/'+ns+'/'+folder+'/'
    return [p[len(prefix):-5] for p in mods[ns].namelist() if p.startswith(prefix) and p.endswith('.json')]
def get(ns,k):
    return json.loads(mods[ns].read('assets/'+ns+'/'+k+'.json'))
def add(ns,k,data):
    key='assets/'+ns+'/'+k+'.json'
    assert key not in res,key
    res[key]=json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()
def replace(ns,k,m):
    add(ns,'blockstates/'+k,{'variants':{'':{'model':m}}})
def cube(ns,k,texture):
    model='compat/'+ns+'/'+k
    add('cir','models/block/'+model,{'parent':'minecraft:block/cube_all','textures':{'all':texture}})
    replace(ns,k,'cir:block/'+model)
ns='copycats'
models=set(paths(ns,'models/block/copycat_base'))
for k in paths(ns,'blockstates'):
    if get(ns,'blockstates/'+k).get('variants',{}).get('',{}).get('model')!='minecraft:block/air':continue
    typ=k.removeprefix('copycat_')
    if typ in ('ghost_block','beam','slab','stairs','block'):continue
    if typ.endswith('pressure_plate'):typ='pressure_plate'
    if typ.endswith('_button'):typ='button'
    typ={'iron_door':'door','iron_trapdoor':'trapdoor','wrapped_copycat':'block'}.get(typ,typ)
    if typ in models:replace(ns,k,'copycats:block/copycat_base/'+typ)
ns='createstockbridge'
for name in ['ae_bridge','ae_bridge_powered']:
    model=get(ns,'models/block/'+name)
    result={'elements':[],'textures':model['textures'].copy()}
    for child,part in model['children'].items():
        for key,val in part.get('textures',{}).items():result['textures'][child+'_'+key]=val
        for el in part.get('elements',[]):
            for side in el['faces'].values():
                ref=side['texture']
                if ref[1:] in part.get('textures',{}):side['texture']='#'+child+'_'+ref[1:]
            result['elements'].append(el)
    assert result['elements']
    add(ns,'models/block/'+name,result)
ns='create_enchantment_industry'
for typ in ('composer','enchanter','forger'):
    hat=get(ns,'models/block/blaze/'+typ+'_hat')
    def move(pt):return [a+b for a,b in zip(pt,[8,13,8])]
    for el in hat['elements']:
        for key in ['from','to']:el[key]=move(el[key])
        if 'rotation' in el:el['rotation']['origin']=move(el['rotation']['origin'])
    add('cir','models/block/compat/'+typ,hat)
for k in ('blaze_composer','blaze_enchanter','classic_blaze_enchanter','blaze_forger'):
    parts=[{'apply':{'model':'create:block/blaze_burner/block','renderer':'cir:mesh'}}]
    for state,val in get(ns,'blockstates/'+k)['variants'].items():
        props=dict(p.split('=') for p in state.split(','))
        mode={'seething':'super_active','kindled':'active','smouldering':'inert'}.get(props['blaze'],'idle')
        for m in ['create:block/blaze_burner/blaze/'+mode,'cir:block/compat/'+k.split('_')[-1]]:
            parts.append({'when':props,'apply':{'model':m,'y':val.get('y',0)}})
    add(ns,'blockstates/'+k,{'multipart':parts})
add('createaddition','blockstates/liquid_blaze_burner',{'variants':{'':{'model':'create:block/blaze_burner/block','renderer':'cir:mesh'}}})
cube('create_aeronautics_toolgun','portable_structure_printer','create_aeronautics_toolgun:item/portable_structure_container')
cube('createoreexcavation','io_block','create:block/brass_casing')
replace('createoreexcavation','kinetic_input','create:block/gearbox/block')
ns='createrailwaysnavigator'
clock=get(ns,'blockstates/train_station_clock')
for v in clock['variants'].values():v['renderer']='cir:mesh'
add(ns,'blockstates/train_station_clock',clock)
ns='createpropulsion'
for k in ['thruster','creative_thruster','ion_thruster']:
    state=get(ns,'blockstates/'+k)
    for s,v in state['variants'].items():
        if 'multi=true' in s:v['model']=state['variants'][s.replace('multi=true','multi=false')]['model']
    add(ns,'blockstates/'+k,state)
for k in ['turpentine','oxidizer']:cube(ns,k,'minecraft:block/water_still')
ns='create_flight_control'
add(ns,'models/block/attitude_hold_block_idle',{'parent':ns+':block/attitude_hold_block_idle_full'})
for k in ['smart_vector_thruster','creative_smart_vector_thruster','smart_vector_ion_thruster']:
    state=get(ns,'blockstates/'+k)
    for part in state['multipart']:
        if part['when'].get('cluster')=='member':continue
        part['apply']['model']=ns+':block/smart_vector_thruster_small_full'
    add(ns,'blockstates/'+k,state)
for k in paths(ns,'models/block'):
    if '/' in k:continue
    m=get(ns,'models/block/'+k)
    if '#missing' in str(m) and m.get('textures'):
        t=m['textures']
        t['missing']=t.get('particle',next(iter(t.values())))
        add(ns,'models/block/'+k,m)
ns='create_integrated_farming'
for k in paths(ns,'models/block'):
    if 'roost' not in k:continue
    m=get(ns,'models/block/'+k)
    # Optional mobs are supplied by third party mods. Show only the nest when absent.
    if any(':' in v and v.split(':')[0] not in [ns,'minecraft','create'] for v in m.get('textures',{}).values()):
        add(ns,'models/block/'+k,{'parent':ns+':block/roost'})
for ns in ['create_enchantment_industry','createaddition','createdieselgenerators','createpropulsion','create_things_and_misc','create_confectionery','create_dragons_plus']:
    blocks=set(paths(ns,'blockstates'))
    for k in paths(ns,'models/block'):
        if k not in blocks or k.endswith('burner'):continue
        model=get(ns,'models/block/'+k)
        t=model.get('textures',{}).get('particle','')
        if set(model)!={'textures'} or not t or not t.startswith(ns+':'):continue
        if 'still' not in t and 'stil' not in t:continue
        if 'assets/'+ns+'/textures/'+t.split(':')[1]+'.png' in mods[ns].namelist():cube(ns,k,t)
ns='twilightforest'
cli=zipfile.ZipFile('../bm57-cli.jar')
ext=zipfile.ZipFile(io.BytesIO(cli.read('de/bluecolored/bluemap/resourceExtensions.zip')))
for k in paths(ns,'blockstates'):
    if not k.endswith('_chest') or k=='skull_chest':continue
    typ=k.removesuffix('_chest').removesuffix('_trapped')
    wood={'dark':'darkwood','twilight_oak':'twilight'}.get(typ,typ)
    j=json.loads(ext.read('mc1_15/assets/minecraft/blockstates/chest.json'))
    done=set()
    for state,b in j['variants'].items():
        side=state.split('=')[1].split(',')[0]
        name='compat/'+k+'_'+side
        b['model']='cir:block/'+name
        if side not in done:
            parent='minecraft:entity/chest/chest'+('' if side=='single' else '_double_'+side)
            stem=('trapped'+('' if side=='single' else '_'+side)) if '_trapped_' in k else side
            path='entity/chest/'+wood+'/'+stem
            assert 'assets/'+ns+'/textures/'+path+'.png' in mods[ns].namelist(),path
            add('cir','models/block/'+name,{'parent':parent,'textures':{'chest':ns+':'+path}})
            done.add(side)
    add(ns,'blockstates/'+k,j)
# Closed containers use the supplied entity texture, without displaying player NBT.
for k,tex in [('keepsake_casket','keepsake_casket_0'),('skull_chest','skull_chest')]:
    faces={side:{'texture':'#skin','uv':[x/4 for x in rect]} for side,rect in {
        'up':[14,0,30,14],'down':[30,0,46,14],'north':[14,14,30,24],
        'east':[30,14,44,24],'south':[44,14,60,24],'west':[0,14,14,24]}.items()}
    add(ns,'models/block/'+k,{'textures':{'skin':ns+':entity/casket/'+tex,'particle':'minecraft:block/netherite_block'},
        'elements':[{'from':[0,0,1],'to':[16,12,15],'faces':faces}]})
res['pack.mcmeta']=json.dumps({'pack':{'pack_format':34,'description':'Bluemap Create | CIR optional add-on models'}}).encode()
archive(out/'cir-map-extensions.zip',res)
