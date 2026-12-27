# Karakeep 官方完整版：本地隔离验收

2026-12-28，`0.1.0-lab`。本轮完成收藏、抓取、搜索、附件、重启保留、停写备份与独立恢复。采用官方三组件镜像，业务源码未修改；未安装 PIKG、未启动 BuckyOS Zone、未连接 204。

## 1. 环境与范围

宿主机 Linux x86_64 / Ubuntu 26.04.1 LTS，8 个逻辑 CPU、约 47 GiB RAM、无 swap；开始时约 25 GiB 可用内存、工作磁盘约 1.8 TiB 可用。Docker 29.9.2，Compose v5.6.1，数据根 `/data/docker`。开始前没有运行或已停止的 Docker 容器；已有镜像和其他宿主机服务没有清理。

| 产品组件 | 本轮版本 | 实验限制 |
|---|---|---|
| Karakeep Web + workers | 0.36.0，API 与 UI 均回读确认 | 3 GiB / 2 CPU / 256 PIDs；单 crawler worker |
| 官方 Chrome 镜像 | release 解析后的固定 digest | 1.5 GiB / 1.5 CPU / 256 PIDs；仅内部 9222 |
| Meilisearch | v1.55.0 | 1 GiB / 1 CPU / 128 PIDs；仅内部 7700；索引内存 256 MB |

完整摘要和大小见 [镜像记录](evidence/20261228-image-lock.json)。这些是实验上限，不是硬件推荐。

主实例 `kk-lab-main`、恢复实例 `kk-lab-restore` 各有独立目录和网络。业务组件与虚构网页 fixture 只加入 Docker `internal` 网络；测试 edge 代理连接入口桥接网络并只发布 `127.0.0.1:18480` / `18481`。inspect 确认其他组件无宿主机发布端口、无 privileged、无 Docker socket 挂载。详见 [隔离记录](evidence/20261228-isolation.json)。这不是针对 BuckyOS 的安全隔离验收。

fixture/edge 使用官方应用镜像随带 Node，只运行本项目测试脚本。所有网页、笔记、图片、PDF 和账号均为虚构数据。未配置 AI provider，不下载视频/归档；关闭需要联网取规则的广告过滤器。该配置不能抓取真实互联网网页。完整版在此指 Web/workers + Chrome + Meili 组件齐全，不表示所有可选功能均已测。

## 2. 验收结果

| 项目 | 实测证据 | 结果 |
|---|---|---|
| 初始化/登录 | 随机私有测试凭据；首用户注册成功；关闭注册后另一账号注册 HTTP 403 | 通过；不等于平台 owner 初始化 |
| 收藏与编辑 | 2 条网页、1 条文字、PNG/PDF；标签、收藏标记、备注；真实网页 UI 另建一条笔记并由 API 回读 | 通过 |
| 静态与动态抓取 | 静态页面与 JS 延迟生成正文，crawlStatus=success；正文提取匹配独有 token | 通过 |
| 全文搜索/截图 | token 只在正文、不在 URL/标题；搜索返回对应条目；两个页面截图实际下载 | 通过；[UI 截图](evidence/screenshots/fulltext-search.png) |
| 附件往返 | PNG 252 B、PDF 667 B，登录后下载的长度及 SHA-256 与上传原件一致；PDF 文字提取/搜索 | 通过；[原件摘要](fixtures/manifest.json) |
| 两个会话 | 独立 CookieJar 登录、编辑与回读；匿名列表和图片请求均 401 | 通过；不是两台物理设备或自动推送同步测试 |
| 离线 OCR 依赖 | 首次缺模型触发 worker 异常；预置官方英语数据后新图处理任务 24 成功 | 缓解通过；纯色图只测处理链，不测文字识别准确率 |
| 小批抓取 | 20 条虚构网页，单 crawler worker；提交 0.283 秒，全部抓取及末条全文搜索 94.290 秒 | 通过 |
| 重启保留 | 本实验组 restart，两次重启后新会话读回所有 27 条记录、标签、截图和附件 | 通过；有计时的一次 Web 恢复约 32.427 秒 |
| 停写备份 | Web/workers、Chrome、Meili 全部退出后归档，完成后主实例重新启动 | 通过；从停止到 Web 可用约 6.207 秒 |
| 独立恢复 | 新目录/网络/18481，同版本镜像，原测试账号重新登录，全 27 条回读与附件摘要通过 | 通过；解包/启动至 Web 可用约 3.096 秒 |
| 恢复后的独立性 | 恢复实例新建标记，在原实例按 ID 访问返回 404；原实例再次完整回归 | 通过 |
| 恢复后的后台任务 | 恢复实例新文字被检索；再提交新网页，抓取和搜索约 6.069 秒完成 | 通过 |
| 恢复数据库 | 停止恢复实例后，对 db.db、queue.db 执行只读 PRAGMA integrity_check | 均为 ok |

