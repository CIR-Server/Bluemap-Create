"""Inventory packaged CT and multi-block candidates without executing any mod code."""
import os,re,io,json,zipfile,collections
from pathlib import Path
base=Path(os.environ['CIR_CLIENT'])
out=Path(__file__).parent/'research'
out.mkdir(exist_ok=True)
report={}
def scan(f,name,depth=0):
    result=collections.defaultdict(list)
    with zipfile.ZipFile(f) as z:
        for k in z.namelist():
            if k.endswith('.jar') and depth<2 and ('jarjar/' in k or 'jars/' in k) and z.getinfo(k).file_size<80000000:
                scan(io.BytesIO(z.read(k)), name+'!'+k.split('/')[-1],depth+1)
            if k.startswith('assets/') and '/blockstates/' in k and k.endswith('.json'):
                result['blocks'].append(k.split('/')[1]+':'+Path(k).stem)
            if k.startswith('assets/') and re.search(r'(?:/ctm/|/fusion/|/continuity/|/connected_textures?/|(?:_ctm|_connected|_connect|_ct)(?:_|\.)|connected_glass)',k,re.I) and k.endswith(('.png','.png.mcmeta','.properties','.json')):
                result['textures'].append(k)
            if k.endswith('.class'):
                body=z.read(k)
                if re.search(rb'ConnectedTexture|CTBehaviou?r|CTSprite|CTModel|CTShift|CTMModel|ConnectedGlass|ConnectivityHandler|/I?Multi[Bb]lock|MultiblockController|MultiBlockController|CraftingCPUCluster|ConnectedModel|FormedModel|connected_texture_block',body):
                    result['links'].append(k)
            if k.endswith('.class') and '$' not in k:
                if re.search('[Cc]onnected[Tt]exture|CTBehaviou?r|CTSprite|connectedmodel|CTModel|ConnectedGlass|CTMModel|casingconnect|ConnectedBlock|Connected.*Baked|CTShift|ConnectingModel',k):
                    result['ct'].append(k)
                if re.search('multiblock|multi_block|multitile|multiblock|[a-z]cluster(\\.|/|block|manager|calculator)|connectivityhandler|multifold|multiBlockController|structurecontroller|multiblockstructure|multiblockpattern|multiblockmanager|formedmodel|multitank',k,re.I):
                    result['multi'].append(k)
            if k.startswith('assets/') and k.endswith('.json') and '/blockstates/' in k:
                data=z.read(k)
                if re.search(rb'formed=|multiblock|connected_texture|:ctm|_formed["/]|assembled=|is_connected=|connected=true',data):
                    result['states'].append(k.split('/')[1]+':'+Path(k).stem)
            if k.startswith('assets/') and k.endswith('.json') and '/models/block/' in k and re.search(rb'(?:connected_texture|:connected|:ctm"|:fusion"|_ctm"|_connected"|:connecting)',z.read(k)):
                result['models'].append(k)
    report[name]=dict(result)
for jar in sorted((base/'mods').glob('*.jar')):scan(jar,jar.name)
for top in ('assets','data'):
    sub=base/'kubejs'/top
    files=[str(k.relative_to(sub)) for k in sub.rglob('*') if k.is_file() and re.search(r'(?:multiblock|_ctm|connected_texture|_connected|/ctm/)',k.as_posix(),re.I)]
    if files:report['kubejs/'+top]={'models':files}
(out/'catalog.json').write_text(json.dumps(report,indent=1,ensure_ascii=False),'utf8')
print('jars',len(list((base/'mods').glob('*.jar'))),'all',len(report),'blocks',sum(len(q.get('blocks',[])) for q in report.values()))
for name,q in report.items():
    if q.keys()-{'blocks'}:print(name.split('!')[-1][:44],*(k+':'+str(len(v)) for k,v in q.items() if k!='blocks'))
