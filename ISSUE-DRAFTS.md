# 平台议题与提交记录

## 完整版阶段提交（历史记录）

2026-12-28。完整版草稿经确认后，按当时分类提交了两个新 issue 和一条既有 issue 评论。平台实现仍待负责人审核；本轮没有平台代码或部署改动。

### 已提交并回读

| 跟踪项 | GitHub 记录 | 范围 |
|---|---|---|
| BKO-KK-001 | [#981 多组件第三方应用的统一交付、内部发现与生命周期](https://github.com/buckyos/buckyos/issues/981) | 新 issue，suggestion；请求确认完整多组件产品的标准交付方式 |
| BKO-KK-003 | [#982 第三方应用的后台功能健康、停写备份与恢复验收](https://github.com/buckyos/buckyos/issues/982) | 独立新 issue，suggestion；正文关联 #975、#981 |
| BKO-KK-002 | [#958 的 Karakeep 补充评论](https://github.com/buckyos/buckyos/issues/958#issuecomment-8127781712) | 实例配置、首用户初始化、关闭注册实测及待审核验收要求 |

#982 关注部署完成后的持续功能状态和完整备份恢复；#975 关注安装/升级完成点、部署就绪与可回退基线。本次未修改 #975 正文或追加评论，关联保留在 #982 内。

每条已回读核对正文；两个新 issue 为 open，标签 suggestion。提交者为 lurenpluto。GitHub 连接器首次创建返回 403，未生成 issue；改用本机 GitHub CLI 提交成功，再通过连接器回读。没有重试生成重复 issue。

### 原文与机器回执

- [BKO-KK-001 提交原文](evidence/20261228-issue-submissions/issue-bko-kk-001.md)
- [BKO-KK-003 提交原文](evidence/20261228-issue-submissions/issue-bko-kk-003.md)
- [#958 评论原文](evidence/20261228-issue-submissions/comment-958.md)
- [提交与回读记录](evidence/20261228-issue-submissions/submission.json)

正文区分官方 Karakeep 的本地 Compose 实验、应用侧配置缓解和仍待平台设计的能力。测试数据均为虚构数据；没有公开凭据、业务数据包或私有备份。实验范围见 [本地验收记录](LOCAL-VALIDATION.md)。

### 当时保留观察，暂不提单

- BKO-KK-004：内部依赖端口、抓取出站范围和资源限额；没有在 BuckyOS 上复现隔离缺陷。
- #955：PIKG 无预载镜像冷装仍未执行；本轮不追加评论。
- #980：仅测独立网页，没有 iframe 验收证据；本轮不追加评论。
- KK-UP-001：离线 OCR 模型依赖/worker 异常作为 #982 的平台设计证据，上游 issue 暂不提交。
- Docker internal 网络入口、browser-use 工具兼容、测试等待器/资源采样器问题继续按实验环境或自有工具记录，不另建平台 issue。

后续先由负责人讨论接口和版本安排，再按正式发布能力验收。204 与既有应用保持原状。issue 提交时未执行 commit/push；后续本地 Git 归档见 README，已发表原文与回执保持原样。

## Lite 冷装证据补充（2026-12-28）

本轮按授权提交并推送 Lite 适配、测试和记录，代码快照为 [3221792](https://github.com/lurenpluto/karakeep-buckyos/commit/32217929c637d2622ae76f7378518ca5b1c44ced)。回查既有讨论后，只补充本轮冷装有新增证据的两条，没有新建 issue 或修改原正文。

| Issue | 已发布评论 | 本轮增量 |
|---|---|---|
| #955 | [冷装复现](https://github.com/buckyos/buckyos/issues/955#issuecomment-8129685175) | 另一个容器应用的独立空 Docker 库、嵌套 OCI index 链、缺 config 错误和零运行容器；无预载绕行 |
| #975 | [安装与运行对照](https://github.com/buckyos/buckyos/issues/975#issuecomment-8129693468) | 同部署的任务 Succeeded / 配置已发布与 deploy_failed / NOT_READY / 网关 500 对照；维持既有安装完成合同，仍待设计审核 |

评论链接均指向已推送的固定源码/证据快照；平台构建为旧的本地实验构建，未宣称正式版验收。#958 的应用侧初始化和 #982 的业务恢复进展保留在 LITE.md 与 PLATFORM-ISSUES.md，本轮未增加评论。

[评论 #955 原文](evidence/20261228-lite-issue-updates/comment-955.md)、[评论 #975 原文](evidence/20261228-lite-issue-updates/comment-975.md)、[提交回执与正文 SHA-256](evidence/20261228-lite-issue-updates/submission.json)。两条均通过连接器逐字回读一致；连接器写入返回 403 后，使用已登录的 GitHub CLI 提交，没有重复评论。

本轮仅运行离线配置/生命周期错误分支测试、脚本语法、文档链接和秘密值检查；没有重跑业务服务、重新构建 PIKG 或访问 204。后续等负责人审核和平台正式版本，再执行空库冷装、初始化、网关与生命周期验收。
