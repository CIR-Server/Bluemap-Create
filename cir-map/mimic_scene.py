"""All stair shapes plus partial blocks crossing the x=34 tile edge."""
import fixture as fx
from nbtlib import Compound,String,Int,Byte
assert fx.suite=='mimic'
def scene(cx,cz):
    pal=[Compound({'Name':String(s)}) for s in ('minecraft:air','minecraft:white_concrete')]
    seq=[1]*256+[0]*(4096-256)
    entities=[]
    def put(x,z,block,props,ct=1):
        if x//16!=cx or z//16!=cz:return
        state=Compound({'Name':String(block),'Properties':Compound({k:String(v) for k,v in props.items()})})
        if state not in pal:pal.append(state)
        seq[x%16+(z%16)*16+4*256]=pal.index(state)
        bus=block=='ae2:cable_bus'
        be=Compound({'id':String(block if bus else block.split(':')[0]+':copycat'),
            'x':Int(x),'y':Int(68),'z':Int(z),'EnableCT':Byte(ct)})
        be['facadeUp' if bus else 'Material']=Compound({'Name':String('create:brass_casing')})
        if bus:be['cable']=Compound({'id':String('ae2:orange_covered_cable')})
        entities.append(be)
    for i,f in enumerate(('north','east','south','west')):
        for j,shape in enumerate(('outer_left','outer_right','straight','inner_left','inner_right')):
            for h,half in enumerate(('bottom','top')):
                put(5+3*j,5+3*i+h*15,'copycats:copycat_stairs',dict(facing=f,shape=shape,half=half,waterlogged='false'))
    for x in (33,34):
        for z in (5,6,7):put(x,z,'create:copycat_panel',dict(facing='up'))
        put(x,10,'ae2:cable_bus',{})
        put(x,13,'create:copycat_panel',dict(facing='up'),int(x==33))
    for i,axis in enumerate("xyz"):
        for j in range(3):
            x,z=22+4*i,18
            if x//16!=cx or z//16!=cz:continue
            st=Compound({'Name':String('create:brass_encased_cogwheel'),'Properties':Compound({
                'axis':String(axis),'bottom_shaft':String('false'),'top_shaft':String('false')})})
            if st not in pal:pal.append(st)
            seq[x%16+(z%16)*16+(4+j)*256]=pal.index(st)
    from nbtlib import Float, IntArray
    for j,yaw in enumerate((0,90,180,270,-11.25,112.5)):
        x,z=23+3*j,23
        if x//16!=cx or z//16!=cz:continue
        put(x,z,'create:package_frogport',{})
        entities[-1]=Compound({'id':String('create:package_frogport'),'x':Int(x),'y':Int(68),'z':Int(z),
                              'PlacedYaw':Float(yaw),'Goggles':Byte(j==3)})
        if j>=4:entities[-1]['Target']=Compound({'type':String('create:chain_conveyor'),
            'relative_pos':IntArray([-2,2,0 if j==4 else -3]),'chain_pos':Float(135 if j==4 else 0)})
    return seq,pal,entities
fx.initial=scene
fx.scene()
