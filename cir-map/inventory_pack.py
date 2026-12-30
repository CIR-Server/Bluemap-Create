"""Extract only block-model assets into an offline test fixture, never execute mod code."""
from pathlib import Path
import json,zipfile,io
def pack(client):
    already={p.name for p in Path('mods').glob('*.jar')}
    index={}
    seen=set()
    def scan(j,copy,depth=0):
        for k in j.namelist():
            if k.endswith('.jar') and depth<2 and ('jarjar/' in k or 'jars/' in k) and j.getinfo(k).file_size<80000000:
                with zipfile.ZipFile(io.BytesIO(j.read(k))) as inner:scan(inner,True,depth+1)
            if not k.startswith('assets/') or '..' in k or not k.endswith(('.json','.png','.mcmeta')):continue
            if '/blockstates/' in k and k.endswith('.json'):
                name=k.split('/')[1]+':'+k.split('/blockstates/')[1][:-5]
                try:index[name]=json.loads(j.read(k))
                except ValueError:
                    print('Nonstandard JSON',k);index[name]={}
            elif not any(s in k for s in ('/models/','/textures/')):continue
            if copy and k not in seen:
                dest.writestr(k,j.read(k));seen.add(k)
    with zipfile.ZipFile('mods/catalog-resources.jar','w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as dest:
        for f in sorted((client/'mods').glob('*.jar')):
            with zipfile.ZipFile(f) as j:scan(j,f.name not in already)
        assets=client/'kubejs'/'assets'
        for f in assets.rglob('*'):
            if not f.is_file():continue
            path=f.relative_to(assets).as_posix()
            if not path.startswith('kubejs/') or not path.endswith(('.json','.png','.mcmeta')) or not any(s in path for s in ('/blockstates/','/models/block/','/textures/block/')):continue
            if '/blockstates/' in path:index['kubejs:'+f.stem]=json.loads(f.read_text('utf-8-sig'))
            if 'assets/'+path not in seen:dest.write(f,'assets/'+path)
    Path('inventory_states.json').write_text(json.dumps(index),'utf8')
