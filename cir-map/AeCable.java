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
import java.util.*;
import static cn.rit.cirmap.CirConnected.*;

/** AE2 19 multipart snapshot. Read only part ids and facade block names, never grid/channel or inventory state. */
public final class AeCable extends MCABlockEntity {
    public static final class Part { @NBTName("id") public String id; }
    public static final class Cover extends Camouflage.Material {}
    @NBTName("cable") public Part cable;
    @NBTName("north") public Part north;
    @NBTName("south") public Part south;
    @NBTName("east") public Part east;
    @NBTName("west") public Part west;
    @NBTName("down") public Part down;
    @NBTName("up") public Part up;
    @NBTName("facadeNorth") public Cover facadeNorth;
    @NBTName("facadeSouth") public Cover facadeSouth;
    @NBTName("facadeEast") public Cover facadeEast;
    @NBTName("facadeWest") public Cover facadeWest;
    @NBTName("facadeDown") public Cover facadeDown;
    @NBTName("facadeUp") public Cover facadeUp;
    static void install(){
        BlockEntityType.REGISTRY.register(new BlockEntityType.Impl(new Key("ae2","cable_bus"),AeCable.class));
        BlockRendererType.REGISTRY.register(new BlockRendererType.Impl(new Key("cir","ae_bus"),BusRenderer::new));
    }
    private static final Vec[] DIR={Z.neg(),Z,X,X.neg(),Y.neg(),Y};
    private Part part(int i){return switch(i){case 0->north;case 1->south;case 2->east;case 3->west;case 4->down;default->up;};}
    Cover facade(int i){return switch(i){case 0->facadeNorth;case 1->facadeSouth;case 2->facadeEast;case 3->facadeWest;case 4->facadeDown;default->facadeUp;};}
    private static String path(Part p){
        if(p==null||p.id==null||p.id.length()>128)return "";
        return p.id.substring(p.id.indexOf(':')+1);
    }
    private record Wire(String id,String dye,boolean dense,boolean glass){}
    private static final Map<String,Wire> WIRES=new HashMap<>();
    static {
        for(String color:"white orange magenta light_blue yellow lime pink gray light_gray cyan purple blue brown green red black fluix".split(" "))
            for(String kind:List.of("glass","covered","smart","covered_dense","smart_dense")){
                String id=color+"_"+kind+"_cable";
                WIRES.put(id,new Wire(id,color,kind.endsWith("_dense"),kind.equals("glass")));
            }
    }
    private static boolean bridge(String part){
        return part.equals("quartz_fiber") || part.endsWith("toggle_bus");
    }
    private static boolean device(BlockState s,int face){
        String name=s.getValue();
        if(s.getNamespace().equals("extendedae_plus") && name.endsWith("wireless_transceiver"))return true;
        if(s.getNamespace().equals("ae2") && name.equals("growth_accelerator")){
            int axis=switch(s.getProperties().getOrDefault("facing","")){
                case "north","south" -> 0;
                case "east","west" -> 1;
                case "up","down" -> 2;
                default -> -1;
            };
            return axis==face/2;
        }
        return switch(s.getNamespace()){
            case "ae2" -> switch(name){
                case "controller","drive","chest","interface","pattern_provider","energy_acceptor",
                     "energy_cell","dense_energy_cell","creative_energy_cell","io_port","wireless_access_point",
                     "crafting_unit","crafting_accelerator","crafting_monitor","molecular_assembler",
                     "spatial_io_port","spatial_anchor","spatial_pylon","quantum_ring",
                     "inscriber","charger","vibration_chamber" -> true;
                default -> name.endsWith("_crafting_storage");
            };
            case "extendedae","advanced_ae","ae2lt","extendedae_plus","neoecoae","appflux","appliedflux","megacells" ->
                name.endsWith("drive")||name.endsWith("interface")||name.endsWith("provider")||name.endsWith("controller")
                ||name.endsWith("assembler")||name.endsWith("acceptor")||name.endsWith("access_point")
                ||name.equals("ex_charger")||name.equals("tianshu_supercomputer_port")||name.endsWith("me_port")||name.endsWith("energy_cell")||name.endsWith("crafting_storage");
            default -> false;
        };
    }
    static boolean canJoin(String a,String b){
        Wire wa=WIRES.get(a),wb=WIRES.get(b);
        return wa!=null && wb!=null && (wa.dye.equals(wb.dye)||wa.dye.equals("fluix")||wb.dye.equals("fluix"));
    }
    private static boolean join(BlockNeighborhood b,int i,Wire w){
        ExtendedBlock next=DIR[i].at(b);
        if(next.getBlockEntity() instanceof AeCable n){
            String tip=path(n.part(i^1));
            if(!tip.isEmpty())return bridge(tip);
            return canJoin(w.id,path(n.cable));
        }
        return device(next.getBlockState(),i);
    }
    private static String kind(String p){
        if(p.isEmpty())return "";
        if(p.contains("annihilation_plane"))return "annihilation_plane";
        if(p.contains("formation_plane"))return "formation_plane";
        if(p.contains("import_bus"))return "import_bus";
        if(p.contains("export_bus"))return "export_bus";
        if(p.contains("storage_bus"))return "storage_bus";
        if(p.contains("level_emitter"))return "level_emitter";
        if(p.contains("pattern_provider"))return "pattern_provider";
        if(p.contains("interface"))return "interface";
        if(p.contains("pattern_access"))return "pattern_access_terminal";
        if(p.contains("pattern_encoding"))return "pattern_encoding_terminal";
        if(p.contains("crafting_terminal"))return "crafting_terminal";
        if(p.contains("terminal"))return "terminal";
        if(p.contains("p2p_tunnel"))return switch(p){
            case "fluid_p2p_tunnel"->"p2p_fluids"; case "item_p2p_tunnel"->"p2p_items";
            case "redstone_p2p_tunnel"->"p2p_redstone"; case "fe_p2p_tunnel","energy_p2p_tunnel"->"p2p_fe";
            case "light_p2p_tunnel"->"p2p_light"; default->"p2p_me";};
        return switch(p){
            case "quartz_fiber","toggle_bus","inverted_toggle_bus","cable_anchor","storage_monitor",
                 "conversion_monitor","energy_acceptor" -> p;
            default -> "storage_bus";
        };
    }
    private static int depth(String kind){
        return switch(kind){
            case "annihilation_plane","formation_plane"->2;
            case "terminal","crafting_terminal","pattern_encoding_terminal","pattern_access_terminal","storage_monitor","conversion_monitor"->3;
            case "import_bus","export_bus","level_emitter","toggle_bus","inverted_toggle_bus"->5;
            case "quartz_fiber","cable_anchor"->6;
            default->4;
        };
    }
    static final class BusRenderer implements BlockRenderer {
        private final ResourcePack pack;
        private final ResourceModelRenderer vanilla;
        private final Camouflage.Skins skins;
        private final Map<String,List<Variant>> cached=new HashMap<>();
        BusRenderer(ResourcePack p, TextureGallery g, RenderSettings s){
            pack=p;vanilla=new ResourceModelRenderer(p,g,s);skins=new Camouflage.Skins(p,vanilla,g);
        }
        private List<Variant> variants(String name,int facing){
            return cached.computeIfAbsent(name+"/"+facing,k->{
                var state=new BlockState("cir:ae_"+name,Map.of("facing",Integer.toString(facing)));
                var choices=new ArrayList<Variant>();
                var model=pack.getBlockState(state);
                if(model!=null)model.forEach(state,0,0,0,choices::add);
                return choices;
            });
        }
        private void draw(String name,int facing,BlockNeighborhood b,TileModelView view,Color c){
            // ResourceModelRenderer rotates every face in the view. Bound each layer to its own slice.
            int start=view.getStart();
            for(var v:variants(name,facing))vanilla.render(b,v,view.initialize(),c);
            view.initialize(start);
        }
        public void render(BlockNeighborhood b, Variant fallback, TileModelView view, Color c){
            if(!(b.getBlockEntity() instanceof AeCable bus))return;
            Wire w=WIRES.get(path(bus.cable));
            int links=0,parts=0;
            for(int i=0;i<6;i++){
                if(bus.part(i)!=null)parts|=1<<i;
                else if(w!=null&&join(b,i,w))links|=1<<i;
            }
            if(w!=null){
                if(parts==0&&(links==3||links==12||links==48)){
                    draw(w.id+"_straight",Integer.numberOfTrailingZeros(links),b,view,c);
                }else{
                    draw(w.id+"_center",0,b,view,c);
                    for(int i=0;i<6;i++)if((links&(1<<i))!=0)draw(w.id+"_connection",i,b,view,c);
                }
            }
            for(int i=0;i<6;i++){
                String type=kind(path(bus.part(i)));
                if(!type.isEmpty()){
                    draw(type,i,b,view,c);
                    if(type.endsWith("_plane"))draw("plane_mount",i,b,view,c);
                    int d=depth(type);
                    if(w!=null&&d<(w.dense?3:w.glass?6:5)){
                        String id=w.dense?w.dye+"_covered_cable":w.id;
                        draw(id+"_to"+d,i,b,view,c);
                    }
                }
                Cover f=bus.facade(i);
                if(f!=null && f.name!=null){
                    float hole=switch(type){
                        case "" -> (links&(1<<i))!=0?(w.dense?5:3):0;
                        case "level_emitter","cable_anchor" -> 1;
                        case "toggle_bus","quartz_fiber","inverted_toggle_bus" -> 2;
                        case "import_bus","export_bus" -> 4;
                        case "annihilation_plane","formation_plane" -> 8;
                        default -> 6;
                    };
                    if(hole<8)skins.facade(f,i,hole,b,view,c);
                }
            }
        }
    }
}
