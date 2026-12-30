package cn.rit.cirmap;

import de.bluecolored.bluemap.core.map.TextureGallery;
import de.bluecolored.bluemap.core.map.hires.*;
import de.bluecolored.bluemap.core.map.hires.block.*;
import de.bluecolored.bluemap.core.resources.pack.resourcepack.ResourcePack;
import de.bluecolored.bluemap.core.resources.pack.resourcepack.blockstate.Variant;
import de.bluecolored.bluemap.core.util.Key;
import de.bluecolored.bluemap.core.util.math.Color;
import de.bluecolored.bluemap.core.world.BlockState;
import de.bluecolored.bluemap.core.world.block.*;
import de.bluecolored.bluemap.core.world.mca.blockentity.*;
import de.bluecolored.bluenbt.NBTName;
import java.util.HashMap;
import java.util.Map;

/** Static, read-only BlueMap 5.7 render extension. No access to the game JVM's level or player data. */
public final class CirConnected implements Runnable {
    public static class Vault extends MCABlockEntity {
        @NBTName("Controller") public int[] controller;
        boolean same(Vault v) {
            for(int i=0;i<3;i++) if(origin(i)!=v.origin(i)) return false;
            return true;
        }
        private int origin(int i) {
            if(controller!=null && controller.length==3) return controller[i];
            return i==0 ? getX() : i==1 ? getY() : getZ();
        }
    }
    public void run() {
        ConnectedMachines.install();
        AeCable.install();
        Camouflage.install();
        BlockEntityType.REGISTRY.register(new BlockEntityType.Impl(new Key("create","package_frogport"),Frogport.Port.class));
        BlockRendererType.REGISTRY.register(new BlockRendererType.Impl(new Key("cir","frogport"),Frogport::new));
        BlockRendererType.REGISTRY.register(new BlockRendererType.Impl(new Key("cir","glass"), VanillaGlass::new));
        BlockRendererType.REGISTRY.register(new BlockRendererType.Impl(new Key("cir","mesh"), Meshes::new));
        BlockEntityType.REGISTRY.register(new BlockEntityType.Impl(new Key("create","item_vault"),Vault.class));
        BlockEntityType.REGISTRY.register(new BlockEntityType.Impl(new Key("create","track"),TrackCurves.class));
        BlockRendererType.REGISTRY.register(new BlockRendererType.Impl(new Key("cir","connected"), Renderer::new));
    }
    record Vec(int x,int y,int z) {
        Vec neg(){return new Vec(-x,-y,-z);}
        Vec plus(Vec b){return new Vec(x+b.x,y+b.y,z+b.z);}
        ExtendedBlock at(BlockNeighborhood b){return b.getNeighborBlock(x,y,z);}
        int dot(Vec v){return x*v.x+y*v.y+z*v.z;}
        Vec cross(Vec v){return new Vec(y*v.z-z*v.y,z*v.x-x*v.z,x*v.y-y*v.x);}
    }
    static final Vec X=new Vec(1,0,0),Y=new Vec(0,1,0),Z=new Vec(0,0,1);
    static final Vec[] NORMAL={Y,Y.neg(),X,X.neg(),Z,Z.neg()};
    static int rect(boolean l, boolean r, boolean u, boolean d) {
        return (l?(r?2:3):(r?1:0))+4*(u?(d?1:2):(d?0:3));
    }
    // The 8x8 Create atlas includes inside corners. A diagonal only matters when both sides exist.
    static int omni(boolean l,boolean r,boolean u,boolean d,boolean ul,boolean ur,boolean dl,boolean dr){
        int x=(u?1:0)+(d?2:0), y=(l?1:0)+(r?2:0), edges=Integer.bitCount(x)+Integer.bitCount(y);
        if(edges==4)return x+(ur?1:0)+(ul?2:0)+8*(y+(dl?1:0)+(dr?2:0));
        if(edges==3){
            if(!r && (ul||dl))return 31+(dl?1:0)+(ul?2:0);
            if(!l && (ur||dr))return 39+(dr?1:0)+(ur?2:0);
            if(!d && (ul||ur))return 47+(ul?1:0)+(ur?2:0);
            if(!u && (dl||dr))return 55+(dl?1:0)+(dr?2:0);
        }
        if(edges==2 && (ul||ur||dl||dr))x+=3;
        return x+8*y;
    }
    /** Precompiled from the local Create OBJ resources. No external model loader or GPU required. */
    static final class Meshes implements BlockRenderer {
        record Triangle(int tex,float[] vals) {}
        private static Map<String,Triangle[]> load() {
            Map<String,Triangle[]> result=new HashMap<>();
            try(var in=new java.io.DataInputStream(Meshes.class.getResourceAsStream("models.bin"))){
                names=new String[in.readUnsignedByte()];
                for(int i=0;i<names.length;i++)names[i]=in.readUTF();
                for(int n=in.readUnsignedByte();n>0;n--){
                    String name=in.readUTF();
                    Triangle[] mesh=new Triangle[in.readUnsignedShort()];
                    for(int i=0;i<mesh.length;i++){
                        int k=in.readUnsignedByte();float[] v=new float[15];
                        for(int j=0;j<15;j++)v[j]=in.readFloat();
                        mesh[i]=new Triangle(k,v);
                    }
                    result.put(name,mesh);
                }
            }catch(java.io.IOException | RuntimeException ex){
                System.err.println("[CIRMap] OBJ meshes unavailable: "+ex.getClass().getSimpleName());
            }
            return result;
        }
        static String[] names={};
        static final Map<String,Triangle[]> MESHES=load();
        final int[] mats=new int[names.length];
        final ResourceModelRenderer vanilla;
        Meshes(ResourcePack p,TextureGallery g,RenderSettings s){
            vanilla=new ResourceModelRenderer(p,g,s);
            for(int i=0;i<names.length;i++)mats[i]=g.get(p.getTexturePath(names[i]));
        }
        public void render(BlockNeighborhood b, Variant v, TileModelView view, Color color){
            if(b.getBlockEntity() instanceof TrackCurves track)track.draw(this,b,view);
            var mesh=MESHES.get(v.getModel().getValue());
            if(mesh==null){vanilla.render(b,v,view,color);return;}
            int angle=Math.floorMod(Math.round(v.getY()/90),4);
            int cs=new int[]{1,0,-1,0}[angle],sn=new int[]{0,1,0,-1}[angle];
            int ax=Math.floorMod(Math.round(v.getX()/90),4);
            int cx=new int[]{1,0,-1,0}[ax],sx=new int[]{0,1,0,-1}[ax];
            float[] q=new float[15];var m=view.getTileModel();
            int i=view.add(mesh.length);
            for(Triangle t:mesh){
                float[] a=t.vals;
                for(int k=0;k<15;k+=5){
                    float z=cx*(a[k+2]-.5f)-sx*(a[k+1]-.5f);
                    q[k+1]=.5f+cx*(a[k+1]-.5f)+sx*(a[k+2]-.5f);
                    q[k]=.5f+cs*(a[k]-.5f)-sn*z;
                    q[k+2]=.5f+sn*(a[k]-.5f)+cs*z;
                }
                m.setPositions(i,q[0],q[1],q[2],q[5],q[6],q[7],q[10],q[11],q[12])
                 .setUvs(i,a[3],a[4],a[8],a[9],a[13],a[14]).setAOs(i,1,1,1)
                 .setMaterialIndex(i,mats[t.tex]).setColor(i,1,1,1)
                 .setSunlight(i,b.getSunLightLevel()).setBlocklight(i,b.getBlockLightLevel());
                i++;
            }
            color.set(.24f,.22f,.20f,.5f,true);
        }
    }
    record Sheet(int index,Color color){}
    static class Renderer implements BlockRenderer {
        final ResourcePack pack;
        final TextureGallery gallery;
        final ResourceModelRenderer vanilla;
        final Map<String,Sheet> sheets = new HashMap<>();
        Renderer(ResourcePack p, TextureGallery g, RenderSettings s){
            pack=p;gallery=g;vanilla=new ResourceModelRenderer(p,g,s);
        }
        Sheet sheet(String key){
            return sheets.computeIfAbsent(key,k->{
                var path=pack.getTexturePath(k);
                var tex=path==null?null:pack.getTexture(path);
                return tex==null?new Sheet(0,new Color()):new Sheet(gallery.get(path),tex.getColorPremultiplied());
            });
        }
        static boolean shellFace(BlockState state,Vec n){
            String k=state.getValue();
            if(!k.contains("_glass_encased_"))return true;
            int axis=switch(state.getProperties().getOrDefault("axis","y")){case "x"->n.x;case "y"->n.y;default->n.z;};
            if(k.endsWith("_cogwheel"))return axis!=0 && !"true".equals(state.getProperties().get(axis>0?"top_shaft":"bottom_shaft"));
            return axis==0;
        }
        static String material(BlockState s){
            var k=s.getValue();
            int i=k.indexOf("_glass_encased_");
            return i<0?k:k.substring(0,i)+"_glass_casing";
        }
        static boolean connected(BlockNeighborhood b,Vec v,boolean vault,Vec n){
            var other=v.at(b);
            var state=b.getBlockState();var os=other.getBlockState();
            if(!os.getNamespace().equals(state.getNamespace()) || !material(os).equals(material(state)))return false;
            if(!vault)return shellFace(os,n);
            return b.getBlockEntity() instanceof Vault a && other.getBlockEntity() instanceof Vault c && a.same(c);
        }
        static int index(BlockNeighborhood b,Vec right,Vec up,boolean vault,String name,Vec n){
            Vec left=right.neg(),down=up.neg();
            boolean l=connected(b,left,vault,n),r=connected(b,right,vault,n),u=connected(b,up,vault,n),d=connected(b,down,vault,n);
            if(vault)return rect(l,r,u,d);
            if(name.equals("horizontal_framed_glass"))return l?(r?1:3):(r?2:0);
            if(name.equals("vertical_framed_glass"))return (u?1:0)+(d?2:0);
            return omni(l,r,u,d,l&&u&&connected(b,left.plus(up),false,n),r&&u&&connected(b,right.plus(up),false,n),
                l&&d&&connected(b,left.plus(down),false,n),r&&d&&connected(b,right.plus(down),false,n));
        }
        public void render(BlockNeighborhood b, Variant variant, TileModelView view, Color color){
            BlockState s=b.getBlockState();
            String id=material(s);
            boolean container=id.endsWith("_shipping_container");
            boolean vault=id.equals("item_vault") || container,xAxis="x".equals(s.getProperties().get("axis"));
            if(vault && !(b.getBlockEntity() instanceof Vault)){vanilla.render(b,variant,view,color);return;}
            boolean tinted=id.contains("tinted_glass");
            int width=vault?4:(id.equals("horizontal_framed_glass")||id.equals("vertical_framed_glass"))?2:8;
            String glass=(s.getNamespace().equals("create")?"create:block/palettes/":"createprism:block/")+id+"_connected";
            String size="true".equals(s.getProperties().get("large"))?"_large":"_medium";
            if(!vault && sheet(glass).index<=0){vanilla.render(b,variant,view,color);return;}
            String vaultRoot=container?"createdeco:block/palettes/shipping_containers/"+id.substring(0,id.length()-19)+"/vault_":"create:block/vault/vault_";
            if(vault && sheet(vaultRoot+"front"+size).index<=0){vanilla.render(b,variant,view,color);return;}
            for(Vec n:NORMAL){
                if(!shellFace(s,n))continue;
                var neighbor=n.at(b);
                if(neighbor.getProperties().isCulling() || connected(b,n,vault,n))continue;
                int sky=neighbor.getSunLightLevel(),light=neighbor.getBlockLightLevel();
                Vec right=n.y!=0?X:new Vec(n.z,0,-n.x),up=n.y!=0?new Vec(0,0,-n.y):Y;
                String key=glass;
                if(vault){
                    boolean end=xAxis?n.x!=0:n.z!=0;
                    String face=n.y>0?"top":n.y<0?"bottom":end?"front":"side";
                    key=vaultRoot+face+size;
                    if(n.y!=0 && xAxis){right=Z;up=new Vec(n.y,0,0);}
                    if(n.y==0 && !end){right=new Vec(0,n.x+n.z,0);up=xAxis?X:Z.neg();}
                }
                int frame=index(b,right,up,vault,id,n);
                Sheet material=sheet(key);
                if(n.y>0){
                    if(vault || tinted)color.set(material.color);
                    else color.set(0,0,0,0,true);
                }
                if(!vault && !tinted && frame==54)continue;
                quad(view,n,right,up,material.index,frame,width,sky,light);
            }
        }
        static void quad(TileModelView view,Vec n,Vec r,Vec u,int texture,int frame,int side,int sun,int light){
            float a=(frame%side+.001f)/side,b=(frame/side+.001f)/side,c=a+.998f/side,d=b+.998f/side;
            // Use an outward winding even for a mirrored face on a horizontal vault.
            if(r.cross(u).dot(n)<0){r=r.neg();float t=a;a=c;c=t;}
            int i=view.add(2);
            var m=view.getTileModel();
            int x=(1+n.x-r.x-u.x)/2,y=(1+n.y-r.y-u.y)/2,z=(1+n.z-r.z-u.z)/2;
            int x1=x+r.x,y1=y+r.y,z1=z+r.z,x2=x1+u.x,y2=y1+u.y,z2=z1+u.z;
            m.setPositions(i,x,y,z,x1,y1,z1,x2,y2,z2).setUvs(i,a,d,c,d,c,b);
            m.setPositions(i+1,x,y,z,x2,y2,z2,x+u.x,y+u.y,z+u.z).setUvs(i+1,a,d,c,b,a,b);
            for(int t=i;t<=i+1;t++){
                m.setMaterialIndex(t,texture).setColor(t,1,1,1).setSunlight(t,sun).setBlocklight(t,light).setAOs(t,1,1,1);
            }
        }
    }
}
