import re
initial=None
import io,zlib,os,shutil,json,struct,zipfile
from pathlib import Path
from nbtlib import File,Compound,Int,Long,Byte,String,IntArray,LongArray,ByteArray,List
import numpy as np
mode=os.getenv('CIR_TEST_MODE','addon')
assert mode in ['neo','addon']
suite=os.getenv('CIR_SUITE','base')
assert suite in ['base','extensions','scene','joined','modded','catalog','glass','glassfusion','ae','mimic']
testdir=Path(__file__).resolve().parent/('test-'+mode+('' if suite=='base' else '-'+suite))
testdir.mkdir(exist_ok=True)
os.chdir(testdir)
client=Path(os.environ['CIR_CLIENT'])
for d in ['bluemap','conf/packs','world/region','mods','conf/storages','conf/maps']:Path(d).mkdir(parents=True,exist_ok=True)
if not Path('bluemap/minecraft-client-1.21.1.jar').exists():shutil.copyfile(client/(client.name+'.jar'),'bluemap/minecraft-client-1.21.1.jar')
for pat in ['create-1.21.1-6.0.10.jar','*createprism*.jar','*ppliedenergistics2-*.jar','*dvancedAE-*.jar','*xtendedAE-*.jar','*twilightforest-*.jar']:
    f=next((client/'mods').glob(pat))
    if not (Path('mods')/f.name).exists():shutil.copyfile(f,Path('mods')/f.name)
if suite=='mimic':
    cc=next((client/'mods').glob('*copycats-3*.jar'))
    if not (Path('mods')/cc.name).exists():shutil.copyfile(cc,Path('mods')/cc.name)
if suite=='glassfusion':
    fusion=next((client/'mods').glob('fusion-*.jar'))
    if not (Path('mods')/fusion.name).exists():shutil.copyfile(fusion,Path('mods')/fusion.name)
if suite in ('glass','glassfusion'):
    dd=next((client/'mods').glob('*deeperdarker-*.jar'))
    if not (Path('mods')/dd.name).exists():shutil.copyfile(dd,Path('mods')/dd.name)
if suite in ('joined','modded'):
    for pat in ['*ae2lt-*.jar','*createaddition-*.jar','*createdieselgenerators-*.jar','*extendedae_plus*.jar','*neoecoae*.jar','*pigmee-craft*.jar','*createpropulsion-*.jar','*createdeco-*.jar','*createrailwaysnavigator-*.jar','*createoreexcavation-*.jar','*create-enchantment-industry-*.jar']:
        f=next((client/'mods').glob(pat))
        if not (Path('mods')/f.name).exists():shutil.copyfile(f,Path('mods')/f.name)
if suite=='extensions':
    for f in sorted((client/'mods').glob('*.jar')):
        if 'create' not in f.name.lower() and 'copycat' not in f.name.lower():continue
        with zipfile.ZipFile(f) as jar:
            if 'bluemap.addon.json' in jar.namelist() or not any('/blockstates/' in n for n in jar.namelist()): continue
            if not (Path('mods')/f.name).exists():shutil.copyfile(f,Path('mods')/f.name)
if suite=='joined':
    with zipfile.ZipFile(next((client/'mods').glob('create-aeronautics-bundled-*.jar'))) as outer:
        with zipfile.ZipFile(io.BytesIO(outer.read(next(k for k in outer.namelist() if k.startswith('META-INF/jarjar/dev.eriksonn.aeronautics') and k.endswith('.jar'))))) as inner, zipfile.ZipFile('mods/levitite-assets.jar','w') as pack:
            for k in inner.namelist():
                if k.startswith('assets/aeronautics/') and 'levitite' in k and k.endswith(('.json','.png')):pack.writestr(k,inner.read(k))
if suite=='catalog':
    from inventory_pack import pack
    pack(client)
artifact='bluemap-create-1.0.0-'+('neoforge-1.21.1' if mode=='neo' else 'bm5.7')+'.jar'
shutil.copyfile('../dist/'+artifact,Path('mods' if mode=='neo' else 'conf/packs')/artifact)
shutil.copyfile('../dist/cir-map-extras.zip','conf/packs/cir-map-extras.zip')
if Path('../dist/cir-map-extensions.zip').exists():shutil.copyfile('../dist/cir-map-extensions.zip','conf/packs/cir-map-extensions.zip')
for k in ['core','maps/overworld']:
    s=Path('../../bm-stage/'+k+'.conf').read_text('utf8')
    Path('conf/'+k+'.conf').write_text(s,encoding='utf8')
Path('conf/storages/file.conf').write_text('storage-type: file\nroot: "web/maps"\ncompression: gzip\n')
Path('conf/webapp.conf').write_text('enabled: true\nwebroot: "web"\n')
File({'Data':Compound({'DataVersion':Int(3955),'LevelName':String('Fixture'),'SpawnX':Int(8),'SpawnY':Int(66),'SpawnZ':Int(8),
'WorldGenSettings':Compound({'seed':Long(1)}),'Version':Compound({'Id':Int(3955),'Name':String('1.21.1')})})},gzipped=True).save('world/level.dat')
def encode(x):
    data=io.BytesIO();File(x).write(data);return zlib.compress(data.getvalue())
