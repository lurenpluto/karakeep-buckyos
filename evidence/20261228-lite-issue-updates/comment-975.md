补充 **普通容器 dapp 的首次安装对照**（Karakeep Lite，本地实验，2026-12-28），与原有 native 故障升级证据区分。

平台为此前保留的本地 0.7.1 实验构建（基于 a99e27235，含既有 native 原型），本次走 Docker runtime；CLI/SDK 0.7.235、Docker 29.9.2。不是正式发布版本验收，也未部署本地 readiness 候选补丁来改变完成语义。

新 Zone 和独立空 Docker 库中，通过标准 PIKG 预检、计划和提交后，对**同一 AppDoc、包摘要及 generation 1** 回读：

| 层次 | 观察 |
|---|---|
| 安装任务 | `Terminal / Succeeded` |
| 安装记录 / 配置 | `installed`、`config_published=true` |
| 目标部署 | `deploy_failed`、`deployed=false`、`NOT_READY`、0 ready |
| 实际运行 / 网关 | Docker 仍 0 镜像 / 0 容器；HTTP 500 |

直接原因是 #955 的嵌套 OCI index 解析失败，服务进程尚未启动。随后经标准 stop 得到 desired/deployment 均 stopped、0 ready；此时 READY 只表示停用目标已满足，不代表应用可以访问。

这与 #858/#919 明确的“安装完成＝配置发布成功”合同一致，**不把成功任务本身另判为 Bug**。它为本议题增加了首次安装、容器 runtime、镜像尚未装载这一组合的设计输入：

- CLI/Desktop 应分别表达配置提交结果与匹配目标部署的验收结果；后者保留阶段、错误和报告有效期。
- 首次安装没有旧健康部署可回退；是否停用、重试或如何提示由平台统一设计。
- 如后续支持初始化等待，应区分“需要 owner 完成配置/初始化”与部署失败，衔接 #958，避免把应用尚未初始化直接算作已就绪。
- #982 的持续后台功能健康与备份恢复仍是运行后的另一个验收范围。

[固定快照的完整回执与平台二进制摘要](https://github.com/lurenpluto/karakeep-buckyos/blob/32217929c637d2622ae76f7378518ca5b1c44ced/evidence/20261228-lite-validation.json)、[实验范围与未验项目](https://github.com/lurenpluto/karakeep-buckyos/blob/32217929c637d2622ae76f7378518ca5b1c44ced/LITE.md)。没有预载镜像绕行，没有继续做该 PIKG 的升级/回滚或业务验收；原应用和共享 OOD 保持不动。等待负责人审核及正式版本后重跑。
