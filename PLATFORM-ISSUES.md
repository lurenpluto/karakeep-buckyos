# Karakeep 平台观察与待讨论事项

2026-12-28。下表保留预研发现和本地隔离实验的证据；已按确认后的分类提交 #981、#982，并补充 #958，平台实现保持未修改。提交正文与回读见 [ISSUE-DRAFTS.md](ISSUE-DRAFTS.md)，实际运行结果见 [LOCAL-VALIDATION.md](LOCAL-VALIDATION.md)。

## 复用既有议题

| 议题 | 本轮在线状态 | Karakeep 相关性与后续证据 |
|---|---|---|
| [#958 实例配置与公开地址](https://github.com/buckyos/buckyos/issues/958) | open | NEXTAUTH_URL、实例密钥、内部依赖地址；同包跨 Zone 与初始化。需要适配实际正式接口 |
| [#955 镜像冷装](https://github.com/buckyos/buckyos/issues/955) | open | Lite 标准冷装已复现嵌套 OCI index 解析 missing field config；零预载且失败后零镜像/容器，见本轮证据。正式版本仍需重验 |
| [#975 部署验收与健康基线](https://github.com/buckyos/buckyos/issues/975) | open | 安装/升级完成语义和可回退基线；后台运行健康及备份恢复另建 #982，内部关联本议题，本次未评论 #975 |
| [#980 Desktop 打开方式](https://github.com/buckyos/buckyos/issues/980) | open | 当前只列为兼容性验收；尚无 Karakeep 被 iframe 拒绝的证据，不能照搬 Vaultwarden 的诊断 |

以上 open 只表示议题状态，不证明当前源码或后续版本一定没有解决路径。必须结合目标正式版本、实际发布产物与冷安装验证。

## 新观察，不预先归为平台 Bug

### BKO-KK-001：完整应用的多组件交付

提交记录：[#981](https://github.com/buckyos/buckyos/issues/981)，suggestion，已回读，待负责人审核。

事实：上游标准 Compose 包含应用、Chrome、Meili；应用自身已含 Web/workers。BuckyOS 本轮核对的常规 Docker loader 一次选择一个镜像、启动一个容器；未找到 Compose 解释或 AppDoc 多容器依赖声明。

范围：src/kernel/buckyos-api/src/app_doc.rs、node_daemon、scheduler、control_panel 与 sdk/zh_CN；GitHub issue 检索 compose、sidecar、多容器，未找到直接对应的讨论。不是证明整个生态不存在其他正式方案。

建议先请负责人确认已有推荐方式。若需新能力，讨论逻辑应用与多个运行组件的归属、内部发现、密钥传递、分组件健康、版本组合、启停/卸载与升级失败恢复。是否采用应用组、附属服务或组合镜像由设计决定；本轮不提出强制 schema。

验收：用户只装一个产品入口；重启后组件能恢复，Chrome/Meili 不暴露管理端口；卸载精确清理自身资源；依赖故障可诊断；不同实例的数据与内部地址独立。

本轮补充：已建立官方三组件的本地完整参照，包含 27 条虚构记录、20 条抓取批次、重启与独立恢复证据；已提交需求讨论。没有执行平台原型。

### BKO-KK-002：owner 受控初始化与实例私有配置

事实：首个 Karakeep 用户自动成为 admin，DISABLE_SIGNUPS 会拒绝普通注册；稳定版接受独立 NEXTAUTH_SECRET 与最终 NEXTAUTH_URL。

归属：应用适配必须先复用上游流程；平台配置与 owner 初始化入口已[补充到 #958](https://github.com/buckyos/buckyos/issues/958#issuecomment-8127781712)，不拆新 issue。

验收：公网开放业务前，owner 完成首用户创建；并发/中断/重试不导致陌生首用户或意外多管理员；完成后公开注册关闭，后续可由管理员创建用户；同一 PIKG 不含共享账号、实例密钥或发布者域名。

### BKO-KK-003：后台功能状态与数据恢复

事实：官方健康接口只返回 Web 正常；内置备份是用户 JSON 导出，稳定版导出函数不包含资产二进制；SQLite、任务队列和搜索引擎有不同生命周期。

归属：业务探针与一致性备份首先由应用定义。运行期间的功能健康、停写备份和独立恢复验收已单独提交 [#982](https://github.com/buckyos/buckyos/issues/982)，suggestion，待审核；正文关联 #975，但与安装/升级任务完成语义、可回退基线分开跟踪。完整版阶段未向 #975 追加评论；Lite 冷装有新的容器部署证据，单独记录。

本轮补充：封闭网络下首次 OCR 下载失败导致 worker 进程退出、被 s6 重启，Web 健康接口继续 200；预置官方英语模型并设置 OCR_CACHE_DIR 后，新图片处理成功。这是上游离线依赖与健康语义证据，不是在 BuckyOS 上复现的 Bug。备份恢复使用停写快照与全新登录会话验证，包含资产原件摘要。

验收：worker 崩溃/抓取器不可达/索引失败的情况下，保留阶段、组件和任务结果。恢复到空目录后可登录，所有合成资产实际可读，搜索可恢复。不能靠“容器 running / 首页 200 / ZIP 存在”判定产品健康。

### BKO-KK-004：入口绑定与抓取网络范围

事实：常规 start_docker 使用未指定 host IP 的端口发布；上游抓取器主动出站，并明确有内部地址防护的边界。本轮没有做目标网络探测或复现越权访问。

建议分别核对：应用端口是否应限定网关可达；内部 Chrome/Meili 的可达范围；抓取 workers/browser 是否需要受管出站策略；资源限额如何防止单应用影响同节点其他应用。

验收：公网仅有设计中的 Web/API；内部管理端口不可由访客到达；受控测试目标证明抓取不能读取 OOD/Zone 内部服务；限制只作用于实验实例。若有既有平台网络能力，优先复用并记录，无需直接新增功能。

## 提单与推进边界

先做本地对照并复查目标正式版本；复现后按应用、打包、工具、平台分类。只有需要平台合同变化或确认缺陷时整理议题，按后续授权提交。平台实现继续遵循先审核、后发布、再安装验收的流程。

本轮未形成“平台已支持 Karakeep 完整安装”的结论；也未要求用户先等全部平台能力才允许做本地产品实验。现有 204 与其他应用保持原样。

## 完整版阶段归类（历史记录）

| 编号 | 现象与处理 | 归属与状态 |
|---|---|---|
| KK-UP-001 | 默认 OCR 在封闭网络下载模型失败；worker 进程被重启。持久模型缓存后新任务完成 | 上游/离线依赖；缓解已验证，未改第三方源码，未向上游提单 |
| KK-LAB-001 | Docker internal 网络下直接回环发布未生效；增加仅转发至 web 的实验 edge | 本机 Docker/实验拓扑；不归为 BuckyOS Bug，未证明所有 Docker 环境都有此行为 |
| KK-LAB-002 | 测试客户端没捕获重启时 ConnectionResetError；补充等待重试后回归通过 | 自有测试脚本，已修正 |
| KK-LAB-003 | browser-use 在本机 Python 3.14 的事件循环/浏览器启动兼容问题 | 开发工具；临时 event-loop shim 与独立受控测试浏览器，不涉及平台 |

本轮提交为 BKO-KK-001 → #981、BKO-KK-003 → #982（正文关联 #975）、BKO-KK-002 → #958 评论。#955/#980、BKO-KK-004 和其他环境/工具观察继续保留，暂不提单或评论。所有平台实现保持待审核。

## 2026-12-28 Lite 增量与后续提交

详见 [Lite 验收](LITE.md) 和 [机器回执](evidence/20261228-lite-validation.json)。

- **#955：已补齐本地冷装复现。** 官方 0.36.0 基础镜像加入口，经 Docker 29.9.2 / CLI 0.7.235 生成标准 PIKG，离线校验和安装预检通过。独立 Docker 初始 0 镜像/0 容器，加载阶段因下一层 OCI index 缺 image-manifest 的 config 而 deploy_failed。失败后仍 0 镜像/0 容器，没有预载绕行。当前本地源码的 inspect_docker_image_layout 也仍直接按 manifest 读取该 blob；发布版修复状态不能只靠源码或 issue open 判定。
- **#975：扩大证据范围至容器应用。** 安装任务 Terminal/Succeeded、记录 installed，但 NOT_READY、0 ready、网关 500。遵守 #858/#919 的既有“配置发布即安装完成”语义，继续讨论独立部署验收和健康基线，不将本轮直接归为新 Bug。只观察了既有本地实验二进制，未使用/部署 readiness 候选修复来改变结论。
- **#958：应用侧准备完成，平台流程待验证。** 私有实例文件、唯一随机密钥、无公开入口的首用户初始化、注册关闭和中断续做已在本地 Compose 验证。同一包未写入账号、密钥或真实 origin。平台 cold install 更早被 #955 阻断，owner 授权准备配置及路由开启流程仍未验收，不宣称已实现跨 Zone 自由安装。
- **#982：功能健康证据补充。** s6 默认丢弃空 OCR_LANGS 导致离线模型下载和 worker 异常退出，而 Web 探针仍 200。应用侧用已有 S6_KEEP_ENV=1 修复，新增 PNG 处理成功；独立恢复的新抓取也成功。此项不需要新增平台改造或重复 issue。
- **上游/适配观察。** 无 Meili 的搜索 API 返回 500；作为 0.36.0 Lite 边界记录。初始化最初误从 whoami 读 role、BNS App 使用 did:web owner、隔离 root 漏模板/服务等均为本轮脚本/准备问题，已修正，不冒充平台缺陷。

本轮回查既有讨论后，已向 [#955](https://github.com/buckyos/buckyos/issues/955#issuecomment-8129685175) 和 [#975](https://github.com/buckyos/buckyos/issues/975#issuecomment-8129693468) 补充上述冷装证据，并逐字回读；记录见 [ISSUE-DRAFTS.md](ISSUE-DRAFTS.md)。没有新建 issue 或修改平台代码；#958/#982 的 Lite 进展继续保留在本仓库。保持“负责人审核 → 正式版本 → 同包、空镜像库重验”的下一步顺序，204 继续不动。
