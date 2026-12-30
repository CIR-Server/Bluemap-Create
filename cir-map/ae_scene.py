"""Synthetic regression world with all dyes, size classes and six orientations."""
import fixture as fx
from nbtlib import Compound,String,Int
from pathlib import Path
import json
assert fx.suite=='ae'
blocks={}
def bus(x,y,z,wire='orange_covered_cable',**sides):
    if wire:sides['cable']=wire
    blocks[x,y,z]={k:('ae2:'+v if ':' not in v else v) for k,v in sides.items()}
for i,c in enumerate('white orange magenta light_blue yellow lime pink gray light_gray cyan purple blue brown green red black fluix'.split()):
    for k,t in enumerate(('glass','covered','smart','covered_dense','smart_dense')):
        for x in range(6):
            bus(10+k*11+x,4,5+i*2,c+'_'+t+'_cable')
for i,face in enumerate(('north','south','east','west','down','up')):
    for k,name in enumerate(('import_bus','export_bus','storage_bus','annihilation_plane','formation_plane','me_p2p_tunnel',
                             'redstone_p2p_tunnel','cable_interface','cable_pattern_provider','level_emitter','crafting_terminal',
                             'toggle_bus','quartz_fiber','extendedae:ex_import_bus_part','energy_acceptor','conversion_monitor')):
        bus(4+4*k,5,42+4*i,**{face:name})
for x in range(25,39):bus(x,4,65,'red_covered_cable' if x<34 else 'blue_covered_cable')
for x in range(29,39):bus(x,4,64,"yellow_smart_cable")
bus(51,4,65,None,up='import_bus',south='export_bus',west='storage_bus')
bus(55,4,65,'fluix_glass_cable',north='annihilation_plane',south='formation_plane',up='level_emitter')
bus(58,4,65,'pink_covered_cable',facadeUp='createprism:brass_clear_glass_casing')
bus(61,4,65,'pink_covered_cable',facadeSouth='create:andesite_casing')
bus(8,7,64,'orange_smart_cable',east='export_bus',facadeEast='create:andesite_casing')
bus(12,7,64,'white_covered_cable',facadeUp='minecraft:gold_block',facadeDown='minecraft:iron_block')
def scene(cx,cz):
    pal=[Compound({'Name':String(s)}) for s in ('minecraft:air','minecraft:white_concrete','ae2:cable_bus')]
    seq=[1]*256+[0]*(4096-256)
    entities=[]
    for (x,y,z),parts in blocks.items():
        if x//16!=cx or z//16!=cz:continue
        seq[(x%16)+(z%16)*16+y*256]=2
        be=Compound({'id':String('ae2:cable_bus'),'x':Int(x),'y':Int(64+y),'z':Int(z)})
        for face,name in parts.items():
            be[face]=Compound({'Name' if face.startswith('facade') else 'id':String(name)})
        entities.append(be)
    return seq,pal,entities
fx.initial=scene
fx.scene()
Path('ae_cases.json').write_text(json.dumps([[x,y+64,z,parts] for (x,y,z),parts in blocks.items()]))
