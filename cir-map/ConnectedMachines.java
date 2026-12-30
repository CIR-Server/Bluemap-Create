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
import static cn.rit.cirmap.CirConnected.*;
import java.util.*;
import java.io.*;
import java.nio.charset.StandardCharsets;

public final class ConnectedMachines extends Renderer {
    public static final class Offset { @NBTName("X") public int x; @NBTName("Y") public int y; @NBTName("Z") public int z; }
    public static final class Port { @NBTName("Data") public List<Offset> data; }
    public static final class Crafter extends MCABlockEntity {
        @NBTName("ConnectedInput") public Port group;
        Vec owner(){
            if(group==null || group.data==null || group.data.isEmpty())return null;
            Offset o=group.data.get(0);
            return new Vec(getX()+o.x,getY()+o.y,getZ()+o.z);
        }
    }
    public static final class Boiler { @NBTName("Engines") public int engines; @NBTName("Whistles") public int whistles; }
    public static final class Unit extends Vault {
        @NBTName("Size") public int width;
        @NBTName("Height") public int height;
        @NBTName("Window") public boolean window;
        @NBTName("Boiler") public Boiler boiler;
    }
    static final List<String[]> rules=load();
    static List<String[]> load(){
        try(var r=new BufferedReader(new InputStreamReader(Objects.requireNonNull(ConnectedMachines.class.getResourceAsStream("surface.tsv")),StandardCharsets.UTF_8))){
            return r.lines().filter(s->!s.isBlank()).map(s->s.split("\t")).toList();
        }catch(IOException ex){throw new UncheckedIOException(ex);}
    }
    static void install(){
        for(String[] row:rules)if(row[0].equals("be")){
            var key=new Key(row[1],row[2]);
            BlockEntityType.REGISTRY.register(new BlockEntityType.Impl(key,row[2].equals("mechanical_crafter")?Crafter.class:Unit.class));
        }
        BlockRendererType.REGISTRY.register(new BlockRendererType.Impl(new Key("cir","surface"), ConnectedMachines::new));
        BlockRendererType.REGISTRY.register(new BlockRendererType.Impl(new Key("cir","panel"), PanelRenderer::new));
    }
    record Mapping(int texture,int width,String kind){}
    final Map<String,Map<Integer,Mapping>> maps=new HashMap<>();
    final Map<String,String> groups=new HashMap<>();
    final JoinedSurface decorator=new JoinedSurface(this);
    final TileModelView dst=new TileModelView(new ArrayTileModel(0));
    final Color discard=new Color();
    BlockNeighborhood block;
    String id,mode;
    Map<Integer,Mapping> current;
    final int[][] cached=new int[12][6];
    ConnectedMachines(ResourcePack p,TextureGallery g,RenderSettings s){
        super(p,g,s);
        for(String[] row:rules){
            if(row[0].equals("group"))groups.put(row[1],row[2]);
            if(!row[0].equals("uv"))continue;
            var start=p.getTexturePath(row[2]);var end=p.getTexturePath(row[3]);
            if(start==null||end==null||p.getTexture(start)==null||p.getTexture(end)==null)continue;
            int source=g.get(start),target=g.get(end);
            if(source>0&&target>0)maps.computeIfAbsent(row[1],n->new HashMap<>()).put(source,new Mapping(target,Integer.parseInt(row[4]),row[5]));
        }
    }
    static String key(BlockState s){return s.getNamespace()+":"+s.getValue();}
    static String prop(BlockState s,String name){return s.getProperties().getOrDefault(name,"");}
    static boolean yes(BlockState s,String name){return "true".equals(prop(s,name));}
    static int axis(BlockState s,Vec n){
        return switch(prop(s,"axis")){case "x"->n.x();case "y"->n.y();case "z"->n.z();default->0;};
    }
    static String dir(Vec n){return n.y()>0?"up":n.y()<0?"down":n.x()>0?"east":n.x()<0?"west":n.z()>0?"south":"north";}
    static boolean solid(BlockState s,Vec n){
        String name=s.getValue();int a=axis(s,n);
        if(name.endsWith("_shaft"))return a==0;
        if(name.endsWith("_cogwheel"))return a!=0&&!yes(s,a>0?"top_shaft":"bottom_shaft");
        if(name.equals("gearbox"))return a!=0;
        if(name.endsWith("pipe"))return !yes(s,dir(n));
        return true;
    }
    boolean join(Vec to,Vec n,String kind){
        var b=to.at(block);var s=block.getBlockState();var o=b.getBlockState();
        String other=key(o);
        if(mode.startsWith("shell:") && !kind.equals("gear")){
            if(!mode.equals(groups.get(other))||!solid(s,n)||!solid(o,n))return false;
            return !to.plus(n).at(block).getProperties().isCulling();
        }
        if(!other.equals(id))return false;
        if(mode.equals("tank")||mode.equals("engine")){
            if(id.endsWith(":distillation_tank")&&to.y()!=0&&to.x()==0&&to.z()==0)
                return !yes(s,to.y()>0?"top":"bottom")&&!yes(o,to.y()>0?"bottom":"top");
            return block.getBlockEntity() instanceof Unit a&&b.getBlockEntity() instanceof Unit c&&a.same(c);
        }
        if(mode.equals("input")){
            if(!prop(s,"facing").equals(prop(o,"facing")))return false;
            if(block.getBlockEntity() instanceof Crafter a && b.getBlockEntity() instanceof Crafter c){
                Vec origin=a.owner();return origin!=null&&origin.equals(c.owner());
            }
            return false;
        }
        if(!prop(s,"axis").equals(prop(o,"axis"))||!prop(s,"facing").equals(prop(o,"facing")))return false;
        if(kind.equals("gear"))return axis(s,n)==0;
        if(mode.equals("display")&&!prop(s,"type").equals(prop(o,"type")))return false;
        return !to.plus(n).at(block).getProperties().isCulling();
    }
    boolean internal(Vec n,float plane){
        if(id.endsWith("_window")&&Math.abs(plane)>7.99f)
            return id.equals(key((plane>0?n:n.neg()).at(block).getBlockState()));
        if(!mode.equals("tank")||n.y()!=0||Math.abs(plane)<6.99f)return false;
        return join(plane>0?n:n.neg(),n,"rect");
    }
    Mapping lookup(int source,Vec n){
        if(current==null)return null;
        Mapping m=current.get(source);
        if(m==null)return null;
        if(m.kind.equals("distill") && n.equals(NORMAL[5]))return maps.getOrDefault(id+"#pipe",Map.of()).getOrDefault(source,m);
        if(m.kind.equals("weather")){
            int frame=1+Math.floorMod(block.getX()*73^block.getZ()*31^block.getY()*13^n.hashCode(),4);
            return maps.getOrDefault(id+"#"+frame,Map.of()).getOrDefault(source,m);
        }
        if(m.kind.equals("oil")){
            var group=maps.get(id+"#"+prop(block.getBlockState(),"color"));
            if(group!=null)return group.getOrDefault(source,m);
        }
        return m;
    }
    int frame(Vec n,Mapping m){
        int k=switch(m.kind){case "crafter"->1;case "gear"->2;case "h"->3;case "v"->4;case "k"->5;case "roof"->6;case "omni"->7;case "pillar"->8;case "cross"->9;default->0;};
        int i=n.y()==1?0:n.y()==-1?1:n.x()==1?2:n.x()==-1?3:n.z()==1?4:5;
        int old=cached[k][i];if(old>=0)return old;
        Vec right=n.y()!=0?X:new Vec(n.z(),0,-n.x()),up=n.y()!=0?new Vec(0,0,-n.y()):Y;
        var state=block.getBlockState();
        if(k==1&&n.y()!=0){
            String f=prop(state,"facing");
            boolean reverse=f.equals("west")||(n.y()>0?f.equals("north"):f.equals("south"));
            if(reverse){right=right.neg();up=up.neg();}
        }
        if(k==2||k==8||id.contains("chassis")){
            Vec a=switch(prop(state,"axis")){case "x"->X;case "z"->Z;default->Y;};
            if(n.dot(a)==0){up=a;right=up.cross(n);}
        }
        boolean l=join(right.neg(),n,m.kind),r=join(right,n,m.kind),u=join(up,n,m.kind),d=join(up.neg(),n,m.kind);
        int idx;
        if(k==1||k==2){
            boolean facingX=k==1?Set.of("east","west").contains(prop(state,"facing")):false;
            boolean horizontal=k==1?n.y()!=0&&!facingX:!"y".equals(prop(state,"axis"))&&n.y()==0;
            idx=horizontal?(k==1?(r?1:0)+(l?2:0):(u?1:0)+(d?2:0)):(u?1:0)+(d?2:0);
        }else if(k==3)idx=(r?1:0)+(l?2:0);
        else if(k==4)idx=(u?1:0)+(d?2:0);
        else if(k==5)idx=l?(r?1:3):(r?2:0);
        else if(k==6||k==7){
            boolean ul=l&&u&&join(right.neg().plus(up),n,m.kind),ur=r&&u&&join(right.plus(up),n,m.kind),
                    dl=l&&d&&join(right.neg().plus(up.neg()),n,m.kind),dr=r&&d&&join(right.plus(up.neg()),n,m.kind);
            idx=k==7?omni(l,r,u,d,ul,ur,dl,dr):roof(l,r,u,d,ul,ur,dl,dr);
        }else if(k==9)idx=(u?1:0)+(d?2:0)+(l?4:0)+(r?8:0);
        else idx=rect(l,r,u,d);
        return cached[k][i]=idx;
    }
    static int roof(boolean l,boolean r,boolean u,boolean d,boolean ul,boolean ur,boolean dl,boolean dr){
        if(u!=d&&(l||r))return l&&r?(u?9:1):u?(l?(ul?10:5):(ur?8:5)):(l?(dl?2:5):(dr?0:5));
        if(l!=r&&(u||d))return l?6:4;
        if(l&&r&&u&&d){
            if(dl&&ur)return ul?(dr?5:12):dr?15:7;
            if(dr&&ul)return ur?13:dl?14:11;
        }
        return 5;
    }
    private void gauge(BlockNeighborhood b,Variant variant,TileModelView view){
        if(!(b.getBlockEntity() instanceof Unit e)||e.width<1||e.width>8||e.height<1||e.height>64)return;
        if(e.controller!=null&&(e.controller.length!=3||e.controller[0]!=b.getX()||e.controller[1]!=b.getY()||e.controller[2]!=b.getZ()))return;
        if(id.equals("create:fluid_tank")&&(e.window||e.boiler==null||(e.boiler.engines<=0&&e.boiler.whistles<=0)))return;
        if(id.endsWith(":distillation_tank")&&!yes(b.getBlockState(),"bottom"))return;
        int level=id.endsWith(":modular_accumulator")?e.height-1:0;
        Vec n=switch(Math.floorMod(Math.round(variant.getY()/90),4)){case 0->X;case 1->Z;case 2->X.neg();default->Z.neg();};
        float shift=(e.width-1)*.5f;
        int px=(int)(shift*(1+n.x())),pz=(int)(shift*(1+n.z()));
        // Avoid looking outside BlueMap's bounded neighborhood for tall accumulators.
        if(level<4&&px<4&&pz<4){
            var next=b.getNeighborBlock(px+n.x(),level,pz+n.z());
            if(!next.getBlockState().isAir()&&(!next.getBlockState().isWater()))return;
        }
        int pos=view.getTileModel().size();
        discard.set(0,0,0,0,true);
        vanilla.render(b,variant,view.initialize(pos),discard);
        view.initialize(pos).translate(shift*(1+n.x()),level,shift*(1+n.z()));
    }
    @Override public void render(BlockNeighborhood b,Variant variant,TileModelView view,Color color){
        block=b;id=key(b.getBlockState());
        if(variant.getModel().getValue().startsWith("block/instrument/")){gauge(b,variant,view);return;}
        mode=groups.getOrDefault(id,"plain");
        current=maps.get(id);
        if(current==null){vanilla.render(b,variant,view,color);return;}
        for(int[] row:cached)Arrays.fill(row,-1);
        decorator.rx=Math.floorMod(Math.round(variant.getX()/90),4);
        decorator.ry=Math.floorMod(Math.round(variant.getY()/90),4);
        decorator.out=view.getTileModel();
        int start=decorator.out.size();
        try{
            vanilla.render(b,variant,dst.initialize(decorator),color);
            view.initialize(start);
        }finally{decorator.out=null;block=null;}
    }
}
