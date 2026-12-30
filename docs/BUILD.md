# 构建与验证 / Building and testing

## 中文

本项目通过 Java 21 编译渲染器，用 Python 从本机模组安装包提取模型引用，再分别封装为 BlueMap 和 NeoForge 入口。下载现成 JAR 时不需要下面的构建环境。

- 使用 Windows PowerShell、JDK 21、Python 3.11+，在仓库根目录放入 BlueMap 5.7 CLI 和 NeoForge 文件，分别命名为 `bm57-cli.jar` 和 `bluemap-5.7-neoforge.jar`。
- `CIR_CLIENT` 指向本机整合包版本目录。该目录包含 `mods/`、可选的 `kubejs/assets/` 和同名的、已获许可的 Minecraft 1.21.1 客户端 JAR。使用独立测试目录，避免新旧模组 JAR 混放。
- `CIR_LIBRARIES` 指向启动器 libraries，构建脚本读取 FancyModLoader 4.0.45 和 mergetool 2.0.0 API。
- 复现 CIR 构建需要对应资源。除 Create 6.0.10 外，包含 Create Prism、Create Railways Navigator、Create Deco 2.1.3、Create Enchantment Industry、AE2、AdvancedAE、ExtendedAE、Twilight Forest，以及[资源选择器](../cir-map/connected.py)和[扩展脚本](../cir-map/extensions.py)匹配的模组。部分测试还需 Deeper and Darker、Fusion 或整合包附属。不同资源组合的构建产物会有差异。运行已发布的 JAR 只需要对应入口的依赖和待显示的资源。
- `cir-map/uiniel-resources.zip` 只保留原资源包的 JSON 和 MIT 文本，构建时校验摘要。

```powershell
$env:JAVA_HOME = 'C:\Program Files\Java\jdk-21'
$env:Path = "$env:JAVA_HOME\bin;$env:Path"
$env:CIR_CLIENT = 'D:\MC\versions\MyPack'
$env:CIR_LIBRARIES = 'D:\MC\libraries'
python -m pip install -r requirements.txt
.\cir-map\Build.ps1 -Test
python -B cir-map/test_viewer.py
```

只构建时去掉 `-Test`。输出位于 `cir-map/dist/`。测试使用 `cir-map/test-*` 下的合成存档和本地客户端资源。可另运行 `Test-Glass.ps1`、`Test-Glass.ps1 -WithFusion` 及 `Test-Joined.ps1`。网页集成测试依赖基础测试先生成的临时地图。

## English

The build compiles Java 21 renderers, resolves models from a local modpack and produces two alternative entry points. End users can install release binaries directly.

Use Windows PowerShell, Python 3.11+, JDK 21 and the commands above. Place BlueMap 5.7 CLI and NeoForge JARs at the repository root under the exact names shown above. The launcher's libraries must include FancyModLoader 4.0.45 and the mergetool 2.0.0 API. The instance directory must contain a licensed Minecraft 1.21.1 client JAR named after the directory, a mods directory and any applicable KubeJS assets.

The CIR resource build relies on Create 6.0.10, Create Prism, Railways Navigator, Create Deco 2.1.3, Enchantment Industry, AE2, AdvancedAE, ExtendedAE and Twilight Forest. Optional add-ons are selected by the build scripts. Reproducing all fixtures requires the corresponding modpack dependencies. Different input resources may give different results.

Omit `-Test` for a build only. Outputs are written to `cir-map/dist/`. The test pipeline creates isolated worlds in `cir-map/test-*/`. Run the synthetic viewer test after the base render. Additional glass and multiblock test scripts live alongside the build script.

## 1.0.0 验证 / Validation

| 测试 / Test | 结果 / Result |
| --- | --- |
| 方块状态 / Sampled block states | 1,541 IDs · 17,619 states · 17,607 with geometry · 0 missing material IDs |
| 两种入口 / Both loaders | 140 identical decompressed high-resolution base tiles |
| AE2 | 636 positions per loader, including 85 cable variants, all six faces, color boundaries and cross-tile connections |
| 伪装与机壳 / Connected textures | 40 stair states, 160 tread quadrants, 10 cross-tile samples including AE2 facades and disabled CT, six casing normals per loader |
| 蛙港 / Frogports | Six idle poses per loader, including goggles and two conveyor loop targets |
| 网页导出 / Viewer export | Two-block synthetic Y-axis bearing at 2 RPM, one mesh, one viewer hook |

[各模组统计 / Coverage by namespace](coverage.json)

12 个空样例包括轨道占位、粉碎轮控制器、水车结构占位和幽灵伪装块等。测试检查可见面、指定材质和连接边界，无法证明所有附属、方块实体状态及视角均与客户端一致。离线运行时可能出现 Mojang 元数据请求失败或暮色森林生物群系注册缺失警告，本次使用已准备好的本地资源完成渲染。

The 12 empty samples include track placeholders, a crushing wheel controller, water wheel structure blocks and ghost blocks. These checks cover geometry, selected textures and connections. They do not establish visual parity for every variant. The offline run reported Mojang metadata and Twilight Forest biome registry warnings, and completed with the local resources.
