/** Exercise the NeoForge mod entrypoint inside an isolated BlueMap CLI worker. */
public final class EntryTest {
    public static void main(String[] args) throws Exception {
        Class.forName("cn.rit.cirmap.BluemapCreate").getConstructor().newInstance();
        de.bluecolored.bluemap.cli.BlueMapCLI.main(args);
    }
}
