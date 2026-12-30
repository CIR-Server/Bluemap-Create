# 更新日志 / Changelog

## [1.0.0](https://github.com/CIR-Server/Bluemap-Create/releases/tag/v1.0.0) · 首次公开发布 / First public release

### 中文

- **机械动力。** 补全传送带、传动杆、齿轮等客户端动态渲染部件的静态模型。按曲线数据排列轨枕与左右钢轨，避免在两端重复生成同一弯轨。
- **玻璃和机壳。** 合并相邻的边框玻璃、玻璃机壳与原版玻璃接缝。修复透明玻璃遮掉下层铺装、压暗地面的问题。覆盖染色玻璃、玻璃板和幽邃黑暗隔音玻璃，原版玻璃连接无需 Fusion。
- **多方块。** 按控制器和相邻关系处理保险库、动力合成器、储罐和锅炉外观。增加模块化蓄电池、分馏塔、大型发酵罐、量子计算机及部分矩阵外壳的规则。
- **伪装。** 读取 Create 和 Copycats+ 保存的材料、朝向及上下层，绘制板、台阶、梁、半砖和楼梯。保留未设置材料的基底。按实际轮廓裁切连接纹理，区分内外角、正放和倒放，保留关闭连接时的边框。
- **机壳和蛙港。** 修复旋转后黄铜等机壳的连接边方向。补上蛙港的身体、头部及可选护目镜。环链按挂点计算朝向，直链按连接段估算位置，未连接时使用放置角度。不展示包裹内容。
- **AE2。** 解析线缆总线的中心线缆与六面部件。修复整段线缆、总线和伪装板缺失，为同面部件预留开口，检查跨区块连接及异色断开。
- **网页结构。** 增加离线导出工具。在浏览器中按快照速度旋转工作轴承，静置卡停结构和电梯。共享地形深度，剔除被挡住的结构，卸载瓦片时释放网格。
- **补充资源。** 玩家头颅使用 Steve，修复部分暮色森林、AE2 附属、机械动力附属和 KubeJS 缺失模型。按地图实际安装的模组提供素材。
- **分发。** 提供原生附属与 NeoForge 两个互斥的 JAR、两个按需使用的 ZIP、独立网页工具和 SHA-256 清单。升级测试构建时应按校验值确认文件，早期本地包也曾使用相同版本号。

### English

- Added static geometry for belts, shafts, gears and other client-rendered parts. Curves use the saved track connection, with one mesh per segment.
- Connected framed glass, glass casings, vanilla glass, panes and soundproof glass. Corrected occlusion and darkening on floors below glass. Vanilla glass connections work without Fusion.
- Added controller-aware vaults, crafters, tanks and boiler details, plus selected accumulator, distillation tower, fermenter, quantum computer and matrix surfaces.
- Restored materials and orientation on Create and Copycats+ panels, steps, beams, slabs and stairs, including separate slab layers. Connected surfaces follow the exposed faces of inner, outer and upside-down stairs and respect disabled connections.
- Fixed reversed casing edges on rotated models. Restored the frogport body, head and optional goggles. The idle pose uses the loop attachment, an estimated point on a chain span or the placed angle. Parcel contents are omitted.
- Restored AE2 cables, six-sided parts and facades. Cutouts keep parts visible on covered faces. Tests include color separation and links crossing chunk and tile boundaries.
- Added an offline viewer exporter for rotating bearings and static assembly poses. Terrain depth testing, occlusion queries and tile disposal limit rendering work.
- Added Steve head fallbacks and selected resource fixes for Twilight Forest, AE2 add-ons, Create add-ons and KubeJS.
- Published alternative BlueMap and NeoForge JARs, two optional resource packs, a viewer toolkit and SHA-256 checksums. Some local development builds used the same version number. Compare hashes when upgrading.

[安装方式 / Installation](README.md) · [网页工具 / Viewer](docs/VIEWER.md) · [验证范围 / Test scope](docs/BUILD.md)
