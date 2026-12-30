package cn.rit.cirmap;

import java.util.*;
import de.bluecolored.bluemap.core.map.TextureGallery;
import de.bluecolored.bluemap.core.map.hires.*;
import de.bluecolored.bluemap.core.map.hires.block.*;
import de.bluecolored.bluemap.core.resources.pack.resourcepack.ResourcePack;
import de.bluecolored.bluemap.core.resources.pack.resourcepack.blockstate.Variant;
import de.bluecolored.bluemap.core.util.Key;
import de.bluecolored.bluemap.core.util.math.Color;
import de.bluecolored.bluemap.core.world.BlockState;
import de.bluecolored.bluemap.core.world.block.BlockNeighborhood;
import de.bluecolored.bluemap.core.world.mca.blockentity.*;
import de.bluecolored.bluenbt.NBTName;
import static cn.rit.cirmap.ConnectedMachines.prop;

/** Material snapshots deliberately omit consumed items, filters, inventories and owners. */
public final class Camouflage extends MCABlockEntity {
    public static class Props {
        public String axis,facing,half,type;
        Map<String,String> values(){
            Map<String,String> m=new HashMap<>();
            if(axis!=null)m.put("axis",axis);
            if(facing!=null)m.put("facing",facing);
            if(half!=null)m.put("half",half);
            if(type!=null)m.put("type",type);
            return m;
        }
    }
    public static class Material {
        @NBTName("Name") public String name;
        @NBTName("Properties") public Props properties;
    }
    public static final class Layer {public Material material;}
    public static final class Layers {public Layer top,bottom;}
    @NBTName("Material") public Material skin;
    @NBTName("EnableCT") public boolean connected=true;
    @NBTName("material_data") public Layers layers;
    public static void install(){
        for(String id:List.of("create:copycat","copycats:copycat","copycats:multistate_copycat")){
            String[] parts=id.split(":");
            BlockEntityType.REGISTRY.register(new BlockEntityType.Impl(new Key(parts[0],parts[1]),Camouflage.class));
        }
        BlockRendererType.REGISTRY.register(new BlockRendererType.Impl(new Key("cir","mimic"),Mimic::new));
    }