主实例 27 条 = 首轮 5 条 + OCR 复测 1 条 + UI 笔记 1 条 + 批次 20 条。恢复实例在此基础上增加 2 条独立性/后台任务探针，保留但已停止。没有用原浏览器缓存证明恢复成功。

机器证据见 [测试回执](evidence/20261228-test-results.jsonl)。原始时间戳是 UTC，实验发生在北京时间 2026-12-28 凌晨；不能把 UTC 2026-12-27 误认为前一轮实验。

## 3. 资源观测

约每 5 秒运行一次 Docker stats；内存是 Docker 报告值，不是进程 RSS；CPU 的 100% 表示一个逻辑 CPU。下表按同一采样时刻累加三个产品组件，排除 fixture、edge、宿主机测试浏览器和恢复实例。

| 阶段 | 完整样本数 | 内存中位数 | 采样内存峰值 | CPU 中位数 / 采样峰值 |
|---|---:|---:|---:|---:|
| 初始空闲 | 7 | 355.448 MiB | 405.348 MiB | 0.54% / 1.04% |
| 20 条批次及其后等待 | 22 | 607.285 MiB | 737.550 MiB | 14.305% / 154.53% |
| 重启/恢复之后的主实例空闲 | 30 | 393.290 MiB | 400.500 MiB | 0.55% / 3.24% |

各组件独立内存峰值：Web/workers 516.5 MiB，Chrome 269.6 MiB，Meili 19.02 MiB；不同时间的峰值不可相加当成同步峰值。测试 fixture/edge 各自峰值为 16.7/28.67 MiB。

资源记录跨度 UTC 18:03:55–18:19:45。初始采样器曾因容器重建时 stats 返回 EOF 退出，修正后恢复，留下约 109 秒缺口；另排除一个不完整采样桶。没有覆盖完整冷启动，不把未观测峰值当成没有。业务测试开始后的采样完整性和全部阶段值见 [汇总](evidence/20261228-resources.json) / [原始数据](evidence/20261228-resource-samples.jsonl)。

磁盘测量：主应用目录约 14.40 MiB，Meili 约 1.00 MiB；应用目录含约 4.96 MiB OCR 模型、数据库、任务队列和抓取截图。备份 tar 为 15,861,760 B，约 15.13 MiB。三份镜像 `Size` 合计约 3.77 GiB，包含可能共享的层，不能等同真实新增磁盘或网络下载量。小数据实验不据此承诺最低内存、长期容量或并发吞吐。

## 4. 数据、备份与恢复边界

应用对 `/data` 的要求通过 bind mount 适配到 `.local/main/app-data/`，其中包含 db.db、queue.db、assets/ 和 ocr-cache/。Meili 独立映射到 `.local/main/meili-data/`。这些是本地实验路径，未来 BuckyOS 路径应走正式 App 实例数据合同，不能把本目录路径硬编码入 PIKG。

