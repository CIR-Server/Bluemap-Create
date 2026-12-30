"""Embed only validated PRBM geometry and display pose, never the entity NBT."""
from pathlib import Path
import gzip,json,math,re,base64,sys,struct,hashlib
def package(root,output):
    gallery=(root/'assembly/textures.json.gz').read_bytes()
    textures=json.loads(gzip.decompress(gallery))
    epoch=int((root/'assembly.json').stat().st_mtime*1000)
    models=[]
    for entry in json.loads((root/'assembly.json').read_text()):
        item={k:entry[k] for k in ['map','axis','angle','rpm','pivot']}
        assert re.fullmatch('[a-z0-9_-]{1,64}',item['map'])
        assert (root/item['map']/'textures.json.gz').read_bytes()==gallery
        assert item['axis'] in ('x','y','z') and len(item['pivot'])==3
        assert all(math.isfinite(i) for i in [*item['pivot'],item['angle'],item['rpm']])
        item.update(mesh=[],epoch=epoch)
        x,y,z=entry['origin']
        for tx,tz in entry['tiles']:
            assert 0<=tx<15 and 0<=tz<15
            f=root/'assembly/tiles/0'/('x'+'/'.join(str(tx)))/('z'+'/'.join(str(tz))+'.prbm.gz')
            blob=f.read_bytes()
            data=gzip.decompress(blob)
            assert data[0]==1 and not data[1]&0xe0
            n=int.from_bytes(data[2:5],'little')
            k=8
            for _ in range(data[1]&31):
                j=data.index(0,k);flags=data[j+1]
                width={1:4,3:1,4:2,6:4,7:1,8:2,10:4}[flags&15]*(1+((flags>>4)&3))
                k=((j+5)//4)*4+width*n
            k=(k+3)&~3;used=0
            while k+4<=len(data) and struct.unpack_from('<i',data,k)[0]>=0:
                idx,start,count=struct.unpack_from('<iii',data,k);k+=12
                assert 0<idx<len(textures) and 0<=start<=start+count<=n
                used+=count
            assert used==n and n>0
            item['mesh'].append([tx*32+2-x,-y,tz*32+2-z,base64.b64encode(blob).decode('ascii')])
        models.append(item)
    template=Path(__file__).with_name('contraption-viewer.js').read_text('utf8')
    assert template.count('/*CIR_ASSEMBLIES*/[]')==1
    js=template.replace('/*CIR_ASSEMBLIES*/[]',json.dumps(models,separators=(',',':'),allow_nan=False))
    output.write_bytes(js.encode('utf8'))
    print('models',len(models),'moving',sum(bool(i['rpm']) for i in models),'bytes',output.stat().st_size,'gallery',hashlib.sha256(gallery).hexdigest())
if __name__=='__main__':package(Path(sys.argv[1]),Path(sys.argv[2]))
