<!-- governance: class=stable default_load=task -->

# 技术决策

这里保存有长期影响的技术取舍、理由和边界。新增决策沿用四位编号和[现有模板](0000-decision-template.md)。后续决定改变既有约束时，说明取代的条款与继续有效的部分。具体业务规则、接口定义与操作步骤归各自的产品和工程文档，处置依据见[文档治理规范 §4](../standards/workflow/doc-governance.md#2-原型生命周期与冲突裁决转正即退役)。

## 当前生效决策

- [0001: 平台依赖能力（API / 浏览器双模）统一执行架构](0001-platform-runtime-unification.md)：统一三层执行阶梯、无头/有头触发红线、浏览器驱动抽象、风控与代理分治、DOM 集中管理区，以及合并 `clients/` 与 `platforms/` 按平台自治拆分。
- [0002: OSS 单桶统一、图片直连缓存、生命周期退场与双端 CAS 缓存](0002-oss-storage-and-caching.md)：清退旧 `data` 桶，统一单主桶 `wt-media` 与英文切片路径；全站图片直连 `files_public_base_url`（3 天缓存，删除服务端图片代理）；素材 320px WebP 缩略图与自动退场 GC（保护人工上传/图片库/视频库）；Agent 与 Compose Worker 硬盘 CAS 硬链接缓存。

产品、工程和契约的现行规则从[文档总入口](../README.md)进入。历史交付记录中的 ADR 编号按当时版本解读，原文通过 Git 历史查阅。