备份位于私有 `.local/backups/20261227T181725/`。停止写入者后归档 app-data 和 meili-data，另存 instance.env、credentials.json；恢复时保持 NEXTAUTH_SECRET/Meili key，改为独立数据目录与入口端口。归档摘要见 [备份回执](evidence/20261228-backup.json)，真实密钥和数据 tar 不导出到 evidence。

上游用户导出不替代这份包含资产原件的实例备份。本轮只验同机、同版本、停写快照；未验在线备份、灾难异机迁移、Meili 版本迁移/重建和升级回滚。

## 5. 本轮发现与处理

1. **KK-UP-001：OCR 首次联网依赖和后台健康。** 缺少语言数据时，Tesseract fetch 失败抛出到 worker 进程，s6 重启 workers；Web 健康接口仍返回 200。预置官方英语模型并设置 `OCR_CACHE_DIR=/data/ocr-cache` 后，新图处理完成。缓存路径来自上游配置，未改业务源码；其他语言和 OCR 准确率未验证。[日志片段](evidence/20261228-worker-observation.log)、[上游处理实现](https://github.com/karakeep-app/karakeep/blob/v0.36.0/apps/workers/workers/assetPreprocessing/localAssetProcessor.ts)。
2. **KK-LAB-001：本机 Docker internal 网络入口。** 直接在只连 internal 网络的 Web 上声明回环发布，HostConfig 有绑定但 NetworkSettings.Ports 为 null，宿主机回环请求失败，容器内服务正常。实验增加固定转发至 Web 的 edge，保留业务组件封闭网络。代理支持本轮 HTTP/API/流式响应，没有验证 WebSocket；这是实验设施，不作为正式 gateway 替代品。
3. **KK-LAB-002：测试等待器。** 第一次 restart 后测试客户端漏捕获 ConnectionResetError，中止的是等待脚本；服务随后可用且数据回读成功。补充 OSError 重试并完整重启回归，保留修正记录。
4. **KK-LAB-003：浏览器工具兼容。** 本机 Python 3.14 下使用临时 event-loop shim；测试浏览器使用专用 profile/CDP 和 no-sandbox，仅打开受控实验页面。没有修改工具安装或系统浏览器。测试浏览器与采样器在结束时关闭。

平台层按 [PLATFORM-ISSUES.md](PLATFORM-ISSUES.md) 分类。实验完成后，经确认提交 [#981 多组件交付](https://github.com/buckyos/buckyos/issues/981)、[#982 运行期后台健康与备份恢复](https://github.com/buckyos/buckyos/issues/982)，并[补充 #958 实例配置/初始化](https://github.com/buckyos/buckyos/issues/958#issuecomment-8127781712)。#982 正文关联 #975；#975 本身未修改或评论。提交原文与回读见 [议题记录](ISSUE-DRAFTS.md)。没有将实验环境问题直接归为平台 Bug，没有平台实现；其余观察暂不提单。

## 6. 交付状态与未测项

主实例继续在本机 127.0.0.1:18480 运行，公开注册关闭；恢复实例全部停止，数据/备份保留。生命周期命令、账号文件位置及新环境复现步骤在 [README](README.md)。所有改动仅在本项目目录，没有修改 BuckyOS/Cookbook/Vaultwarden 工作区，没有连接、部署或重启 204。

验证包括真实浏览器 UI、API 业务回归、Docker 状态/网络检查、备份摘要与恢复数据库完整性、Python/Node 语法、Compose 配置、文档链接和秘密值导出检查。BuckyOS 没有改动，因此未运行 Cargo/平台构建或 DV。

尚未验证：真实外部网站/大附件/高并发、移动端及扩展、HTTPS/SN、WebSocket、Desktop iframe、PIKG 冷装与跨 Zone 首装、正式 owner 初始化、受管出站策略、全套依赖故障恢复、系统主机重启自启动、版本升级回滚、AI 与 ARM64。先完成平台方案审核，再安排标准链路验证。
