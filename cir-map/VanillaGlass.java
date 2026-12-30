package cn.rit.cirmap;

import de.bluecolored.bluemap.core.map.TextureGallery;
import de.bluecolored.bluemap.core.map.hires.*;
import de.bluecolored.bluemap.core.map.hires.block.*;
import de.bluecolored.bluemap.core.resources.pack.resourcepack.ResourcePack;
import de.bluecolored.bluemap.core.resources.pack.resourcepack.blockstate.Variant;
import de.bluecolored.bluemap.core.util.math.Color;
import de.bluecolored.bluemap.core.world.BlockState;
import de.bluecolored.bluemap.core.world.block.*;
import static cn.rit.cirmap.CirConnected.*;
import static cn.rit.cirmap.ConnectedMachines.dir;
import static cn.rit.cirmap.ConnectedMachines.yes;

/** Same-block, corner-aware connections. Samples the native sprites in pixel coordinates.
 * Runs in BlueMap's own class loader even on a server without a client texture loader. */
final class VanillaGlass extends Renderer {
    VanillaGlass(ResourcePack pack, TextureGallery gallery, RenderSettings settings){
        super(pack,gallery,settings);
    }
    private static boolean matches(BlockState a, BlockState b){
        return a.getValue().equals(b.getValue()) && a.getNamespace().equals(b.getNamespace());
    }
    private static boolean same(BlockNeighborhood b, Vec at){
        return matches(b.getBlockState(),at.at(b).getBlockState());
    }
    private static boolean arm(BlockState s, Vec v){return yes(s,dir(v));}
    private static boolean joins(BlockNeighborhood b, Vec arm, Vec offset){
        var next=arm.plus(offset).at(b).getBlockState();
        return matches(b.getBlockState(),next) && arm(next,arm.neg());
    }
    private static final Vec ZERO=new Vec(0,0,0);
    private static final Vec[] SIDES={X,X.neg(),Z,Z.neg()};
    @Override public void render(BlockNeighborhood b, Variant variant, TileModelView view, Color color){
        String name=b.getBlockState().getValue();
        boolean pane=name.endsWith("_pane");
        String base=b.getBlockState().getNamespace()+":block/"+(pane?name.substring(0,name.length()-5):name);
        Sheet glass=sheet(base), edge=pane?sheet(base+"_pane_top"):glass;
        if(glass.index()<=0 || edge.index()<=0){vanilla.render(b,variant,view,color);return;}
        boolean clear=base.equals("minecraft:block/glass");
        if(clear || pane)color.set(0,0,0,0,true);
        else color.set(glass.color());
        for(Vec n:NORMAL){
            var adj=n.at(b);
            if(adj.getProperties().isCulling() && (!pane || n.y()!=0))continue;
            Vec right=n.y()!=0?X:new Vec(n.z(),0,-n.x());
            Vec up=n.y()!=0?new Vec(0,0,-n.y()):Y;
            Face face=new Face(view,n,right,up,adj.getSunLightLevel(),adj.getBlockLightLevel());
            if(pane)panes(b,face,glass.index(),edge.index());
            else if(!same(b,n))cube(b,face,glass.index(),clear);
        }
    }

    private static void cube(BlockNeighborhood b,Face f,int mat,boolean clear){
        Vec r=f.r,u=f.u,l=r.neg(),d=u.neg();
        boolean left=same(b,l),right=same(b,r),top=same(b,u),bottom=same(b,d);
        boolean tl=left&&top&&!same(b,l.plus(u)),tr=right&&top&&!same(b,r.plus(u));
        boolean bl=left&&bottom&&!same(b,l.plus(d)),br=right&&bottom&&!same(b,r.plus(d));
        // A missing diagonal leaves exactly one border pixel. No overlapping translucent layers.
        if(!tl&&!tr&&!bl&&!br){
            if(left&&right&&top&&bottom){
                if(!clear)f.draw(mat,8,0,0,16,16,8,8,9,9);
            }else f.draw(mat,8,0,0,16,16,left?1:0,top?1:0,right?15:16,bottom?15:16);
            return;
        }
        // Partition only the two rims that actually need inside corners.
        int y0=tl||tr?1:0,y1=bl||br?15:16;
        f.draw(mat,8,0,y0,16,y1,left?1:0,top?1:y0,right?15:16,bottom?15:y1);
        if(y0==1)rim(f,mat,0,tl,tr,left,right);
        if(y1==15)rim(f,mat,15,bl,br,left,right);
    }
    private static void rim(Face f,int mat,int y,boolean l,boolean r,boolean left,boolean right){
        int v=y==0?1:14;
        if(l)f.draw(mat,8,0,y,1,y+1,0,y,1,y+1);
        if(r)f.draw(mat,8,15,y,16,y+1,15,y,16,y+1);
        f.draw(mat,8,l?1:0,y,r?15:16,y+1,left?1:0,v,right?15:16,v+1);
    }

