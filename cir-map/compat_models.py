"""Adapt loader-only model references to BlueMap static geometry, using only installed resources."""
import json,re

def supplement(jars,get,put,apply):
    for ns,jar in jars.items():
        if ns not in {'neoecoae','advanced_ae','extendedae','ae2','twilightforest','ae2lt','pigmeecraft'}:continue
        stem='assets/'+ns+'/'
        for k in jar.namelist():
            if not k.startswith(stem) or not k.endswith('.json'):continue
            path=k[len(stem):-5]
            b=path.split('/')[-1]
            if path.startswith('blockstates/'):
                j=get(ns,path)
                original=json.dumps(j)
                def boolean(o):
                    if isinstance(o,dict):return {k:boolean(v) for k,v in o.items()}
                    if isinstance(o,list):return list(map(boolean,o))
                    return str(o).lower() if isinstance(o,bool) else o
                for part in j.get('multipart',[]):
                    if 'when' in part:part['when']=boolean(part['when'])
                for v in apply(j):
                    if 'renderer' in v:continue
                    replacement={'ae2:drive':'drive/drive_base','extendedae:ex_drive':'extended_drive/extended_me_drive_base',
                                'neoecoae:eco_drive':'eco_drive_empty'}.get(ns+':'+b)
                    if replacement:
                        assert stem+'models/block/'+replacement+'.json' in jar.NameToInfo
                        v['model']=ns+':block/'+replacement
                if ns=='neoecoae' and b=='cryotheum_solution':
                    put(stem+'models/block/cryotheum_static.json',{'parent':'minecraft:block/cube_all','textures':{'all':'neoecoae:block/cryotheum_solution_still'}})
                    j={'variants':{'':{'model':'neoecoae:block/cryotheum_static'}}}
                if json.dumps(j)!=original:put(k,j)
                continue
            if not path.startswith('models/block/'):continue
            if ns=='neoecoae' and b!='cryotheum_solution':
                if b'/controller_formed/colored/' not in jar.read(k):continue
                j=get(ns,path)
                for tag,v in j.get('textures',{}).items():
                    if '/controller_formed/colored/' not in v:continue
                    folder=v.split('/colored/')[0]+'/controller_formed_light/'
                    j['textures'][tag]=folder+('dark' if 'dark' in v.split('/')[-1] else 'light')
                put(k,j)
            if (ns=='advanced_ae' and b in ('quantum_core','quantum_core_formed_on')) or (ns=='extendedae' and b in ('crystal_fixer','fishbig','mddyue')):
                j=get(ns,path);t=j['textures']
                t['missing']=t.get('base') or t.get('3' if ns=='extendedae' else '0') or t['particle']
                put(k,j)
            if ns=='twilightforest' and b in ('giant_leaves','giant_log','giant_cobblestone','giant_obsidian'):
                t=get(ns,path)['textures']
                put(k,{'parent':'minecraft:block/'+('cube_all' if 'all' in t else 'cube'),'textures':t})
            if ns=='twilightforest' and b.startswith('castle_rune_brick_'):
                j=get(ns,path)
                if not j.get('children'):continue
                r=j['children']['runes']
                r['textures']['brick']=j['children']['brick']['textures']['all']
                r['elements'].insert(0,{'from':[0,0,0],'to':[16,16,16],'faces':{side:{'texture':'#brick','cullface':side} for side in ('north','east','south','west','up','down')}})
                put(k,r)
