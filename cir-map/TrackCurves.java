package cn.rit.cirmap;

import de.bluecolored.bluemap.core.map.hires.TileModelView;
import de.bluecolored.bluemap.core.world.block.BlockNeighborhood;
import de.bluecolored.bluemap.core.world.mca.blockentity.MCABlockEntity;
import de.bluecolored.bluenbt.NBTName;
import java.util.List;
import static cn.rit.cirmap.CirConnected.Meshes;

/** Static Create 6 rail geometry. Only the primary connection draws the span. */
public final class TrackCurves extends MCABlockEntity {
    @NBTName("Connections") public List<Span> connections;
    public static final class Span {
        @NBTName("Starts") public List<Vector> starts;
        @NBTName("Axes") public List<Vector> axes;
        @NBTName("Normals") public List<Vector> normals;
        @NBTName("Primary") public boolean primary;
    }
    public static final class Vector {
        @NBTName("V") public List<Double> values;
    }
    record P(double x,double y,double z) {
        P plus(P b){return new P(x+b.x,y+b.y,z+b.z);}
        P sub(P b){return new P(x-b.x,y-b.y,z-b.z);}
        P scale(double t){return new P(x*t,y*t,z*t);}
        P mix(P b,double t){return scale(1-t).plus(b.scale(t));}
        P cross(P b){return new P(y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x);}
        double length(){return Math.sqrt(x*x+y*y+z*z);}
        P unit(){double n=length();return n>1e-7?scale(1/n):this;}
    }
    static P read(List<Vector> pair,int index){
        if(pair==null || pair.size()!=2 || pair.get(index)==null)return null;
        var a=pair.get(index).values;
        if(a==null || a.size()!=3)return null;
        for(Double d:a)if(d==null || !Double.isFinite(d))return null;
        return new P(a.get(0),a.get(1),a.get(2));
    }
    static double handle(P d,P a,P b){
        double det=a.x*b.z-a.z*b.x;
        double dot=a.x*b.x+a.z*b.z;
        if(Math.abs(det)<1e-5){
            double aa=Math.abs(d.x*a.x+d.z*a.z),bb=Math.abs(d.x*a.z-d.z*a.x);
            double lo=Math.min(aa,bb),hi=Math.max(aa,bb);
            return lo>1.2 && hi>lo && hi<3*lo?hi-lo:d.length()/3;
        }
        double theta=Math.atan2(Math.abs(det),-dot);
        double radius=Math.abs((d.x*a.x+d.z*a.z)/det);
        double h=radius*4/3*Math.tan(theta/4);
        return h<1e-5?1:h;
    }
    record Frame(P center,P right,P up) {
        P vertex(double x,double y){return center.plus(right.scale(x)).plus(up.scale(y));}
    }
    void draw(Meshes renderer,BlockNeighborhood block,TileModelView view){
        if(connections==null)return;
        for(int k=0;k<Math.min(8,connections.size());k++){
            Span s=connections.get(k);
            if(s==null || !s.primary)continue;
            P p=read(s.starts,0),q=read(s.starts,1),a=read(s.axes,0),b=read(s.axes,1);
            if(p==null || q==null || a==null || b==null || p.length()>5 || a.length()<.01 || b.length()<.01)continue;
            P d=q.sub(p);double length=d.length();
            if(length<.1 || length>128)continue;
            a=a.unit();b=b.unit();
            double h=handle(d,a,b);
            if(!Double.isFinite(h) || h>length*2)continue;
            P c=p.plus(a.scale(h)),e=q.plus(b.scale(h));
            P n0=read(s.normals,0),n1=read(s.normals,1);
            if(n0==null || n1==null){n0=n1=new P(0,1,0);}
            int steps=96;
            double[] arc=new double[steps+1];P last=p;
            for(int i=1;i<=steps;i++){
                double t=(double)i/steps,u=1-t;
                P pt=p.scale(u*u*u).plus(c.scale(3*t*u*u)).plus(e.scale(3*t*t*u)).plus(q.scale(t*t*t));
                arc[i]=arc[i-1]+pt.sub(last).length();last=pt;
            }
            int count=Math.clamp(Math.round(arc[steps]*2),1,320);
            Frame prev=null;
            for(int i=0,j=1;i<=count;i++){
                double distance=arc[steps]*i/count;
                while(j<steps && arc[j]<distance)j++;
                double t=(j-1+(distance-arc[j-1])/Math.max(1e-10,arc[j]-arc[j-1]))/steps;
                P u=p.mix(c,t).mix(c.mix(e,t),t),v=c.mix(e,t).mix(e.mix(q,t),t);
                P forward=v.sub(u).unit(),right=n0.mix(n1,t).unit().cross(forward).unit();
                Frame next=new Frame(u.mix(v,t),right,forward.cross(right).unit());
                if(prev!=null){
                    section(renderer,block,view,prev,next,"tie",-.5);
                    section(renderer,block,view,prev,next,"segment_left",-.965625);
                    section(renderer,block,view,prev,next,"segment_right",.965625);
                }
                prev=next;
            }
        }
    }
    static void section(Meshes renderer,BlockNeighborhood block,TileModelView view,Frame start,Frame end,String key,double offset){
        var mesh=Meshes.MESHES.get("block/track/"+key);
        if(mesh==null)return;
        float[] q=new float[9];var m=view.getTileModel();int i=view.add(mesh.length);
        for(var tri:mesh){
            var a=tri.vals();
            for(int j=0;j<3;j++){
                int k=j*5;
                P pt=start.vertex(offset+a[k],a[k+1]).mix(end.vertex(offset+a[k],a[k+1]),2*a[k+2]);
                q[3*j]=(float)pt.x;q[3*j+1]=(float)pt.y;q[3*j+2]=(float)pt.z;
            }
            m.setPositions(i,q[0],q[1],q[2],q[3],q[4],q[5],q[6],q[7],q[8])
             .setUvs(i,a[3],a[4],a[8],a[9],a[13],a[14]).setAOs(i,1,1,1)
             .setMaterialIndex(i,renderer.mats[tri.tex()]).setColor(i,1,1,1)
             .setSunlight(i,block.getSunLightLevel()).setBlocklight(i,block.getBlockLightLevel());
            i++;
        }
    }
}
