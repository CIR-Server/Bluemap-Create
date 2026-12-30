import struct,math

def attrs(data):
    assert data[0]==1 and data[1]&0xe0==0
    count=int.from_bytes(data[2:5],'little')
    offset=8; fields={}
    for _ in range(data[1]&31):
        stop=data.index(0,offset)
        flags=data[stop+1]
        width={1:4,3:1,4:2,6:4,7:1,8:2,10:4}[flags&15]*(1+((flags>>4)&3))
        start=((stop+5)//4)*4
        fields[data[offset:stop].decode()]=(start,width)
        offset=start+width*count
    offset=(offset+3)&~3
    groups=[];end=offset;total=0
    while offset+4<=len(data):
        tex=struct.unpack_from('<i',data,offset)[0]
        if tex<0:break
        _,first,n=struct.unpack_from('<iii',data,offset)
        assert n>=0 and first+n<=count
        groups.append((tex,first,n))
        total+=n
        offset+=12
    assert total==count
    return fields,groups,end
def faces(data,tx,tz,interesting,delta=2):
    a,groups,_=attrs(data)
    for tex,first,n in groups:
        if tex not in interesting:continue
        for i in range(first,first+n,3):
            p=struct.unpack_from('<9f',data,a['position'][0]+12*i)
            normal=struct.unpack_from('<bbb',data,a['normal'][0]+3*i)
            q=[math.floor(sum(p[k::3])/3-normal[k]*0.00001) for k in range(3)]
            yield tex,i,(tx*32+delta+q[0],q[1],tz*32+delta+q[2]),normal
