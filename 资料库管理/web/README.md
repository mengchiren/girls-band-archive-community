# 本地阅读站

站点的正式入口由本地 FastAPI 服务提供，并与公开仓 `docs/index.html` 纯静态离线站同源构建。页面、JS、CSS、图标、插画与字体栈均完全离线本地化；原文中的外部参考地址和官方试听音频需要主动点击才会访问网络。

## 界面架构与品牌设计（P16–P17）

阅读站采用**「前台日式唱片画册 + 后台研究台」双模式分流**，并内置**浅色白纸 / 护眼暖纸 / 暗夜舞台**三套离线主题（顶栏一键循环切换，防 FOUC 内联脚本位于 `src/index.html`，修改须同步后端 CSP sha256）：

- **品牌标与 favicon**：`RecordMark.vue` 为「五色星芒吉他拨片（Guitar Pick × 五团光谱黑胶）」SVG（轻音琥珀 / MyGO 苍蓝 / Ave 绛紫 / GBC 绯红 / 孤独摇滚霓虹粉 5 段对称圆弧 + 黑胶纹路 + 四角舞台星芒），搭配衬线杂志字标与悬停微动效（受 `prefers-reduced-motion` 保护）；`src/index.html` 同步内联精简版五色拨片 favicon。
- **极简前台顶栏**：精简为 `首页 / 人物 / 曲库`、`Ctrl K` 全局搜索、三主题切换与右侧低调的「研究台」入口（移动端抽屉分「前台浏览 / 研究台工具」两组）。
- **极简策展首页（`Home.vue`）**：3 个区块——① 首屏 5 主作展柜（直达作品主页）与 2 延伸库入口条；② 6 张人话策展精选专题；③ 继续阅读（仅在有浏览历史时出现，支持清空与撤销）。
- **统一作品主页（`WorkHub.vue` / `#/work/:slug`）**：5 主作（轻音 / MyGO / Ave Mujica / GBC / 孤独摇滚！）与 2 延伸库（邦多利统一库 / 跨作品关联）统一提供 4 个子页签：`概览导读 / 人物 / 曲库 / 剧情与专题`（文档按语义分区折叠，告别平铺长列表）。旧链接 `#/works?folder=...` 无搜索参数时无缝直开对应作品主页。
- **后台「研究台」（`Studio.vue` / `#/studio`）**：统一收口 6 项重度工具切签——`创作检索`、`剧情时间线`、`人物关系图`、`资料来源`、`疑点清单`、`全库文档检索`；所有旧路由（`#/context`、`#/timeline`、`#/graph`、`#/sources`、`#/issues`、`#/search`）100% 向后兼容。
- **跨页不断音试听条（`player.js` + `MiniPlayer.vue`）**：全局单例音频状态机（首次点击前绝不实例化 `new Audio()`），在曲库或作品主页点击「短试听」后，切去人物页或读长文依然保持播放不中断，并提供快捷跳转对应剧情场景与曲库。
- **五主团通栏人物舞台（`People.vue` + `BandStage.vue`）**：列表页将 `世界 / 分组 / 图片状态` 收纳至「筛选」面板；详情页五主团（`結束バンド` / `无刺有刺` / `Ave Mujica` / `MyGO!!!!!` / `放课后茶时`）采用全宽通栏官网风格舞台（去重外部切人条），其中 **GBC v3** 为「深炭黑街头摇滚 Zine + 米白绯红硬影实体后台通行证 + 底部 5 人切换坞」并按原图透明边界实测 `optX` 光学居中；舞台下方统一收进 `人物档案 / 出场场景（限流可展开+按作筛选）/ 人物关系 / 待核差异` 页签。
- **长文阅读器（`Reader.vue`）**：面包屑返回所属作品主页；左侧新增可折叠「**本作品目录侧栏**」（窄屏抽屉滑出）；顶部新增「**考据模式**」开关（默认关闭隐藏机器核查徽章，`⚠️存疑` 保留克制行内提醒）；支持专注阅读、字号调节与文末上下篇导航。

## 配图与素材来源

