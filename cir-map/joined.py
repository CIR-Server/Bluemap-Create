"""Small, synthetic multipart scenes. Tests never read a real save."""
import fixture as f
from nbtlib import Compound,Int,IntArray,String,List,Byte
import collections
layout={}
def part(x,y,z,name,entity=None,**props):
    tag=Compound({'Name':String(name)})
    if props:tag['Properties']=Compound({k:String(str(v).lower()) for k,v in props.items()})
    if entity is not None:
        entity=Compound({'id':String(entity.pop('id',name)),'x':Int(x),'y':Int(64+y),'z':Int(z),**entity})
    assert (x,y,z) not in layout,(x,y,z)
    layout[x,y,z]=tag,entity
def grid(x,z,block,w=3,height=3,depth=1,**props):
    for i in range(w):
        for j in range(height):
            for k in range(depth):
                part(x+i,1+j,z+k,block,**props)
def machine(x,z,name,width=3,height=4,boiler=False):
    for ix in range(width):
        for y in range(height):
            for iz in range(width):
                args={}
                tag={}
                if name=='createdieselgenerators:distillation_tank':tag['id']=name+'_block_entity'
                if name!='createdieselgenerators:bulk_fermenter':
                    args={'top':y==height-1,'bottom':y==0}
                    if not name.startswith('createaddition'):
                        args['shape']='plain' if boiler or y in (0,height-1) or (ix!=1 and iz!=1) else 'window'
                if ix or iz or y:tag['Controller']=IntArray([x,65,z])
                else:
                    tag.update(Size=Int(width),Height=Int(height),Window=Byte(not boiler))
                    if boiler:tag['Boiler']=Compound({'Engines':Int(1),'Whistles':Int(0)})
                part(x+ix,1+y,z+iz,name,tag,**args)
for i,b in enumerate(['andesite','brass','copper','railway','refined_radiance','shadow_steel']):
    grid(11+i*4,11,'create:'+b+'_casing',depth=2)
for i,name in enumerate(['createaddition:copper_wire_casing','createpropulsion:platinum_casing','createprism:brass_illumination_casing']):
    grid(35+i*4,11,name,depth=2)
# Joined input on the left; independent column directly beside it. Cross a chunk edge.
for i in range(4):
    for y in range(3):
        data=List[Compound]([Compound({'X':Int(-i if i<3 else 0),'Y':Int(-y),'Z':Int(0)})])
        part(14+i,1+y,18,'create:mechanical_crafter',{'ConnectedInput':Compound({'Controller':Byte((i==0 or i==3) and not y),'Data':data})},facing='south',pointing='down')
machine(19,16,'create:fluid_tank')
machine(22,16,'create:fluid_tank',boiler=True)
part(23,3,19,'create:steam_engine',face='wall',facing='south',waterlogged=False)
machine(27,16,'createaddition:modular_accumulator')
machine(31,16,'createdieselgenerators:bulk_fermenter')
machine(35,16,'createdieselgenerators:distillation_tank',height=6)
machine(40,16,'create:creative_fluid_tank')
# Quantum computer, two kinds of connected components and a free-standing unformed unit.
for i in range(5):
    for j in range(5):
        for k in range(5):
            case=0 in (i,j,k) or 4 in (i,j,k)
            name='quantum_structure' if case else ('quantum_core' if (i,j,k)==(2,2,2) else ['quantum_unit','quantum_accelerator','quantum_storage_128'][(i+j+k)%3])
            part(12+i,1+j,25+k,'advanced_ae:'+name,formed=True,multiblocked=True,powered=True)
grid(17,29,'advanced_ae:quantum_unit',1,1,formed=False,powered=False)
for offset,key in [(20,'tianshu_supercomputer'),(29,'matter_warping_matrix')]:
    for i in range(7):
        for j in range(5):
            for k in range(5):
                if i in (0,6) or j in (0,4) or k in (0,4):
                    suf='glass' if i not in (0,6) and j not in (0,4) else 'constraint_frame' if key.startswith('matter') and i in (0,6) else 'casing'
                    part(offset+i,1+j,25+k,'ae2lt:'+key+'_'+suf,formed=True)
    part(offset+3,3,27,'ae2lt:'+('tianshu' if offset==20 else key)+'_quantum_main_core',formed=True)
    grid(offset+7,29,'ae2lt:'+key+'_casing',1,2,formed=False)
grid(38,29,'ae2lt:phase_change_cooling_unit',2,3,formed=True)
grid(40,29,'ae2lt:closed_loop_seed_storage',1,3,formed=True)
grid(41,29,'ae2lt:closed_loop_pattern_storage',1,3,formed=True)
for i,b in enumerate(['ae2:1k_crafting_storage','ae2:crafting_accelerator','extendedae_plus:16x_crafting_accelerator']):
    grid(12+i,36,b,1,3,2,formed=True,powered=True)
for i,b in enumerate(['ae2:quartz_glass','extendedae:assembler_matrix_glass','extendedae_plus:super_assembler_matrix_frame','pigmeecraft:blue_pigmee_building_panel','twilightforest:arctic_fur_block','create:oak_window','create:industrial_iron_window','create:layered_andesite']):
    grid(16+i*4,36,b,powered=True)
for x in range(24,27):
    for y in range(3):
        for z in range(43,48):
            part(x,y+1,z,'createdeco:red_shipping_container',{'id':'createdeco:shipping_container_red','Controller':IntArray([24,65,43])},large=True,axis='z')
for i,b in enumerate(['aeronautics:levitite','aeronautics:pearlescent_levitite','create:weathered_iron_window']):
    grid(11+4*i,44,b)
for i in range(3):
    for j in range(3):part(29+i,1,45+j,'twilightforest:coronation_carpet')
for i in range(4):
    part(35+i,1,45,'createdieselgenerators:large_diesel_engine',{'id':'createdieselgenerators:large_diesel_engine_tile_entity','Controller':IntArray([35,65,45])},facing='south',pipe=False,powered=False)
def content(cx,cz):
    pal=[Compound({'Name':String('minecraft:air')}),Compound({'Name':String('minecraft:smooth_stone')})]
    blocks=[1]*256+[0]*3840;bes=[]
    for (x,y,z),(tag,entity) in layout.items():
        if x//16!=cx or z//16!=cz:continue
        if tag not in pal:pal.append(tag)
        blocks[x%16+(z%16)*16+y*256]=pal.index(tag)
        if entity is not None:bes.append(entity)
    return blocks,pal,bes
f.initial=content
f.scene()
print('Test rig:',len(layout),'blocks')
