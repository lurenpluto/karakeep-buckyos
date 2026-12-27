# Karakeep 接入方案与验收设计

2026-12-28。方案来源于官方文档、GitHub release/源码、BuckyOS 本地源码；本轮已补充官方完整版的本地隔离实验。运行证据和未测范围以 [LOCAL-VALIDATION.md](LOCAL-VALIDATION.md) 为准，平台安装仍未执行。

## 1. 产品目标与范围

第一阶段面向 Linux x86_64 OOD：网页、官方 iOS/Android App 和浏览器扩展连接同一个 HTTPS 地址，保存链接、文本、图片与 PDF，在其他设备读取、检索和整理。每个安装者拥有独立实例、数据库和密钥。

本轮授权范围为本地完整参照及虚构数据测试。目标 OOD 部署与发布不在本轮执行。保留 204 上的 Vaultwarden 容器，以及既有平台原型。Windows、native 运行时、统一账号、AI 和 Agent 自动化不作为首个产品闭环的前置条件。

## 2. 版本与证据边界

| 对象 | 本轮核对值 | 边界 |
|---|---|---|
| Karakeep 最新稳定 release | v0.36.0，2026-12-06 发布，commit 99bd9915f9c7fb946142244ef2562e68434a9024 | 已运行官方 amd64 镜像，/api/version 回读 0.36.0；三组件摘要见 evidence/20261228-image-lock.json |
| Karakeep main | 7fb406c24d0febae30c328a0049f33084ceb3804 | 开发分支变化不能自动算入稳定版 |
| 移动端 | 稳定版 apps/mobile/app.config.js 的 Expo version 为 1.16.0 | package.json 的 1.0.0 不是这里的 App 发行版本；未核验商店上架或真实设备 |
| BuckyOS 本地源码 | 0.7.1，HEAD 91eab6aafc47bc3d38d311bb2619c3669e14c443 | 含既有已提交/未提交原型，不代表平台正式发布 |
| 原型前对照 | a99e27235a4604507e87bcdb9cf94e9d27cdde4e | start_docker 和应用数据路径函数与当前 HEAD 相同 |
| Cookbook | 278b3cffcc7bfa85587b673754ea2d604603f3ef | 使用第三方服务接入教程、手册、数据与验收模板 |
| 目标运行版本、CLI/SDK、PIKG | 未选定/未构建 | 没有连接 204，不沿用旧实验的运行版本推断新节点能力 |

所有 Git SHA/tag 在此用于记录研究证据；没有引入源码依赖。后续如克隆或声明 Git 源码依赖，按工程约定显式使用 main，记录实际构建提交；镜像发行版本和实际摘要另外核验。

两个已确认的版本差异：

1. v0.36.0 的最小安装说明明确无 Meilisearch 时关闭搜索；main 的说明已有基础字段搜索回退。首轮使用稳定版时不能承诺后者。
2. v0.36.0 的 MCP 文档是独立 MCP 程序加 API key；main 新增内置远程 /mcp 和 OAuth 接入说明。不要把 main 的 MCP_SERVER_ENABLED 当成稳定版参数。

## 3. 服务组成

官方 docker/docker-compose.yml（本轮稳定版与 main 内容相同）：

| 组件 | 上游职责与接口 | 持久化/运行特点 |
|---|---|---|
| ghcr.io/karakeep-app/karakeep | Web/API，内部 3000；同容器启动 workers | /data；SQLite 与附件；s6 入口 /init；启动先执行迁移 |
| ghcr.io/karakeep-app/karakeep-chrome | Chrome 抓取器，应用通过 BROWSER_WEB_URL 连接内部 9222 | 浏览器调试接口仅供内部组件；不发布公网入口 |
| getmeili/meilisearch:v1.55.0 | 全文索引，内部 7700；MEILI_ADDR | /meili_data；独立版本与数据升级规则 |

官方模板中的应用和 Chrome 使用浮动 release 标签。本轮已记录三个实际 amd64 镜像摘要，Compose 使用 digest，不将“release”当作可重现版本。arm64 仍未运行验证。

下图为拟验证的路径，不是已部署拓扑：

```mermaid
flowchart LR
    C["网页 / 手机 App / 浏览器扩展"] --> G["BuckyOS gateway / SN 与 HTTPS"]
    G --> W
    subgraph K["官方 Karakeep 应用容器"]
      W["Web 与 API"] --> D["SQLite 与资产目录"]
      Q["后台 workers"] --> D
    end
    Q --> B["内部 Chrome"]
    Q --> M["内部 Meilisearch"]
    W --> M
```