def make(cx,cz):
    blocks=[0]*4096;pal=[];bes=[]
    def put(x,y,z,name,**props):
        b=Compound({'Name':String(name)})
        if props:b['Properties']=Compound({k:String(str(v)) for k,v in props.items()})
        if b not in pal:pal.append(b)
        blocks[x+z*16+y*256]=pal.index(b)
    put(0,2,0,'minecraft:air')
    for x in range(16):
        for z in range(16):
            put(x,0,z,'minecraft:white_concrete')
            put(x,1,z,'create:framed_glass')
            if cx==1 and cz==1 and 2<=x<=5 and 2<=z<=4:put(x,2,z,'createprism:brass_glass_casing')
    if cx==cz==1:
        for x in range(8,11):
            for y in range(2,5):
                for z in range(3,8):
                    put(x,y,z,'create:item_vault',large='true',axis='z')
                    be=Compound({'id':String('create:item_vault'),'x':Int(x+16),'y':Int(y+64),'z':Int(z+16)})
                    if (x,y,z)!=(8,2,3):be['Controller']=IntArray([24,66,19])
                    else:be.update({'Size':Int(3),'Length':Int(5)})
                    bes.append(be)
        for x,part in enumerate(['start','middle','end']):put(3+x,2,9,'create:belt',slope='horizontal',facing='east',part=part,casing='false',waterlogged='false')
        for x,part in enumerate(['shaft','cogwheel','large_cogwheel']):put(3+x*3,2,12,'create:'+part,axis='x')
        for x,part in enumerate(['xo','zo','cr_o','an','pd']):put(1+x*3,2,14,'create:track',shape=part,turn='false',waterlogged='false')
        put(5,2,6,'createprism:brass_glass_encased_shaft',axis='x')
        put(6,2,6,'createprism:brass_glass_encased_cogwheel',axis='x',bottom_shaft='false',top_shaft='true')
        for x,k in enumerate(['crushing_wheel','large_water_wheel','flywheel']):put(3+4*x,8,6,'create:'+k,axis='x',extension='false')
        put(11,2,2,'minecraft:player_head',rotation='8',powered='false')
    if cx==2 and cz==1:
        for x in range(2):put(x,2,2,'create:track',shape='xo',turn='false',waterlogged='false')
        for z in range(12,16):put(11,2,z,'create:track',shape='zo',turn='false',waterlogged='false')
        from nbtlib import Double
        def pair(a,b):
            return List[Compound]([Compound({'V':List[Double](map(Double,x))}) for x in (a,b)])
        for (x,z,primary) in [(2,2,True),(11,11,False)]:
            put(x,2,z,'create:track',shape='xo' if primary else 'zo',turn='true',waterlogged='false')
            curve=Compound({'Starts':pair([1,.0625,.5],[9.5,.0625,9]) if primary else pair([.5,.0625,0],[-8,.0625,-8.5]),
                'Axes':pair([1,0,0],[0,0,-1]),'Normals':pair([0,1,0],[0,1,0]),'Primary':Byte(primary)})
            bes.append(Compound({'id':String('create:track'),'x':Int(x+32),'y':Int(66),'z':Int(z+16),'Connections':List[Compound]([curve])}))
    if initial:blocks,pal,bes=initial(cx,cz)
    b=max(4,(len(pal)-1).bit_length());per=64//b
    bits=[sum(v<<(i*b) for i,v in enumerate(blocks[k:k+per])) for k in range(0,4096,per)]
    sec=[]
    for y in range(-5,21):
        state=Compound({'palette':List[Compound]([pal[0]])})
        if y==4:state=Compound({'palette':List[Compound](pal),'data':LongArray(np.asarray(bits,dtype='uint64').view('int64'))})
        sec.append(Compound({'Y':Byte(y),'block_states':state,'biomes':Compound({'palette':List[String]([String('minecraft:plains')])}),
           'SkyLight':ByteArray([-1]*2048),'BlockLight':ByteArray([0]*2048)}))
    return encode({'Status':String('minecraft:full'),'DataVersion':Int(3955),'xPos':Int(cx),'zPos':Int(cz),'yPos':Int(-4),
      'isLightOn':Byte(1),'sections':List[Compound](sec),'block_entities':List[Compound](bes),'LastUpdate':Long(300)})
def scene():
    out=bytearray(8192)
    for x in range(5):
     for z in range(5):
        data=make(x,z);length=len(data)+5
        struct.pack_into('>I',out,4*(x+32*z),((len(out)//4096)<<8)+((length+4095)//4096));struct.pack_into('>I',out,4096+4*(x+32*z),1799999999)
        out.extend(struct.pack('>IB',len(data)+1,2)+data+bytes((-length)%4096))
    Path('world/region/r.0.0.mca').write_bytes(out)
if __name__=='__main__':scene()
