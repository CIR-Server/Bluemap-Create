package cn.rit.cirmap;

import de.bluecolored.bluemap.core.map.hires.*;
import de.bluecolored.bluemap.core.util.math.MatrixM3f;
import de.bluecolored.bluemap.core.util.math.MatrixM4f;
import static cn.rit.cirmap.CirConnected.*;

/**
 * Decorates BlueMap's standard renderer for one variant. A 5.7 model face emits
 * two adjacent triangles. Keep its rotation, shape, colour, light and cutouts.
 * Only the UV region and material of a registered sprite can change.
 */
final class JoinedSurface implements TileModel {
    final ConnectedMachines owner;
    TileModel out;
    int rx,ry;
    final Vec[] dir=new Vec[2];
    // The model's local UV axes may be rotated independently of the world CT mask.
    final float[][] projected=new float[2][6];
    private void project(int i,int k,float x,float y,float z){
        x-=8;y-=8;z-=8;
        for(int t=0;t<rx;t++){float v=y;y=z;z=-v;}
        for(int t=0;t<ry;t++){float v=x;x=-z;z=v;}
        Vec n=dir[i];
        projected[i][k]=.5f+(n.y()!=0?x:x*n.z()-z*n.x())/16;
        projected[i][k+1]=.5f+(n.y()!=0?z*n.y():-y)/16;
    }
    final int[] pane=new int[2];
    final float[] distance=new float[2];
    final ConnectedMachines.Mapping[] rule=new ConnectedMachines.Mapping[2];
    JoinedSurface(ConnectedMachines owner){this.owner=owner;}
    Vec rotate(Vec normal){
        int x=normal.x(),y=normal.y(),z=normal.z();
        for(int i=0;i<rx;i++){int v=y;y=z;z=-v;}
        for(int i=0;i<ry;i++){int v=x;x=-z;z=v;}
        for(Vec n:NORMAL)if(n.x()==x&&n.y()==y&&n.z()==z)return n;
        return normal;
    }
    public TileModel setPositions(int i,float x,float y,float z,float x1,float y1,float z1,float x2,float y2,float z2){
        float u=x1-x,v=y1-y,w=z1-z,a=x2-x,b=y2-y,c=z2-z;
        float nx=v*c-w*b,ny=w*a-u*c,nz=u*b-v*a;
        Vec local=nx>0?X:nx<0?NORMAL[3]:ny>0?Y:ny<0?NORMAL[1]:nz>0?Z:NORMAL[5];
        distance[i&1]=(x-8)*local.x()+(y-8)*local.y()+(z-8)*local.z();
        dir[i&1]=rotate(local);
        if(owner.mode.startsWith("shell:")){
            project(i&1,0,x,y,z);project(i&1,2,x1,y1,z1);project(i&1,4,x2,y2,z2);
        }
        out.setPositions(i,x,y,z,x1,y1,z1,x2,y2,z2);
        return this;
    }
    public TileModel setMaterialIndex(int i,int material){
        int j=i&1;
        var m=owner.lookup(material,dir[j]);
        rule[j]=m;
        if(m!=null){
            pane[j]=owner.frame(dir[j],m);
            material=m.texture();
        }
        if(owner.internal(dir[j],distance[j]))out.setPositions(i,0,0,0,0,0,0,0,0,0);
        out.setMaterialIndex(i,material);
        return this;
    }
    static float inset(float a){return Math.max(.001f,Math.min(.999f,a));}
    public TileModel setUvs(int i,float x,float y,float u,float v,float s,float t){
        int j=i&1;
        var m=rule[j];
        if(m==null)out.setUvs(i,x,y,u,v,s,t);
        else{
            if(m.kind().equals("omni")&&owner.mode.startsWith("shell:")&&Math.abs(distance[j])>7.99f){
                float[] w=projected[j];
                x=w[0];y=w[1];u=w[2];v=w[3];s=w[4];t=w[5];
            }
            int d=m.width(),l=pane[j]%d,h=pane[j]/d;
            out.setUvs(i,(l+inset(x))/d,(h+inset(y))/d,(l+inset(u))/d,(h+inset(v))/d,(l+inset(s))/d,(h+inset(t))/d);
        }
        return this;
    }
    public int size(){return out.size();}
    public int add(int a){return out.add(a);}
    public TileModel setAOs(int a,float b,float c,float d){out.setAOs(a,b,c,d);return this;}
    public TileModel setColor(int a,float b,float c,float d){out.setColor(a,b,c,d);return this;}
    public TileModel setSunlight(int a,int b){out.setSunlight(a,b);return this;}
    public TileModel setBlocklight(int a,int b){out.setBlocklight(a,b);return this;}
    public TileModel rotate(int a,int b,float c,float d,float e,float f){out.rotate(a,b,c,d,e,f);return this;}
    public TileModel rotate(int a,int b,float c,float d,float e){out.rotate(a,b,c,d,e);return this;}
    public TileModel rotateByQuaternion(int a,int b,double c,double d,double e,double f){out.rotateByQuaternion(a,b,c,d,e,f);return this;}
    public TileModel scale(int a,int b,float c,float d,float e){out.scale(a,b,c,d,e);return this;}
    public TileModel translate(int a,int b,float c,float d,float e){out.translate(a,b,c,d,e);return this;}
    public TileModel transform(int a,int b,MatrixM3f c){out.transform(a,b,c);return this;}
    public TileModel transform(int a,int b,MatrixM4f c){out.transform(a,b,c);return this;}
    public TileModel transform(int a,int b,float c,float d,float e,float f,float g,float h,float i,float j,float k){out.transform(a,b,c,d,e,f,g,h,i,j,k);return this;}
    public TileModel transform(int a,int b,float c,float d,float e,float f,float g,float h,float i,float j,float k,float l,float m,float n,float o,float p,float q,float r){out.transform(a,b,c,d,e,f,g,h,i,j,k,l,m,n,o,p,q,r);return this;}
    public TileModel reset(int a){out.reset(a);return this;}
    public TileModel clear(){out.clear();return this;}
    public void sort(){out.sort();}
}