应用不是单个独立 ELF：稳定版 Dockerfile 采用 Node.js 24，包含 better-sqlite3 等原生依赖、Web、workers、迁移和工具。native 会增加 Node ABI、工具链与子进程生命周期验证，首轮容器收益更直接。

## 4. 交付方式比较

| 方式 | 本轮判断 | 下一关 |
|---|---|---|
| 本地官方三容器 Compose | 最接近完整产品，适合建立参照 | 隔离运行、资源测量、重启/恢复与真实客户端 |
| 官方精简单容器 PIKG | 贴近 BuckyOS 已有单镜像启动方式，适合平台探针 | 明确无搜索、无截图与 JS 抓取限制；不能当完整版交付 |
| 一个平台应用管理三个组件 | 生命周期和升级归属比较自然，属于待审核方向 | 核对现有多组件方案，若无则讨论最小依赖/网络/状态合同 |
| 将 Chrome/Meili 打入组合镜像 | 技术候选，尚未选择或构建 | 额外维护、浏览器隔离、子进程健康与独立升级成本 |
| 三个独立 App/共享服务 | 技术候选，尚未选择 | 服务发现、凭据、依赖版本、卸载引用与数据归属 |
| Docker socket/宿主脚本启动 Compose | 不作为标准交付方案 | 会绕过平台应用生命周期与隔离；不能用于宣称验收通过 |

不能因为平台支持多个 HTTP service_endpoints，就推断支持多个容器。当前 start_docker 选择一个镜像并启动一个实例容器；AppDoc 的两个 Docker 子包字段用于不同 CPU 架构。

无需为了本轮实验修改 BuckyOS 内核、注册特权系统服务，或自行发明新的 AppDoc 字段。完整交付有明确方案后再考虑打包实现。

## 5. 最小配置与首次初始化

| 配置/入口 | 接入要求 | 验证 |
|---|---|---|
| NEXTAUTH_URL | 使用安装实例的最终 HTTPS origin | 重定向、Cookie、生成链接不指向 localhost 或发布者 Zone |
| NEXTAUTH_SECRET | 每实例首次生成、持久保存，重启/升级复用 | 包内不带固定密钥；新实例独立；日志不输出值 |
| DATA_DIR / ASSETS_DIR | 优先保留上游 /data，通过正式声明挂载适配 | 若改 DATA_DIR，先查所有入口与工具，回读实际 mounts 和文件写入 |
| MEILI_ADDR / MEILI_MASTER_KEY | 内部发现与独立实例密钥 | 浏览器/App 不接触管理密钥；不发布 7700 |
| BROWSER_WEB_URL | 仅连本实例内部 Chrome | 不发布 9222，核验失败后的任务状态 |
| DISABLE_SIGNUPS | 受控首用户创建，随后关闭公开注册 | 读回关闭状态，未授权者不能新注册 |
| 原生客户端认证 | 保留 Karakeep 自己的登录与 API 认证 | 保留 Authorization、Cookie、原始请求路径；不能被 Desktop 登录页拦截 |
| AI | 第一轮不配置外部或本地模型 | 保存、抓取、全文搜索不依赖 AI key |

首用户自动成为管理员，源码在 users.create 前根据空用户表决定角色。单纯让“第一个访问公网地址的人注册”不满足 owner 初始化要求；两个并发首用户的竞争也要作为反例验证。

本地验证可以只在回环地址提供初始化窗口，由测试者用上游 UI 注册，完成后重启关闭注册并复查。标准安装需要 owner 受控的初始化/配置入口，不能把本地窗口办法直接当成公网产品流程。优先复用上游注册与管理 API，不直改数据库密码或角色。

应用账号不自动等同 BuckyOS owner。Karakeep 支持 OIDC 客户端不表示它已能直接使用 BuckyOS 登录；统一身份另行核对协议与手机支持。

## 6. 数据清单与备份

当前 BuckyOS 常规应用兼容目录由 app_data_dir 生成：
`$BUCKYOS_ROOT/data/home/<owner>/.local/share/<appid>/`。
实际声明挂载、权限与 retain/delete 要在标准安装后回读。本轮未创建运行数据目录。

建议为研究中的实例分开 app-data、meili-data 与私有配置；名称属于实验目录约定，不是平台新规范。

