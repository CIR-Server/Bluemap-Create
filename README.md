<p align="center"><img src="cir-map/bluemap-create.png" width="144" alt="Bluemap Create"></p>

# Bluemap Create

**让 BlueMap 看清机械动力生产线和 ME 网络。** 在网页地图里查看连成一体的保险库、透明玻璃下的铺装、弯轨、齿轮和带伪装板的线缆。可选的网页工具还能让风车按存档转速旋转。

**See Create factories and ME networks on BlueMap.** Inspect vaults, floors under glass, curved tracks, gears and covered cables. The optional viewer tool animates bearings at their saved speed.

[下载 / Downloads](https://github.com/CIR-Server/Bluemap-Create/releases/latest) · [English installation](#english) · [更新日志 / Changelog](CHANGELOG.md) · [结构动画 / Viewer](docs/VIEWER.md) · [构建 / Build](docs/BUILD.md)

![BlueMap 测试场景，包含保险库、玻璃机壳、传送带和曲线轨道 / BlueMap test scene](docs/machines.jpg)

## 中文

### 选一个安装版本

适配 **Minecraft Java 1.21.1 · BlueMap 5.7 · Java 21**。测试环境为 NeoForge 21.1.267、Create 6.0.10 和 AE2 19.2.20。网页访问者无需安装模组。

| 下载 | 安装位置 | 适用情况 |
| --- | --- | --- |
| [BlueMap 原生附属](https://github.com/CIR-Server/Bluemap-Create/releases/download/v1.0.0/bluemap-create-1.0.0-bm5.7.jar) | 服务端 `config/bluemap/packs/`，或 CLI 配置目录的 `packs/` | 推荐。可独立离线渲染 |
| [NeoForge 模组](https://github.com/CIR-Server/Bluemap-Create/releases/download/v1.0.0/bluemap-create-1.0.0-neoforge-1.21.1.jar) | 服务端 `mods/` | 由 NeoForge 加载。需要 BlueMap 5.7 和 Create 6.0.10 至 6.0.x |

1. 停止渲染器，移走旧版，仅放入上表中的一个 JAR。两个入口同时启用会重复注册。
2. 在 BlueMap 的 `core.conf` 开启 `scan-for-mod-resources: true`。让渲染端读取所用模组 JAR，离线 CLI 也需要对应资源。
3. 需要附属兼容时，把 [扩展包](https://github.com/CIR-Server/Bluemap-Create/releases/download/v1.0.0/cir-map-extensions.zip) 和 [补充包](https://github.com/CIR-Server/Bluemap-Create/releases/download/v1.0.0/cir-map-extras.zip) 原样放到 BlueMap 的 `packs/`。两个 ZIP 按 CIR 整合包生成，按实际模组选择。更新时保留材质表备份。
4. 冷启动服务端或重新启动独立渲染器，确认日志已加载 Bluemap Create。强制重绘需要更新的区域，刷新代理和浏览器缓存。只更新 JAR 不会重写旧瓦片。
5. 希望轴承在网页上转动时，另下载 [结构动画工具](https://github.com/CIR-Server/Bluemap-Create/releases/download/v1.0.0/bluemap-create-viewer-1.0.0.zip)，按照[离线生成步骤](docs/VIEWER.md)为自己的快照生成网页资源。

### 兼容范围

| 模组 | 地图上能看到的内容 |
| --- | --- |
| Create | 传送带、齿轮和传动杆。蛙港显示底座、身体、头部和护目镜，按目标或放置角度显示静止姿态。连接机壳、边框玻璃、保险库、动力合成器、储罐与锅炉外观。直轨、斜轨、坡道、交叉和弯轨 |
| Create Prism、Copycats+ | 11 种玻璃机壳的连接纹理。读取伪装材料。机壳和边框玻璃等支持连接，楼梯按半格高度与内外转角拼接 |
| Applied Energistics 2 | 5 类线缆，每类含 16 种染色与默认色，共 85 种。六面部件、输入输出总线、存储总线、P2P、终端、破坏与成型面板。伪装板为同面的部件留出开口 |
| AdvancedAE、ExtendedAE、ExtendedAE Plus、AE2LT | 量子计算机、装配矩阵玻璃、天枢计算和扭曲矩阵等结构的部分外壳、面板及连接纹理 |
| Create Crafts & Additions、Create Diesel Generators | 模块化蓄电池、分馏塔、大型发酵罐与油桶的连接外观 |
| 原版、Deeper and Darker | 普通玻璃、遮光玻璃、染色玻璃及玻璃板、隔音玻璃的连接纹理，无需 Fusion。补充包将玩家头颅显示为 Steve |
| 其他按方块适配 | Create Deco、Create Propulsion、Create Railways Navigator、Create Enchantment Industry、Create Stock Bridge、Create Ore Excavation、Twilight Forest 和部分 KubeJS 资源。详见[验证范围](docs/BUILD.md) |

**快照边界**　可选网页工具只让保存时正在工作的轴承旋转，停转、卡停和升降机保留原姿态。结构与地形共享深度缓冲，完全被挡住时暂停绘制。物理船体、列车运行、实时频道数、物品流动和动态光照均不模拟。特殊机壳、流体和附属部件可能使用近似模型。

## English

### Installation

Targets **Minecraft Java 1.21.1, Java 21 and BlueMap 5.7**. Tested with NeoForge 21.1.267, Create 6.0.10 and AE2 19.2.20. No client installation is needed.

1. Stop the renderer. Install **one** [release](https://github.com/CIR-Server/Bluemap-Create/releases/latest) JAR. Use `bluemap-create-1.0.0-bm5.7.jar` in `config/bluemap/packs/` or the CLI configuration's `packs/` directory. Alternatively, install `bluemap-create-1.0.0-neoforge-1.21.1.jar` in the server's `mods/` directory with BlueMap 5.7 and Create 6.0.10 or later in the 6.0 series.
2. Set `scan-for-mod-resources: true` in `core.conf`. The renderer needs access to your installed mod resources, including when you use the CLI.
3. Optional CIR packs go into BlueMap's `packs/` directory as ZIP files. `cir-map-extensions.zip` adds block mappings for Create add-ons. `cir-map-extras.zip` includes Steve heads, AE2-related fixes, Twilight Forest and selected KubeJS models. Use only the packs relevant to your installation.
4. Restart the server or CLI, check the registration log and force a fresh render of affected tiles. Preserve a backup of the texture table. Invalidate old browser and proxy caches.
5. For rotating assemblies, download `bluemap-create-viewer-1.0.0.zip` and [build the viewer for your own map](docs/VIEWER.md). The JARs provide the block renderers. The viewer is an additional offline export.

### Compatibility

| Mod | Coverage |
| --- | --- |
| Create | Static belts, gears and shafts. Frogports show the base, body, head and optional goggles, oriented toward the target or at their placed angle. Connected casings, framed glass, vaults, crafters, tanks and boiler details. Straight, diagonal, sloped, crossing and curved tracks |
| Create Prism and Copycats+ | 11 glass casings, material-aware panels, steps, beams, slabs and stairs. Connected finishes follow the height and shape of each tread |
| Applied Energistics 2 | 85 cable variants, six mounting faces, import/export/storage buses, tunnels, terminals, planes and per-face facades with part cutouts |
| AdvancedAE, ExtendedAE, ExtendedAE Plus, AE2LT | Selected quantum computer, matrix, multiblock casing and panel surfaces |
| Create Crafts & Additions and Create Diesel Generators | Modular accumulators, distillation tanks, bulk fermenters and oil barrels |
| Vanilla and Deeper and Darker | Connected glass, tinted/stained glass, panes and soundproof glass. Fusion is optional. The extras pack uses Steve for player heads |
| Selected blocks | Create Deco, Create Propulsion, Create Railways Navigator, Create Enchantment Industry, Create Stock Bridge, Create Ore Excavation, Twilight Forest and KubeJS |

Running bearings rotate at their sampled speed. Stalled bearings, elevators and other supported assemblies retain their saved pose. The viewer shares terrain depth and skips fully occluded meshes. Ship physics, train movement, live channel counts, transported items and dynamic lighting are outside this release. Some fluids, parts and casing details are approximations.

### Credits and terms / 致谢与许可

CIR-Server retains the rights to its original work under the terms declared in the [mod metadata](cir-map/neoforge.mods.toml). Selected models from [Uiniel's resource pack](https://github.com/Uiniel/BlueMap-Create-Resource-Pack) retain their [MIT license](LICENSE-Uiniel.txt). The icon combines the BlueMap logo with a Create wrench illustration. Third-party names, marks and assets belong to their respective owners.

项目自有代码沿用模组元数据中的权利声明。Uiniel 的模型保留原 MIT 许可。封面采用 BlueMap 徽标与机械动力扳手插图，第三方标识和素材归各自权利人所有。
