# Karakeep BuckyOS 实验约定

本项目是 Linux 本地隔离实验：完整版与 Lite 应用回归已完成；Lite 标准 PIKG 隔离首装受 #955 阻断，HTTPS/SN/手机尚未验收。先读 README.md、LOCAL-VALIDATION.md、LITE.md、PLATFORM-ISSUES.md；运行事实以脚本、回执和目标实例核对为准。

- scripts/ 放实验生命周期和资源采样工具；tests/test_client.py 是业务集成测试入口。fixtures/ 保留当前 Compose 的固定挂载路径，新增共享测试辅助放 tests/common/。
- 只在已授权的实验目录、Compose project 和回环端口操作。main 与 restore 的数据/网络必须独立；禁止全局 docker stop/prune。204、现有 Vaultwarden 与 BuckyOS 平台原型不在默认操作范围。
- 平台需求先讨论 issue：多组件交付 #981，运行期健康/备份恢复 #982，实例配置/首用户初始化 #958。负责人审核并发布正式能力后再进行平台验收。
- 使用当前用户运行脚本；Docker 权限不足时仅在所需步骤回退 sudo，不把整个开发脚本用 sudo 执行。
- .local/ 包含账号密码、实例密钥、浏览器状态、数据库、模型和备份。不得提交或输出这些值。提交前检查实际暂存列表和秘密值；不能只相信 .gitignore。
- evidence/ 仅保存已经检查的合成数据结果。不要因后台进程 running 或 /api/health 返回 200 就宣称功能健康；恢复必须用新会话回读并验证新任务。
- 本项目自有内容按 AGPL-3.0-only 授权，第三方材料按 THIRD_PARTY.md 保留来源与原条款。引入源码依赖须先确认，Git 源码依赖显式使用 main；发行镜像摘要与证据版本不属于源码依赖分支声明。
- Git 使用 main 和英文动词开头的提交说明。commit、push、目标部署按用户本轮授权范围分别执行；不要将本地 commit 当作远端发布。
- 修改文档/路径时核对本地链接和所有命令引用。脚本修改先跑相关检查；不为纯归档重启服务或重复安装。不得覆盖用户已有的无关改动。
