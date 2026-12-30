"""Validate material use and UV continuity on the final, decoded BlueMap high resolution tiles."""
from pathlib import Path
import re,json,hashlib,os
os.chdir(Path(__file__).resolve().parent)
import sys,struct,gzip,collections
sys.path.insert(0,'..')
import bm_audit as bm
def check(mode, suite='glass'):
    p=Path(f'test-{mode}-{suite}/web/maps/overworld')
    table=[x['resourcePath'] for x in json.load(gzip.open(p/'textures.json.gz'))]
    counts=collections.Counter()
    pieces=collections.defaultdict(list)
    for f in (p/'tiles/0').rglob('*.prbm.gz'):
     tx,tz=map(int,re.findall('-?[0-9]+',f.relative_to(p/'tiles/0').as_posix().replace('/','')))
     d=gzip.open(f).read();attrs,groups,_=bm.attrs(d)
     for t,i,n in groups:counts[table[t]]+=n
     for tex,i,pos,normal in bm.faces(d,tx,tz,set(range(len(table)))):
        uv=struct.unpack_from('<6f',d,attrs['uv'][0]+8*i)
        pieces[pos].append((table[tex],normal,uv))

    assert not counts[table[0]],counts[table[0]]
    names=["minecraft:glass","minecraft:glass_pane","minecraft:tinted_glass","minecraft:white_stained_glass","minecraft:white_stained_glass_pane","minecraft:orange_stained_glass","minecraft:orange_stained_glass_pane","minecraft:magenta_stained_glass","minecraft:magenta_stained_glass_pane","minecraft:light_blue_stained_glass","minecraft:light_blue_stained_glass_pane","minecraft:yellow_stained_glass","minecraft:yellow_stained_glass_pane","minecraft:lime_stained_glass","minecraft:lime_stained_glass_pane","minecraft:pink_stained_glass","minecraft:pink_stained_glass_pane","minecraft:gray_stained_glass","minecraft:gray_stained_glass_pane","minecraft:light_gray_stained_glass","minecraft:light_gray_stained_glass_pane","minecraft:cyan_stained_glass","minecraft:cyan_stained_glass_pane","minecraft:purple_stained_glass","minecraft:purple_stained_glass_pane","minecraft:blue_stained_glass","minecraft:blue_stained_glass_pane","minecraft:brown_stained_glass","minecraft:brown_stained_glass_pane","minecraft:green_stained_glass","minecraft:green_stained_glass_pane","minecraft:red_stained_glass","minecraft:red_stained_glass_pane","minecraft:black_stained_glass","minecraft:black_stained_glass_pane","deeperdarker:soundproof_glass"]
    assert bool(list((p.parents[2]/'mods').glob('fusion-*.jar')))==(suite=='glassfusion')
    for idx,block in enumerate(names):
     x=15+idx%7*5;z=14+idx//7*5
     base=block.replace(':', ':block/').removesuffix('_pane')
     middle=pieces[(x+1,66,z)]
     if block=='minecraft:glass':
        assert not middle
     else:
        assert middle and all(k==base and n[2]!=0 and min(uv)>1/16 and max(uv)<15/16 for k,n,uv in middle),block
     assert any(k==base for k,n,uv in pieces[(x,67,z)])
     if block.endswith('_pane'):
        assert any(k==base+'_pane_top' and n[1]>0 for k,n,uv in pieces[(x,67,z)])
     else:
        assert not any(n[0]>0 for k,n,uv in pieces[(x,67,z)])
    for pos,sign in [((25,66,44),1),((26,66,44),-1)]:
     assert any(n[0]*sign>0 for k,n,uv in pieces[pos])
    assert any(k=='minecraft:block/yellow_concrete' and n[1]>0 for k,n,uv in pieces[(15,64,43)])
    assert not any(n[1] for k,n,uv in pieces[(33,66,44)])
    assert any('pane_top' in k for k,n,uv in pieces[(37,65,44)])
    assert any('glass' in k and n[1]>0 and min(uv)<1/16 and max(uv)>15/16 for k,n,uv in pieces[(15,65,43)]) or len(pieces[(15,65,43)])>4
    print(mode,suite,'36 glass variants OK; no missing textures; vertices',sum(counts.values()))
    return dict(pieces)

baseline=check('addon')
assert baseline==check('neo')
if '--with-fusion' in sys.argv:
    assert baseline==check('addon','glassfusion')
