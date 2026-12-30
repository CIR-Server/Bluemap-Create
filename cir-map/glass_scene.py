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
names=["minecraft:glass","minecraft:glass_pane","minecraft:tinted_glass","minecraft:white_stained_glass","minecraft:white_stained_glass_pane","minecraft:orange_stained_glass","minecraft:orange_stained_glass_pane","minecraft:magenta_stained_glass","minecraft:magenta_stained_glass_pane","minecraft:light_blue_stained_glass","minecraft:light_blue_stained_glass_pane","minecraft:yellow_stained_glass","minecraft:yellow_stained_glass_pane","minecraft:lime_stained_glass","minecraft:lime_stained_glass_pane","minecraft:pink_stained_glass","minecraft:pink_stained_glass_pane","minecraft:gray_stained_glass","minecraft:gray_stained_glass_pane","minecraft:light_gray_stained_glass","minecraft:light_gray_stained_glass_pane","minecraft:cyan_stained_glass","minecraft:cyan_stained_glass_pane","minecraft:purple_stained_glass","minecraft:purple_stained_glass_pane","minecraft:blue_stained_glass","minecraft:blue_stained_glass_pane","minecraft:brown_stained_glass","minecraft:brown_stained_glass_pane","minecraft:green_stained_glass","minecraft:green_stained_glass_pane","minecraft:red_stained_glass","minecraft:red_stained_glass_pane","minecraft:black_stained_glass","minecraft:black_stained_glass_pane","deeperdarker:soundproof_glass"]
def put(x,y,z,name,**kw):
    if name.endswith('_pane'):
        kw=dict(dict.fromkeys(['north','south','east','west','waterlogged'],False),**kw)
    part(x,y,z,name,**kw)
for index,name in enumerate(names):
    x=15+index%7*5; z=14+index//7*5
    for dx in range(3):
        for y in range(1,4):
            kw={'west':dx>0,'east':dx<2} if name.endswith('_pane') else {}
            put(x+dx,y,z,name,**kw)
for i in range(9):
    for j in range(6):
        if i in [2,5] and j==3:continue
        put(12+i,1,41+j,'minecraft:glass')
        part(12+i,0,41+j,'minecraft:yellow_concrete' if i%2 else 'minecraft:black_concrete')
for i in range(6):
    for j in range(1,5):
        put(23+i,j,44,'minecraft:'+('lime' if i<3 else 'blue')+'_stained_glass')
pane='minecraft:cyan_stained_glass_pane'
for j in [1,2,3]:
    put(33,j,44,pane,east=True,west=True,north=True,south=True)
    for dx,dz,d in [(1,0,'west'),(-1,0,'east'),(0,1,'north'),(0,-1,'south')]:
        put(33+dx,j,44+dz,pane,**{d:True})
put(37,1,44,'minecraft:glass_pane')
put(39,1,44,'minecraft:tinted_glass')
for i in range(3):
    for y in range(1,4):
        if i==0 and y==3:continue
        put(41+i,y,44,pane,west=i>0 and not (i==1 and y==3),east=i<2)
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