    private static void panes(BlockNeighborhood b,Face f,int mat,int edge){
        var s=b.getBlockState();
        Vec n=f.n;
        var neighbor=n.at(b);
        if(n.y()!=0){
            var other=neighbor.getBlockState();
            boolean connected=matches(s,other);
            if(!connected)f.draw(edge,8,7,7,9,9,7,7,9,9);
            for(Vec a:SIDES){
                if(!arm(s,a) || (connected && arm(other,a)))continue;
                if(a.x()!=0){
                    // Orient the thin strip along the X arm.
                    Face turn=new Face(f.view,n,f.u,f.r.neg(),f.sky,f.light);
                    int y=a.x()>0?9:0;
                    turn.draw(edge,8,7,y,9,y+7,7,y,9,y+7);
                }else{
                    int y=a.dot(f.u)>0?0:9;
                    f.draw(edge,8,7,y,9,y+7,7,y,9,y+7);
                }
            }
            return;
        }
        Vec l=f.r.neg(),r=f.r;
        boolean left=arm(s,l),right=arm(s,r);
        var above=Y.at(b).getBlockState();var below=Y.neg().at(b).getBlockState();
        boolean top=matches(s,above),bottom=matches(s,below);
        if(!arm(s,n)){
            if(!left&&!right)f.draw(edge,1,7,0,9,16,7,0,9,16);
            else f.draw(mat,1,7,0,9,16,7,top?1:0,9,bottom?15:16);
        }else if(!joins(b,n,ZERO) && !neighbor.getProperties().isCulling()){
            f.draw(edge,8,7,0,9,16,7,0,9,16);
        }
        if(left)side(b,f,mat,l,0,top&&arm(above,l),bottom&&arm(below,l));
        if(right)side(b,f,mat,r,9,top&&arm(above,r),bottom&&arm(below,r));
    }
    private static void side(BlockNeighborhood b,Face f,int mat,Vec a,int x,boolean top,boolean bottom){
        boolean link=joins(b,a,ZERO);
        int u=x==0?1:14;
        boolean notchUp=link&&top&&!joins(b,a,Y),notchDown=link&&bottom&&!joins(b,a,Y.neg());
        int v0=notchUp?1:0,v1=notchDown?15:16;
        if(notchUp)notch(f,mat,x,0,1);
        if(notchDown)notch(f,mat,x,15,14);
        f.draw(mat,1,x,v0,x+7,v1,link&&x==0?u:x,top?1:0,link&&x==9?u+1:x+7,bottom?15:16);
    }

    private static void notch(Face f,int mat,int x,int y,int v){
        int corner=x==0?0:15, start=x==0?1:9;
        f.draw(mat,1,corner,y,corner+1,y+1,corner,y,corner+1,y+1);
        f.draw(mat,1,start,y,start+6,y+1,start,v,start+6,v+1);
    }

    // r cross u = n. Use the 0..16 pixel local frame with a slight inset to avoid texture bleed.
    private record Face(TileModelView view,Vec n,Vec r,Vec u,int sky,int light){
        void draw(int texture,int depth,int x,int y,int x1,int y1,int a,int b,int c,int d){
            float px=(8+n.x()*depth+r.x()*(x-8)+u.x()*(8-y1))/16f;
            float py=(8+n.y()*depth+r.y()*(x-8)+u.y()*(8-y1))/16f;
            float pz=(8+n.z()*depth+r.z()*(x-8)+u.z()*(8-y1))/16f;
            float w=(x1-x)/16f,h=(y1-y)/16f;
            float qx=px+w*r.x(),qy=py+w*r.y(),qz=pz+w*r.z();
            float dx=h*u.x(),dy=h*u.y(),dz=h*u.z();
            float s=(a+.04f)/16,t=(b+.04f)/16,e=(c-.04f)/16,v=(d-.04f)/16;
            var m=view.getTileModel();int i=view.add(2);
            m.setPositions(i,px,py,pz,qx,qy,qz,qx+dx,qy+dy,qz+dz).setUvs(i,s,v,e,v,e,t);
            m.setPositions(i+1,px,py,pz,qx+dx,qy+dy,qz+dz,px+dx,py+dy,pz+dz).setUvs(i+1,s,v,e,t,s,t);
            for(int j=i;j<=i+1;j++)m.setMaterialIndex(j,texture).setColor(j,1,1,1)
                .setSunlight(j,sky).setBlocklight(j,light).setAOs(j,1,1,1);
        }
    }
}
