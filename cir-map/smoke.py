# Real BlueMap render of one station for each declared variant and applicable multipart cases.
import sys,os,json,zipfile,math,collections
from pathlib import Path
import fixture as fx
from bm_audit import attrs,faces
import gzip
root=Path.cwd()
def entries(j):
    for var in j.get('variants',{}):
        yield {k:v.split('|')[0] for k,v in (pair.split('=') for pair in var.split(',') if '=' in pair)}
    def cond(x):
        if 'OR' in x:
            for v in x['OR']:yield from cond(v)
        elif 'AND' in x:
            d={}
            for v in x['AND']:d.update(next(cond(v)))
            yield d
        else:yield {k:str(v).lower().split('|')[0] for k,v in x.items()}
    defaults={}
    cases=[]
    for p in j.get('multipart',[]):
        for s in cond(p.get('when',{})):defaults.update(s);cases.append(s)
    for v in cases:yield {**defaults,**v}
def generate():
    specs=[]
    sources=[(next(Path('mods').glob(pat)),ns) for pat,ns in [('*createprism*.jar','createprism'),('create-1.*.jar','create')]]
    if fx.suite=='extensions':
        sources=[]
        for jar in sorted(Path('mods').glob('*.jar')):
            if 'create' not in jar.name.lower() and 'copycat' not in jar.name.lower():continue
            with zipfile.ZipFile(jar) as j:
                sources.extend((jar,ns) for ns in sorted(set(p.split('/')[1] for p in j.namelist() if p.startswith('assets/') and '/blockstates/' in p)-{'create','createprism','cir','minecraft'}))
    if fx.suite=='modded':
        sources=[]
        for jar in sorted(Path('mods').glob('*.jar')):
            with zipfile.ZipFile(jar) as j:
                sources.extend((jar,ns) for ns in sorted(set(p.split('/')[1] for p in j.namelist() if p.startswith('assets/') and '/blockstates/' in p)&{'ae2','ae2lt','extendedae','extendedae_plus','advanced_ae','pigmeecraft','neoecoae','twilightforest'}))
    if fx.suite=='catalog':
        sources=[]
        index=json.loads(Path('inventory_states.json').read_text('utf8'))
        import gallery
        walls=gallery.build(index,entries)
        for name,state in sorted(index.items()):
            props=next(entries(state),{})
            if name.endswith('_sign') and not props:props={'rotation':'0','facing':'south','attached':'false','waterlogged':'false'}
            if name.endswith(('_chest','_casket')) and not props:props={'type':'single','facing':'south','waterlogged':'false','multilogged':'air'}
            specs.append((name,props))
    for jar,ns in sources:
        with zipfile.ZipFile(jar) as z:
            for path in sorted(z.namelist()):
                if not path.startswith('assets/'+ns+'/blockstates/') or not path.endswith('.json'):continue
                if fx.suite=='modded' and ns=='twilightforest' and not fx.re.search(r'castle|force_field|fur_block|auroralized|fiery_block|ironwood|carpet|giant_',path):continue
                state=json.loads(z.read(path));k=ns+':'+Path(path).stem
                for v in dict.fromkeys(json.dumps(t,sort_keys=True) for t in entries(state)):specs.append((k,json.loads(v)))
    assert specs and len(specs)<112*112
    if fx.suite=='extensions':
        jar=next(Path('mods').glob('*twilightforest*.jar'))
        with zipfile.ZipFile(jar) as z:
            for path in sorted(z.namelist()):
                if path.startswith('assets/twilightforest/blockstates/') and path.endswith('_chest.json') and not path.endswith('skull_chest.json'):
                    for side in ['single','left','right']:
                        for facing in ['north','south','west','east']:
                            specs.append(('twilightforest:'+Path(path).stem,{'type':side,'facing':facing,'waterlogged':'false'}))
        for k in ['keepsake_casket','skull_chest']:
            for mat in ['air','basalt','lava','obsidian','stone','water']:specs.append(('twilightforest:'+k,{'multilogged':mat}))
    layout={}
    for i,q in enumerate(specs):
        x=4*(i%112)+4;z=4*(i//112)+4
        layout[x,z]=q
    def content(cx,cz):
        blocks=[0]*4096;pal=[fx.Compound({'Name':fx.String('minecraft:air')})]
        for x in range(0,16,4):
            for z in range(0,16,4):
                key=cx*16+x,cz*16+z
                if key not in layout:continue
                name,props=layout[key]
                b=fx.Compound({'Name':fx.String(name)})
                if props:b['Properties']=fx.Compound({k:fx.String(v) for k,v in props.items()})
                pal.append(b);blocks[x+z*16+6*256]=len(pal)-1
        bes=[]
        if fx.suite=='catalog' and cz>=12:gallery.fill(fx,blocks,pal,bes,cx,cz,walls)
        return blocks,pal,bes
    fx.initial=content
    out=bytearray(8192)
    for x in range(30):
        for z in range(4+max(k[1] for k in layout)//16 if fx.suite!='catalog' or x>4 else (walls[-1][1]//16+5)):
            assert z<32
            data=fx.make(x,z);length=len(data)+5
            fx.struct.pack_into('>I',out,4*(x+32*z),((len(out)//4096)<<8)+((length+4095)//4096));fx.struct.pack_into('>I',out,4096+4*(x+32*z),1799999999)
            out.extend(fx.struct.pack('>IB',len(data)+1,2)+data+bytes((-length)%4096))
    (root/'world/region/r.0.0.mca').write_bytes(out)
    (root/'stations.json').write_text(json.dumps([[*k,*v] for k,v in layout.items()]))
    print('cases',len(layout))
def check():
    if fx.suite=='catalog':
        import gallery
        gallery.check()
    data=json.loads(Path('stations.json').read_text());expected={(x,z):k for x,z,k,v in data}
    seen=set();bad=set();p=root/'web/maps/overworld'
    for f in (p/'tiles/0').rglob('*.prbm.gz'):
        x,z=map(int,fx.re.findall('-?[0-9]+',f.relative_to(p/'tiles/0').as_posix().replace('/','')))
        d=gzip.open(f).read();at,groups,_=attrs(d)
        for t,i,n in groups:
            for k in range(i,i+n,3):
                vals=fx.struct.unpack_from('<9f',d,at['position'][0]+12*k)
                point=tuple(round((o*32+1.5+sum(vals[a::3])/3)/4)*4 for o,a in [(x,0),(z,2)])
                if point not in expected:continue
                seen.add(point)
                if not t:bad.add(point)
    for ns in sorted({k.split(':')[0]+':' for k in expected.values()}):
        allp={k for k,v in expected.items() if v.startswith(ns)}
        print(ns,'cases',len(allp),'blocks',len({expected[k] for k in allp}),'geometry',len(seen&allp),'missing material',len(bad&allp))
        for k,points in [('blank',allp-seen),('bad',bad&allp)]:
            if points:print(k,collections.Counter(expected[q] for q in points).most_common(12))
    out=[{'x':x,'z':z,'block':k,'state':v,'geometry':(x,z) in seen,'missing':(x,z) in bad} for x,z,k,v in data]
    (root/'coverage.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
if sys.argv[-1]=='check':check()
else:generate()