    // Dimensions in sixteenths. Values 0..5 follow the same face order as AeCable.
    record Box(float x,float y,float z,float w,float h,float d){
        Box side(int side,float fraction){
            return switch(side){
                case 0->new Box(x,y,z,w,h,d*fraction);
                case 1->new Box(x,y,z+d*(1-fraction),w,h,d*fraction);
                case 2->new Box(x+w*(1-fraction),y,z,w*fraction,h,d);
                case 3->new Box(x,y,z,w*fraction,h,d);
                case 4->new Box(x,y,z,w,h*fraction,d);
                default->new Box(x,y+h*(1-fraction),z,w,h*fraction,d);
            };
        }
        Box middle(int axis){
            return new Box(axis==0?0:4,axis==1?0:4,axis==2?0:4,axis==0?16:8,axis==1?16:8,axis==2?16:8);
        }
    }
    static final Box FULL=new Box(0,0,0,16,16,16);
    static int dir(String facing){
        return switch(facing){case "south"->1;case "east"->2;case "west"->3;case "down"->4;case "up"->5;default->0;};
    }
    record Piece(Material mat,Box box){}
    static final class Parts extends ArrayList<Piece> {
        void add(Material mat,Box box){if(mat!=null&&mat.name!=null)add(new Piece(mat,box));}
        Parts(Camouflage be,BlockState s){
            String name=s.getValue(),axis=prop(s,"axis");
            int face=dir(prop(s,"facing")),half="top".equals(prop(s,"half"))?5:4;
            Material mat=be.skin;
            switch(name){
                case "copycat_panel" -> add(mat,FULL.side(face^1,3/16f));
                case "copycat_step" -> add(mat,FULL.side(face,.5f).side(half,.5f));
                case "copycat_beam" -> add(mat,FULL.middle("x".equals(axis)?0:"y".equals(axis)?1:2));
                case "copycat_slab" -> {
                    int plus="x".equals(axis)?2:"y".equals(axis)?5:1;
                    String type=prop(s,"type");
                    if(be.layers!=null){
                        if(!"bottom".equals(type)&&be.layers.top!=null)
                            add(be.layers.top.material,FULL.side(plus,.5f));
                        if(!"top".equals(type)&&be.layers.bottom!=null)
                            add(be.layers.bottom.material,FULL.side(plus^1,.5f));
                    }
                }
                case "copycat_stairs" -> {
                    String shape=prop(s,"shape");
                    int right=switch(face){case 0->2;case 1->3;case 2->1;default->0;};
                    int turn=shape.endsWith("_right")?right:right^1;
                    Box low=FULL.side(half,.5f),high=FULL.side(half^1,.5f);
                    add(mat,low);
                    Box step=high.side(face,.5f);
                    add(mat,shape.startsWith("outer")?step.side(turn,.5f):step);
                    if(shape.startsWith("inner"))add(mat,high.side(face^1,.5f).side(turn,.5f));
                }
                default -> add(mat,FULL);
            }
        }
    }
    static final class Skins {
        final ResourcePack pack;
        final ResourceModelRenderer vanilla;
        final MimicSurface surface;
        Skins(ResourcePack p,ResourceModelRenderer r,TextureGallery g){pack=p;vanilla=r;surface=new MimicSurface(p,g);}
        boolean box(Material mat,Box box,BlockNeighborhood block,TileModelView view,Color c){
            if(mat==null||mat.name==null||mat.name.length()>160||mat.name.contains("..")||
                !mat.name.matches("[a-z0-9_.-]+:[a-z0-9_./-]+")||mat.name.equals("minecraft:air"))return false;
            if(surface.render(mat.name,box,block,view,c))return true;
            var state=new BlockState(mat.name,mat.properties==null?Map.of():mat.properties.values());
            var model=pack.getBlockState(state);
            if(model==null||model==pack.getBlockState(ResourcePack.MISSING_BLOCK_STATE))return false;
            int start=view.getStart(),first=view.getTileModel().size();
            // Isolate each layer: the resource renderer rotates all triangles in its current view.
            model.forEach(state,0,0,0,v->{
                if(v.getModel()==null||v.getModel().equals(ResourcePack.MISSING_BLOCK_MODEL))return;
                vanilla.render(block,v,view.initialize(),c);
            });
            view.initialize(first);
            boolean drawn=view.getSize()>0;
            if(drawn)view.scale(box.w/16,box.h/16,box.d/16).translate(box.x/16,box.y/16,box.z/16);
            view.initialize(start);
            return drawn;
        }
        void facade(Material mat,int face,float radius,BlockNeighborhood block,TileModelView view,Color c){
            surface.facade=face;
            Box skin=FULL.side(face,2/16f);
            if(radius<=0){surface.strips=List.of(skin);box(mat,skin,block,view,c);return;}
            var strips=new ArrayList<Box>(4);
            // Keep the original AE2 part or cable accessible through a centered opening.
            int horizontal=face/2==1?1:2,vertical=face/2==2?1:5;
            float border=(8-radius)/16f;
            for(int side:new int[]{horizontal,horizontal^1})strips.add(skin.side(side,border));
            Box strip=skin.side(horizontal,.5f+radius/16).side(horizontal^1,2*radius/(8+radius));
            for(int side:new int[]{vertical,vertical^1})strips.add(strip.side(side,border));
            surface.strips=strips;
            for(Box part:strips)box(mat,part,block,view,c);
        }
    }
    static final class Mimic implements BlockRenderer {
        final Skins skins;
        Mimic(ResourcePack p,TextureGallery g,RenderSettings s){skins=new Skins(p,new ResourceModelRenderer(p,g,s),g);}
        public void render(BlockNeighborhood b,Variant v,TileModelView view,Color c){
            int first=view.getTileModel().size();
            if(b.getBlockEntity() instanceof Camouflage be){
                BlockState s=b.getBlockState();
                Parts parts=new Parts(be,s);
                boolean painted=false;
                for(Piece p:parts)painted|=skins.box(p.mat,p.box,b,view,c);
                if(painted)return;
            }
            if(view.getTileModel().size()==first)skins.vanilla.render(b,v,view,c);
        }
    }
}
