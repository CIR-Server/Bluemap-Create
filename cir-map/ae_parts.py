"""BlueMap-only variants. Geometry and textures resolve from the installed AE2 jar."""

def install(jars, put, properties):
    if 'ae2' not in jars: return
    ae=jars['ae2']
    keys=set()
    def variant(name, *models):
        assert name not in keys
        keys.add(name)
        rotations=[(0,0),(0,180),(0,90),(0,270),(90,0),(270,0)]
        # Each layer is a multipart entry, not a list of random alternatives.
        put('assets/cir/blockstates/ae_'+name+'.json',{'multipart':[
            {'when':{'facing':str(i)},'apply':{'model':m,'x':x,'y':y}}
            for i,(x,y) in enumerate(rotations) for m in models]})
    def model(name, data):
        put('assets/cir/models/block/ae/'+name+'.json',data)
        return 'cir:block/ae/'+name
    def native(name):
        assert 'assets/ae2/models/part/'+name+'.json' in ae.NameToInfo,name
        return 'ae2:part/'+name
    def cuboid(a,b,t,front=None,back=None):
        return {'from':a,'to':b,'faces':{d:{'texture':(front if d=='north' and front else back if d=='south' and back else t)}
                                          for d in ['up','down','north','south','east','west']}}
    def slab(k,t,front,back,depth=1):
        variant(k,model(k,{'textures':{'side':t,'face':front,'back':back,'particle':back},
                            'elements':[cuboid([0,0,0],[16,16,depth],'#side','#face','#back')]}))
    properties['ae2:cable_bus']={'occluding':False,'culling':False,'cullingIdentical':False}
    put('assets/ae2/blockstates/cable_bus.json',{'variants':{'':{
        'model':'ae2:part/cable/glass/center','renderer':'cir:ae_bus'}}})
    for kind,folder in [('glass','glass'),('covered','covered'),('smart','smart'),
                        ('covered_dense','dense_covered'),('smart_dense','dense_smart')]:
        for color in 'white orange magenta light_blue yellow lime pink gray light_gray cyan purple blue brown green red black fluix'.split():
            cable=color+'_'+kind+'_cable'
            assert 'assets/ae2/models/item/'+cable+'.json' in ae.NameToInfo
            base='ae2:part/cable/'+folder+'/'
            texture=base+('transparent' if color=='fluix' else color)
            for shape in ('center','straight','connection'):
                name=cable+'_'+shape
                tex={'base':texture,'particle':texture}
                if 'smart' in kind and shape!='center':tex['channels']=base+'channels_00'
                for t in tex.values():assert 'assets/ae2/textures/'+t.split(':')[1]+'.png' in ae.NameToInfo,t
                variant(name,model(name,{'parent':native('cable/'+folder+'/'+shape),'textures':tex}))
            # An attached part occupies the tip. Never push a cable through its face.
            for depth in (2,3,4,5):
                if 'dense' in kind or (kind!='glass' and depth==5):continue
                name=cable+'_to'+str(depth)
                variant(name,model(name,{'textures':{'base':texture,'particle':texture},
                    'elements':[cuboid([6,6,depth],[10,10,6],'#base')]}))
    for name in ('import_bus','export_bus','storage_bus','interface'):
        variant(name,native(name+'_base'),native(name+'_off'))
    for name in ('toggle_bus','inverted_toggle_bus'):
        variant(name,native(name+'_base'),native('toggle_bus_status_off'))
    for name in ('quartz_fiber','cable_anchor','energy_acceptor'):
        variant(name,native(name))
    variant('pattern_provider',native('pattern_provider_base'))
    variant('level_emitter',native('level_emitter_base_off'),native('level_emitter_status_off'))
    for typ in ('redstone','items','fluids','me','fe','light'):
        variant('p2p_'+typ,native('p2p/p2p_tunnel_'+typ),native('p2p/p2p_tunnel_status_off'))
    for name in ('terminal','crafting_terminal','pattern_access_terminal','pattern_encoding_terminal',
                 'storage_monitor','conversion_monitor'):
        variant(name,native('monitor_base' if 'monitor' in name else 'display_base'),native(name+'_off'))
    for name in ('annihilation_plane','formation_plane'):
        slab(name,'ae2:part/plane_sides','ae2:part/'+name,'ae2:part/transition_plane_back')
    variant('plane_mount',native('transition_plane_off'))
    for name,texture in {'framed_glass':'create:block/palettes/framed_glass','andesite_casing':'create:block/andesite_casing',
                         'brass_casing':'create:block/brass_casing','copper_casing':'create:block/copper_casing',
                         'railway_casing':'create:block/railway_casing',
                         **{m+g+'_casing':'createprism:block/'+m+g+'_casing' for m in ['andesite','brass'] for g in ['_glass','_clear_glass']}}.items():
        ns,path=texture.split(':')
        if ns in jars and 'assets/'+ns+'/textures/'+path+'.png' in jars[ns].NameToInfo:
            slab('cover_'+name,texture,texture,texture,1.9)
    print('AE2 multipart variants',len(keys))
