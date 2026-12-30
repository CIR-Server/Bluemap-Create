"""Synthetic two-block rotor. No player data. Run after Build.ps1 -Test."""
from pathlib import Path
from types import SimpleNamespace
import io,json,struct,tempfile,zlib
import nbtlib as n
from render_snapshot import run

def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    stream=io.BytesIO()
    n.File(data).write(stream)
    raw=zlib.compress(stream.getvalue())
    assert len(raw)+5<=4096
    path.write_bytes(b'\0\0\2\1'+bytes(8188)+struct.pack('>IB',len(raw)+1,2)+raw+bytes(4091-len(raw)))

def test():
    src=Path(__file__).resolve().parent
    stage=src/'test-addon'
    with tempfile.TemporaryDirectory() as private:
        root=Path(private)
        world=root/'input'
        work=root/'scratch'
        bs=n.Compound({'Palette':n.List[n.Compound]([n.Compound({'Name':n.String('minecraft:stone')})]),
            'BlockList':n.List[n.Compound]([n.Compound({'State':n.Int(0),'Pos':n.Long(x<<38)}) for x in (0,1)])})
        e=n.Compound({'id':n.String('create:stationary_contraption'),'Pos':n.List[n.Double]([8,80,8]),
            'Axis':n.String('Y'),'Angle':n.Float(15),'ControllerRelative':n.IntArray([0,-1,0]),
            'Contraption':n.Compound({'Type':n.String('create:bearing'),'Blocks':bs})})
        save(world/'entities/r.0.0.mca',{'Entities':n.List[n.Compound]([e])})
        control=n.Compound({'id':n.String('create:windmill_bearing'),'x':n.Int(8),'y':n.Int(79),'z':n.Int(8),
            'Running':n.Byte(1),'Speed':n.Float(2)})
        save(world/'region/r.0.0.mca',{'sections':n.List[n.Compound]([n.Compound({'Y':n.Byte(5),'SkyLight':n.ByteArray([-1]*2048)})]),
            'block_entities':n.List[n.Compound]([control])})
        run(SimpleNamespace(work=work,world=world,maps=stage/'web/maps',mods=stage/'mods',packs=stage/'conf/packs',
            viewer=stage/'web/assets/index-b72fc5a8.js',cli=src.parent/'bm57-cli.jar',dim=['overworld'],
            client=stage/'bluemap/minecraft-client-1.21.1.jar'))
        model,=json.loads((work/'assembly.json').read_bytes())
        assert model['blocks']==2 and model['rpm']==2 and model['axis']=='y'
        assert (work/'patched-viewer.js').read_bytes().count(b'cirDrawContraptions(this,i,r)')==1
        print('Viewer integration OK')

if __name__=='__main__':test()
