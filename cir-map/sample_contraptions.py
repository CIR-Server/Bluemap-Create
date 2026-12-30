"""One-off read-only Create entity extraction for an offline CIR world snapshot.
Call with a world directory and a new private working directory. Never serve it.
Supports normal zlib Anvil sectors only. Reject unsupported storage explicitly.
"""
import argparse,io,zipfile,zlib
from pathlib import Path
import nbtlib as n
from contraptions import unpack
import math

DIMS={'overworld':'','nether':'DIM-1','end':'DIM1','twilight':'dimensions/twilightforest/twilight_forest','otherside':'dimensions/deeperdarker/otherside'}
def chunk(f,index):
    f.seek(index*4)
    header=f.read(4)
    if len(header)!=4:raise ValueError('truncated region header')
    sector=int.from_bytes(header[:3],'big')
    if not sector:return None
    f.seek(4096*sector)
    length=int.from_bytes(f.read(4),'big')
    if sector<2 or not 1<length<=4096*header[-1]-4 or f.read(1)!=b'\x02':
        raise ValueError(f'Unsupported or partial Anvil chunk {index} in {f.name}')
    value=f.read(length-1)
    if len(value)!=length-1:raise ValueError('partial chunk')
    return value
def parse(raw):
    dec=zlib.decompressobj()
    buf=dec.decompress(raw,32<<20)
    if not dec.eof:raise ValueError('oversized or incomplete NBT')
    return buf
def write(z,name,doc):
    b=io.BytesIO()
    doc.write(b)
    z.writestr(name,zlib.compress(b.getvalue()))
def subset(d,keys):
    return n.Compound({k:d[k] for k in keys if k in d})
def sample(base,root,maps):
    root.mkdir(mode=0o700,parents=True,exist_ok=False)
    with zipfile.ZipFile(root/'sample.zip','x') as z:
        for tag in maps:
            folder=base/DIMS[tag]
            wanted=set()
            for path in sorted((folder/'entities').glob('r.*.*.mca')):
                rx,rz=map(int,path.name.split('.')[1:3])
                if min(rx,rz)<-128 or max(rx,rz)>127:continue
                with path.open('rb') as f:
                    for i in range(1024):
                        raw=chunk(f,i)
                        if not raw:continue
                        buf=parse(raw)
                        if b'contraption' not in buf:continue
                        selected=[]
                        for e in n.File.parse(io.BytesIO(buf)).get('Entities',()):
                            if e.get('id') not in ('create:stationary_contraption','create:contraption','create:gantry_contraption','create:oriented_contraption'):continue
                            c=e.get('Contraption',{});bs=c.get('Blocks',{})
                            if not bs or c.get('Type') in ('create:carriage','create:train') or not 0<len(bs.get('BlockList',()))<=8192:continue
                            out=subset(e,['id','Pos','Axis','Angle','Yaw','ControllerRelative','Stalled'])
                            out['Contraption']=subset(c,['Type','Stalled'])
                            out['Contraption']['Blocks']=n.Compound({
                                'BlockList':n.List[n.Compound]([subset(b,['Pos','State']) for b in bs['BlockList']]),
                                'Palette':n.List[n.Compound]([subset(b,['Name','Properties']) for b in bs['Palette']])})
                            x,_,z0=map(math.floor,e['Pos'])
                            def include(offset):
                                a,_,b=offset
                                if abs(a)<=256 and abs(b)<=256:wanted.add(((x+int(a))//16,(z0+int(b))//16))
                            include(e.get('ControllerRelative',(0,0,0)))
                            for b in bs['BlockList']:include(unpack(b['Pos']))
                            selected.append(out)
                        if selected:
                            write(z,f'{tag}/entities/{rx*32+i%32}_{rz*32+i//32}',n.File({'Entities':n.List[n.Compound](selected)}))
            for x,z0 in sorted(wanted):
                path=folder/'region'/f'r.{x//32}.{z0//32}.mca'
                if not path.is_file():continue
                with path.open('rb') as f:raw=chunk(f,x%32+32*(z0%32))
                if not raw:continue
                ch=n.File.parse(io.BytesIO(parse(raw)))
                controllers=[subset(b,['id','x','y','z','Running','Speed']) for b in ch.get('block_entities',()) if 'bearing' in b.get('id','')]
                sky=[subset(s,['Y','SkyLight']) for s in ch.get('sections',())]
                write(z,f'{tag}/region/{x}_{z0}',n.File({'block_entities':n.List[n.Compound](controllers),'sections':n.List[n.Compound](sky)}))
            print(tag,len(wanted),'sampled chunk columns')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('world',type=Path);p.add_argument('output',type=Path)
    p.add_argument('maps',nargs='+',choices=list(DIMS))
    args=p.parse_args()
    sample(args.world,args.output,args.maps)
