package cn.rit.cirmap;

import java.util.*;
import de.bluecolored.bluemap.core.map.TextureGallery;
import de.bluecolored.bluemap.core.map.hires.TileModelView;
import de.bluecolored.bluemap.core.resources.pack.resourcepack.ResourcePack;
import de.bluecolored.bluemap.core.util.math.Color;
import de.bluecolored.bluemap.core.world.block.*;
import static cn.rit.cirmap.Camouflage.*;
import static cn.rit.cirmap.CirConnected.*;

/** Project connected material onto the exposed faces of a partial block.
 * Probe each half of a tread separately so a concave corner never covers a missing quadrant. */
final class MimicSurface {
    private final ResourcePack pack;
    private final TextureGallery gallery;
    private final Map<String,Sheet> sheets=new HashMap<>();
    int facade=-1;
    List<Box> strips=List.of();
    MimicSurface(ResourcePack p,TextureGallery g){pack=p;gallery=g;}
    private Sheet sheet(String id){
        return sheets.computeIfAbsent(id,k->{
            var path=pack.getTexturePath(k+"_connected");
            var t=path==null?null:pack.getTexture(path);
            return t==null?new Sheet(0,new Color()):new Sheet(gallery.get(path),t.getColorPremultiplied());
        });
    }
    boolean render(String material,Box piece,BlockNeighborhood block,TileModelView view,Color color){
        String tile=switch(material){
            case "create:brass_casing","create:andesite_casing","create:copper_casing","create:railway_casing" ->
                "create:block/"+material.substring(7);
            case "create:framed_glass","create:tinted_framed_glass" -> "create:block/palettes/"+material.substring(7);
            default -> material.startsWith("createprism:")&&material.endsWith("_glass_casing")?
                    "createprism:block/"+material.substring(12):null;
        };
        if(tile==null)return false;
        Sheet atlas=sheet(tile);
        if(atlas.index()<=0)return false;
        boolean rail=material.equals("create:railway_casing");
        Sheet side=rail?sheet(tile+"_side"):atlas;
        if(material.contains("glass"))color.set(0,0,0,0,true);else color.set(atlas.color());
        Surface s=new Surface(block,material,view);
        for(Vec n:NORMAL)s.draw(piece,n,n.y()==0&&side.index()>0?side.index():atlas.index());
        return true;
    }
    private static float lo(Box b,Vec a){
        return a.x()>0?b.x():a.x()<0?16-b.x()-b.w():a.y()>0?b.y():a.y()<0?16-b.y()-b.h():a.z()>0?b.z():16-b.z()-b.d();
    }
    private static float hi(Box b,Vec a){return 16-lo(b,a.neg());}
    private static boolean has(Box b,float x,float y,float z){
        return x>=b.x()&&x<b.x()+b.w()&&y>=b.y()&&y<b.y()+b.h()&&z>=b.z()&&z<b.z()+b.d();
    }
    private final class Surface {
        final BlockNeighborhood host;
        final String mat;
        final TileModelView view;
        final boolean enabled;
        final Map<Integer,List<Box>> cache=new HashMap<>();
        Vec normal,right,down;
        int sun,light,tex;
        float plane;
        Surface(BlockNeighborhood b,String id,TileModelView v){
            host=b;mat=id;view=v;
            enabled=!(b.getBlockEntity() instanceof Camouflage be)||be.connected;
        }
        List<Box> shapes(int x,int y,int z){
            boolean own=x==0&&y==0&&z==0;
            if(!own&&!enabled)return List.of();
            var block=host.getNeighborBlock(x,y,z);
            var state=block.getBlockState();
            if(block.getBlockEntity() instanceof Camouflage be){
                if(!own&&!be.connected)return List.of();
                List<Box> boxes=new ArrayList<>(3);
                for(Piece p:new Parts(be,state))if(mat.equals(p.mat().name))boxes.add(p.box());
                return boxes;
            }
            if(facade>=0&&block.getBlockEntity() instanceof AeCable bus){
                if(own)return strips;
                var cover=bus.facade(facade);
                if(cover!=null&&mat.equals(cover.name))return List.of(FULL.side(facade,2/16f));
            }
            return mat.equals(ConnectedMachines.key(state))?List.of(FULL):List.of();
        }
        boolean filled(float a,float b,float offset){
            float x=8+normal.x()*(plane+offset)+right.x()*(a-8)+down.x()*(b-8);
            float y=8+normal.y()*(plane+offset)+right.y()*(a-8)+down.y()*(b-8);
            float z=8+normal.z()*(plane+offset)+right.z()*(a-8)+down.z()*(b-8);
            int i=x<0?-1:x>=16?1:0,j=y<0?-1:y>=16?1:0,k=z<0?-1:z>=16?1:0;
            int key=i+3*j+9*k;
            List<Box> boxes=cache.get(key);
            if(boxes==null){boxes=shapes(i,j,k);cache.put(key,boxes);}
            for(Box box:boxes)if(has(box,x-i*16,y-j*16,z-k*16))return true;
            return false;
        }
        boolean open(float a,float b){return filled(a,b,-.125f)&&!filled(a,b,.125f);}
        void draw(Box box,Vec n,int texture){
            normal=n;tex=texture;
            right=n.y()!=0?X:new Vec(n.z(),0,-n.x());
            down=n.y()!=0?new Vec(0,0,n.y()):Y.neg();
            plane=hi(box,n)-8;
            var adj=n.at(host);
            if(plane==8&&adj.getProperties().isCulling())return;
            sun=plane==8?adj.getSunLightLevel():host.getSunLightLevel();
            light=plane==8?adj.getBlockLightLevel():host.getBlockLightLevel();
            float x0=lo(box,right),x1=hi(box,right),y0=lo(box,down),y1=hi(box,down);
            for(float x=x0;x<x1;){
                float x2=x<8?Math.min(8,x1):x1;
                for(float y=y0;y<y1;){
                    float y2=y<8?Math.min(8,y1):y1;
                    part(x,y,x2,y2);
                    y=y2;
                }
                x=x2;
            }
        }
        void part(float x,float y,float x2,float y2){
            float a=(x+x2)/2,b=(y+y2)/2;
            if(filled(a,b,.125f))return;
            float l=x-.125f,r=x2+.125f,t=y-.125f,d=y2+.125f;
            boolean L=open(l,b),R=open(r,b),U=open(a,t),D=open(a,d);
            int frame=omni(L,R,U,D,L&&U&&open(l,t),R&&U&&open(r,t),L&&D&&open(l,d),R&&D&&open(r,d));
            // Crop outer edges at their original pixel scale, even for an isolated 8 x 8 corner.
            for(int i=0;i<(!L&&!R?2:1);i++){
                float left=i==1?a:x,end=!L&&!R&&i==0?a:x2;
                float u=i==1||L&&!R?16-(end-left):!L?0:left;
                for(int j=0;j<(!U&&!D?2:1);j++){
                    float top=j==1?b:y,bottom=!U&&!D&&j==0?b:y2;
                    float v=j==1||U&&!D?16-(bottom-top):!U?0:top;
                    quad(left,top,end,bottom,16*(frame%8)+u,16*(frame/8)+v);
                }
            }
        }
        void quad(float x,float y,float x1,float y1,float a,float b){
            float px=(8+normal.x()*plane+right.x()*(x-8)+down.x()*(y1-8))/16;
            float py=(8+normal.y()*plane+right.y()*(x-8)+down.y()*(y1-8))/16;
            float pz=(8+normal.z()*plane+right.z()*(x-8)+down.z()*(y1-8))/16;
            float w=(x1-x)/16,h=(y1-y)/16;
            float qx=px+w*right.x(),qy=py+w*right.y(),qz=pz+w*right.z();
            float dx=-h*down.x(),dy=-h*down.y(),dz=-h*down.z();
            float s=(a+.015f)/128,t=(b+.015f)/128,e=(a+x1-x-.015f)/128,v=(b+y1-y-.015f)/128;
            var m=view.getTileModel();int i=view.add(2);
            m.setPositions(i,px,py,pz,qx,qy,qz,qx+dx,qy+dy,qz+dz).setUvs(i,s,v,e,v,e,t);
            m.setPositions(i+1,px,py,pz,qx+dx,qy+dy,qz+dz,px+dx,py+dy,pz+dz).setUvs(i+1,s,v,e,t,s,t);
            for(int j=i;j<=i+1;j++)m.setMaterialIndex(j,tex).setColor(j,1,1,1)
                    .setSunlight(j,sun).setBlocklight(j,light).setAOs(j,1,1,1);
        }
    }
}
