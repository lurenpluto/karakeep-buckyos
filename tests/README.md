# 集成测试

`test_client.py` 是原 `scripts/test-client.py` 的迁移，测试逻辑保持不变，使用 Python 标准库，经 Karakeep HTTP API 检查业务结果；它不是 pytest/unittest 自动发现的单元测试。所有命令在项目根目录运行。

## 已有实验实例

```bash
python3 tests/test_client.py --help
python3 tests/test_client.py verify --label local-regression
```

verify 需要 `.local/credentials.json` 和对象回执，以及已启动的本地实例。它会创建新登录会话、回读记录/标签/搜索/附件，检查匿名拒绝，并在两会话写读测试中更新指定虚构笔记的 summary；不要对真实用户数据库运行。

## 空实例与恢复

bootstrap、关闭注册、seed、batch、备份恢复的完整顺序见 [根 README](../README.md)。seed/batch 已有回执时拒绝重复创建。恢复实例使用 `--port 18481`；只有 18480/18481 两个回环端口被允许。

本次已有 27 条记录是 API、浏览器、OCR 探针和批次的合并结果；新环境仅按 CLI 基础流程会创建 5 + 20 条。不要把没有实际执行的浏览器/OCR 探针计为已通过。

## 测试素材与历史证据

`fixtures/` 保留当前 Compose 挂载所用的固定位置，含合成网页服务器、PNG/PDF 和仅用于实验的回环代理。目录位置在本次归档中不变；新增可共享的测试辅助代码放在 `tests/common/`。文件摘要见 [manifest](../fixtures/manifest.json)。

已完成的业务、重启、备份恢复和资源观测在 [LOCAL-VALIDATION.md](../LOCAL-VALIDATION.md)。`evidence/` 是经筛选的历史证据，日期和本地路径反映当时环境；新运行结果先写入被 Git 忽略的 `.local/`，核对和脱敏后再归档。已提交 issue 正文及其 SHA-256 不随文档整理改写。

## Lite

`test_lite.py` 复用原 Client 的可选凭据路径，使用独立端口 18482/18483 和 `.local/lite*` 回执；没有改完整版测试场景。命令见 [LITE.md](../LITE.md)。verify 会双向修改虚构笔记；restored-work 只在恢复副本创建新抓取并检查源实例没有该条目。搜索 500、无截图和无 JS 渲染按固定 0.36.0 的边界单独记录。

`lite-config.test.mjs` 检查配置拒绝、权限/符号链接与初始化阶段。`test_lite_lifecycle.py` 检查并发锁及部分停止失败后的恢复分支。`zone_namespace.py` 是有副作用的 Linux 隔离实验入口，不属于默认单测；必须先准备私有 Zone root，并用 unshare 启动。
