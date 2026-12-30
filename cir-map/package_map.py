from pathlib import Path
import zipfile,os,json,hashlib
os.chdir(Path(__file__).resolve().parent)
out=Path('dist');out.mkdir(exist_ok=True)
def archive(path,items):
    with zipfile.ZipFile(path,'w') as dst:
        for k,v in sorted(items.items()):
            info=zipfile.ZipInfo(k,(2026,12,27,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            dst.writestr(info,v)
    print(path,len(items),path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest())
def split():
    with zipfile.ZipFile('cir-visuals-5.7.jar') as z:
        allfiles={n:z.read(n) for n in z.namelist()}
    core={};extras={}
    for n,data in allfiles.items():
        special=n.startswith(('assets/kubejs/','assets/twilightforest/','assets/minecraft/','assets/ae2/','assets/netmusic/','assets/advanced_ae/','assets/extendedae/','assets/create_enchantment_industry/','assets/simulated/','assets/createdeco/'))
        if n.split('/')[-1] in ['firefly.json','cicada.json','laser_pointer.json','sign.json','wall_sign.json','player_head.json','player_wall_head.json']:special=True
        if n.startswith('assets/minecraft/blockstates/') and b'"cir:glass"' in data:special=False
        if n=='assets/ae2/blockstates/cable_bus.json':special=False
        (extras if special else core)[n]=data
    extras['pack.mcmeta']=json.dumps({'pack':{'pack_format':34,'description':'CIR BlueMap 5.7 world-specific fixes'}}).encode()
    core['pack.mcmeta']=json.dumps({'pack':{'pack_format':34,'description':'Bluemap Create 1.0.0 for BlueMap 5.7'}}).encode()
    core['pack.png']=core['icon.png']
    archive(out/'bluemap-create-1.0.0-bm5.7.jar',core)
    archive(out/'cir-map-extras.zip',extras)
    assert all(core.get(n,extras.get(n))==v for n,v in allfiles.items() if n!='pack.mcmeta')
if __name__=='__main__':split()
