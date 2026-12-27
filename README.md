# Karakeep 接入 BuckyOS：本地实验

2026-12-28，实验版本 `0.1.0-lab`。官方 Karakeep 0.36.0 + Chrome + Meilisearch 的本地完整参照已建立。运行结果见 [本地验收记录](LOCAL-VALIDATION.md)。完整版继续作为参照；单容器 Lite 的应用适配、私有初始化与恢复已回归，并新增标准 PIKG 隔离实验，见 [Lite 运行说明](LITE.md)。所有结果仍是本地实验，未部署到 204。

项目仓库：[lurenpluto/karakeep-buckyos](https://github.com/lurenpluto/karakeep-buckyos)。默认分支为 `main`；源码、测试和脱敏记录在该仓库维护，私有实例数据与安装包保留在本地忽略目录。

## 许可证

本项目自有代码、文档及合成测试素材采用 **GNU AGPL v3 only**，SPDX：`AGPL-3.0-only`。Copyright (C) 2026 lurenpluto and contributors。完整条款见 [LICENSE](LICENSE)，来源与授权边界见 [THIRD_PARTY.md](THIRD_PARTY.md)。

Karakeep 上游也使用 GNU AGPL v3；BuckyOS 的 Cargo workspace 明确声明 `AGPL-3.0-only`。这不是两种不同的“Karakeep 许可”和“BuckyOS 许可”。本仓库的授权不覆盖上游软件、镜像内其他组件、UI 图像或商标的原有权利；目前只保存源码、配置和实验记录，不随 Git 分发容器镜像、OCR 模型或实例数据。

目标是让用户在自己的 Linux OOD 安装个人收藏服务，用网页、官方手机 App 和浏览器扩展连接同一 HTTPS 地址。平台问题继续按“证据与议题 → 负责人审核 → 正式版本 → 安装验收”推进，204 和既有 Vaultwarden 实例保持原状。

## 当前入口

- 本机入口：<http://127.0.0.1:18480>，只接受回环访问；抓取目标为内部虚构网页。
- 账号及随机密码：本目录 `.local/credentials.json`，权限 600；实例密钥在 `.local/main.env`。不要把这些文件提交或贴到 issue。
- 业务数据：`.local/main/app-data/`；搜索数据：`.local/main/meili-data/`。
- 恢复验证使用另一套 `.local/restore/` 与端口 18481，完成后停止；保留数据用于复核。
- Lite 冷装的 [#955 复现](https://github.com/buckyos/buckyos/issues/955#issuecomment-8129685175) 和 [#975 状态对照](https://github.com/buckyos/buckyos/issues/975#issuecomment-8129693468) 已补充，代码与证据快照已推送；正式版本验收继续等待。
- 已提交平台讨论 [#981](https://github.com/buckyos/buckyos/issues/981)、[#982](https://github.com/buckyos/buckyos/issues/982)，并[补充 #958](https://github.com/buckyos/buckyos/issues/958#issuecomment-8127781712)；实现仍待审核。

## 文件入口

- [完整版验收结果、资源开销、问题与边界](LOCAL-VALIDATION.md)
- [Lite 私有配置、初始化、业务恢复与 PIKG](LITE.md)
- [接入方案与后续阶段](INTEGRATION.md)
- [平台问题与待讨论事项](PLATFORM-ISSUES.md)
- [下一阶段：精简单容器、PIKG 与目标 OOD 验收](NEXT-STEPS.md)
- [议题正文、提交编号与回读记录](ISSUE-DRAFTS.md)
- [Compose 实验拓扑](compose.yaml)、[生命周期脚本](scripts/lab.py)、[业务回归脚本](tests/test_client.py)、[测试运行说明](tests/README.md)
- [锁定镜像](evidence/20261228-image-lock.json)、[OCR 模型记录](evidence/20261228-ocr-model.json)、[预研来源](evidence/20261228-research.json)

## 已有实例的操作

以下命令在本目录运行。脚本先尝试当前用户的 Docker 权限，仅遇到权限拒绝才使用 `sudo -n docker`；不要给整个开发脚本套 sudo。

```bash
python3 scripts/lab.py status
python3 scripts/lab.py up
python3 tests/test_client.py verify --label manual-regression
python3 scripts/lab.py restart
python3 tests/test_client.py verify --label after-restart
python3 scripts/lab.py stop
```

只操作 `kk-lab-main` 或明确指定的 `kk-lab-restore` Compose 项目，不使用全局 stop/prune。`restart: no` 是本地实验选择，主机重启后需显式 `up`。

## 新建空实验环境

需要 Linux Docker/Compose、Python 3、网络下载权限和足够磁盘；模型或镜像下载在宿主机进行，业务容器留在封闭网络。先确认 18480/18481 空闲，且目标目录没有已有 `.local/main.env`。已有实例不要重复 prepare/bootstrap/seed。

```bash
python3 scripts/lab.py pull
python3 scripts/lab.py prepare
python3 scripts/lab.py prepare-ocr
python3 scripts/lab.py config-check
python3 scripts/lab.py up
python3 tests/test_client.py bootstrap
python3 scripts/lab.py close-signups
python3 tests/test_client.py registration-closed
python3 tests/test_client.py seed
python3 tests/test_client.py verify --label initial-functional
python3 tests/test_client.py batch --count 20
python3 tests/test_client.py verify --label after-batch
```

镜像使用已记录 digest；英语 OCR 模型复核已记录摘要。首次账号只在回环入口开放注册，创建后关闭并实测第二账号注册返回 403。这是本地实验初始化，不等于已实现平台 owner 受控初始化。

fixture 与 edge 两个容器使用同一官方应用镜像内的 Node 运行测试脚本；它们是测试基础设施。正式产品三组件的业务源码没有修改。此网络不能抓取真实互联网网页；不要把它当成面向外部用户的部署配置。

## 备份与独立恢复

```bash
python3 scripts/lab.py backup
python3 scripts/lab.py restore
python3 tests/test_client.py verify --port 18481 --label independent-restore
python3 scripts/lab.py stop --instance restore
```

backup 停止本实验 Web/workers、Chrome、Meili，确认写入者已退出后打包数据，再启动主实例。备份目录另存实例配置与测试账号，整体置于私有 `.local/`，不是可以公开分享的产物。`restore` 校验 tar 摘要，拒绝覆盖已有恢复目录。当前本机已经保留一份恢复目录；再次运行 restore 会拒绝，不应删除已有数据来强行通过。

恢复使用相同版本和相同实例密钥。不同版本升级、在线快照、异机恢复及索引重建未在本轮验收。

## 下一阶段

Lite 当前进展与限制见 [LITE.md](LITE.md)。完整多组件、owner 初始化和功能健康需求继续等待平台审核；204、HTTPS/SN、手机与扩展、跨 Zone 安装、Desktop 打开方式仍需后续实际测试。
