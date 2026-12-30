"""Select opt-in renderers for existing model variants. Keep sprites in their owning JAR."""
from pathlib import Path
import re,json,struct,collections

def generate(data,mod):
    sprites=set()
    rules=set()
    def rule(*row):rules.add('\t'.join(map(str,row)))
    jars={}
    for name,pat in {
        'create':'create-1.21.1-6.0.10','createaddition':'createaddition-','createprism':'createprism-',
        'createdieselgenerators':'createdieselgenerators-','createdeco':'createdeco-','createpropulsion':'createpropulsion-',
        'createrailwaysnavigator':'createrailwaysnavigator-','ae2lt':'ae2lt-','advanced_ae':'AdvancedAE-','ae2':'ppliedenergistics2-',
        'extendedae':'ExtendedAE-','extendedae_plus':'extendedae_plus-','pigmeecraft':'pigmee-craft-',
        'neoecoae':'neoecoae-','twilightforest':'twilightforest-'
    }.items():
        try:jars[name]=mod('*'+pat+'*.jar')
        except StopIteration:continue
    try:
        import io,zipfile
        with mod('create-aeronautics-bundled-*.jar') as outer:
            jars['aeronautics']=zipfile.ZipFile(io.BytesIO(outer.read(next(k for k in outer.namelist() if k.startswith('META-INF/jarjar/dev.eriksonn.aeronautics') and k.endswith('.jar')))))
    except StopIteration:pass
    def put(k,j):
        data[k]=json.dumps(j,separators=(',',':')).encode()
    def get(name,path):
        path='assets/'+name+'/'+path+'.json'
        return json.loads(data[path] if path in data else jars[name].read(path))
    def tex(k):
        n,v=k.split(':');return 'assets/'+n+'/textures/'+v+'.png'
    def track(k):
        if k and k!='-':
            assert tex(k) in jars[k.split(':')[0]].NameToInfo,k
            sprites.add(k)
        return k
    def apply(j):
        arr=list(j.get('variants',{}).values())+[p['apply'] for p in j.get('multipart',[])]
        for a in arr:
            yield from (a if isinstance(a,list) else [a])
    def asparts(j):
        if 'multipart' in j:return j['multipart']
        return [dict({'apply':v},**({'when':dict(p.split('=') for p in t.split(','))} if t else {})) for t,v in j['variants'].items()]
    def blockkey(ns,b):return 'assets/'+ns+'/blockstates/'+b+'.json'
    def panel(name,group,style,*params):
        rule('panel',name,group,style,*params)
    def gauge(parts,ns,k):
        for ix,part in enumerate(k):
            m=get(ns,'models/block/'+part)
            for e in m['elements']:
                for f in e['faces'].values():f.pop('cullface',None)
            path='block/instrument/'+ns+'/'+part
            put('assets/cir/models/'+path+'.json',m)
            for y in range(0,360,90):parts.append({'apply':{'model':'cir:'+path,'renderer':'cir:surface','y':y}})
    def emit(ns,b,mode,table,instruments=()):
        nonlocal installed
        name=ns+':'+b
        if not table:return
        key=blockkey(ns,b)
        if key not in jars[ns].NameToInfo:return
        j=get(ns,'blockstates/'+b)
        touched=False
        for v in apply(j):
            if not v.get('renderer'):
                v['renderer']='cir:surface'
                touched=True
        if not touched:return
        if instruments:
            j={'multipart':asparts(j)}
            gauge(j['multipart'],ns,instruments)
        if mode=='input':
            j={'multipart':asparts(j)}
            for f,y in zip(['north','east','south','west'],range(0,360,90)):
                j['multipart'].append({'when':{'facing':f},'apply':{'model':'create:block/cogwheel_shaftless','x':90,'y':y}})
        put(key,j);rule('group',name,mode);installed+=1
        for src,dst,kind,*option in table:
            target=dst if ':' in dst else ns+':block/'+dst
            source=src if ':' in src else ns+':block/'+src
            if tex(source) not in jars[ns].NameToInfo or tex(target) not in jars[ns].NameToInfo:continue
            width={'omni':8,'rect':4,'distill':4,'oil':4,'roof':4,'pillar':4,'cross':4,'weather':4}.get(kind,2)
            rule('uv',name+(option[0] if option else ''),track(source),track(target),width,kind)
    def linked(*pairs):
        return [(k,k+'_connected',v) for k,v in pairs]
    installed=0
    def blocks(ns):
        return [Path(k).stem for k in jars[ns].namelist() if k.startswith('assets/'+ns+'/blockstates/') and k.endswith('.json')] if ns in jars else []
    for ns,b in [('create','mechanical_crafter'),('create','fluid_tank'),('create','creative_fluid_tank'),
                 ('createaddition','modular_accumulator'),('createdieselgenerators','bulk_fermenter'),
                 ('createdieselgenerators','distillation_tank_block_entity'),('createdieselgenerators','oil_barrel_block_entity'),
                 ('createpropulsion','platinum_fluid_tank_block_entity'),('createpropulsion','platinum_fluid_vessel_block_entity')]:
        rule('be',ns,b)
    for b in blocks('create'):
        cases=[]
        if b.endswith('_casing') or b in ('gearbox','encased_fluid_pipe') or b.startswith(('andesite_encased_','brass_encased_')):
            m='andesite' if b=='gearbox' else 'copper' if b=='encased_fluid_pipe' else re.split('_encased_|_casing',b)[0]
            cases=linked((m+'_casing','omni'))
            if m=='railway':cases+=linked(('railway_casing_side','omni'))
            if 'cogwheel' in b:cases+=linked((m+'_encased_cogwheel_side','gear'))
            emit('create',b,'shell:'+m,cases);continue
        if b.endswith(('_window','_window_pane')):
            base='palettes/'+b.removesuffix('_pane')
            if base.endswith('weathered_iron_window'):cases=[(base,base+'_'+str(i)+'_connected','weather','' if i==1 else '#'+str(i)) for i in range(1,5)]
            else:cases=linked((base,'rect' if 'industrial_iron' in base else 'v'))
        elif b.startswith('layered_'):cases=linked(('palettes/stone_types/layered/'+b[8:]+'_cut_layered','v'))
        elif b.endswith('_pillar'):
            cases=linked(('palettes/stone_types/cap/'+b[:-7]+'_cut_cap','omni'),('palettes/stone_types/pillar/'+b[:-7]+'_cut_pillar','pillar'))
        elif b.endswith(('_copper_tiles','_copper_shingles')) or b in ('copper_tiles','copper_shingles'):
            root='copper/'+b.removeprefix('waxed_')
            cases=[(root.rsplit('_',1)[0]+'_roof_top',root+'_top_connected','roof')]
        elif b.endswith('linear_chassis'):cases=linked((b+'_side','omni'),('linear_chassis_end','omni'),('linear_chassis_end_sticky','omni'))
        elif b in ('metal_girder','metal_girder_encased_shaft'):cases=linked(('girder_pole_side','v'))
        elif b.endswith('_scaffolding'):cases=linked(('scaffold/'+b[:-3],'h'),('scaffold/'+b[:-3]+'_inside','h'))
        elif b=='brass_tunnel':cases=linked(('tunnel/brass_tunnel_top','v'))
        if cases:emit('create',b,'plain',cases)
    emit('create','mechanical_crafter','input',linked(('brass_casing','omni'),('crafter_side','crafter')))
    for ns,blk in [('create','fluid_tank'),('create','creative_fluid_tank'),('createpropulsion','platinum_fluid_tank'),('createpropulsion','platinum_fluid_vessel')]:
        if ns not in jars:continue
        emit(ns,blk,'tank',linked(('creative_fluid_tank' if blk.startswith('creative') else 'fluid_tank','rect'),('fluid_tank_top','rect'),('fluid_tank_inner','rect'),('creative_casing','rect')),
             ['steam_engine/gauge','steam_engine/gauge_dial'] if blk=='fluid_tank' else [])
    if 'createaddition' in jars:
        emit('createaddition','modular_accumulator','tank',linked(('modular_accumulator/block','rect'),('modular_accumulator/block_top','rect')),['modular_accumulator/guage','modular_accumulator/dial'])
        emit('createaddition','copper_wire_casing','plain',linked(('copper_wire_casing/block','omni')))
    ns='createdieselgenerators'
    if ns in jars:
        rule('be',ns,'large_diesel_engine_tile_entity')
        emit(ns,'large_diesel_engine','engine',linked(('diesel_engine_big','cross')))
        root='distillation_tower/distillation_tank'
        emit(ns,'distillation_tank','tank',linked((root,'distill'),(root+'_top','rect'))+[(root,root+'_pipes_connected','rect','#pipe')],['distillation_tank/gauge'])
        emit(ns,'bulk_fermenter','tank',linked(('bulk_fermenter/top','rect'),('bulk_fermenter/side','rect')),['bulk_fermenter_gauge'])
        oil=linked(('oil_barrel/top','rect'),('oil_barrel/vertical/iron','oil'),('oil_barrel/sideways/iron','oil'))
        for f in jars[ns].namelist():
            if '/textures/block/oil_barrel/' in f and f.endswith('_connected.png') and '/top_' not in f:
                d=f.split('/textures/block/')[1][:-4]
                if d.endswith('iron_connected'):continue
                oil.append((d.rsplit('/',1)[0]+'/iron',d,'rect','#'+Path(d).stem.removesuffix('_connected')))
        emit(ns,'oil_barrel','tank',oil)
    for b in ('levitite','pearlescent_levitite'):
        if b in blocks('aeronautics'):emit('aeronautics',b,'plain',linked((b,'omni')))
    for b in blocks('createpropulsion'):
        if b.endswith('_casing') or b in ('wing','tempered_wing','symmetric_wing'):emit('createpropulsion',b,'plain',linked((b.removeprefix('symmetric_'),'omni')))
    for b in blocks('createprism'):
        if '_illumination_' in b:
            m=b.split('_illumination_')[0]
            emit('createprism',b,'shell:'+m+'_illumination',linked((m+'_illumination_casing','omni'),('encased_cogwheels/'+m+'_encased_cogwheel_side','gear')))
    for b in blocks('createdeco'):
        if b.endswith('_shipping_container'):
            color=b.removesuffix('_shipping_container')
            rule('be','createdeco','shipping_container_'+color)
            j=get('createdeco','blockstates/'+b)
            for v in apply(j):v['renderer']='cir:connected'
            put(blockkey('createdeco',b),j)
            for side in ('front','side','top','bottom'):
                for size in ('medium','large'):track('createdeco:block/palettes/shipping_containers/'+color+'/vault_'+side+'_'+size)
        elif b.endswith('_catwalk'):emit('createdeco',b,'plain',linked(('palettes/catwalks/'+b,'omni')))
        elif b.endswith(('_sheet_metal','_window','_window_pane','_plate_metal','_pipes')):
            metal='industrial_iron' if b.startswith('industrial_iron_') else b.split('_')[0]
            emit('createdeco',b,'plain',linked(*[('palettes/'+a+'/'+metal+'_'+v,'v') for a,v in [('sheet_metal','sheet_metal'),('windows','window'),('plate_metal','plate_metal'),('pipes','pipes')]]))
    for b in blocks('createrailwaysnavigator'):
        if b.startswith('advanced_display'):
            k='advanced_display_small' if b.endswith(('_small','_slab','_half_panel','_sloped')) else 'advanced_display'
            ty='k' if k.endswith('_small') else 'omni'
            emit('createrailwaysnavigator',b,'display',linked((k,ty),(k+'_border',ty)))
    from compat_models import supplement
    supplement(jars,get,put,apply)
    properties=json.loads(data['assets/cir/blockProperties.json'])
    for b in blocks('create'):
        if b.endswith('_window'):
            properties['create:'+b]={'occluding':False,'culling':False,'cullingIdentical':True}
    # A formed AE2 machine uses a baked model; tag just its baked variants.
    for ns in ['advanced_ae','ae2lt','extendedae','extendedae_plus','ae2','pigmeecraft','twilightforest','neoecoae']:
        for b in blocks(ns):
            key=blockkey(ns,b);name=ns+':'+b
            j=get(ns,'blockstates/'+b)
            changed=False
            for v in apply(j):
                k=v['model']
                if not k.startswith(ns+':'):continue
                path='models/'+k.split(':')[1]
                if ns=='ae2' and k=='ae2:block/crafting/monitor_formed':m={}
                elif 'assets/'+ns+'/'+path+'.json' in jars[ns].NameToInfo:m=get(ns,path)
                elif k=='advanced_ae:block/crafting/quantum_core_formed':m={}
                else:continue
                attrs=m.get('textures',{});loader=m.get('loader','')
                transparent=False
                if ns=='advanced_ae' and k.endswith('_formed') and ('/quantum_' in k or b=='data_entangler'):
                    group='qcase' if b=='quantum_structure' else 'qcpu'
                    transparent=group=='qcase'
                    root='advanced_ae:block/crafting/quantum_'+('structure' if transparent else 'internal')+'_'
                    panel(name,group,'quantum',*[track(root+s) for s in ['formed_face','formed_sides','powered_sides']+([] if transparent else ['powered_animation','powered_animation_tb'])])
                elif ns=='extendedae' and b=='assembler_matrix_glass':
                    root='extendedae:block/assembler_matrix/glass/'
                    panel(name,name,'quantum',*[track(root+s) for s in ('face_a','sides','sides','face_b','face_c')])
                    transparent=True
                elif ns=='extendedae_plus' and b=='super_assembler_matrix_frame':
                    panel(name,name,'matrix',*[track(ns+':block/matrix_frame_connections/'+s) for s in ('single_off','edge_off','corner_off','strip_off','interior','single_on','edge_on','corner_on','strip_on')])
                elif ns in ['ae2lt','pigmeecraft'] and loader.endswith(':connected_texture'):
                    transparent='glass' in b
                    group='cooling' if 'cooling_compatible' in m['connection'] else name
                    panel(name,group,'ctm',track(attrs['base']),track(attrs['ctm']),track(attrs.get('overlay','-')))
                elif ns=='ae2lt' and k.endswith('/multiblock_core_hidden') and b.endswith('_main_core'):
                    # Only the central core is visible in an assembled machine. Keep hidden internals hidden.
                    unformed=get(ns,'models/block/'+b)
                    img=next(t for t in unformed['textures'].values() if ':' in t)
                    panel(name,name,'core',track(img))
                elif ns=='twilightforest' and b=='coronation_carpet':
                    panel(name,name,'ctm',track(attrs['wool']),track(attrs['wool_ctm']),'-')
                    transparent=True
                elif ns=='twilightforest' and loader.endswith('connected_texture_block') and 'vanished' not in b:
                    panel(name,'castledoor' if 'door' in b else name,'ctm',track(attrs['overlay_texture']),track(attrs['overlay_connected']),'-',track(attrs.get('base_texture','-')))
                    transparent='glass' in b
                elif ns in ('ae2','extendedae_plus') and '/crafting/' in k and '_formed' in k:
                    base=k.split('_formed')[0]
                    core='ae2:block/crafting/unit_base' if b in ('crafting_unit','crafting_monitor') else ns+':block/crafting/light_base'
                    panel(name,'cpu','cpu',track(core),*[track('ae2:block/crafting/'+s) for s in ('ring_corner','ring_side_hor','ring_side_ver')],track(base+'_light' if tex(base+'_light') in jars[ns].NameToInfo else '-'),track('ae2:block/crafting/monitor_base' if b=='crafting_monitor' else '-'))
                elif ns=='ae2' and (b=='quartz_glass' or b=='quartz_vibrant_glass'):
                    root='ae2:block/glass/quartz_glass_'
                    panel(name,'quartz','quartz',*[track(root+s) for s in ['a','b','c','d']+[f'frame{num:04b}' for num in range(1,16)]])
                    transparent=True
                elif ns=='ae2' and b in ('quantum_link','quantum_ring') and '_formed' in k:
                    panel(name,'bridge','bridge',track('ae2:block/'+b),track('ae2:block/quantum_ring_light'),track('ae2:block/quantum_ring_light_corner'))
                    transparent=True
                elif ns=='ae2' and b=='spatial_pylon':
                    panel(name,name,'pylon',*[track('ae2:block/spatial_pylon/'+s) for s in ('base','base_spanned','base_end','dim','dim_spanned')])
                elif ns=='neoecoae' and loader=='neoforge:composite':
                    # BlueMap does not invoke NeoForge's composite loader.
                    pieces=[]
                    for child in m.get('children',{}).values():
                        if not isinstance(child,dict):continue
                        if child.get('parent','').startswith(ns+':'):
                            parent=get(ns,'models/'+child['parent'].split(':')[1])
                            child={**parent,**child,'textures':{**parent.get('textures',{}),**child.get('textures',{})}}
                        if 'elements' in child:pieces.append(child)
                    if pieces:
                        merged={'textures':{},'elements':[]}
                        for ix,ch in enumerate(pieces):
                            section='part'+str(ix)+'_'
                            def rename(t):return '#'+section+t[1:] if t.startswith('#') else t
                            merged['textures'].update({section+n:rename(t) for n,t in ch['textures'].items()})
                            for el in ch['elements']:
                                for face in el['faces'].values():face['texture']=rename(face['texture'])
                                merged['elements'].append(el)
                        put('assets/'+ns+'/'+path+'.json',merged)
                    continue
                else:continue
                if transparent:properties[name]={'occluding':False,'culling':False,'cullingIdentical':False}
                # Point at a neutral, valid particle model, avoiding the game's empty/loader-only JSON.
                v['renderer']='cir:panel';v['model']='create:block/belt/particle';changed=True
            if changed:put(key,j)
    for ns,parts in [('create',('panel','step')),('copycats',('beam','slab','stairs','block'))]:
        for part in parts:
            path=blockkey(ns,'copycat_'+part)
            put(path,{'variants':{'':{'model':ns+':block/copycat_base/'+part,'renderer':'cir:mimic'}}})
            properties[ns+':copycat_'+part]={'occluding':False,'culling':False,'cullingIdentical':False}
    import ae_parts
    ae_parts.install(jars,put,properties)
    put('assets/cir/blockProperties.json',properties)
    for i,k in enumerate(sorted(sprites)):
        # Ensure each source and target texture is indexed during BlueMap resource loading.
        nm='join_sheet_'+str(i)
        put('assets/cir/models/block/'+nm+'.json',{'parent':'minecraft:block/cube_all','textures':{'all':k}})
        put(blockkey('cir',nm),{'variants':{'':{'model':'cir:block/'+nm}}})
    data['cn/rit/cirmap/surface.tsv']=('\n'.join(sorted(rules))+'\n').encode()
    print('Surface rules',installed,'panels',sum(x.startswith('panel\t') for x in rules),'sprites',len(sprites))
