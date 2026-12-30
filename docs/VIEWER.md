# 结构动画 / Assembly viewer

## 中文

这套工具为 BlueMap 5.7 默认网页生成一份带结构动画的 JavaScript 副本。已有地图必须使用文件存储、gzip 压缩和默认高清网格布局。只需在生成新快照时运行。

1. 准备 JDK 21，将 `java`、`javac` 加入 PATH。使用 Python 3.11+ 安装依赖。在源码根目录或解压后的工具目录执行以下命令。
2. 使用只读世界副本。准备独立的 `packs` 文件夹，其中放入 BlueMap 原生版 JAR 和渲染该地图时使用的兼容包。离线工具即使在 NeoForge 服上也用原生版进行独立渲染。不要把两个 JAR 装进同一个实例。
3. 将下面的示例路径改为实际路径。`--maps` 指向现有网页的 maps 文件夹，`--viewer` 指向未修改的 BlueMap 主脚本，`--client` 指向你有权使用的 Java 版客户端 JAR。`--work` 必须是尚不存在的私有目录，不能放在网站或存档内。工具会复制模组资源，需要预留空间。

```powershell
python -m pip install -r requirements.txt
python cir-map/render_snapshot.py `
  --world "D:/snapshot/world" --dim overworld `
  --maps "D:/map/web/maps" --mods "D:/snapshot/mods" `
  --packs "D:/snapshot/packs" --cli "D:/tools/bm57-cli.jar" `
  --client "D:/tools/minecraft-client-1.21.1.jar" `
  --viewer "D:/map/web/assets/index-b72fc5a8.js" `
  --work "D:/private/assembly-001"
```

4. 先在网页副本里测试。把生成的 `patched-viewer.js` 以新文件名放到原脚本旁边，更新 BlueMap 的 `index.html` 中对应引用并刷新缓存。只替换主脚本引用，不要另加第二份主脚本。回退时恢复原引用。只发布生成的网页脚本，工作目录含中间区块，须保持私有。
5. 拉近到轴承附近。浏览器需支持 WebGL 2、DecompressionStream。正常旋转的轴承按保存的角度和转速播放，电梯及停转结构保留存档姿态。移动视角时，遮挡查询会暂停完全被挡住的结构绘制。网页不连接游戏进程。重新装配、变速、停机后要重新导出。

### 范围和限制

- 本版配置了 `overworld`、`nether`、`end`、`twilight`、`otherside` 五种地图 ID。默认主世界。可在 `--dim` 后列出多张共享同一材质表的地图。其他命名需调整采样器中的映射。
- 支持标准 zlib Anvil 区块。限坐标绝对值小于 65536，每个结构最多 8192 个方块，单批使用一个临时区域。主世界保留有天光的样本。实际测试覆盖普通轴承、风车轴承和电梯。物理船体、列车和复杂嵌套结构不在本版范围内。
- 网页脚本包含选中结构的几何和位置。遮挡剔除只影响画面。自定义隐私区域或地图裁切范围需要在导出前另行过滤。公开前核对导出范围。
- 材质表、网格布局和脚本插入位置必须匹配。插件版本或网站前端升级后，请从未修改的主脚本重新生成。网页工具不能通用于其他版本的压缩脚本。

## English

This optional offline exporter creates a copy of the BlueMap 5.7 viewer with assembly meshes. It expects gzip file storage, the default 32-block high-resolution grid and a matching texture table.

1. Install Python 3.11+, the packages in `requirements.txt` and JDK 21 with both `java` and `javac` on PATH. Use the PowerShell example above from the repository or toolkit root.
2. Point `--world` at a read-only snapshot, `--maps` at the existing web maps directory, and `--viewer` at the original BlueMap JS. Use your own licensed client JAR. Supply matching mod resources and a private packs directory with the standalone BlueMap edition, even if your main server uses the NeoForge edition.
3. Pick a fresh private working directory with room for a copy of the mod resources. The tool scans saved entities once, renders a synthetic world and checks the gallery and viewer hook. It does not update the running server.
4. Test `patched-viewer.js` alongside the original JS under a new filename. Change the entry script reference in BlueMap's HTML, invalidate caches and keep the old reference for rollback. Publish only the patched script. Never publish the private working directory.
5. Zoom in with a browser that supports WebGL 2 and DecompressionStream. Moving bearings use the sampled pose and RPM. Export again after a machine changes speed or is rebuilt.

The default map is `overworld`. The sampler also knows `nether`, `end`, `twilight` and `otherside`. A run can include maps with identical galleries. Inputs are ordinary zlib Anvil chunks within ±65,536 blocks. Each assembly is limited to 8,192 blocks and the batch must fit a single synthetic region. The overworld export filters blocks without sky light. Physics ships, moving trains and complex nested assemblies are unsupported. The script contains geometry and positions. Occlusion is a visual optimization. Apply any private-area restrictions before export.
