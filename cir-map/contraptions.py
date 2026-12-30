"""Convert selected Create entity chunks to a render-only, inventory-free scratch world.
The sample zip contains zlib-compressed NBT chunks at MAP/(entities|region)/CX_CZ.
Never publish the archive or synthetic world. Only generated meshes reach the viewer.
"""
import io,math,struct,json,zipfile,zlib,sys
from pathlib import Path
from collections import defaultdict,Counter
import nbtlib as n
import numpy as np

def unpack(v):
    i=int(v)
    return i>>38,((i+2048)&4095)-2048,(((i>>12)+(1<<25))&((1<<26)-1))-(1<<25)
def position(be):return tuple(int(be[a]) for a in 'xyz')
def light(chunks,m,x,y,z):
    chunk=chunks.get(f'{m}/region/{x//16}_{z//16}')
    if not chunk:return None
    for s in chunk.get("sections",()):
        if int(s['Y'])==y//16:
            sky=s.get('SkyLight')
            if sky is None or len(sky)!=2048:return 0
            i=x%16+16*(z%16)+256*(y%16)
            return (int(sky[i//2])>>((i%2)*4))&15
    return 0
def section(y,blocks):
    air=n.Compound({'Name':n.String('minecraft:air')})
    pal=[air];bits=[0]*4096
    for (x,by,z),state in blocks:
        if state not in pal:pal.append(state)
        bits[x%16+16*(z%16)+256*(by%16)]=pal.index(state)
    bs=n.Compound({'palette':n.List[n.Compound](pal)})
    if len(pal)>1:
        b=max(4,(len(pal)-1).bit_length());per=64//b
        values=[sum(v<<(j*b) for j,v in enumerate(bits[i:i+per])) for i in range(0,4096,per)]
        bs['data']=n.LongArray(np.array(values,dtype='uint64').view('int64'))
    return n.Compound({'Y':n.Byte(y),'block_states':bs,'biomes':n.Compound({'palette':n.List[n.String]([n.String('minecraft:plains')])}),
        'SkyLight':n.ByteArray([-1]*2048),'BlockLight':n.ByteArray([0]*2048)})

def build(root):
    with zipfile.ZipFile(root/'sample.zip') as z:
        chunks={k:n.File.parse(io.BytesIO(zlib.decompress(z.read(k)))) for k in z.namelist()}
    controllers={(k.split('/')[0],position(e)):e for k,c in chunks.items() for e in c.get('block_entities',()) if 'bearing' in e.get('id','')}
    scene=defaultdict(list);manifest=[];job=set();column=0
    for k,ch in chunks.items():
        m=k.split('/')[0]
        for e in ch.get('Entities',()):
            if e.get('id') not in ('create:stationary_contraption','create:contraption','create:gantry_contraption','create:oriented_contraption'):continue
            c=e.get('Contraption',{});bs=c.get('Blocks',{})
            if not bs or 'BlockList' not in bs:continue
            kind=str(c.get('Type',''))
            if kind in ('create:carriage','create:train') or len(bs['BlockList'])>8192:continue
            orig=list(map(float,e['Pos']))
            if not all(map(math.isfinite,orig)) or max(abs(orig[0]),abs(orig[2]))>=65536:continue
            axis=str(e.get('Axis','')).lower()
            angle=float(e.get('Angle',0));rpm=0.
            if axis not in ('x','y','z'):axis='y';angle=float(e.get('Yaw',0))
            ctrl=tuple(math.floor(v)+int(d) for v,d in zip(orig,e.get('ControllerRelative',())))
            owner=controllers.get((m,ctrl),{})
            if kind in ('create:bearing','create:clockwork') and owner.get('Running') and not (e.get('Stalled') or c.get('Stalled')):
                rpm=float(owner.get('Speed',0))
            if not math.isfinite(angle) or not math.isfinite(rpm) or abs(rpm)>4096:continue
            parts=[];total=0
            for item in bs['BlockList']:
                q=unpack(item['Pos']);idx=int(item['State'])
                if not 0<=idx<len(bs['Palette']) or max(map(abs,q))>256:continue
                state=bs['Palette'][idx]
                if state['Name'] in ('minecraft:air','minecraft:structure_void','minecraft:barrier'):continue
                total+=1
                # Match the public sky-lit overworld policy. Unknown samples stay private.
                dest=tuple(math.floor(a)+i for a,i in zip(orig,q))
                if m=='overworld' and not light(chunks,m,*dest):continue
                safe=n.Compound({key:state[key] for key in ('Name','Properties') if key in state})
                parts.append((q,safe))
            if not parts:continue
            lo=[min(q[i] for q,_ in parts) for i in range(3)]
            hi=[max(q[i] for q,_ in parts) for i in range(3)]
            cy=80 if -128<=lo[1] and hi[1]<235 else -60-lo[1]
            if cy+hi[1]>318:continue
            x0=column*32+2+max(2,16-(hi[0]-lo[0])//2)-lo[0]
            z0=2+max(2,16-(hi[2]-lo[2])//2)-lo[2]
            tiles=set()
            for (x,y,z),state in parts:
                u,v,w=x+x0,y+cy,z+z0
                scene[u//16,w//16,v//16].append(((u,v,w),state))
                tiles.add(((u-2)//32,(w-2)//32))
            column=max(x for x,z in tiles)+1
            assert column<15 and max(z for x,z in tiles)<15 and not tiles.intersection(job)
            job.update(tiles)
            manifest.append(dict(map=m,pivot=[a+.5 for a in orig],origin=[x0+.5,cy+.5,z0+.5],axis=axis,angle=angle,rpm=rpm,
                kind=kind,blocks=len(parts),total=total,tiles=sorted(tiles)))
    out=bytearray(8192)
    for x in range(column*2+2):
        for z in range(max((tz for _,tz in job),default=0)*2+4):
            sections=[section(y,scene[x,z,y]) for y in range(-5,21)]
            doc=n.File({'Status':n.String('minecraft:full'),'DataVersion':n.Int(3955),'xPos':n.Int(x),'zPos':n.Int(z),'yPos':n.Int(-4),
                'isLightOn':n.Byte(1),'sections':n.List[n.Compound](sections),'block_entities':n.List[n.Compound]([]),'LastUpdate':n.Long(300)})
            stream=io.BytesIO();doc.write(stream);data=zlib.compress(stream.getvalue());length=len(data)+5
            struct.pack_into('>I',out,4*(x+32*z),((len(out)//4096)<<8)+((length+4095)//4096))
            struct.pack_into('>I',out,4096+4*(x+32*z),1799999999)
            out.extend(struct.pack('>IB',len(data)+1,2)+data+bytes((-length)%4096))
    (root/'r.0.0.mca').write_bytes(out)
    (root/'jobs.tsv').write_text(''.join(f'assembly\t{x}\t{z}\n' for x,z in sorted(job)),newline='\n')
    (root/'assembly.json').write_text(json.dumps(manifest,allow_nan=False))
    for row in manifest:print(row)
if __name__=='__main__':build(Path(sys.argv[1]))