- [Craft Egg 的 MyGO!!!!! 发布资料](https://prtimes.jp/main/html/rd/p/000000067.000091141.html)提供首页舞台插画与高松灯特写。[Our Notes](https://bang-dream-on.bushimo.jp/)提供 MyGO!!!!! 和 Ave Mujica 组合图。作品配图用于识别作品，和具体一场演出的正片画面可能不同。
- 《轻音少女》选用 [TBS 第二季第 11、22 话](https://www.tbs.co.jp/tbs-ch/item/a0086/)的画面。《哭泣少女乐队》选用[东映动画第 4、11 话](https://girls-band-cry.com/story/)的画面。
- 《孤独摇滚！》选用《ギターと孤独と蒼い惑星》的[官方影像封面](https://www.youtube.com/watch?v=B7BxrAAXl94)与 [LIVE at STARRY](https://www.youtube.com/watch?v=p010N38zFrA) 的封面。
- 曲库在本机随附 397 张发行封面小图，按 Apple Music 的曲目编号和试听地址匹配 1,747 个版本。其他版本显示当前列表中的序号。作品配图和专辑封面的权利归原权利人，页面仅用于本地查阅。

作品配图在 `src/covers/`。专辑封面在 `src/public/assets/sleeves/`，文件名对应 Apple Music 发行编号。[曲目映射](src/sleeves.json)将稳定曲目编号指向发行编号，[发行及图片来源](sleeve-sources.json)保留核对地址。修改后重新构建，确认 `assets/sleeves/` 同步。显示字体优先使用本地系统字体栈（Noto Sans SC / Noto Serif SC 等），不依赖外部字体服务。

## 从哪里开始

- 按 `Ctrl K` 或点击顶部搜索框检索全库，跳转至研究台「全库文档检索」并支持命中段落高亮。
- 从首页点进任意作品主页，一条龙浏览推荐起点、主团成员、代表曲试听与按分区组织的文档目录。
- 在「曲库」或作品主页点击「短试听」可开启站内 Apple Music 官方短预览，切换页面时音乐不断流；MV、现场、发行及完整播放入口在新标签页打开。
- 在「人物图鉴」可通过顶部作品胶囊快速筛选或展开「筛选」面板；详情页支持图鉴弹窗（左右方向键换图、`Esc` 关闭）与下方页签切换；Ave Mujica 五人支持金菱形 `1/2` 日常/演出双形态切换（弹窗仍固定从 `images[0]` 开始）。
- 阅读普通正文与时间线可能包含后续剧情。写作查证请进入右上角「研究台 → 创作检索」，限定作品与媒介、人物、观看进度及故事时点。
- 阅读记录、字号、主题、考据模式与目录展开状态均仅存在当前浏览器本地存储中。

## 构建与验证

现成的 `index.html` 和 `assets/` 已包含构建结果。只有修改前端源码才需在本目录用 Node.js 环境重新构建：

```powershell
npm ci --no-audit --no-fund
npm run build
```

开发时使用 Node.js 24，源码在 `src/`，采用 Vue 3、Vite 与 Lucide。第三方许可证见 [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt)。构建在 `dist/` 中生成中间文件，再由 `deliver.mjs` 复制正式资源。

本地 API 启动后，在本目录使用已安装 Playwright 和 Microsoft Edge 的 Python 环境执行三套浏览器回归测试（均严格拦截一切非本机外链请求）：

```powershell
# 多视口（16 视口零溢出）、三主题、WorkHub、通栏舞台、Reader、Studio 与离线资产校验
python -B -X utf8 tests/appearance.py --url http://127.0.0.1:8765/

# 交互动线：旧路由兼容、WorkHub 4 切签、Reader 侧栏/考据开关、Person 页签、Studio 6 工具与防剧透
python -B -X utf8 tests/smoke.py --url http://127.0.0.1:8765/ --widths 1366 390

# 媒体回归：跨页不断音 MiniPlayer、试听重试/暂停/停止、图鉴弹窗契约与缺图说明
python -B -X utf8 tests/media_smoke.py --url http://127.0.0.1:8765/ --widths 1366 390 320
```

用 `--shots` 指定截图目录可保存实测界面。
