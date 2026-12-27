# 授权范围与第三方来源

核对日期：2026-12-28。项目维护者已选择 **AGPL-3.0-only**。

## 本项目

Copyright (C) 2026 lurenpluto and contributors.

除本文件列出的第三方内容及另有声明的材料外，本仓库自有的 Python/Node 实验代码、文档、配置新增部分和合成测试素材，按 GNU Affero General Public License version 3 only 授权；不额外授予按未来版本使用的选项。见 [LICENSE](LICENSE)。

LICENSE 是未改写的 GNU AGPL v3 标准正文，保留 Free Software Foundation 对许可证文本的声明。文末“如何应用许可证”中的 or-later 示例是说明文字；本项目的实际授权选择是此处明确的 `AGPL-3.0-only`。[SPDX 对这一差别的说明](https://spdx.org/licenses/AGPL-3.0-only.html)。

## 已使用或参考的第三方材料

| 材料 | 本仓库的使用方式 | 授权与来源 |
|---|---|---|
| Karakeep 0.36.0 | 通过上游镜像运行；未复制或修改其业务源码 | [上游 AGPL v3 LICENSE](https://github.com/karakeep-app/karakeep/blob/v0.36.0/LICENSE)，原项目权利保留 |
| 上游 Compose 配置 | 本仓库 compose.yaml 参考并改编上游三服务布局、变量和 Chrome 参数；2026-12-28 增加实验隔离、限额、固定镜像、持久模型缓存和 fixture/edge，调整重启策略 | [上游原文件](https://github.com/karakeep-app/karakeep/blob/v0.36.0/docker/docker-compose.yml)，保留上游 AGPL v3 条款；本项目新增部分采用 AGPL-3.0-only |
| Karakeep UI 截图 | evidence/screenshots/fulltext-search.png 为本地浏览器实拍；内容为合成网页，界面包含上游 UI/标识 | 上游 UI 和标识权利保留；记录该 release 的界面状态，不将其宣称为本项目原创或官方背书 |
| 官方 Chrome 与 Meilisearch 镜像及其基础软件 | Compose 中记录官方镜像和摘要，Git 内不包含镜像字节 | 每个组件保留自己的许可证；没有完成镜像内所有包的许可审计，不能把整份镜像一概标为 AGPL |
| Tesseract 英语训练数据 | 脚本从上游使用的 CDN 地址下载至忽略目录；evidence 仅记录地址与摘要 | [下载来源及摘要](evidence/20261228-ocr-model.json)；本次不分发模型，不对模型及运行库更换许可 |
| BuckyOS | 仅对接方案、源码核对与 issue 引用，没有复制平台实现 | [根许可证](https://github.com/buckyos/buckyos/blob/main/LICENSE)为 AGPL v3；[Cargo workspace](https://github.com/buckyos/buckyos/blob/main/src/Cargo.toml)明确 `AGPL-3.0-only` |
| GNU AGPL 标准许可证正文 | LICENSE 完整保留该标准文本；取自 Karakeep v0.36.0 根 LICENSE，正文一致性由 Git blob 摘要核对 | Copyright (C) 2007 Free Software Foundation, Inc.；文本允许原样复制分发 |

原始日志、测试结果和提交回执是本实验记录；其中的第三方名称、错误片段和引用保留原来源。合成 PNG/PDF 不包含真实个人数据。API Cookie、账号密码、模型文件、数据库和备份只在 `.local/`，不属于本次 Git 内容。

## 是否必须沿用上游许可

对于独立编写、通过标准接口与独立进程协作的适配部分，运行在 BuckyOS 或调用 Karakeep 本身不自动决定它的许可证。是否构成独立作品还取决于实际代码来源和组合方式，不能只凭“用了 Docker”判断。

复制或改编上游 AGPL 内容时仍须遵守相应条件；本项目主动采用 AGPL-3.0-only，也覆盖上游 Compose 改编时的 AGPL v3 要求，不把上游内容改成另一种许可。依据为 [AGPL v3 第 4、5 节及独立聚合说明](https://spdx.org/licenses/AGPL-3.0-only.html)。

## 后续分发时再核对

目前是源码与实验记录归档；Lite PIKG 仅在私有本地目录构建和验证，没有对外分发。今后若分发含上游二进制/镜像的安装包，需要保留适用的许可和声明，并按相应条款提供对应源码及必要构建材料；镜像摘要或一个普通 GitHub 首页链接本身不替代这些义务。若修改 AGPL 程序并向网络用户提供服务，还要按第 13 节为交互用户提供该修改版本的对应源码获取方式。范围以实际分发/运行内容及许可证为准，不能只提供本适配仓库源码就认为所有组件均已覆盖。[AGPL v3 第 6、13 节](https://spdx.org/licenses/AGPL-3.0-only.html)。

## Lite 适配增量

`compose.lite.yaml` 沿用上游 [0.36.0 最小安装说明](https://github.com/karakeep-app/karakeep/blob/v0.36.0/docs/docs/02-installation/07-minimal-install.md) 的单业务容器配置思路。`container/` 为本项目新增入口，exec 上游 `/init`；`S6_KEEP_ENV` 属于镜像自带 s6 的配置，没有复制或修改业务源码。打包脚本复用同一维护者的 Vaultwarden BuckyOS 实验链路。原始镜像锁定 `evidence/20261228-image-lock.json` 中的 Karakeep 摘要；Lite 不引入新的模型或服务依赖。
