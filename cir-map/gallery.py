"""Compare formed and joined surfaces on 3 x 3 samples in an isolated part of the fixture."""
import json,zipfile,collections,re,struct,gzip
from pathlib import Path
import bm_audit as bm
def build(index,entries):
    rules={}
    for p in Path('conf/packs').iterdir():
        with zipfile.ZipFile(p) as z:
            for k in z.namelist():
                if '/blockstates/' not in k or not k.startswith('assets/'): continue
                name=k.split('/')[1]+':'+Path(k).stem
                if name not in index:continue
                render=set(re.findall(rb'cir:(connected|surface|panel)',z.read(k)))
                if render:rules[name]=','.join(sorted(m.decode() for m in render))
    ids=sorted(set(rules)|{k for k in index if 'casing' in k},key=lambda k:('casing' not in k,not k.startswith('create:'),k))
    result=[]
    for i,name in enumerate(ids):
        x,z=8+i%10*5,192+i//10*5
        ori=list(entries(index[name])) or [{}]
        def score(row):
            return sum((15 if prop in ('formed','multiblocked') else 2) for prop,val in row.items() if val=={'formed':'true','multiblocked':'true','powered':'true','type':'double','facing':'south','invisible':'false','large':'true','axis':'z','waterlogged':'false','shape':'plain','top':'false','bottom':'false'}.get(prop))
        props=max(ori,key=score)
        result.append([x,z,name,rules.get(name,''),props])
    Path('gallery.json').write_text(json.dumps(result),'utf8')
    print('Gallery',len(result),'samples')
    return result

def fill(fx,blocks,pal,bes,cx,cz,gallery):
    for x,z,name,style,props in gallery:
        if not cx*16-2<=x<cx*16+16 or z//16!=cz:continue
        key=fx.Compound({'Name':fx.String(name)})
        if props:key['Properties']=fx.Compound({k:fx.String(v) for k,v in props.items()})
        pal.append(key)
        for xi in range(x,x+3):
            if xi//16!=cx:continue
            for y in range(5,8):
                blocks[xi%16+z%16*16+y*256]=len(pal)-1
                tag=None;be=name
                if name.endswith('_shipping_container'):be='createdeco:shipping_container_'+name.split(':')[1].removesuffix('_shipping_container')
                elif name.startswith('createpropulsion:platinum_fluid_') or name in ['createdieselgenerators:distillation_tank','createdieselgenerators:oil_barrel']:be+='_block_entity'
                elif name=='createdieselgenerators:large_diesel_engine':be='createdieselgenerators:large_diesel_engine_tile_entity'
                if name=='create:mechanical_crafter':
                    tag={'ConnectedInput':fx.Compound({'Data':fx.List[fx.Compound]([fx.Compound({'X':fx.Int(x-xi),'Y':fx.Int(5-y),'Z':fx.Int(0)})])})}
                elif name.endswith(('_shipping_container','_tank','_fluid_vessel',':item_vault',':modular_accumulator',':bulk_fermenter',':oil_barrel',':large_diesel_engine')):
                    tag={'Controller':fx.IntArray([x,69,z])}
                if tag is not None:bes.append(fx.Compound({'id':fx.String(be),'x':fx.Int(xi),'y':fx.Int(64+y),'z':fx.Int(z),**tag}))
def check():
    grid=json.loads(Path('gallery.json').read_text())
    data=collections.defaultdict(list)
    p=Path('web/maps/overworld')
    table=[x['resourcePath'] for x in json.load(gzip.open(p/'textures.json.gz'))]
    for f in (p/'tiles/0').rglob('*.prbm.gz'):
        tx,tz=map(int,re.findall('-?[0-9]+',f.relative_to(p/'tiles/0').as_posix().replace('/','')))
        if tz<5:continue
        raw=gzip.open(f).read()
        for tex,i,(x,y,z),normal in bm.faces(raw,tx,tz,set(range(len(table)))):
            if z<190:continue
            ix,iz=round((x-9)/5),round((z-192)/5)
            if 0<=ix<10:data[ix+10*iz].append(table[tex])
    result=[]
    for i,(x,z,k,style,props) in enumerate(grid):
        result.append({'block':k,'style':style,'x':x,'z':z,'state':props,'textures':sorted(set(data[i])),'missing':table[0] in data[i],'geometry':bool(data[i])})
    Path('gallery-report.json').write_text(json.dumps(result,indent=1),'utf8')
    print('Gallery cases',len(grid),'missing',[r['block'] for r in result if r['missing']],'empty',[r['block'] for r in result if not r['geometry']])
