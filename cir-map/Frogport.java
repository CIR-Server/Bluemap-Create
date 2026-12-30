package cn.rit.cirmap;

import de.bluecolored.bluemap.core.map.TextureGallery;
import de.bluecolored.bluemap.core.map.hires.TileModelView;
import de.bluecolored.bluemap.core.map.hires.RenderSettings;
import de.bluecolored.bluemap.core.resources.pack.resourcepack.ResourcePack;
import de.bluecolored.bluemap.core.resources.pack.resourcepack.blockstate.Variant;
import de.bluecolored.bluemap.core.util.math.Color;
import de.bluecolored.bluemap.core.world.block.BlockNeighborhood;
import de.bluecolored.bluemap.core.world.mca.blockentity.MCABlockEntity;
import de.bluecolored.bluenbt.NBTName;

/** Static idle pose. Read only visual fields, never the mailbox, filter or parcel contents. */
final class Frogport extends CirConnected.Renderer {
    public static final class Target {
        @NBTName("relative_pos") public int[] delta;
        @NBTName("type") public String type;
        @NBTName("chain_pos") public float angle;
        @NBTName("connection") public int[] connection;
    }
    public static final class Port extends MCABlockEntity {
        @NBTName("PlacedYaw") public float yaw;
        @NBTName("Goggles") public boolean goggles;
        @NBTName("Target") public Target target;
        float facing(){
            float fallback=Float.isFinite(yaw)?yaw%360:0;
            if(target==null||target.delta==null||target.delta.length!=3)return fallback;
            double x=target.delta[0],z=target.delta[2];
            if("create:chain_conveyor".equals(target.type)&&Float.isFinite(target.angle)){
                // A loop position is in degrees. On a span the same field is a distance.
                if(target.connection==null){
                    double radians=Math.toRadians(target.angle);
                    x+=.875*Math.sin(radians);
                    z+=.875*Math.cos(radians);
                }else if(target.connection.length==3){
                    int[] d=target.connection;
                    double len=Math.hypot(Math.hypot(d[0],d[2]),d[1]);
                    double fraction=Math.clamp(target.angle/Math.max(len,1),0,1);
                    x+=fraction*d[0];z+=fraction*d[2];
                }
            }
            return x==0&&z==0?fallback:(float)(Math.toDegrees(Math.atan2(x,z))+180);
        }
    }
    Frogport(ResourcePack p,TextureGallery g,RenderSettings s){super(p,g,s);}
    @Override public void render(BlockNeighborhood block,Variant part,TileModelView view,Color color){
        Port port=block.getBlockEntity() instanceof Port p?p:null;
        String name=part.getModel().getValue();
        boolean goggles=port!=null&&port.goggles;
        if(name.endsWith("/head")&&goggles||name.endsWith("/head_goggles")&&!goggles)return;
        int start=view.getTileModel().size();
        vanilla.render(block,part,view.initialize(start),color);
        float yaw=port==null?0:port.facing();
        if(yaw!=0)view.initialize(start).translate(-.5f,0,-.5f).rotate(yaw,0,1,0).translate(.5f,0,.5f);
    }
}
