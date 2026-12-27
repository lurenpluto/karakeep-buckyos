# Karakeep Lite 本地实验

2026-12-28。Linux amd64，Karakeep 0.36.0 原版镜像加应用入口适配。Lite 是单业务容器配置，仍使用完整官方镜像；不是缩小镜像，也没有修改上游业务源码。完整版、Vaultwarden 和 204 不在本轮变更范围。

## 本轮结果

机器回执：[20261228-lite-validation.json](evidence/20261228-lite-validation.json)；冷装保留包的 [OCI index 结构](evidence/20261228-lite-oci-layout.json)。

| 验收 | 结果 |
|---|---|
| 私有首用户初始化 | 缺配置退出 78；无端口发布时创建账号；暂停续做及重复运行后 1 用户/1 管理员；公开注册 403 |
| 基础业务 | 收藏/文字、标签/列表、静态正文抓取、两个新会话双向编辑通过；匿名业务与附件 401 |
| 附件 | PNG 252 字节、PDF 667 字节；源实例、重启后及恢复副本下载摘要一致 |
| 重启与恢复 | 停写备份 737,280 字节；独立恢复新会话通过，新增抓取 2.125 秒完成且源实例无该条目；db.db/queue.db 临时副本 integrity_check=ok |
| 资源 | 6 个闲置样本，主容器工作集内存中位数 181.4 MiB、最大 182.5 MiB；不是负载峰值或最低配置 |
| 标准 PIKG | doctor/build/pack/info、Cookbook check、正式 staging/fetch/plan/submit 均已执行；实际冷装失败 |
| 隔离冷装 | 零预载镜像；任务 Terminal/Succeeded、记录 installed，实际 deploy_failed/NOT_READY、0 ready、网关 500；失败后仍为 0 镜像/0 容器 |
| 保留范围 | 原 10 个容器的 ID/镜像/启动时间相同；204 未连接；恢复副本与隔离 Zone 已停止 |

有效候选包 `.local/pikg-bns/dapp_dist/karakeep-lite-0.1.0.pikg`：488,984,412 字节，SHA-256 `d2463c7b4e31310a105b7ad8591f38aa242af77d483a3369850511d24a05afc9`，未签名。第一份 did:web owner 声明错误的包保留在 `.local/pikg/`，不再用于验收；未覆盖或混用两份候选的字节与回执。

