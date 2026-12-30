"""Append the optional snapshot renderer to a copy of the BlueMap 5.7 viewer."""
from pathlib import Path
import sys

def patch(original, extra):
    hook=b'this.renderer.render(this.map.hiresTileManager.sceneParent,this.camera)'
    if original.count(hook)!=1 or b'cirDrawContraptions(' in original:
        raise ValueError('Unknown or already patched BlueMap viewer')
    if b'const cirDrawContraptions =' not in extra or b'/*CIR_ASSEMBLIES*/' in extra:
        raise ValueError('Run build_viewer.py first')
    return original.replace(hook,hook+b',cirDrawContraptions(this,i,r)')+b'\n'+extra

if __name__=='__main__':
    src,addon,dest=map(Path,sys.argv[1:])
    data=patch(src.read_bytes(),addon.read_bytes())
    with dest.open('xb') as f:f.write(data)
