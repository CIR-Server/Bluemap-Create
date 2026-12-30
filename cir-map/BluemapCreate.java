package cn.rit.cirmap;

import net.neoforged.fml.common.Mod;

/** NeoForge distribution. BlueMap loads asset resources from the mods directory. */
@Mod("bluemap_create")
public final class BluemapCreate {
    public BluemapCreate() {
        new CirConnected().run();
        System.getLogger("BluemapCreate").log(System.Logger.Level.INFO,
            "Bluemap Create 1.0.0 renderers registered for BlueMap 5.7");
    }
}