冷装解析顶层 OCI index 后，下一层仍是 index（包含 linux/amd64 manifest 和 unknown/unknown attestation）。loader 直接按 image manifest 读取，报 `missing field config`；与 [#955](https://github.com/buckyos/buckyos/issues/955) 一致。没有手工 docker load、改标签、改平台或修改包格式绕行。停在此阶段，未进入平台实例配置和业务启动，因此 **PIKG 下的应用启停、升级、回滚、数据保留和网关业务访问尚未通过**。

任务成功与运行未就绪继续作为 [#975](https://github.com/buckyos/buckyos/issues/975) 的设计讨论证据：现有安装完成语义是配置发布成功，不能单凭此现象宣布它违反了现有契约。该实验使用此前的本地构建，后续必须在负责人确认的正式版本重新验收。

本轮补充的 [#955 评论](https://github.com/buckyos/buckyos/issues/955#issuecomment-8129685175) 与 [#975 评论](https://github.com/buckyos/buckyos/issues/975#issuecomment-8129693468) 已发布并回读，详见 [提交记录](ISSUE-DRAFTS.md)。

## 本地入口与能力

- Lite：`http://127.0.0.1:18482`。账号只在 `.local/lite/credentials.json`，权限 600，不要发送或提交该文件。
- 私有数据：`.local/lite/data/`。`db.db`、`queue.db`、`assets/` 和 `.buckyos/instance.json` 一起保留；它们是应用私有 SQLite/文件，不代表平台 RDB、对象桶或跨 OOD 复制。
- 恢复副本：`.local/lite-restore/`，端口 18483；完成验收后停止，数据保留。
- 只支持本轮验过的基础收藏、文字、标签/列表、静态 HTTP 抓取和图片/PDF 原件。两个会话通过 API 验证双向编辑，不等于两台设备或手机自动同步验收。
- 0.36.0 不配置 Meili 时搜索关闭；本轮搜索 API 返回 500。无 Chrome 时不执行页面 JS、没有网页截图。OCR、AI、视频下载和全文归档关闭；PDF 文本提取仍能执行。

测试网络不允许业务容器访问互联网。`fixture` 和 `edge` 是测试基础设施，不属于 PIKG 的产品组件；PIKG 只有一个业务镜像。

## 私有配置与初始化

`container/config.mjs` 将平台的 `BUCKYOS_DATA_DIR` 转换为上游 `DATA_DIR`。实例配置位于该目录的 `.buckyos/instance.json`，目录 700、文件 600：

```json
{
  "version": 1,
  "origin": "https://your-app.example.invalid",
  "secret": "<每实例独立生成的 64 位十六进制随机值>",
  "phase": "ready"
}
```

这是应用自身的实验格式。占位内容不是可运行配置。包中没有真实 origin、账号或实例密钥；缺配置或处于未授权初始化阶段时退出 78，不启动应用监听。HTTPS origin 不含凭据或路径，HTTP 只允许本地 `127.0.0.1`。

本地 `scripts/lite.py initialize` 先停 edge，检查 web 未发布端口且只连接内部网络。注册只在 `bootstrap` 阶段和显式私有初始化标志同时存在时开启。账号创建后进入 `closing`，重建 Web/workers，实际登录并验证管理员角色、第二账号注册 403，才写 `ready` 并启动本地入口。

初始化使用上游 Better Auth API，不直接写用户表。随机测试密码在发起注册前保存；中断续做先尝试登录已有账号。生命周期操作使用同一非阻塞文件锁，已有实例配置拒绝覆盖。管理员角色来自 `/api/auth/get-session`，`/api/v1/users/me` 本身不返回角色。

已验证账号创建后的暂停续做、完成后重复执行与最终 1 用户/1 管理员；配置权限、符号链接和并发拒绝有离线检查。突然断电、磁盘故障和不同主机同时初始化未验证。

这些步骤是应用侧本地运维流程，不是平台 owner 初始化页面。跨 Zone 的私有配置入口、授权和公开路由开启时机仍属于 [#958](https://github.com/buckyos/buckyos/issues/958)。不能把真实参数填入 AppDoc 或共享 PIKG 来绕过该需求。

## 从空目录复现

以下命令在本仓库根运行。已有实例不要重复 prepare/seed；脚本会拒绝覆盖。仅 Docker 权限拒绝时回退 `sudo -n docker`，不要给整段命令加 sudo。

```bash
python3 scripts/lite.py build
python3 scripts/lite.py prepare
python3 scripts/lite.py initialize --pause-after-account
python3 scripts/lite.py initialize
python3 tests/test_lite.py seed
python3 tests/test_lite.py verify --label initial
python3 scripts/lite.py restart
python3 tests/test_lite.py verify --label restart
python3 scripts/lite.py backup
python3 scripts/lite.py restore
python3 tests/test_lite.py verify --instance lite-restore --label restore
python3 tests/test_lite.py restored-work --instance lite-restore
python3 scripts/lite.py stop --instance lite-restore
```

恢复必须使用独立空目录，不覆盖已有副本。备份先停止该实例的 edge 和唯一业务容器，确认 Web/workers 全部退出后打包；配置和密钥在归档内，测试账号另存私有备份目录。即使停止或归档出错，finally 仍尝试恢复原实例；失败不会发布成功 manifest。部分 stop 失败的恢复分支由故障模拟测试覆盖，不是实际节点停机故障验收。

恢复保留实例密钥，只调整独立测试 origin；用新会话核对条目、附件摘要和新抓取。备份不只是 SQLite 文件导出，也不包含可重建的程序镜像。当前工具面向固定版本实验，不执行上游 schema 降级。

## s6 空环境变量注意事项

第一次尝试通过 `OCR_LANGS=""` 关闭 OCR 时，s6 的默认 envdir 导入把空变量当作未设置，上游回退到英语 OCR 并尝试联网下载模型，导致 worker 异常退出；Web 健康探针仍可返回 200。静态任务随后重试完成，不能把这次迟到成功当成无异常运行。

适配入口现设置上游 s6 已有的 `S6_KEEP_ENV=1`，使空参数到达 worker。重新上传 PNG 的 preprocessing 成功，没有再次下载模型或出现对应 worker 崩溃。未补丁第三方源码。这个观察延续 [#982](https://github.com/buckyos/buckyos/issues/982) 的功能健康证据，不新增重复平台 issue。

## PIKG

本地包元数据位于 `packaging/*.local.json`，身份均为合成实验值，不能用于公开上架。将两份文件复制到新的私有工作目录的 `dapp_meta/app.json`、`dapp_meta/pikg.json`，然后：

```bash
BUCKYOS_CLI=/path/to/installed/bin/buckyos bash scripts/build-pikg.sh .local/pikg-bns
BUCKYOS_CLI=/path/to/installed/bin/buckyos node ../buckyos-app-cookbook/tools/pikg-delivery/cli.mjs check .local/pikg-bns/dapp_dist/karakeep-lite-0.1.0.pikg
```

build-pikg 复用既有 doctor/build/pack/info 链路，已有包不覆盖。先取得实际 CLI 路径，不假定系统 PATH 有全局命令。正式发布需要真实发布者、签名和对应源代码交付，本地 unsigned 包不能算上架验收。

隔离 Zone 使用全新合成身份、独立 mount/net/PID/UTS 命名空间和空 Docker 数据根；无外网路由，不挂宿主 Docker socket。`tests/zone_namespace.py` 是实验 harness，要求先备好独立 rootfs、必要服务/网关、SDK/CLI、named-store 模板和激活输入，不能直接对宿主 `/opt/buckyos` 运行。`scripts/zone-cli.py` 核对命名空间身份，使用该 Zone 的短期 owner 会话和标准 app 命令，回执只存 `.local/pikg-zone/work/`。

本轮复用此前已构建的平台实验二进制（包含未发布 native 原型；本应用不使用 native 路径），不是正式平台版本兼容性承诺。冷装是否成功、运行/初始化是否就绪分别见本轮 evidence 和 PLATFORM-ISSUES.md。不得手工 docker load/tag 后补记成标准冷装通过。

## 检查入口

```bash
node --test tests/lite-config.test.mjs
python3 -m unittest discover -s tests -p test_lite_lifecycle.py
python3 -m py_compile scripts/lite.py scripts/zone-cli.py tests/test_client.py tests/test_lite.py tests/zone_namespace.py
git diff --check
```

浏览器 UI、移动端、HTTPS/SN、完整公网抓取、标准平台 owner 初始化和正式版生命周期仍需后续验收；本轮不连接 204。
