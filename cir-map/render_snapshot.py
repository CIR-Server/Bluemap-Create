"""Build a private BlueMap 5.7 assembly map, then export a patched viewer copy."""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path
import nbtlib as n
from sample_contraptions import sample, DIMS
from contraptions import build
from build_viewer import package
from patch_viewer import patch

def run(args):
    work=args.work.resolve()
    for p in (args.world,args.maps,args.mods,args.packs,args.viewer.parent):
        if work.is_relative_to(p.resolve()):
            raise ValueError('Use a new private directory outside the world, web root, mods and packs.')
    for p in (args.cli,args.client,args.viewer):
        if not p.is_file():raise FileNotFoundError(p)
    for p in (args.mods,args.world,args.maps,args.packs):
        if not p.is_dir():raise NotADirectoryError(p)
    if work.exists():raise FileExistsError('Choose a fresh working directory')
    if len(set(args.dim))!=len(args.dim):raise ValueError('Duplicate map ID')
    if not any(args.packs.glob('bluemap-create-*-bm5.7.jar')):
        raise ValueError('Include the standalone BlueMap edition in the private packs directory')
    src=Path(__file__).resolve().parent
    sample(args.world,work,args.dim)
    build(work)
    models=json.loads((work/'assembly.json').read_bytes())
    if not models:raise ValueError('No supported visible assemblies found in this snapshot.')
    # Render once for matching galleries. Separate exports are needed for different tables.
    gallery=None
    for key in sorted({entry['map'] for entry in models}):
        source=args.maps/key
        hires=json.loads((source/'settings.json').read_bytes())['hires']
        if hires['tileSize']!=[32,32] or hires['translate']!=[2,2] or hires.get('scale',[1,1])!=[1,1]:
            raise ValueError('Expected the default BlueMap 5.7 tile layout')
        raw=(source/'textures.json.gz').read_bytes()
        if gallery is not None and raw!=gallery:raise ValueError('Run separately for different texture tables')
        gallery=raw
        (work/key).mkdir()
        (work/key/'textures.json.gz').write_bytes(raw)
    for name in ('conf/maps','conf/storages','conf/packs','bluemap','mods','world/region','web/maps/assembly'):
        (work/name).mkdir(parents=True,exist_ok=True)
    for p in args.packs.iterdir():
        if p.suffix.lower() in ('.jar','.zip') and p.is_file():shutil.copyfile(p,work/'conf/packs'/p.name)
    for p in args.mods.glob('*.jar'):
        if not p.name.startswith('bluemap-create-'):shutil.copyfile(p,work/'mods'/p.name)
    shutil.copyfile(args.client,work/'bluemap/minecraft-client-1.21.1.jar')
    shutil.copyfile(work/'r.0.0.mca',work/'world/region/r.0.0.mca')
    shutil.copyfile(work/'jobs.tsv',work/'selection.tsv')
    n.File({'Data':n.Compound({'DataVersion':n.Int(3955),'LevelName':n.String('Assembly'),
        'SpawnX':n.Int(8),'SpawnY':n.Int(66),'SpawnZ':n.Int(8),
        'WorldGenSettings':n.Compound({'seed':n.Long(1)}),
        'Version':n.Compound({'Id':n.Int(3955),'Name':n.String('1.21.1')})})},gzipped=True).save(work/'world/level.dat')
    (work/'web/maps/assembly/textures.json.gz').write_bytes(gallery)
    conf=work/'conf'
    (conf/'core.conf').write_text('accept-download: false\ndata: "bluemap"\nrender-thread-count: 1\nscan-for-mod-resources: true\nmetrics: false\n')
    (conf/'storages/file.conf').write_text('storage-type: file\nroot: "web/maps"\ncompression: gzip\n')
    (conf/'maps/assembly.conf').write_text('world: "world"\ndimension: "minecraft:overworld"\nname: "assembly"\nstorage: "file"\nenable-hires: true\n')
    (conf/'webapp.conf').write_text('enabled: false\nwebroot: "web"\n')
    cli=str(args.cli.resolve())
    subprocess.run(['javac','-proc:none','--release','21','-cp',cli,'-d',str(work),str(src/'DrawTiles.java')],cwd=work,check=True)
    subprocess.run(['java','-XX:ActiveProcessorCount=2','-Xmx1536m','-cp','.'+os.pathsep+cli,'DrawTiles'],cwd=work,check=True)
    shutil.copytree(work/'web/maps/assembly',work/'assembly')
    extra=work/'kinetics.js'
    package(work,extra)
    dest=work/'patched-viewer.js'
    dest.write_bytes(patch(args.viewer.read_bytes(),extra.read_bytes()))
    print('New viewer copy:',dest)
    print('Keep the work directory private. Deploy the patched viewer under a versioned asset URL.')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('world','maps','mods','packs','cli','client','viewer','work'):
        ap.add_argument('--'+key,required=True,type=Path)
    ap.add_argument('--dim',choices=list(DIMS),nargs='+',default=['overworld'])
    run(ap.parse_args())
