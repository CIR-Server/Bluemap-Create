package cn.rit.cirmap;
import java.util.*;
import de.bluecolored.bluemap.core.map.TextureGallery;
import de.bluecolored.bluemap.core.map.hires.*;
import de.bluecolored.bluemap.core.resources.pack.resourcepack.ResourcePack;
import de.bluecolored.bluemap.core.resources.pack.resourcepack.blockstate.Variant;
import de.bluecolored.bluemap.core.util.math.Color;
import de.bluecolored.bluemap.core.world.BlockState;
import de.bluecolored.bluemap.core.world.block.BlockNeighborhood;
import static cn.rit.cirmap.CirConnected.*;
import static cn.rit.cirmap.ConnectedMachines.*;

/** Per-quadrant connectivity for baked models. No game-client classes or live grid access. */
final class PanelRenderer extends Renderer {
    record Panel(String group,String family,String[] sprites){}
    final Map<String,Panel> types=new HashMap<>();
    PanelRenderer(ResourcePack p,TextureGallery g,RenderSettings s){
        super(p,g,s);
        for(var row:rules)if(row[0].equals("panel"))
            types.put(row[1],new Panel(row[2],row[3],Arrays.copyOfRange(row,4,row.length)));
    }
    private BlockNeighborhood b;
    private TileModelView view;
    private Panel panel;
    private String id;
    private int light,sky,hash;
    private float y0,y1;
    private boolean on;
    private Vec n,r,u;
    private int tint;
    private static final String[] DYES={"white","orange","magenta","light_blue","yellow","lime","pink","gray","light_gray","cyan","purple","blue","brown","green","red","black"};
    private static final int[] RGB={0xf9fffe,0xf9801d,0xc74ebd,0x3ab3da,0xfed83d,0x80c71f,0xf38baa,0x474f52,0x9d9d97,0x169c9c,0x8932b8,0x3c44aa,0x835432,0x5e7c16,0xb02e26,0x1d1d21};
    boolean adjacent(Vec q){
        BlockState state=q.at(b).getBlockState();
        Panel o=types.get(key(state));
        if(o==null||!panel.group.equals(o.group))return false;
        if("ae2lt".equals(state.getNamespace())&&!yes(state,"formed"))return false;
        if(panel.group.equals("qcpu")||panel.group.equals("cpu")||panel.group.equals("bridge")){
            if(!yes(state,"formed"))return false;
            if(state.getValue().equals("quantum_core")&&!yes(state,"multiblocked"))return false;
        }
        if(id.endsWith("_slab")){
            String type=prop(state,"type");
            if(q.y()==0)return type.equals("double")||type.equals(prop(b.getBlockState(),"type"));
            return q.y()>0?y1==1&&!type.equals("top"):y0==0&&!type.equals("bottom");
        }
        return true;
    }
    void tile(int index,float l,float t,float h,float d,int x,int y,int cols,float depth,boolean glow,int rot){
        if(index<0||index>=panel.sprites.length||"-".equals(panel.sprites[index]))return;
        int material=sheet(panel.sprites[index]).index();
        if(material<=0)return;
        float x0=(x+.001f)/cols,x1=(x+.999f)/cols,z0=(y+.001f)/cols,z1=(y+.999f)/cols;
        if(panel.family.equals("cpu")){
            // Match AE2 CubeBuilder: crop a 16px face, never stretch an entire ring into a strip.
            x0=l;x1=h;z0=t;z1=d;
        }
        float[] pos=new float[12],uv=new float[8];
        for(int j=0;j<4;j++){
            float right=(j==1||j==2?Math.max(h,l):Math.min(h,l))-.5f,up=.5f-(j<2?Math.max(t,d):Math.min(t,d));
            float a=.5f+n.x()*(.5f+depth)+r.x()*right+u.x()*up;
            float v=.5f+n.y()*(.5f+depth)+r.y()*right+u.y()*up;
            float c=.5f+n.z()*(.5f+depth)+r.z()*right+u.z()*up;
            pos[3*j]=a;pos[3*j+1]=y0+v*(y1-y0);pos[3*j+2]=c;
            int k=(j+rot)&3;
            uv[2*j]=((k==1||k==2)^(l>h))?x1:x0;uv[2*j+1]=((k<2)^(t>d))?z1:z0;
        }
        var m=view.getTileModel();int first=view.add(2);
        for(int j=0;j<2;j++){
            int i=first+j,p=3*(j+1),q=2*(j+1);
            m.setPositions(i,pos[0],pos[1],pos[2],pos[p],pos[p+1],pos[p+2],pos[p+3],pos[p+4],pos[p+5])
             .setUvs(i,uv[0],uv[1],uv[q],uv[q+1],uv[q+2],uv[q+3])
             .setColor(i,((tint>>16)&255)/255f,((tint>>8)&255)/255f,(tint&255)/255f)
             .setMaterialIndex(i,material).setSunlight(i,sky).setBlocklight(i,glow?15:light).setAOs(i,1,1,1);
        }
    }
    void plane(int i,float depth,boolean glow){tile(i,0,0,1,1,0,0,1,depth,glow,0);}
    void corners(boolean left,boolean right,boolean top,boolean bottom,boolean computer){
        for(int a=0;a<2;a++)for(int v=0;v<2;v++){
            boolean side=a==0?left:right,vertical=v==0?top:bottom;
            boolean diagonal=side&&vertical&&adjacent((a==0?r.neg():r).plus(v==0?u:u.neg()));
            float x=a*.5f,y=v*.5f;
            if(computer){
                if(diagonal)continue;
                int choice=side?(vertical?1:3):(vertical?2:0);
                int cx=choice%2,cy=choice/2;
                // Mirror the source corner rather than rotating a side into a cap.
                tile(on?2:1,a==0?x:x+.5f,v==0?y:y+.5f,a==0?x+.5f:x,v==0?y+.5f:y,cx,cy,2,.002f,on,0);
            }else{
                int extra=side&&vertical?(diagonal?0:3):vertical?1:side?2:0;
                boolean single=!(vertical||side);
                tile(single?0:1,x,y,x+.5f,y+.5f,a+2*(extra&1),v+(extra&2),single?2:4,0,false,0);
            }
        }
    }
    @Override public void render(BlockNeighborhood block,Variant variant,TileModelView dst,Color color){
        b=block;view=dst;BlockState state=b.getBlockState();id=key(state);panel=types.get(id);
        if(panel==null){vanilla.render(block,variant,dst,color);return;}
        on=yes(state,"powered")||yes(state,"active")||yes(state,"online")||yes(state,"lit");
        y0=0;y1=id.equals("twilightforest:coronation_carpet")?.0625f:1;tint=0xffffff;
        if(id.endsWith("_slab")){
            if(prop(state,"type").equals("bottom"))y1=.5f;
            if(prop(state,"type").equals("top"))y0=.5f;
        }
        if(id.startsWith("pigmeecraft:"))for(int i=0;i<DYES.length;i++)if(state.getValue().startsWith(DYES[i]+"_pigmee"))tint=RGB[i];
        if(panel.group.equals("castledoor"))tint=id.contains("violet")?0xab66ff:id.contains("blue")?0x4683ff:id.contains("pink")?0xff68e3:0xffde57;
        hash=b.getX()^b.getY()^b.getZ();
        color.set(sheet(panel.sprites[0]).color());
        for(Vec normal:NORMAL){
            n=normal;
            boolean flush=n.y()==0||(n.y()>0?y1==1:y0==0);
            var next=n.at(b);
            if(flush&&(adjacent(n)||next.getProperties().isCulling())&&!panel.family.equals("core")&&!panel.family.equals("bridge"))continue;
            sky=Math.max(b.getSunLightLevel(),next.getSunLightLevel());
            light=Math.max(b.getBlockLightLevel(),next.getBlockLightLevel());
            r=n.y()==0?new Vec(n.z(),0,-n.x()):X;
            u=n.y()==0?Y:new Vec(0,0,-n.y());
            boolean l=adjacent(r.neg()),right=adjacent(r),t=adjacent(u),d=adjacent(u.neg());
            int mask=(t?1:0)|(right?2:0)|(d?4:0)|(l?8:0);
            switch(panel.family){
                case "ctm" -> {
                    if(panel.sprites.length>3){int save=tint;tint=0xffffff;plane(3,-.001f,false);tint=save;}
                    corners(l,right,t,d,false);
                    plane(2,.001f,false);
                }
                case "quantum" -> {
                    boolean glass=panel.group.startsWith("extendedae:");
                    plane(glass?new int[]{0,3,4}[Math.abs(hash%3)]:0,0,false);
                    if(!glass&&on&&panel.group.equals("qcpu"))plane(n.y()==0?3:4,.001f,true);
                    corners(l,right,t,d,true);
                }
                case "cpu" -> {
                    float rim=3f/16, x0=l?0:rim,x1=right?1:1-rim,z0=t?0:rim,z1=d?1:1-rim;
                    boolean monitor=id.equals("ae2:crafting_monitor") && dir(n).equals(prop(state,"facing"));
                    tile(monitor?5:0,x0,z0,x1,z1,0,0,1,0,false,0);
                    tile(4,x0,z0,x1,z1,0,0,1,.001f,on,0);
                    if(!t)tile(2,x0,0,x1,rim,0,0,1,0,false,0);
                    if(!d)tile(2,x0,1-rim,x1,1,0,0,1,0,false,0);
                    if(!l)tile(3,0,z0,rim,z1,0,0,1,0,false,0);
                    if(!right)tile(3,1-rim,z0,1,z1,0,0,1,0,false,0);
                    if(!l&&!t)tile(1,0,0,rim,rim,0,0,1,0,false,0);
                    if(!l&&!d)tile(1,0,1-rim,rim,1,0,0,1,0,false,0);
                    if(!right&&!t)tile(1,1-rim,0,1,rim,0,0,1,0,false,0);
                    if(!right&&!d)tile(1,1-rim,1-rim,1,1,0,0,1,0,false,0);
                }
                case "quartz" -> {
                    plane(Math.abs(hash%4),0,false);
                    if(mask!=15)plane(3+(15^mask),.001f,false);
                }
                case "core" -> tile(0,.09f,.09f,.91f,.91f,0,0,1,-.09f,true,0);
                case "bridge" -> {
                    float inset=id.endsWith("_link")?.125f:.0625f;
                    tile(0,inset,inset,1-inset,1-inset,0,0,1,-inset,false,0);
                    if(!id.endsWith("_link")&&on)tile(mask==5||mask==10?1:2,inset,inset,1-inset,1-inset,0,0,1,-inset+.001f,true,0);
                }
                case "pylon" -> {
                    int i=Integer.bitCount(mask);
                    plane(i==0?0:i==1?2:1,0,false);plane(i==0?3:4,.001f,false);
                }
                case "matrix" -> {
                    int borders=15^mask,count=Integer.bitCount(mask);
                    int part=count<=1?0:count==4?4:count==3?1:(mask==5||mask==10)?3:2;
                    int rot=part==1?Integer.numberOfTrailingZeros(borders):part==3?(mask==5?0:1):part==2?switch(borders){case 3->1;case 6->2;case 12->3;default->0;}:0;
                    tile(part==4?4:part+(on?5:0),0,0,1,1,0,0,1,0,false,(4-rot)&3);
                }
            }
        }
        b=null;view=null;
    }
}
