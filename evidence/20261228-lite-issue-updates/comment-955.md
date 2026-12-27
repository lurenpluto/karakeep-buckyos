补充 **Karakeep Lite 0.1.0 的独立 Zone 冷装证据**（2026-12-28，本地合成数据）。

这是另一个单容器 dapp 的复现：Karakeep 官方 0.36.0 镜像加薄入口，Docker 29.9.2（containerd snapshotter）、CLI/SDK 0.7.235。平台使用此前保留的本地 0.7.1 实验构建，基于 a99e27235 并含既有 native 原型；本次走 Docker 应用路径，**不是正式发布版本验收**。实际平台二进制 SHA-256 已归档。

### 冷装结果

1. 新 mount/net/PID/UTS 命名空间、新 Zone 身份、独立 Docker 数据根；没有挂宿主 Docker socket。安装前确认 **0 镜像 / 0 容器**，未清理其他应用来制造条件。
2. 标准 `pikg doctor/build/pack/info`、Cookbook check 通过，再由本地实验 owner 经 `app fetch --plan`、`app install --plan` 提交原样包；预检无 blockers。
3. 包解开后，loader 报 `docker image layout ... missing field config at line 28 column 1`；实际 `deploy_failed / NOT_READY`、0 ready，网关 HTTP 500。失败后同一 Docker 实例仍为 **0 镜像 / 0 容器**。
4. 未手工 docker load、修标签、改包格式或修改平台实现。标准 stop 后关闭实验命名空间，数据和回执保留；既有应用与共享 OOD 未动。

包：`did:bns:karakeep-lite.lab` / 0.1.0，488,984,412 字节，SHA-256 `d2463c7b4e31310a105b7ad8591f38aa242af77d483a3369850511d24a05afc9`，未签名的本地开发候选。

### 归档结构与验收建议

保留包的顶层 `index.json` 指向另一个 OCI index；下一层包含 linux/amd64 image manifest 和 unknown/unknown attestation manifest。失败 blob 正是该嵌套 index（`sha256:f18c8b76c6c5e28aafb319e0a47e45518385592b9f192180427aaaafa194a274`），不是缺损的镜像 config。

这增加了跨应用、独立空库的复现，不证明后续正式版本仍有此问题。建议修复发布后用此结构回归递归 index 识别、目标平台选择、attestation 处理及现有摘要/身份校验，再经标准安装达到运行和业务就绪；index ID 与 config digest 的关系仍需实现与测试确认，不取消校验。此轮尚未到达应用私有配置或首用户初始化阶段，#958 的平台流程仍待验。

已公开的固定快照：[机器回执及二进制摘要](https://github.com/lurenpluto/karakeep-buckyos/blob/32217929c637d2622ae76f7378518ca5b1c44ced/evidence/20261228-lite-validation.json)、[原归档的 OCI index 链](https://github.com/lurenpluto/karakeep-buckyos/blob/32217929c637d2622ae76f7378518ca5b1c44ced/evidence/20261228-lite-oci-layout.json)、[适配代码与复现说明](https://github.com/lurenpluto/karakeep-buckyos/blob/32217929c637d2622ae76f7378518ca5b1c44ced/LITE.md)。任务完成与运行就绪的语义另补充至 #975，本评论只跟踪镜像装载。
