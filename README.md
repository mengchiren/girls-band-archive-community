# 少女乐队资料库（完整开源版）

收录《轻音少女》《BanG Dream!》系列（含 MyGO!!!!!、Ave Mujica、Our Notes 与各团手游内容）《哭泣少女乐队》（GBC）《孤独摇滚！》五组少女乐队题材的剧情分话、人物档案、音乐作品、演出活动与跨作品对照资料。

这是一个非官方爱好者整理库。资料由公开网页、百科与二手整理整理而来，各篇文末附有来源，正文中标有「⚠️存疑」的位置表示来源互相矛盾或暂无法确认，请以原作出处为准。本库不是官方设定集。

[二十四位核心人物深读](00_跨作品关联/乐队写作资料/00_乐队写作总导航.md#character-studies)　按作品选人，从排练、舞台和私下谈话回看人物选择，含剧透。见 [P10 整理说明](资料库管理/docs/P10_核心人物深读.md)。

[核心双人关系与演变](00_跨作品关联/乐队写作资料/00_乐队写作总导航.md#pair-studies)　覆盖 46 组团内核心关系与 8 组 MyGO!!!!! × Ave Mujica 跨团核心关系的阶段演变，含剧透。见 [P11 人物关系研究](资料库管理/docs/P11_人物关系研究.md)。

[MyGO!!!!! 与 Ave Mujica 两季动画深度考据](资料库管理/docs/P12_动画深度考据.md)　补入官方 STORY 出处、主创/声优访谈核验、跨季伏笔台账与角色信息差记录，含两季完整剧透。见 [跨季伏笔回收台账](<BanG Dream!/08_伏笔与剧情考据/01_伏笔回收台账.md#p12-foreshadow-ledger>) · [从访谈回看剧情](<BanG Dream!/09_官方访谈与设定集/01_从访谈回看剧情.md#p12-interview-audit>)。

## 在线阅读与离线阅读

- **在线站（推荐）**：<https://mengchiren.github.io/girls-band-archive-community/>  
  包含全文检索、人物图鉴、曲库、剧情时间线、关系图、资料来源与按角色视角/观看进度筛选的「创作检索」。
- **下载离线包直接双击**：通过 GitHub `Code → Download ZIP`（或 Release 源码包）下载并**完整解压**后，双击打开 `docs/index.html`。  
  无需联网、无需安装 Python 或 Node.js。全部正文与检索数据已内置在 `docs/bundle.js`，人物图和唱片封面在 `docs/media/` 与 `docs/assets/`。请保持 `docs/` 内文件和子目录一起移动，不要只单独拷出 `index.html`。
- **本机 Python 服务（含完整后端接口）**：进入 `资料库管理/` 目录，先按 [资料库管理说明](资料库管理/README.md) 创建虚拟环境、安装依赖并执行一次 `python -B -X utf8 app/main.py build` 生成索引，之后双击 `资料库管理/打开资料库.cmd` 或运行 `python -B -X utf8 app/main.py serve`，浏览器访问 `http://127.0.0.1:8765/`。

## 收录规模

- 正式索引正文：**860 篇 Markdown**，按七个资料目录组织（跨作品关联、轻音少女、MyGO!!!!!、Ave Mujica、哭泣少女乐队、孤独摇滚、BanG Dream! 统一库）。
- 结构化数据：4 个世界、46 个作品版本、253 位登记人物（主档与分季档分开）、323 个观看/进度单元、941 个场景、1,417 条判断、2,273 条人物知情记录、2,196 条结构化出处。见 [P9 资料质量提升](资料库管理/docs/P9_资料质量提升.md)。
- 曲库：2,330 个曲目版本，含官方试听、播放、MV、现场或发行资料链接；曲库与人物图鉴数据保存在 `06_歌曲与人物图片/`。
- 人物图片：公开版收录 **221 张**配图，逐张标注来源页面、原图地址、类别与版权署名（见各 `人物图片/{世界}/index.json`）。另有部分配图未随公开仓库分发原图文件，可在人物条目中查看来源说明。唱片封面使用 Apple Music 官方封面图（397 张）用于作品识别。

## 目录说明

| 路径 | 内容 |
|---|---|
| `docs/` | 可直接打开或部署到 GitHub Pages 的完整阅读站（同源静态打包，无需后端） |
| `00_跨作品关联/` | 作品对照、时间线与乐队写作导航 |
| `01_轻音少女/`、`02_MyGO!!!!!/`、`03_AveMujica/`、`04_哭泣少女乐队_GBC/`、`05_孤独摇滚_BTR/` | 各作品独立世界观、角色、音乐、影像、剧情详解与写作专题 |
| `BanG Dream!/` | 邦多利统一世界观、动画、手游剧情、跨团人物与乐队写作资料 |
| `06_歌曲与人物图片/` | 曲目版本 JSON、来源说明、人物图登记索引与随公开版收录的图片文件 |
| `资料库管理/` | Python FastAPI 本地后端、SQLite 索引构建工具、`catalog/` 人工核对登记表、前端源码与测试 |

## 本地开发与验证

### 前端 / 静态站（Node.js 24）

```bash
npm ci --ignore-scripts --no-audit --no-fund
npm test
npm run build
```

`npm run build` 从 `资料库管理/web/src` 源码构建单文件应用脚本并刷新 `docs/index.html`。`docs/bundle.js` 与图片数据由维护方的导出流程生成。

### 本机后端与测试（Python 3.13）

```bash
cd 资料库管理
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt -r requirements-test.txt
./.venv/Scripts/python.exe -B -X utf8 app/main.py build
./.venv/Scripts/python.exe -B -X utf8 -m unittest discover -s tests
./.venv/Scripts/python.exe -B -X utf8 tools/check_media.py
```

（Linux / macOS 下把 `.venv/Scripts/python.exe` 换成 `.venv/bin/python`。`tests/test_static_query.py` 额外调用本机 `node`，用于验证纯静态查询层与 Python 后端的检索及创作视角结果完全一致。）

## 许可与版权边界

- 程序代码与构建脚本采用 [MIT 许可](LICENSE)；可识别的原创整理文字在贡献者有权授权范围内采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.zh-hans)。
- 第三方作品的角色名、商标、插画、立绘、剧照、漫画格和唱片封面的权利归各原作者、出版社、动画制作委员会、唱片公司与游戏运营方所有，**不适用上述开源许可**。详见 [NOTICE.md](NOTICE.md)。
- 权利问题反馈：请通过 [Issues 权利反馈表单](https://github.com/mengchiren/girls-band-archive-community/issues/new?template=rights.yml) 提交对应页面或编号，核实后我们会及时更正或移除相关内容。