| 数据 | 权威来源/写入者 | 恢复策略 |
|---|---|---|
| DATA_DIR/db.db | 应用私有 SQLite，Web/workers 写入，包含账号与业务记录 | 连同资产一致采集；迁移后不假设旧程序能读 |
| DATA_DIR/queue.db | 默认 liteque 队列后端 | 保留待处理任务，测试中断恢复与重复执行；不能按无关缓存删掉 |
| DATA_DIR/assets（或 ASSETS_DIR） | 图片、PDF、网页抓取产物等 | 和数据库索引一起备份，恢复后实际下载核对摘要 |
| 实例配置与认证/搜索密钥 | 实例私有配置 | 受保护地备份，不提交到 Git；会话连续性另验 |
| /meili_data | 派生全文索引；可另含向量 | 同版本恢复，或按上游流程重建；重建需时间，向量重算可能调用模型 |
| 临时文件、浏览器运行数据与日志 | 运行过程产生 | 测量并分类；限制大小；不当成唯一业务备份 |

BuckyOS 挂载目录不改变 Karakeep 的数据格式；本轮不接入平台 RDB 或对象桶，不给活动 SQLite 做文件同步，也不宣称多 OOD 自动复制。即使上游支持 S3，也不能据此推断它直接兼容 BuckyOS 的对象存储协议。

**内置备份与完整服务恢复要分别验收。** 稳定版 backupWorker 把导出的 JSON 压成 ZIP；exporters.ts 的 content 只处理 LINK/TEXT，资产类型被排除。它适合用户导出，不能替代包含图片、PDF、账号、队列和配置的实例快照。

第一轮优先做停写备份：停止本实例 Web/workers，确认相关写入者退出，保存应用目录与配置；Meili 同版本快照或空库重建二选一。恢复到独立空目录，使用新浏览器登录，逐项核对条目、列表、标签、图片和 PDF。停止与恢复不能作用于其他应用。

升级时分别备份应用数据库和搜索数据。上游 Meili 升级可能单向迁移；程序版本回滚不代表数据也能回滚。在线无停机备份留待后续设计。

## 7. 网关、抓取和状态边界

只给 Web/API 开放 HTTPS 入口。第三方客户端可以到达登录接口，但受保护业务必须仍由 Karakeep 鉴权。首次验收需覆盖根页面、登录、API、图片/PDF 上传下载、退出和未登录访问拒绝。

当前常规容器启动使用 `-p host_port:container_port`，没有显式限制监听地址。它是需要核对的源码行为；目标主机是否能绕过网关直连还取决于网络/防火墙，本轮没有现场复现。不要据此承诺“只有 HTTPS 可访问”。

抓取器会主动访问用户提交的 URL。它能访问哪些 LAN/Zone 服务是一个真实的隔离边界，HTTPS 入站和 SN 不能代替出站限制。上游已提供部分内部地址防护；本地实验只使用受控合成内容，后续专门检查浏览器、归档工具和 workers 的网络策略，不给不受信用户开放实验实例。

官方 /api/health 只返回 Web 可用，没有检查 Chrome、Meili 或任务能否执行。产品验收必须包括一次完成的抓取和可查询的索引；后台坏了而首页仍是 200，应明确呈现“功能降级/任务失败”。这是跨层健康语义讨论，不直接要求改写平台安装完成合同。

本轮未发现 next.config 中与 Vaultwarden 相同的 frame-ancestors/SAMEORIGIN 设置，但没有执行完整 HTTP/浏览器测试，不能判定 iframe 兼容。先验证独立网页与移动端，再测 Desktop 的 Cookie、导航、上传和跨域行为；不通过时沿用 #980 的打开方式讨论。

## 8. 分阶段验收

| 阶段 | 内容 | 通过依据 | 当前状态 |
|---|---|---|---|
| R0 预研 | 版本、配置、组件、存储、许可和平台源码 | 证据索引与本文件 | 已完成资料核对 |
| R1 本地完整参照 | 官方三容器、独立数据/网络/回环端口、无 AI | 新建账号、链接/文本/图片/PDF、静态与 JS 抓取、搜索 | 已通过，含网页 UI 与 20 条批次 |
| R1 恢复与降级 | 重启、worker/Chrome/Meili 单独故障、停写快照恢复 | 数据完整、错误可定位、恢复后后台处理继续 | 重启与独立恢复已通过；离线 OCR worker 异常以缓存缓解；未穷尽单组件故障 |
| R2 最小 PIKG | 精简容器，标准平台包检查/安装/启停 | 无预载镜像冷装、真实业务、retain/delete | 未构建 |
| R2 完整交付 | 经审核的多组件或其他部署方式 | 整体启停、依赖状态、同一发布组合、精确卸载 | 待方案 |
| R3 独立 Zone | 最终 URL、初始化、升级、失败与数据保留 | 同一包在不同 Zone 不携带发布者配置 | 未测 |
| R4 真实客户端与 SN | 网页、iPhone、扩展；外网与掉线恢复 | 见下面的业务矩阵和真实路径证据 | 未测 |
| R5 对外分发 | 标准首装、许可材料、备份与操作说明 | 接收者无需实验性手工绕行 | 未开始 |

