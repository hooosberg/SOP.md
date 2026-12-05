# SOP.md (`v0.3.0`)

[![DOI](https://zenodo.org/badge/github/1484412735.svg)](https://doi.org/10.5281/zenodo.24857582) [![Spec Validation CI](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml/badge.svg)](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml) [![Spec: CC BY 4.0](https://img.shields.io/badge/Spec-CC%20BY%204.0-555555.svg)](./LICENSE-SPEC) [![Code: Apache 2.0](https://img.shields.io/badge/Code-Apache%202.0-555555.svg)](./LICENSE-CODE)

**面向 AI 智能体的有状态信息流、程序性记忆图谱与痕量路由纯文本开放规范**

[**English**](./README.md) · [**简体中文**](./README.zh-CN.md) · [**完整规范 (RFC 2119)**](./SPEC.md) · [**Frontmatter Schema**](./schema/sop-frontmatter.schema.json) · [**Workspace Schema**](./schema/sop-workspace.schema.json) · [**治理与安全宪章**](./SAFETY_AND_COMPLIANCE.md) · [**Agent 索引 (`llms.txt`)**](./llms.txt) · [**变更日志**](./CHANGELOG.md)

---

## 摘要（Abstract）

当前 AI 智能体生态已逐步标准化**外部工具连接**（`MCP`）与**无状态原子技能**（`SKILL.md`），而智能体记忆研究主要集中在**情景记忆**（会话历史）与**语义记忆**（基于向量的静态知识检索）。但在软件发版治理、财务对账、合规审计与多项目并发运营等长周期工作流中，系统失效主要发生在第三类长期记忆——**程序性记忆（Procedural Memory）**：即如何维护有状态的数据流契约、强制不可逆操作的人工终审边界、消除跨文档规则漂移，并在外部端点状态随时间变化时实现自适应路由。

`SOP.md`（`v0.3.0`）提出一种跨领域、Git 原生、零外部依赖的纯文本规范，由两层解耦结构组成：
1. **静态硬骨架 — 有向无环图（DAG，$G = (V, E_{\text{dag}})$）**：基于 `inputs -> gate -> outputs` 契约组合的 `master` 与共享 `sub` 节点、工作区级单点真源（`env`）、物理目录逻辑挂载（`@mounts`）、按需父级继承（`extends:`）以及跨会话断点状态总线（`run.yaml`）。
2. **动态痕量覆盖层（`trails.log`）**：受生物学痕量协同（Stigmergy）与黏菌/蚁群信息素启发，采用仅追加式 5 符号足迹日志（`+ / - / x / ~ / !`）并在读取时执行指数半衰期挥发，在不修改静态站点契约的前提下实现自适应权重演化与负向记忆保留。

在两组受控双盲 A/B 实验中（见第 4 节），将 27 份真实多项目操作文档重构为等价 `SOP.md` 图谱后，在保持 `20/20` 规则召回精度一致的前提下，盲测总上下文读取量下降 **81.5%**（`309.1 KB` $\to$ `57.3 KB`）；用 `trails.log` 替代静态 YAML 显式权重后，跨 3 阶段（185 天）累计输出 Token 下降 **48.3%**，静态站点文件篡改数由 `5` 降至 `0`。

![图 1：SOP.md v0.3 双层程序性记忆与痕量路由架构](./docs/assets/sop-architecture-bw.svg)

---

## 1. 在智能体协议栈与长期记忆分类中的定位

| 层级 / 记忆类型 | 核心职责 | 代表规范 / 系统 | `SOP.md` 补齐的结构边界 |
| :--- | :--- | :--- | :--- |
| **工具接口层** | 外部 API、进程与 GUI 交互协议 | `MCP`、Function Calling | 解决“如何调工具”，不定义多步因果顺序与审批状态 |
| **原子能力层** | 无状态、可复用的单一技能封装 | `Agent Skills`（`SKILL.md`）、插件 | 封装公共技能，缺乏面向本地资产的有状态数据契约 |
| **单仓静态上下文** | 单代码仓的编码规范与项目说明 | `AGENTS.md`、`CLAUDE.md`、`.cursorrules` | 局限于单一仓库，无法表达跨项目共享拓扑与运行断点 |
| **情景记忆** | 历史会话记录与操作日志 | 聊天日志、Mem0、平铺流水日记 | 线性累积导致上下文膨胀 $\to$ 结构化 `runs/<id>/run.yaml` 总线 |
| **语义记忆** | 静态事实、定义与知识库 | 向量 RAG、GraphRAG、Wiki | 仅存静态事实，不含步骤门控与不可逆操作边界 |
| **程序性记忆** | **跨项目有状态流程、数据契约、人工门控与动态路由** | **`SOP.md`（`v0.3`）** | **纯文本 DAG 硬骨架 + 追加式半衰期痕量层（零数据库、Git 原生）** |

---

## 2. AI 智能体、IDE 与运行时兼容矩阵

`SOP.md` 采用**智能体无关、运行时中立**的纯文本设计（Markdown + YAML Frontmatter），参考校验器 `scripts/sop_cli.py` 仅使用 Python 3 标准库、零第三方依赖。任何可读写本地文件的 AI 工具均可直接接入：

| 生态分类 | 兼容工具与平台 | 接入方式 | 最低运行要求 |
| :--- | :--- | :--- | :--- |
| **命令行编码智能体** | **Claude Code**、**OpenAI Codex CLI**、**Gemini CLI**、**OpenHands**、**Aider** | 将 [`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md) 复制至 `.agents/skills/sop-runner/` 或 `.claude/skills/sop-runner/`，或在 `AGENTS.md` / `CLAUDE.md` 中引用 `sop-workspace.yaml` | 本地文件读写 + 可选 Python 3.9+ |
| **AI IDE 与编辑器扩展** | **Google Antigravity**、**Cursor**、**Windsurf**、**GitHub Copilot (VS Code)**、**Cline**、**Roo Code**、**WorkBuddy** | 将 `skills/sop-runner/SKILL.md` 注册为工作区/全局 Skill 或规则文件，在根目录放置 `sop-workspace.yaml` | 纯文本访问（无需安装专用 IDE 插件） |
| **本地与自托管大模型** | **Ollama**、**llama.cpp**、**vLLM** 及自研 Agent 框架 | 将 `python3 scripts/sop_cli.py activate` 与 `smell` 作为前置上下文构造器，约束小上下文窗口消耗 | 仅需 Python 3.9+ 标准库 |
| **互补开放协议** | **`MCP`**、**`Agent Skills (SKILL.md)`**、**`AGENTS.md`**、**Git / GitHub Actions** | Sub-SOP 执行体可直接调用 MCP 工具或技能；CI 流水线可直接运行 `validate`、`validate-graph` 与 `sanitize` | 标准 Git + JSON Schema 2020-12 |

---

## 3. 形式化模型与核心原语

### 3.1 第一层：静态硬骨架 — 有向无环图（$G = (V, E_{\text{dag}})$）

工作区定义为一个有限有向无环图 $G = (V, E_{\text{dag}})$，其中节点集合 $V = V_{\text{master}} \cup V_{\text{sub}}$，每条有向边 $(u, v) \in E_{\text{dag}}$ 表示经由 `inputs -> gate -> outputs`（及可选 `bind:` 槽位映射）约束的类型化依赖。`sop_cli.py validate-graph` 通过静态深度优先搜索（DFS）验证无环性、引用完整性、数据流完备性与 `env` 单点防漂移。

- **`sop-workspace.yaml`**：集中声明环境常量单点真源（`env`）、物理目录逻辑挂载（`mounts`，以 `@alias/...` 引用而无需搬迁历史目录）、共享节点注册表（`registry` / `sop://...`）、可选上级中枢继承（`extends:`）及 `trails_file`。
- **主从契约（`.sop.md`）**：YAML Frontmatter 声明 `sop_version: "0.3"`、`kind`（`master` | `sub`）、`triggers`、`gate`（`auto` | `checkpoint` | `human_signoff`）、`inputs`、`outputs` 及可选 `bind:` 映射。
- **情景断点总线（`runs/<run_id>/run.yaml`）**：紧凑结构化记录当前 `sop_id`、`stage`、已验收 `artifacts` 与显式 `blockers`，使跨会话或跨智能体接力无需重读冗长聊天历史。
- **有界 `Field Notes` 反向传播**：经实战验证的模式级经验以 `[verified: YYYY-MM]` 写回共享 Sub-SOP（单节点软上限 $\le 12$ 条），所有上游 Master 流程自动继承且无关领域保持隔离。

### 3.2 第二层：动态痕量覆盖层（`trails.log`）

面向真实运行中“无状态、惰性写入”的 AI 智能体特性，运行期结果不修改任何静态 `.sop.md` 文件，而是向 `trails.log` 追加 1 行定长记录（`YYYY-MM-DD | <符号> | <目标> | <说明>`）。路由显著度在读取时按指数半衰期惰性求值（零后台常驻进程）：

$$W(u, t) = \sum_{i \in E(u)} s_i \cdot 2^{-\frac{t - t_i}{H_i}}$$

| 符号 | 语义定义 | 初始权重 ($s_i$) | 半衰期 ($H_i$) | 读取期路由行为（`sop_cli.py smell`） |
| :---: | :--- | :---: | :---: | :--- |
| **`+`** | 正向执行足迹 | $+1.0$ | `30 天` | 强化活跃通路（$W \ge +0.15$）；长期不用则自动衰减为中性（“长回草坪”） |
| **`-`** | 轻度操作摩擦 | $-0.6$ | `45 天` | 临时降权高摩擦目标；当 $|W| < 0.15$ 时自然恢复中性 |
| **`x`** | 硬抑制（负向程序性记忆） | 硬否决 | `150 天` 软化提示 | 永久阻止自动路由，避免失忆重踩封禁坑；满 150 天后仅提示人工复核 |
| **`~`** | 不应期冷却（`until:YYYY-MM-DD`） | 到期前跳过 | 日历到期 | 遵守频率限制与冷却窗口；到达日期 $T$ 后自动重新开放 |
| **`!`** | 瞬时环境故障（如单次 502/超时） | $0.0$ | 仅留审计轨迹 | 保留事故记录但不惩罚目标路由权重 |

### 3.3 三级渐进式生长路径

- **Level 0（单流程起步）**：仅需 1 份 `SOP.md` + 1 份 `run.yaml`，无需工作区配置与痕量日志。
- **Level 1（多项目组网）**：当多个项目开始共用护栏与常量时，按需引入 `sop-workspace.yaml` 与 `extends:`。
- **Level 2（自适应痕量路由）**：在真实运行出现成功、限流冷却或硬性阻断时，向 `trails.log` 追加单行记录。

---

## 4. 受控双盲实证评测

![图 2：SOP.md v0.3 两组受控双盲 A/B 实证评测结果](./docs/assets/sop-memory-graph-comparison.svg)

### 实验 1：传统扁平文件夹 vs. `SOP.md` 有向无环图（$N = 27$ 份真实文档，`251.7 KB`）

两名隔离运行的同模型子代理在完全等价的业务规则集合上独立完成 5 项复合任务（`20` 个精确采分点）。其中 `SOP.md` 组**全程未调用任何 Python 脚本、仅靠纯文本阅读规范结构**，用于隔离检验协议本身的纯文本结构增益。

| 评测指标 | 传统扁平文件夹（基线） | `SOP.md` 记忆图谱 | 相对变化 |
| :--- | :---: | :---: | :---: |
| 盲测总上下文读取量（`transcript_full`） | `309.1 KB` | **`57.3 KB`** | **`-81.5%`**（精简 5.4×） |
| 5 项任务端到端总耗时 | `118 秒` | **`58 秒`** | **`-50.8%`**（提速 2.0×） |
| 工具调用 / 文件检索次数 | `27 次`（读 23 次） | **`15 次`**（读 13 次） | **`-44.4%`** |
| 跨会话断点恢复载荷 | `28.9 KB` | **`3.2 KB`** | **`-88.8%`** |
| 跨文档活跃规则漂移与冲突数 | `5 处` | **`0 处`** | **`-100%`** |
| 20 项规则准确召回率 | `20 / 20` | **`20 / 20`** | 精度持平 |

### 实验 2：静态 YAML 显式权重 vs. `trails.log` 痕量挥发（跨 185 天 6 代理失忆接力）

6 个同模型独立失忆子代理在 6 个合成通道上连续模拟 `Day 1` $\to$ `Day 12` $\to$ `Day 185` 三阶段接力（涵盖永久封禁、冷却到期、瞬时 502 故障与半年闲置）。

| 三阶段累计指标 | A 组（静态 YAML 显式权重） | B 组（`trails.log` 痕量层） | 相对变化 |
| :--- | :---: | :---: | :---: |
| 累计输出 Token（推理 + 编辑） | `27,048` | **`13,995`** | **`-48.3%`** |
| 文件写入 / 编辑操作次数 | `18 次` | **`5 次`** | **`-72.2%`** |
| 静态站点 `.sop.md` 被改动数 | `5 个文件` | **`0 个文件`** | **`-100%`** |
| 累计写入数据体积 | `14.3 KB` | **`3.3 KB`** | **`-76.9%`** |
| 工具调用次数 / 累计耗时 | `55 次` / `153 秒` | **`43 次`** / **`121 秒`** | **`-21.8%` / `-20.9%`** |
| 185 天闲置与旧封禁处理 | 冻结于 `0.72`，依赖人工/心算日期 | 读取时确定性指数衰减 | 零漂移 |

> **效度威胁与适用边界说明**：实验 1 基于单一真实多项目语料（$N=27$ 份文档）与单一模型族完成；实验 2 采用受控的 6 通道时间推演模拟而非长达 6 个月的真实自然时间纵向实验。上述数据应理解为结构性上下文与写入开销下降的受控证据，而非跨所有模型与领域的普适上界。

---

## 5. 最小规范示例与零依赖 CLI 参考

```bash
# 1. 校验全部 SOP 契约、引用链接与 RFC 2119 结构约束
python3 scripts/sop_cli.py validate examples/

# 2. 静态图谱检验：DAG 无环检测、bind 数据流契约、挂载路径与 env 单点防漂移
python3 scripts/sop_cli.py validate-graph examples/multi-project-network/sop-workspace.yaml

# 3. 意图驱动稀疏激活 + 自动回挂未完结 run.yaml + 实时痕量嗅探
python3 scripts/sop_cli.py activate examples/multi-project-network/sop-workspace.yaml --query "software release"

# 4. 读取期半衰期嗅探或追加单行 5 符号足迹（+ / - / x / ~ / !）
python3 scripts/sop_cli.py smell examples/multi-project-network/sop-workspace.yaml
python3 scripts/sop_cli.py trail examples/multi-project-network/sop-workspace.yaml + release-mirror-a "Canary verified"

# 5. 查询共享节点影响半径与导出 Mermaid 拓扑图
python3 scripts/sop_cli.py impact examples/multi-project-network/sop-workspace.yaml shared/privacy-sanitize
python3 scripts/sop_cli.py graph examples/multi-project-network/sop-workspace.yaml

# 6. 提交前隐私脱敏审计（拦截本机路径、密钥、内部 Profile 与私人邮箱）
python3 scripts/sop_cli.py sanitize .
```

### 跨领域参考范例（`examples/`）
- [`examples/multi-project-network/`](./examples/multi-project-network/) — 跨领域多项目程序性记忆网络（含共享节点、`bind:`、`@mounts`、`run.yaml` 与 `trails.log`）。
- [`examples/financial-reconciliation/`](./examples/financial-reconciliation/) — 确定性三方财务对账与财务负责人终审门控。
- [`examples/release-governance/`](./examples/release-governance/) — 软件构建核验、灰度健康检查、回滚不变量与发版审批。
- [`examples/information-syndication/`](./examples/information-syndication/) — 多端点预填分发、异步回执回填与共享资源互斥。

---

## 6. 理论渊源与参考文献

1. **Tulving, E. (1972).** *Episodic and semantic memory.* In E. Tulving & W. Donaldson (Eds.), *Organization of Memory* (pp. 381–403). Academic Press.
2. **Squire, L. R. (2004).** *Memory systems of the brain: A brief history and current perspective.* Neurobiology of Learning and Memory, 82(3), 171–177.
3. **Grassé, P.-P. (1959).** *La reconstruction du nid et les coordinations interindividuelles chez Bellicositermes natalensis et Cubitermes sp. La théorie de la stigmergie.* Insectes Sociaux, 6(1), 41–80.
4. **Tero, A., Takagi, S., Saigusa, T., Ito, K., Bebber, D. P., Fricker, M. D., Yumiki, K., Kobayashi, R., & Nakagaki, T. (2010).** *Rules for Biologically Inspired Adaptive Network Design.* Science, 327(5964), 439–442.
5. **Robinson, E. J. H., Jackson, D. E., Holcombe, M., & Ratnieks, F. L. W. (2005).** *Insect communication: 'No entry' signal in ant foraging.* Nature, 438(7067), 442.
6. **Bradner, S. (1997).** *Key words for use in RFCs to Indicate Requirement Levels.* IETF RFC 2119.

### 引用格式（BibTeX）

```bibtex
@software{hu2026sopmd,
  author       = {Hu, Yuanbo},
  title        = {SOP.md: An Open Plain-Text Specification for Stateful Information Flows, Procedural Memory Graphs, and Stigmergic Trail Routing Across AI Agents},
  version      = {0.3.0},
  year         = {2026},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24857582},
  url          = {https://github.com/hooosberg/SOP.md}
}
```

---

## 开源协议

- **标准规范、Schema、模板与范例**：[CC BY 4.0](./LICENSE-SPEC)（发起人：Yuanbo Hu / [@Hooosberg](https://hooosberg.com)）
- **校验脚本与智能体技能（`scripts/`、`skills/`）**：[Apache License 2.0](./LICENSE-CODE)
