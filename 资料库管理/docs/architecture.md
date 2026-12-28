# 结构卡｜少女乐队本地资料管理

2026-12-27 · P1 确定文件与接口边界。下列应用路径为后续建设位置。

## 一次查询怎么走

1. P2 读取六个目录的原文与人工登记资料。先检查编号、路径、段落和出处，再将文档、搜索内容及已确认的关联写入临时 SQLite 文件。对账成功后才切换，失败返回问题清单。
2. P3 用户搜索「祥子」时，先匹配人物及别名，再取主档、分季档和带出处的事件。不同媒介分栏。原文可独立打开。
3. P5–P6 按观看进度和人物视角查询时，先限定版本和可见范围，再附原文片段。没有足够定位的记录不进防剧透结果。

## 文件与职责

```text
工程根/
├── 六个资料目录/                    既有 Markdown 正文及阅读页，位置不动
└── 资料库管理/
    ├── docs/                       计划对应的规范和验收记录
    ├── schema/catalog.schema.json   P1 人工登记文件格式
    ├── examples/bandori.json        P1 独立试点，正式扫描忽略
    ├── tools/                       P1 离线检查，仅读取文件
    ├── catalog/                     P2 分批登记的稳定编号和人工判断，纳入备份
    ├── app/                         P2 起建设
    │   ├── application/catalog/     model.py 业务规则，ports.py 接口，use_case.py 编排
    │   ├── adapters/files/          读取 Markdown、登记文件和段落
    │   ├── adapters/stores/         sqlite.py 建库、事务和检索
    │   ├── adapters/cli/            索引、差异与查询命令
    │   ├── adapters/api/            P3 本地 HTTP 入口
    │   └── main.py                  创建并组装读取器、存储与用例
    ├── web/                         P3 浏览器界面
    └── var/                         本机派生数据库和临时文件，可重建
```

## 分工与依赖

入口和存储适配器依赖应用接口，应用调用领域规则。领域只处理身份、关联、证据和可见性。路径读写、SQL、HTTP 各自留在适配器。浏览器和创作工具共用查询用例。

| 使用方定义的接口 | 实现方与失败行为 |
|---|---|
| `Source.read() → 文档与登记记录` | 文件读取器报告路径或解析错误，禁止就地改写正文 |
| `Index.replace(snapshot) → 对账结果` | 存储适配器保留上一版，唯一编号与引用错误由用例提前拦截 |
| `Index.search(criteria) → 带出处的命中项` | CLI 和 API 将无效筛选条件转为可读提示。空结果与读取失败分开 |

## 变更演练与回退

| 变化 | 修改位置 |
|---|---|
| 增加按歌曲查场景 | `application/catalog/use_case.py` 和查询入口，必要时扩展 `ports.py` |
| 调整主档唯一规则 | `application/catalog/model.py` 与相应规则测试 |
| 更换数据库 | `adapters/stores/` 与 `main.py`，沿用人物编号 |
| P1 设计不再适用 | 停用样例和检查工具，原资料及三个离线页仍可独立使用 |

## P2–P6 实施记录

入口为 `app/main.py`，适配层的 `files/source.py` 负责合并登记并复用原有校验器。`files/render.py` 负责正文与证据定位。`stores/sqlite.py` 建库前写临时文件，对账后切换，登记失败时恢复旧库。`api/web.py` 与 `cli/commands.py` 调用同一套领域查询。版本和人物知情判定集中在 `application/catalog/model.py`。本地站在 `web/`，仅浏览器保存字号与最近阅读。

分层设置见 [architecture.toml](../architecture.toml)。复验入口为 [系统测试](../tests/test_system.py)、[页面测试](../web/tests/smoke.py)、[检索一致性测试](../tests/test_static_query.py)。变更正式资料后重新构建。保留 P1 小样作为独立回归，避免以全库新内容掩盖最初的规则变化。
