import com.flowpowered.math.vector.Vector2i;
import de.bluecolored.bluemap.common.BlueMapService;
import de.bluecolored.bluemap.common.addons.Addons;
import de.bluecolored.bluemap.common.config.BlueMapConfigManager;
import java.nio.file.*;
import java.util.*;

/** One-off CLI batch. Run in a separate scratch tree with copied lower LODs, never in server/. */
public class DrawTiles {
    public static void main(String[] args) throws Exception {
        Path conf=Path.of("conf"), packs=conf.resolve("packs");
        if(!Files.isRegularFile(Path.of("selection.tsv")) ||
            !Files.readString(conf.resolve("storages/file.conf")).contains("root: \"web/maps\""))
            throw new IllegalStateException("Private scratch storage required");
        Map<String,List<Vector2i>> jobs=new LinkedHashMap<>();
        for(String line:Files.readAllLines(Path.of("selection.tsv"))){
            String[] id=line.split("\\t");
            jobs.computeIfAbsent(id[0],k->new ArrayList<>()).add(new Vector2i(Integer.parseInt(id[1]),Integer.parseInt(id[2])));
        }
        Addons.tryLoadAddons(packs);
        var cfg=BlueMapConfigManager.builder().minecraftVersion("1.21.1").configRoot(conf)
            .modsFolder(Path.of("mods")).packsFolder(packs).usePluginConfig(false)
            .defaultDataFolder(Path.of("bluemap")).defaultWebroot(Path.of("web")).build();
        try(var session=new BlueMapService(cfg)){
            var maps=session.getOrLoadMaps(jobs::containsKey);
            int count=0;
            for(var job:jobs.entrySet()){
                var map=Objects.requireNonNull(maps.get(job.getKey()));
                System.out.println("BEGIN "+job.getKey()+" "+job.getValue().size());
                int j=0;
                for(var tile:job.getValue()){
                    map.renderTile(tile);
                    j++; count++;
                    if(j%100==0)System.out.println("TILES "+job.getKey()+" "+j+" / "+job.getValue().size());
                    if(j%400==0)map.save();
                }
                map.save();
                System.out.println("SAVED "+job.getKey()+" "+j);
            }
            System.out.println("TOTAL "+count);
        }
    }
}
