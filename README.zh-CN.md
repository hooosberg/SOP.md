# SOP.md

[![DOI](https://zenodo.org/badge/github/1484412735.svg)](https://doi.org/10.5281/zenodo.24857582) [![Spec Validation CI](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml/badge.svg)](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml) [![License: CC BY 4.0](https://img.shields.io/badge/Spec-CC%20BY%204.0-lightgrey.svg)](./LICENSE-SPEC) [![License: Apache 2.0](https://img.shields.io/badge/Code-Apache%202.0-blue.svg)](./LICENSE-CODE)

面向 **结构化信息流动（Information Flow）**、**松耦合主从流程契约** 与 **AI 程序性记忆网络（Procedural Memory Graph）** 的跨领域纯文本开源规范。

[**English**](./README.md) · [**简体中文**](./README.zh-CN.md) · [**标准规范 (SPEC)**](./SPEC.md) · [**Frontmatter Schema**](./schema/sop-frontmatter.schema.json) · [**Workspace Schema**](./schema/sop-workspace.schema.json) · [**治理与安全宪章**](./SAFETY_AND_COMPLIANCE.md) · [**参与贡献**](./CONTRIBUTING.md) · [**变更日志**](./CHANGELOG.md)

> **`MCP` 连接外部接口，`SKILL.md` 封装原子能力，`SOP.md` 定义信息如何在流程节点间受控流动——并将散落的多项目文件夹编织为纯文本、零依赖的「程序性记忆网络」。**

![传统扁平文件夹 vs SOP.md v0.2 程序性记忆图谱实测对比](./docs/assets/sop-memory-graph-comparison.svg)

---

## 为什么在 `SKILL.md` 与传统记忆框架之外，还需要 `SOP.md`？

目前主流的 AI 规范与框架主要解决 **工具连接（`MCP`）**、**单一原子能力（`SKILL.md`）**，以及**情景记忆**（聊天/日志回忆）或**语义记忆**（向量 RAG / 静态知识库）。但在同时推进多个并发项目的真实工作流中（金融对账、研发发版、合规审计、超级个体多线运营），最核心的缺失恰恰在第三象限——**程序性记忆（Procedural Memory）**：

| 人类长期记忆类型 | 记住什么 | 市面主流方案 | `SOP.md` 补齐的关键缺口 |
| :--- | :--- | :--- | :--- |
| **情景记忆（Episodic）** | “昨天聊了什么 / 上次干到哪” | 聊天记录、Mem0、平铺总日志 | 线性堆积导致上下文爆炸、卡点被淹没 -> **`run.yaml` 自动断点回挂** |
| **语义记忆（Semantic）** | “静态事实与概念定义” | 向量库、RAG、GraphRAG | 只存静态事实，不知道步骤因果、数据契约与人工审批闸门 |
| **程序性记忆（Procedural）** | **“一类事如何串联资产、红线与踩坑经验并越做越熟”** | **全网近乎空白** | **纯文本 `SOP.md` 程序性记忆网络（零数据库、Git 原生）** |

### 三个底层共识
1. **技能是公共的，但信息流向与经验是本地化的**：大模型能预训练写代码、读表格等公共技能，但永远无法预知你所在组织或个人独有的流程流向、权责关口与隐性边界。
2. **文件系统的第一读者变了（物理存储与逻辑拓扑解耦）**：传统树状文件夹是为“人眼翻找”设计的；当 AI 接管多项目调度后，硬盘上的目录无需强行搬家（通过 `mounts` 逻辑挂载），真正串联一切的是声明式 `SOP.md` 网状图谱。
3. **一次踩坑反哺，全网主线程自动进化**：通过多对多共享节点（`sop://shared/...`），项目 A 在实战中沉淀的 `Field Notes` 经验写回共享节点后，所有挂载它的其他项目瞬间自动继承，同时无关领域项目完全零噪音隔离。

---

## 程序性记忆网络架构

```mermaid
flowchart LR
    WS["sop-workspace.yaml<br/>env 单点真源 · @mounts · registry"]
    M1["主线程 A: software-release"]
    M2["主线程 B: financial-close"]
    M3["主线程 C: public-syndication"]
    S1(["[SHARED] integrity-audit<br/>被 3 条主线程挂载"])
    S2(["[SHARED] privacy-sanitize<br/>被 2 条主线程挂载"])
    S3(["[SHARED] change-digest<br/>支持可选 bind: 槽位映射"])
    S4(["[SHARED] human-signoff-gate<br/>不可逆操作人工终审硬锁"])
    RUN[("runs/*/run.yaml<br/>自动断点回挂状态总线")]

    WS -. "意图稀疏激活" .-> M1
    WS -. "意图稀疏激活" .-> M2
    WS -. "意图稀疏激活" .-> M3
    M1 --> S1 & S2 & S3 & S4
    M2 --> S1 & S3
    M3 --> S1 & S2 & S3 & S4
    S2 -. "Field Notes 经验反向传播" .-> M1 & M3
    M1 & M2 & M3 <--> RUN
```

### 七项极简原语（硬骨架 + 黏菌/蚁群痕量层）
1. **可组合 `master` / `sub` 榫卯契约**：通过显式 `inputs` -> `gate` -> `outputs` 接口松耦合连接脚本、表格、数据库、代码库或桌面/网页系统。
2. **多对多共享注册表、`env` 单点真源与 `extends:` 按需继承（`sop-workspace.yaml`）**：公共红线与环境常量只存唯一真身，子项目可轻量继承上级中枢，彻底根除跨文件漂移。
3. **可选槽位绑定（`bind:`）**：不同领域保留各自自然的工件命名（如 `ledger_summary`、`release_summary`），挂载共享节点时一行 `bind:` 精准咬合。
4. **物理目录与逻辑拓扑解耦（`mounts:`）**：用 `@alias/...` 指向硬盘现有目录，零搬家成本收编历史项目。
5. **情景记忆自动断点回挂（`run.yaml`）**：30 行结构化状态总线替代动辄上千行的流水总日志，跨会话秒级定位阻塞点。
6. **`Field Notes` 反向传播与记忆代谢**：每条模式级教训标注 `[verified: YYYY-MM]`（单节点软上限 `<= 12` 条），防止长期记忆膨胀腐化。
7. **黏菌/蚁群痕量路由层（`trails.log` · 零心算自适应权重）**：面向“惰性 AI”的现实，绝不强迫 AI 手改静态站点 YAML 浮点数——只需文末追加 1 行 5 符号足迹（`+` 正向强化、`-` 轻度摩擦、`x` 硬抑制负向记忆、`~` 生物不应期冷却 `until:YYYY-MM-DD`、`!` 零惩罚瞬时故障）。读取时按半衰期自动挥发，常走的路越踩越宽，长期不走的路自然“长回草坪”。

### 三级有机生长模型（绝不强求一上来画大蓝图）
- **Level 0（第 1 天）**：只需 1 份 `SOP.md` + `run.yaml`，零配置、零权重心智负担。
- **Level 1（多项目组网）**：当多个项目开始共享红线时，按需添加 `sop-workspace.yaml` 与 `extends:` 局部继承。
- **Level 2（自剪枝痕量演化）**：真实运行中出现高频成功、封禁只读或频率冷却时，随手往 `trails.log` 追加 1 行足迹即可自然长出动态路由权重。

---

## 受控双盲 A/B 实测基准摘要

在一组包含 27 份真实多项目运营文档（252 KB）的受控双盲 A/B 测试中（100% 等价保留全部业务规则与约束，由同模型独立隔离测试代理完成 5 项复合业务考题 / 20 个精确采分点）：

| 评测指标 | 传统树状文件夹 SOP（基线） | `SOP.md` 记忆网络 | 实测提升 |
| :--- | :---: | :---: | :---: |
| **盲测完整上下文吞吐 (`transcript_full`)** | 309.1 KB | **57.3 KB** | **-81.5% 上下文开销（省 5.4×）** |
| **5 题端到端总耗时** | 118 秒 | **58 秒** | **-50.8% 耗时（快 2.0×）** |
| **工具调用 / 文件翻找次数** | 27 次（读 23 次） | **15 次（读 13 次）** | **-44.4% 检索步数** |
| **跨会话断点续推载荷** | 28.9 KB | **3.2 KB** | **-88.8% 上下文** |
| **跨文档活跃规则漂移与冲突** | 5 处冲突 | **0 处冲突** | **100% 根除漂移** |
| **20 项规则准确召回率** | 20 / 20 | **20 / 20** | **同等 100% 精度，成本降至 1/5** |

> 值得强调：测试中 B 组代理**全程未调用任何 Python 脚本、仅靠纯文本阅读规范结构**即获得上述收益，验证了协议本身的纯文本结构红利；叠加 `sop_cli.py` 更可获得静态防呆与图谱校验。

### 基准测试 #2：静态 YAML 手工权重 vs 黏菌/蚁群 `trails.log`（跨 6 个月 6 代理失忆接力盲测）

为验证在“AI 天生惰性 + 跨半年时间演化”下的长期维护成本，我们用同模型 6 个独立失忆子代理模拟了 `Day 1 → Day 12 → Day 185`（含永久封禁、频率冷却到期、单次 502 瞬时故障与半年荒废）：

| 三阶段累计指标 | A 组（静态 YAML 显式权重） | B 组（`trails.log` 痕量挥发） | 实测提升 |
| :--- | :---: | :---: | :---: |
| **总输出 Token（思考 + 修改成本）** | 27,048 tokens | **13,995 tokens** | **-48.3%（几乎腰斩）** |
| **文件写入/编辑次数** | 18 次 | **5 次** | **-72.2%（少写 3.6×）** |
| **静态站点 `.sop.md` 被改动数** | 5 个站点文件 | **0 个站点文件** | **站点契约零污染** |
| **总写入载荷体积** | 14.3 KB | **3.3 KB** | **-76.9%（少 4.3×）** |
| **工具调用 / 总耗时** | 55 次 / 153 秒 | **43 次 / 121 秒** | **-21.8% / -20.9%** |
| **半年未走“自然长草”与旧封号软化** | 权重冻在 `0.72`，靠 AI 心算日期 | **读取时半衰期自动挥发** | **确定性剪枝与复核提醒** |

---

## 快速上手

### 1. 零代码接入任意 AI 智能体
将 [`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md) 复制到 `.agents/skills/sop-runner/SKILL.md`（或 `.claude/skills/sop-runner/SKILL.md`），即可让 Claude Code、OpenAI Codex、Google Antigravity、Cursor、WorkBuddy 等原生具备稀疏激活、断点续推与 `Field Notes` 经验反哺能力。

### 2. 跨领域脱敏框架范例
查看 [`examples/`](./examples/)：
- [`examples/multi-project-network/`](./examples/multi-project-network/) — **多项目记忆网络**：演示软件发版、财务结账、公共分发三大领域共享 4 个注册节点、`bind:` 槽位映射与 `run.yaml` 自动断点回挂；
- [`examples/financial-reconciliation/`](./examples/financial-reconciliation/) — **财务与会计**；
- [`examples/release-governance/`](./examples/release-governance/) — **软件工程发版治理**；
- [`examples/information-syndication/`](./examples/information-syndication/) — **跨系统信息分发**。

### 3. 零依赖校验、图谱体检与稀疏激活（纯 Python 3 标准库）

```bash
# 校验全部 SOP 契约、链接与 RFC 2119 约束
python3 scripts/sop_cli.py validate examples/

# 校验工作区记忆网络图谱：DAG 环检测、bind 数据流契约、挂载路径与 env 单点防漂移
python3 scripts/sop_cli.py validate-graph examples/multi-project-network/sop-workspace.yaml

# 意图驱动稀疏激活 + 自动回挂未完结 run.yaml 断点 + 实时嗅探 trails.log 权重
python3 scripts/sop_cli.py activate examples/multi-project-network/sop-workspace.yaml --query "software release"

# 单独嗅探实时半衰期挥发路由，或追加 1 行 5 符号足迹（+ / - / x / ~ / !）
python3 scripts/sop_cli.py smell examples/multi-project-network/sop-workspace.yaml
python3 scripts/sop_cli.py trail examples/multi-project-network/sop-workspace.yaml + release-mirror-a "Canary verified cleanly"

# 查询任意共享节点的反向影响面与经验传播半径
python3 scripts/sop_cli.py impact examples/multi-project-network/sop-workspace.yaml shared/privacy-sanitize

# 一键导出工作区程序性记忆网络 Mermaid 拓扑地图
python3 scripts/sop_cli.py graph examples/multi-project-network/sop-workspace.yaml

# 提交/分享前脱敏扫描：拦截本机路径、密钥、内部 Profile 与私人邮箱
python3 scripts/sop_cli.py sanitize .
```

---

## 开源协议

- **标准规范、Schema、模板与范例**：[CC BY 4.0](./LICENSE-SPEC)（发起人：Yuanbo Hu / [@Hooosberg](https://hooosberg.com)）
- **校验脚本与集成技能（`scripts/`、`skills/`）**：[Apache License 2.0](./LICENSE-CODE)
