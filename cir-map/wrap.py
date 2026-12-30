from package_map import *
import tomllib
src=out/'bluemap-create-1.0.0-bm5.7.jar'
with zipfile.ZipFile(src) as z:
    bundle={name:z.read(name) for name in z.namelist() if name!='bluemap.addon.json'}
bundle['META-INF/neoforge.mods.toml']=Path("neoforge.mods.toml").read_bytes()
assert tomllib.loads(bundle['META-INF/neoforge.mods.toml'].decode())['mods'][0]['modId']=='bluemap_create'
entry='cn/rit/cirmap/BluemapCreate.class'
bundle[entry]=(Path("neo-classes")/entry).read_bytes()
bundle['META-INF/MANIFEST.MF']=b'Manifest-Version: 1.0\r\nAutomatic-Module-Name: cn.rit.bluemapcreate\r\n\r\n'
archive(out/'bluemap-create-1.0.0-neoforge-1.21.1.jar',bundle)
