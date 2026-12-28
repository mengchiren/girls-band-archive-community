# 参与贡献

## 先从一条可复查的线索开始

在 [Issues](https://github.com/mengchiren/girls-band-archive-community/issues/new/choose) 选择资料纠错、资料补充、功能建议、使用故障或权利反馈。附上曲目编号、人物名或页面链接，标明所查的作品版本与章节。标题尽量不剧透。

例如要纠正一个角色听到消息的时点，请给出人物、媒介、场次、在场证据和可查来源，并区分「画面/文本明确展示的事实」与「个人推测」。若出处是访谈，请附发布方、日期与原始链接。

## 修改文件与目录结构

1. Fork 仓库，从 `main` 创建主题分支。一次修改集中解决一个问题。
2. 本仓库与完整版共用同一套目录与数据结构：
   - **正文资料**：在 `00_跨作品关联`、`01_轻音少女`、`02_MyGO!!!!!`、`03_AveMujica`、`04_哭泣少女乐队_GBC`、`05_孤独摇滚_BTR`、`BanG Dream!` 七个目录下维护 UTF-8 Markdown 正文。新增、移动或删除文档前，请先阅读 `资料库管理/docs/02_资料编写与维护.md` 与 `资料库管理/docs/01_数据结构与编号.md`，沿用稳定编号，不自行手工修改 `资料库管理/catalog/documents.json` 中的既有编号。
   - **结构化登记**：人物、场景、知情与出处的人工核对登记在 `资料库管理/catalog/` 下按编写规范维护，保持编号引用有效。
   - **曲库与人物图**：曲目版本登记在 `06_歌曲与人物图片/歌曲/`，人物图索引与图片文件在 `06_歌曲与人物图片/人物图片/{世界}/`。新增图片必须逐张填写可核对的 `source`（来源页）、`url`（原图地址）、`credit`（署名），并在 `note` 中说明图中人物位置或选用依据。请勿上传个人扫书件、来源不明的图片或未经授权的原图文件。
   - **前端源码**：在 `资料库管理/web/src/` 修改（不是在仓库根目录新建 `src/`）。如果改动了搜索、文档读取或创作检索逻辑，必须同时维护纯静态查询实现 `资料库管理/web/src/staticQuery.js`，保证 `tests/test_static_query.py` 中静态层与 Python 后端的等价验证通过。

## 不要提交的内容

请勿在正文、代码、测试或文档中写入本机盘符绝对路径、私人目录或个人信息；不要上传未经授权的音视频文件、完整歌词、整卷漫画扫描、访问凭据或密钥。持续集成会执行隐私路径红线与死链检查。

## 本地验证与提交检查

1. **前端 / 静态站检查**（Node.js 24，仓库根目录执行）：

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm test
npm run build
```

`npm run build` 会从源码重新生成 `docs/index.html`，请一并提交该生成文件（不要手工编辑它），CI 会用 `git diff --exit-code -- docs/index.html` 校验一致性。双击 `docs/index.html` 可在不启动服务的情况下验证离线阅读。

2. **后端与数据检查**（Python 3.13，在 `资料库管理/` 目录执行）：

```bash
python -m venv .venv
# 安装 requirements.txt 与 requirements-test.txt 后：
python -B -X utf8 app/main.py build
python -B -X utf8 app/main.py check
python -B -X utf8 tools/check_media.py
python -B -X utf8 -m unittest discover -s tests
```

正文改动后需保证索引重建成功、库内无断链；若修改了 `资料库管理/web/src` 前端源码，还应在 `资料库管理/web` 目录重新构建本机静态资源（`npm ci` 后运行 `npm run build`），使 `web/index.html` 与 `web/assets/` 保持最新。

3. 提交 Pull Request 时写清来源、变更原因、验证方法和剩余不确定性。数据修改请验证「应命中」和「不应命中」两类查询；界面修改请附桌面与窄屏（如 390px）截图。
4. 维护者核对来源、权利边界与测试结果后合并。对暂时无法确认的事实可保留「⚠️存疑」标记并继续在 Issue 中讨论。

提交即表示你有权提供这些内容，并同意按 [权利说明](NOTICE.md) 中对应的许可贡献代码或文字。请遵守 [社区公约](CODE_OF_CONDUCT.md)。