R1 已记录空闲与小批处理时的 Docker CPU/内存用量、批次完成时间、磁盘和镜像大小；Docker 内存统计不是进程 RSS，短采样不作为最低硬件要求。保留 image ID、CPU 架构、Docker 版本、目录和清理清单。任何后续多组件实现新增依赖前按工程规范确认。

真实客户端业务矩阵：

1. 网页创建条目，手机读取；手机通过系统分享菜单收藏，网页读取。记录手动刷新、前台补读、后台自动到达的差别。
2. 图片/PDF 两个方向上传下载，比较原件长度和摘要；测试超限提示。
3. 标签、列表、笔记与归档在另一设备可见；未授权账号读取失败。
4. 手机离线保存链接/文本，分别在前台、应用重启、服务器较长离线后恢复，检查待上传队列、重复条目及换账号边界。0.36.0 release 描述已有离线保存，但不能代替实际商店客户端验收。
5. 完整模式的全文检索、JS 页面抓取和截图独立验收；精简模式列为不支持。
6. 证明经过 SN 的请求与 OOD 日志关联后，再做仅影响本实例的断线实验。
7. 空实例恢复后用新客户端读取，避免旧客户端缓存掩盖缺数据。

## 9. AI 与 Agent 后续方向

自动标签/摘要和向量功能可后置。现阶段不需要模型凭据。后续若接 AICC，先核对 Karakeep provider 的 API、模型名、流式/结构化响应和鉴权兼容，不能只改 base URL 就宣称完成。

Agent 访问优先使用上游 REST API、CLI 或已发布 MCP，通过用户授予的应用凭据；不直接读取业务 SQLite，也不把平台 root 权限当作用户授权。限制与撤销能力按选定版本核对。本轮没有安装 MCP、授权账户或调用模型。

## 10. 来源与验证范围

关键上游文件均在 [机器索引](evidence/20261228-research.json) 中记录 ref、blob SHA 与链接：

- [稳定版 Compose](https://github.com/karakeep-app/karakeep/blob/v0.36.0/docker/docker-compose.yml)、[最小部署](https://github.com/karakeep-app/karakeep/blob/v0.36.0/docs/docs/02-installation/07-minimal-install.md)、[Dockerfile](https://github.com/karakeep-app/karakeep/blob/v0.36.0/docker/Dockerfile)。
- [配置源码](https://github.com/karakeep-app/karakeep/blob/v0.36.0/packages/shared/config.ts)、[账号实现](https://github.com/karakeep-app/karakeep/blob/v0.36.0/apps/web/server/auth.ts)、[手机服务器地址](https://github.com/karakeep-app/karakeep/blob/v0.36.0/apps/mobile/app/server-address.tsx)。
- [备份 worker](https://github.com/karakeep-app/karakeep/blob/v0.36.0/apps/workers/workers/backupWorker.ts)、[导出范围](https://github.com/karakeep-app/karakeep/blob/v0.36.0/packages/shared/import-export/exporters.ts)、[Web 健康检查](https://github.com/karakeep-app/karakeep/blob/v0.36.0/packages/api/routes/health.ts)。
- [上游许可证](https://github.com/karakeep-app/karakeep/blob/main/LICENSE)为 AGPL v3；BuckyOS 本地 LICENSE 同为 AGPL v3。打包时仍需逐件整理镜像组件许可、对应源码和修改记录；本轮未制作分发包或给出全依赖授权结论。
- [上游网络与抓取说明](https://docs.karakeep.com/administration/security-considerations/)、[Meili 升级](https://docs.karakeep.com/administration/meilisearch-upgrade/)为当前文档；实际运行前与选定镜像再核对。
- 本地平台入口：src/kernel/buckyos-api/src/app_doc.rs；src/kernel/node_daemon/src/app_loader.rs 的 start_docker、build_runtime_env、app_data_dir 与 container_app_data_dir。

预研阶段完成源码/版本比对、在线 issue 状态与重复议题检索；随后完成本地容器、浏览器与 API 业务测试，详见验收记录。没有运行 Cargo、PIKG、BuckyOS Zone、HTTPS/SN 或手机测试，不把本地 Compose 结果写成平台安装通过。
