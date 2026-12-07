# SOP.md (`v0.3.2`)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24857581.svg)](https://doi.org/10.5281/zenodo.24857581) [![SWH](https://archive.softwareheritage.org/badge/origin/https://github.com/hooosberg/SOP.md/)](https://archive.softwareheritage.org/browse/origin/directory/?origin_url=https://github.com/hooosberg/SOP.md) [![PyPI](https://img.shields.io/pypi/v/sop-md.svg)](https://pypi.org/project/sop-md/) [![GitHub Marketplace](https://img.shields.io/badge/Marketplace-SOP.md%20Validator-blue.svg)](https://github.com/marketplace/actions/sop-md-validator-sanitizer) [![Spec Validation CI](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml/badge.svg)](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml) [![Spec: CC BY 4.0](https://img.shields.io/badge/Spec-CC%20BY%204.0-555555.svg)](./LICENSE-SPEC) [![Code: Apache 2.0](https://img.shields.io/badge/Code-Apache%202.0-555555.svg)](./LICENSE-CODE)

**面向 AI 智能体的有状态信息流、程序性记忆图谱与痕量路由纯文本开放规范**

[**技术白皮书官网**](https://hooosberg.com/sop/) · [**English**](./README.md) · [**简体中文**](./README.zh-CN.md) · [**完整规范 (RFC 2119)**](./SPEC.md) · [**Frontmatter Schema**](./schema/sop-frontmatter.schema.json) · [**Workspace Schema**](./schema/sop-workspace.schema.json) · [**治理与安全宪章**](./SAFETY_AND_COMPLIANCE.md) · [**Agent 索引 (`llms.txt`)**](./llms.txt) · [**变更日志**](./CHANGELOG.md)

| 权威归档、官方分发与收录 | 已核验公开锚点 |
| :--- | :--- |
| **永久学术与源码归档** | [**CERN Zenodo Concept DOI**](https://doi.org/10.5281/zenodo.24857581)（`10.5281/zenodo.24857581`，始终解析至最新版本 · 纳入 OpenAIRE 学术索引） · [**Software Heritage（UNESCO / INRIA）**](https://archive.softwareheritage.org/browse/origin/directory/?origin_url=https://github.com/hooosberg/SOP.md)（ISO/IEC 18670 永久源码指纹 SWHID） |
| **官方包与生态分发** | [**PyPI `sop-md`**](https://pypi.org/project/sop-md/)（OIDC 可信发布 · 零外部依赖） · [**GitHub Marketplace 官方 Action**](https://github.com/marketplace/actions/sop-md-validator-sanitizer)（*AI Assisted* 与 *Code quality* 类目） · [**Agent Skills 注册表（`skills.sh`）**](https://skills.sh/hooosberg/sop.md/sop-runner) |
| **权威索引收录与精选** | 收录于 [**TeleAI-UAGI / Bloo-Mind AI `Awesome-Agent-Memory`**](https://github.com/TeleAI-UAGI/Awesome-Agent-Memory)（中国电信人工智能研究院 UAGI 团队维护，*Emerging projects*） · 入选 [**Qiita Advent Calendar 2026**](https://qiita.com/advent-calendar/2026/ai-collabo-engineering)（*AI 协作工程 Series 3* 第 7 日） |

---

## 摘要（Abstract）

当前 AI 智能体生态已逐步标准化**外部工具连接**（`MCP`）与**无状态原子技能**（`SKILL.md`），而智能体记忆研究主要集中在**情景记忆**（会话历史）与**语义记忆**（基于向量的静态知识检索）。但在软件发版治理、财务对账、合规审计与多项目并发运营等长周期工作流中，系统失效主要发生在第三类长期记忆——**程序性记忆（Procedural Memory）**：即如何维护有状态的数据流契约、强制不可逆操作的人工终审边界、消除跨文档规则漂移，并在外部端点状态随时间变化时实现自适应路由。

`SOP.md`（`v0.3.2`）提出一种跨领域、Git 原生、零外部依赖的纯文本规范，由两层解耦结构组成：
1. **静态硬骨架 — 分层组合有向无环图（$G = (V, E_{\text{comp}})$）+ 顺序流水线契约**：`master` 流程组合可复用 `sub` 节点（支持可选 Master 嵌套与主流程内 `inputs -> gate -> outputs` 顺序数据流校验）、工作区级单点真源（`env`）、物理目录逻辑挂载（`@mounts`）、按需父级继承（`extends:`）以及跨会话断点状态总线（`run.yaml`）。
2. **动态痕量覆盖层（`trails.log`）**：受生物学痕量协同（Stigmergy）与信息素挥发机制启发，采用仅追加式 5 符号足迹日志（`+ / - / x / ~ / !`）并在读取时执行指数半衰期衰减，在不修改静态站点契约的前提下实现自适应权重演化与负向记忆保留。

在两组受控双盲 A/B 实验中（见第 4 节），将 27 份真实多项目操作文档（`257.8 kB`）重构为等价 `SOP.md` 第一层结构后，在保持 `20/20` 规则召回精度一致的前提下，盲测总上下文读取量下降 **81.5%**（`309.1 kB` $\to$ `57.3 kB`）；用 `trails.log` 原型替代静态 YAML 显式权重后，跨 3 阶段（185 天）累计输出 Token 下降 **48.3%**、静态站点文件篡改数由 `5` 降至 `0`（沙盒读取量 `+8.3%` 的原因与边界发现在第 4 节如实披露）。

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

### 1.1 与主流 AI 智能体工作流及技能机制的本质区别

2025–2026 年，主流 AI 编程工具已高度收敛到 `AGENTS.md`（仓库常驻规则）、`SKILL.md`（已捐入 Linux 基金会 AAIF 的 Agent Skills 开放标准）与生命周期 Hooks——早期静态 Markdown 提示词宏正被逐步淘汰并收编进 `SKILL.md`（例如 Google Antigravity 已通过 `migrate-workflows` 废弃旧 `.agents/workflows/*.md` 并迁移至 `SKILL.md`）。厘清 **`SOP.md` 与主流方案的边界与互补关系** 至关重要：

| 主流生态 / 机制 | 作用范围 | 状态与路由模型 | 与 `SOP.md` 的真实关系（互补而非替代） |
| :--- | :--- | :--- | :--- |
| **`SKILL.md`（AAIF 标准）** 与旧式斜杠工作流 | 单次会话内的原子能力包或 Prompt 宏 | 无状态；按需渐进加载静态指令与附属脚本 | `SOP.md` **不取代 `SKILL.md`**——反而通过单个桥接技能（`sop-runner/SKILL.md`）运行，把原子技能编排进有状态的长链路流水线 |
| **会话内代码编排器**（如 Antigravity `run_workflow`） | 单次对话内的 Python 异步多智能体扇出（`parallel` / `pipeline`） | 会话内瞬态状态，对话结束即销毁 | 擅长单次任务内的高并发执行；`SOP.md` 负责**跨天、跨客户端**断点续跑（`run.yaml`）与人工签批暂停 |
| **IDE 剧本与规则体系**（Claude Code Skills/Hooks、Cursor Rules、Windsurf Workflows、Devin Playbooks） | 单代码仓库内的开发流程与确定性工具拦截钩子 | 偏无状态指令 + 扁平堆叠的 `Gotchas` / `Auto Memory` 文本 | `SOP.md` 补齐了静态数据流 DAG 体检（`validate-graph`）、跨项目 `@mounts`/`extends:` 与带半衰期的动态避坑路由 |
| **事件驱动 CI 工作流**（GitHub Agentic Workflows `gh-aw`） | 绑定 GitHub Actions 与 Safe Outputs 防火墙的仓库自动化 | 由 Issue/PR/Cron 事件在云端沙盒触发 | 极适合云端仓库 CI/CD；`SOP.md` 坚持本地优先、领域中立（覆盖财税、发版、审计、CLI/GUI 混合流）且零平台锁定 |
| **步骤门控型 SOP 提示词**（如 AWS Strands `agent-sop`） | 单条流程的 RFC 2119（`MUST`/`SHOULD`）参数化引导 | 通过 MCP/Skill 逐步喂给模型，无跨项目图谱与时间衰减层 | 同享 RFC 2119 严谨度；`SOP.md` 进一步扩展出多对多共享子图、`bind:` 槽位验图、`run.yaml` 续跑与 `trails.log` 挥发路由 |
| **`SOP.md`（`v0.3.2`）** | **跨项目、跨会话、领域中立的通用信息流** | **三平面解耦**：不可变 DAG 契约 + 冷热分层 `run.yaml` + 读取期半衰期 `trails.log`（含 `x` 负向记忆与 `150` 行自压缩） | **架在 `MCP`、`SKILL.md` 与 `AGENTS.md` 之上的有状态程序性记忆与动态路由层** |

**核心架构差异（主流工作流尚未融合的 5 项能力）：**
1. **可静态编译校验的数据流电路板（`inputs -> gate -> outputs` + `bind:`）**：不同于纯散文式 Prompt 工作流，`sop_cli.py validate-graph` **零 Token、不调大模型**即可静态检查 DAG 环路、上下游产物断链与 `env` 配置漂移。
2. **跨天、跨客户端、人机签批的一等公民状态机**：借助 `runs/<id>/run.yaml` 与三态闸门（`auto` / `checkpoint` / `human_signoff`），周一在 Claude Code 跑了一半并等待主管签字的流程，周四换 Antigravity 或 Codex 依然可无损续跑。
3. **跨项目多对多记忆图与物理存储解耦（`extends:` + `@mounts` + `Field Notes` 反哺）**：不强迫搬迁硬盘上的历史文件夹，共享 Sub-SOP 节点的 `[verified: YYYY-MM]` 踩坑经验一处更新、所有挂载它的跨项目 Master 流程自动免疫。
4. **硬骨架 + 黏菌/蚁群信息素动态路由层（`trails.log`）**：用读取期指数半衰期衰减将“稳定流程骨架”与“易变外部状态”彻底解耦，提供高优先级**负向程序性记忆**（`x`，150 天半衰期）、不抹除历史深度的冷却与前置条件门控（`~ until:` / `req:`），以及零惩罚瞬时抖动（`!`）。
5. **内建防熵增与公开仓脱敏防火墙**：`runs/archive/` 冷热隔离保持 $O(1)$ 检索、`Field Notes`（$\le 12$ 条/节点）合并、`trails.log`（`150` 行文件头自压缩且永保生效 `x` 抑制）以及提交前 `sanitize` 扫描，根治长期运行中的记忆腐烂与隐私泄漏。

---

## 2. AI 智能体、IDE 与运行时兼容矩阵

`SOP.md` 采用**智能体无关、运行时中立**的纯文本设计（Markdown + YAML Frontmatter），参考校验器 `scripts/sop_cli.py` 仅使用 Python 3 标准库、零第三方依赖。任何可读写本地文件的 AI 工具均可直接接入：

| 生态分类 | 兼容工具与平台 | 接入方式 | 最低运行要求 |
| :--- | :--- | :--- | :--- |
| **命令行编码智能体** | **Claude Code**、**OpenAI Codex CLI**、**Gemini CLI**、**OpenCode**、**Qwen Code**、**Goose**、**Crush**、**OpenHands**、**Aider** | 运行 `npx skills add hooosberg/SOP.md --skill sop-runner` 一键安装，或将 [`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md) 复制至 `.agents/skills/sop-runner/`、`.claude/skills/sop-runner/`、`.opencode/skills/sop-runner/`、`.gemini/skills/sop-runner/` 或 `.qwen/skills/sop-runner/` | 本地文件读写 + 可选 Python 3.8+ |
| **AI IDE 与桌面客户端** | **Google Antigravity**、**Cursor**、**Zed**、**Windsurf**、**GitHub Copilot (VS Code)**、**Kilo Code**、**Cline**、**Cherry Studio**、**WorkBuddy / CodeBuddy**、**Trae**、**Qoder** | 通过 `npx skills add` 安装，或将 `skills/sop-runner/SKILL.md` 挂载至 `.agents/skills/`、`.codebuddy/skills/`、`.trae/skills/`、`.qoder/skills/`，根目录放置 `sop-workspace.yaml` | 纯文本访问（无需安装专用 IDE 插件） |
| **本地、个人与自托管智能体** | **Ollama**、**llama.cpp**、**vLLM**、**OpenClaw**、**nanobot**、**ZeroClaw** 及自研 Agent 框架 | 挂载 `sop-runner` 技能，或将 `python3 scripts/sop_cli.py activate` 与 `smell` 作为前置上下文构造器，约束小上下文窗口消耗 | 仅需 Python 3.8+ 标准库 |
| **互补开放协议** | **`MCP`**、**`Agent Skills (SKILL.md)`**、**`AGENTS.md`**、**Git / GitHub Actions** | Sub-SOP 执行体可直接调用 MCP 工具或技能；CI 流水线可直接运行 `validate`、`validate-graph` 与 `sanitize` | 标准 Git + JSON Schema 2020-12 |

> **实测验证范围说明**：`SOP.md` 不绑定任何厂商专有运行时钩子，跨平台可移植性基于纯文本 Markdown/YAML、开放 `SKILL.md` 约定与零依赖 Python 3.8+ 标准库 CLI。目前端到端智能体执行与自动化 CI 已在 **Google Antigravity** 与 **GitHub Actions（无头 Python 3）** 中完成实测验证；其余工具为协议与纯文本层面的设计兼容。

### 快速安装（一行 CLI 安装或零依赖手动复制）

支持通过开放的 [`skills`](https://skills.sh) CLI 一键安装至主流客户端（**OpenCode**、**Claude Code**、**Codex**、**Gemini CLI**、**Cursor**、**Zed**、**Kilo Code**、**CodeBuddy** 等），也可在无任何包管理器的环境下直接复制纯文本文件：

```bash
# 方式 A — 通用 Agent Skills CLI（自动识别或通过 -a opencode / codex / claude-code / gemini-cli / cursor / zed / codebuddy 指定）
npx skills add hooosberg/SOP.md --skill sop-runner

# 方式 B — 直接通过 uvx 从 PyPI 零安装直跑校验 CLI（或 `pip install sop-md`）
uvx sop-md validate-graph sop-workspace.yaml
```

1. **手动零依赖方式（不要把整个仓库直接塞进技能目录）**：将 [`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md) 复制到客户端的技能目录 `<skills-dir>/sop-runner/SKILL.md`（例如 `.agents/skills/sop-runner/SKILL.md`、`.opencode/skills/sop-runner/SKILL.md`、`~/.codex/skills/sop-runner/SKILL.md`、`~/.gemini/skills/sop-runner/SKILL.md` 或 `~/.claude/skills/sop-runner/SKILL.md`）。针对 **OpenCode**（兼容 `v1` 与 `v2`），可放入项目 `.opencode/skills/sop-runner/SKILL.md` 或全局 `~/.config/opencode/skills/sop-runner/SKILL.md`，并将下方触发钩子写入 `AGENTS.md` 或 `~/.config/opencode/AGENTS.md`。
2. **可选 CLI 脚本**：将 [`scripts/sop_cli.py`](./scripts/sop_cli.py) 复制到技能同级 `scripts/` 目录或任意脚本路径，即可运行 `validate`、`validate-graph`、`activate`、`smell` 与 `sanitize`（仅依赖 Python 3.8+ 标准库）。
3. **登记条件触发钩子**：将 [第 6.1 节](#61-条件式隐性触发零侵入杂活按需自动唤醒) 的 5 行触发规则写入客户端的全局或仓库指令文件（`AGENTS.md` / `CLAUDE.md` / `GEMINI.md` / `.cursorrules` 等）；若你在本机维护跨项目共享中枢，可一并写明你的中央 `sop-workspace.yaml` 路径。

---

## 3. 形式化模型与核心原语

### 3.1 第一层：静态硬骨架 — 分层组合有向无环图（$G = (V, E_{\text{comp}})$）与顺序契约

工作区定义为一个有限**分层组合有向无环图** $G = (V, E_{\text{comp}})$，其中节点集合 $V = V_{\text{master}} \cup V_{\text{sub}}$。显式图边表达多对多组合关系（`Master` $\to$ 共享 `Sub-SOP` 及可选 `Master` $\to$ `Master` 嵌套；共享节点入度 $\ge 2$，因此严格区别于树结构）。在每条 Master 内部，其有序 `units:` 列表按顺序流水线静态校验 `inputs -> gate -> outputs`（及可选 `bind:` 槽位映射）。`sop_cli.py validate-graph` 静态校验任意深度 Master 无环性、`extends:` 继承无环性、数据流完备性与 `env` 单点防漂移。

**`SOP.md` 与经典执行型 DAG（如 Airflow / Make / Prefect）的三点核心区别：**
1. **解耦组合流水线 vs. 任意任务间硬连边**：`Sub-SOP` 节点之间不写死 `Sub -> Sub` 依赖，复用统一由 Master 顺序流水线与 `bind:` 槽位解耦衔接。
2. **跨运行双时间尺度反馈（超越纯单向 DAG）**：单次运行保持无环，但跨运行维度显式引入两层反馈——慢尺度的 `Field Notes` 经验反向传播与中尺度的 `trails.log` 半衰期衰减路由。
3. **面向受限大模型的声明式协议 vs. 后台调度引擎**：零常驻进程、零数据库，直接作为人类与 LLM 共享的纯文本认知契约，并内建 `human_signoff` 权责边界。

- **`sop-workspace.yaml`**：集中声明环境常量单点真源（`env`）、物理目录逻辑挂载（`mounts`，以 `@alias/...` 引用而无需搬迁历史目录）、共享节点注册表（`registry` / `sop://...`）、可选上级中枢继承（`extends:`）及 `trails_file`。
- **主从契约（`.sop.md`）**：YAML Frontmatter 声明 `sop_version: "0.3"`、`kind`（`master` | `sub`）、`triggers`、`gate`（`auto` | `checkpoint` | `human_signoff`）、`inputs`、`outputs` 及可选 `bind:` 映射。
- **情景断点总线（`runs/<run_id>/run.yaml`）**：紧凑结构化记录当前 `sop_id`、`stage`、已验收 `artifacts` 与显式 `blockers`，使跨会话或跨智能体接力无需重读冗长聊天历史。
- **有界 `Field Notes` 反向传播**：经实战验证的模式级经验以 `[verified: YYYY-MM]` 写回共享 Sub-SOP（单节点软上限 $\le 12$ 条），所有上游 Master 流程自动继承且无关领域保持隔离。

### 3.2 第二层：动态痕量覆盖层（`trails.log`）

面向真实运行中“无状态、惰性写入”的 AI 智能体特性，运行期结果不修改任何静态 `.sop.md` 文件，而是向 `trails.log` 追加 1 行定长记录（`YYYY-MM-DD | <符号> | <目标> | <说明>`）。路由显著度在读取时按指数半衰期惰性求值（零后台常驻进程）：

$$W(u, t) = \sum_{i \in E(u)} s_i \cdot 2^{-\frac{t - t_i}{H_i}}$$

| 符号 | 语义定义 | 初始权重 ($s_i$) | 半衰期 ($H_i$) | 读取期路由行为（`sop_cli.py smell`） |
| :---: | :--- | :---: | :---: | :--- |
| **`+`** | 正向执行足迹 | $+1.0$ | `30 天` | 强化活跃通路；若连续闲置 $\ge 90$ 天且 $|W| < 0.15$，则衰减归入 `regrown grass`（“长回草坪”） |
| **`-`** | 轻度操作摩擦 | $-0.6$ | `45 天` | 当 $W \le -0.15$ 时临时剪枝；随时间衰减至 $|W| < 0.15$ 且闲置 $\ge 90$ 天后自动回归草坪 |
| **`x`** | 硬抑制（负向程序性记忆） | $-2.5$ | `150 天` | 最高优先级：阻止自动路由，直至出现更新日期的已验证 `+` 记录覆盖；满 150 天提示人工复核 |
| **`~`** | 不应期冷却（`until:YYYY-MM-DD`，可选 `req:<cond>`） | $0.0$（日期/条件门控） | 日历到期 | 在 $t \le T$ 期间跳过而不抹除正向历史深度；到期后若含未核验 `req:` 条件，自动提示 `[PRECONDITION GATE]` |
| **`!`** | 瞬时环境故障（如单次 502/超时） | $0.0$ | 仅留审计轨迹 | 保留事故记录但不惩罚路由权重（仅有 `!` 的目标保持中性 `0.0`） |

`evaluate_trails()` 的状态判定遵循严格优先级：**`x`（硬抑制）$>$ `~`（活跃冷却）$>$ `req:`（未核验前置条件门控）$>$ 摩擦剪枝（$W \le -0.15$）$>$ 长回草坪（$|W| < 0.15$ 且距最近 `+`/`-` 活动 $\ge 90$ 天）$>$ 活跃 / 中性**。

> **领域无关说明**：`trails.log` 中的 `<目标>` 标识符是完全抽象的通用资源节点——既可以是 CI 构建集群、API 端点、数据库副本、模型接口，也可以是外部网页或发布渠道。文档中出现的限流、维护窗口、只读锁等仅作为跨领域案例，而非协议本身的场景绑定。

### 3.3 三级渐进式生长路径

- **Level 0（单流程起步）**：仅需 1 份 `SOP.md` + 1 份 `run.yaml`，无需工作区配置与痕量日志。
- **Level 1（多项目组网）**：当多个项目开始共用护栏与常量时，按需引入 `sop-workspace.yaml` 与 `extends:`。
- **Level 2（自适应痕量路由）**：在真实运行出现成功、限流冷却、维护窗口或硬性阻断时，向 `trails.log` 追加单行记录。

---

## 4. 受控双盲实证评测

![图 2：SOP.md v0.3 两组受控双盲 A/B 实证评测结果](./docs/assets/sop-memory-graph-comparison.svg)

### 实验 1：传统扁平文件夹 vs. `SOP.md` 第一层结构（$N = 27$ 份真实文档，`257.8 kB`）

两名隔离运行的同模型子代理在完全等价的业务规则集合上独立完成 5 项复合任务（`20` 个精确采分点；全部字节指标统一采用十进制 `kB`）。其中 `SOP.md` 组在第一层规范上**全程未调用任何 Python 脚本、仅靠纯文本阅读协议结构**，用于隔离检验协议本身的纯文本结构增益。

| 评测指标 | 传统扁平文件夹（基线） | `SOP.md` 第一层结构 | 相对变化 |
| :--- | :---: | :---: | :---: |
| 盲测总上下文读取量（`transcript_full`） | `309.1 kB` | **`57.3 kB`** | **`-81.5%`**（精简 5.4×） |
| 5 项任务端到端总耗时 | `118 秒` | **`58 秒`** | **`-50.8%`**（提速 2.0×） |
| 工具调用 / 文件检索次数 | `27 次`（读 23 次） | **`15 次`**（读 13 次） | **`-44.4%`** |
| 跨会话断点恢复载荷 | `28.9 kB` | **`3.2 kB`** | **`-88.8%`** |
| 跨文档活跃规则漂移与冲突数 | `5 处` | **`0 处`** | **`-100%`** |
| 20 项规则准确召回率 | `20 / 20` | **`20 / 20`** | 精度持平 |

### 实验 2：静态 YAML 显式权重 vs. `trails.log` 痕量挥发（跨 185 天 6 代理失忆接力）

6 个同模型独立失忆子代理在 6 个合成通道上连续模拟 `Day 1` $\to$ `Day 12` $\to$ `Day 185` 三阶段接力（涵盖永久封禁、冷却到期、瞬时 502 故障与半年闲置）。该实验评测的是痕量原型脚本（`smell.py`），并直接暴露了轻度摩擦衰减至 `-0.035` 仍卡在 `Inhibited` 的边界问题，进而驱动了 `v0.3.0` 将 `-`（轻度摩擦）与 `x`（硬抑制）显式拆分。

| 三阶段累计指标 | A 组（静态 YAML 显式权重） | B 组（`trails.log` 痕量层） | 相对变化 |
| :--- | :---: | :---: | :---: |
| 累计输出 Token（推理 + 编辑） | `27,048` | **`13,995`** | **`-48.3%`** |
| 文件写入 / 编辑操作次数 | `18 次` | **`5 次`** | **`-72.2%`** |
| 静态站点 `.sop.md` 被改动数 | `5 个文件` | **`0 个文件`** | **`-100%`** |
| 累计写入数据体积 | `14.3 kB` | **`3.3 kB`** | **`-76.9%`** |
| 工具调用次数 / 累计耗时 | `55 次` / `153 秒` | **`43 次`** / **`121 秒`** | **`-21.8%` / `-20.9%`** |
| 工具返回读取总字节数 *（反向指标披露）* | `50.6 kB` | `54.8 kB` | `+8.3%` *（沙盒内重读 `smell.py`）* |
| 185 天闲置与旧封禁处理 | 冻结于 `0.72`，依赖人工/心算日期 | 读取时确定性指数衰减 | 零漂移 |

> **效度威胁与适用边界说明**：实验 1 基于单一真实多项目语料（$N=27$ 份文档）与单一模型族完成；实验 2 采用受控的 6 通道时间推演模拟而非长达 6 个月的真实自然时间纵向实验，且实验沙盒中放置了 4.6 kB 的 `smell.py` 源码文件（导致 3 个失忆代理重复读取并产生 `+8.3%` 读取微增；内置进外部 `sop_cli.py` 后该额外读取即消除）。上述数据应理解为结构性上下文与写入开销下降的受控证据，而非跨所有模型与领域的普适上界。

---

## 5. 最小规范示例与零依赖 CLI 参考

```yaml
# sop-workspace.yaml
workspace_version: "0.3"
name: "cross-domain-memory-network-demo"
# 可选：按需惰性继承上级中枢：
# extends: ["../shared-hub/sop-workspace.yaml"]
env:
  hash_algorithm: "sha256"
mounts:
  finance: "../financial-reconciliation"
  release: "../release-governance"
registry:
  shared/integrity-audit: "shared/integrity-audit.sop.md"
  shared/change-digest: "shared/change-digest.sop.md"
masters:
  - "masters/software-release.sop.md"
  - "masters/financial-close.sop.md"
trails_file: "trails.log"
```

```markdown
---
sop_version: "0.3"
id: network-financial-close
kind: master
title: Monthly Financial Close Flow
triggers: [finance, close, ledger, reconciliation]
gate: checkpoint
state_file: ../runs/{run_id}/run.yaml
inputs: [ledger_files, ledger_summary]
outputs: [integrity_receipt, run_digest_md]
units:
  - use: sop://shared/integrity-audit
    bind:
      source_manifest: ledger_files
  - use: sop://shared/change-digest
    bind:
      upstream_summary: ledger_summary
---
```

### 零依赖参考 CLI（PyPI `sop-md` / `scripts/sop_cli.py`，仅用 Python 3 标准库）

> 以下所有命令均可通过 `uvx sop-md <command>`（或 `pip install sop-md` 后执行 `sop-md <command>`）与 `python3 scripts/sop_cli.py <command>` 等价调用。

```bash
# 1. 校验全部 SOP 契约、引用链接与 RFC 2119 结构约束
python3 scripts/sop_cli.py validate examples/

# 2. 静态图谱检验：DAG 无环检测、bind 数据流契约、挂载路径与 env 单点防漂移
python3 scripts/sop_cli.py validate-graph examples/multi-project-network/sop-workspace.yaml

# 3. 意图驱动稀疏激活 + 自动回挂未完结 run.yaml + 实时痕量嗅探
python3 scripts/sop_cli.py activate examples/multi-project-network/sop-workspace.yaml --query "software release"

# 4. 读取期半衰期嗅探或原子追加单行 5 符号足迹（支持 --until 冷却与 --req 前置条件门控）
python3 scripts/sop_cli.py smell examples/multi-project-network/sop-workspace.yaml
python3 scripts/sop_cli.py trail examples/multi-project-network/sop-workspace.yaml + release-mirror-a "Canary verified"
python3 scripts/sop_cli.py trail examples/multi-project-network/sop-workspace.yaml "~" registry-x "Cooldown" --until 2026-06-01 --req "age>=30d"

# 5. 查询共享节点影响半径与导出 Mermaid 拓扑图
python3 scripts/sop_cli.py impact examples/multi-project-network/sop-workspace.yaml shared/privacy-sanitize
python3 scripts/sop_cli.py graph examples/multi-project-network/sop-workspace.yaml

# 6. 提交前隐私脱敏审计（拦截本机路径、密钥、内部 Profile 与私人邮箱）
python3 scripts/sop_cli.py sanitize .
```

### 一行接入 GitHub Actions CI（`action.yml`）

在任意仓库的 PR 流水线中零依赖自动运行契约校验、图谱体检与隐私脱敏扫描：

```yaml
- uses: hooosberg/SOP.md@v0.3.2
  with:
    path: "."
    workspace: "sop-workspace.yaml" # 可选
    sanitize: "true"
```

### 跨领域参考范例（`examples/`）
- [`examples/multi-project-network/`](./examples/multi-project-network/) — 跨领域多项目程序性记忆网络（含共享节点、`bind:`、`@mounts`、`run.yaml` 与 `trails.log`）。
- [`examples/financial-reconciliation/`](./examples/financial-reconciliation/) — 确定性三方财务对账与财务负责人终审门控。
- [`examples/release-governance/`](./examples/release-governance/) — 软件构建核验、灰度健康检查、回滚不变量与发版审批。
- [`examples/information-syndication/`](./examples/information-syndication/) — 多端点预填分发、异步回执回填与共享资源互斥。

---

## 6. 调用机制、文档存储与经验生命周期

与“按名称显式调用单一能力”的 `SKILL.md` 不同，`SOP.md` 管理的是跨会话、分散且多步骤的流程。在实际部署中，最核心的两个实操问题是：**AI 应在何时调用 `SOP.md`？**以及**文档和试错踩出来的操作要点应该怎么存？**

### 6.1 条件式隐性触发（零侵入杂活，按需自动唤醒）

**不应**在每次简单问答（例如改一行代码、问一个语法问题）时都扫描 SOP 图谱。`SOP.md` 推荐采用 **「1 个总管型 Meta-Skill（[`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md)）+ 5 行条件触发规则」**，将下方简短指令放入全局或仓库级规则文件（`AGENTS.md` / `CLAUDE.md` / `GEMINI.md` / `.cursorrules`）：

```markdown
<!-- 适用于 AGENTS.md / CLAUDE.md / GEMINI.md 的最小条件触发钩子 -->
- 仅当任务命中以下三类信号之一时，自动调用 `sop-runner`：
  (1) 多步骤或重复性流程（发版、多端点分发、对账、审计等）；
  (2) 需要接续跨会话未完结进度（自动读取 `runs/*/run.yaml`）；
  (3) 触达存在历史红线或频率限制的外部目标（先嗅探 `trails.log`）。
- 一次性零碎问答绝不触发 SOP 扫描，避免额外 Token 开销。
- 某次操作经历 >= 2 轮试错才走通时，结束前主动询问用户是否将可复用门道沉淀至 `Field Notes` 或 `trails.log`。
```

日常交互中用户只需说自然语言（例如*“接着上次的发版继续”*、*“把这批内容按流程分发”*），AI 即可自动完成意图稀疏激活、断点续跑与痕量避坑，无需记忆文件名或 CLI 参数；需要强制检查时也可显式提出*“嗅探当前路由状态”*、*“把教训反哺到 Field Notes”* 或 *“体检图谱”*。

### 6.2 两级存储拓扑与按寿命分层的经验管理

`SOP.md` 不强制将所有文档搬进单一黑盒目录，采用**就近存放 + 按需挂载**：
- **项目私有流程**：直接保存在各自项目仓库中，随项目版本迭代与归档；
- **跨项目共用护栏与全局 `trails.log`**：存放于可选的上级中枢目录，子项目通过 `extends:` 惰性继承（全局 `trails.log` 仅记跨项目共用的通道/工具/环境路由信号；单项目发版流水留各自项目 `runs/`）；
- **历史存量文件夹**：原地不动，通过 `mounts:` 挂逻辑别名引用，仅在真实用到或更新时按需渐进迁移。

针对工程发版、跨系统集成、数据核验或网页操作等复杂任务中“试过才知道的暗坑”，为避免文档越攒越乱，所有知识按**保质期**严格分流进四类载体：

| 知识寿命层级 | 跨领域典型示例（发版 / API / 数据 / 网页） | 存储位置 | 演进与代谢规则 |
| :--- | :--- | :--- | :--- |
| **稳定契约骨架** | 目标入口、输入输出契约、`human_signoff` 人工确认门控 | 对应节点 `.sop.md` 正文 | 极少改动；只存该节点独有约束，严禁跨文件重复抄写 |
| **长期试错门道** | “ARM64 构建节点升级基础镜像后需 `--no-cache`”、“外部接口拒收原始 SVG，需导出 2× PNG” | 节点底部 `## Field Notes`（标注 `[verified: YYYY-MM]`） | 单节点软上限 $\le 12$ 条；超限时合并成熟规则进正文并淘汰失效老坑；跨项目共性坑写入 `shared/` 共享节点 |
| **单次运行断点** | “5 个批次阶段已核验 3 个，最终放行等待 `human_signoff`” | `runs/<run_id>/run.yaml` | 仅服务当次批次，完结后移入 `runs/archive/YYYY-QN/`（热扫描自动跳过） |
| **时变外部状态** | 废弃/合规锁定端点（`x`）、冷却与前置条件门控（`~ until:T req:<cond>`）、单次 502/超时抖动（`!`） | 通过 `sop_cli.py trail` 向 `trails.log` 原子追加 1 行 | 读取期按半衰期挥发并内置 `[TRAIL-LINT]` 格式体检；软上限 `150` 条，通过文件头自压缩契约折叠归档至 `archive/trails-YYYY.log` |

### 6.3 长期防膨胀与“文件头自压缩”机制（拒绝过度工程化）

任何长期运行的日志都会面临“用了一年越来越长、AI 读取变慢变乱”的问题。`SOP.md` 不引入后台守护进程或重型压缩引擎，而是借鉴 **热索引行数红线 + 按类型精准裁剪** 的极简思路，直接利用记录中天然自带的权重与频率信号，把规则写在文件头、把判断交给 AI：

- **`runs/` 冷热物理隔离**：热目录 `runs/` 只保留未完工的活跃批次；已完工批次移入 `runs/archive/YYYY-QN/`，`sop_cli.py activate` 自动跳过 `archive/`，确保多年后断点续跑依然是 $O(1)$。
- **`trails.log` 文件头自压缩（软上限 `150` 条）**：文件最顶部自带 3 行 `# Compaction Policy` 契约；当有效条目超过 `150` 条（或热 `runs/` 堆积 $\ge 10$ 个已完工批次）时，`sop_cli.py` 只打印温和的 `[Compaction Hint]` 哨兵提醒（不偷偷改写文件）。智能体按头部规则即可将旧行归档至只存不读的 `archive/trails-YYYY.log`——直剪过期 `~` 与超过 `30` 天的 `!`，按使用频率折叠重复 `+`/`-`，**并强制保留所有生效的 `x` 硬抑制负向记忆**。
- **中枢薄目录原则**：`sop-workspace.yaml` 严禁写流水日志，只做薄路由索引；共享节点 `Field Notes` 维持 $\le 12$ 条软上限。

---

## 7. 理论渊源与参考文献

1. **Tulving, E. (1972).** *Episodic and semantic memory.* In E. Tulving & W. Donaldson (Eds.), *Organization of Memory* (pp. 381–403). Academic Press.（提出情景记忆与语义记忆的区分）
2. **Cohen, N. J., & Squire, L. R. (1980).** *Preserved learning and retention of pattern-analyzing skill in amnesia: Dissociation of knowing how and knowing that.* Science, 210(4466), 207–210.（确立陈述性记忆与程序性记忆“knowing how”的分离）
3. **Squire, L. R. (2004).** *Memory systems of the brain: A brief history and current perspective.* Neurobiology of Learning and Memory, 82(3), 171–177.
4. **Grassé, P.-P. (1959).** *La reconstruction du nid et les coordinations interindividuelles chez Bellicositermes natalensis et Cubitermes sp. La théorie de la stigmergie.* Insectes Sociaux, 6(1), 41–80.
5. **Tero, A., Takagi, S., Saigusa, T., Ito, K., Bebber, D. P., Fricker, M. D., Yumiki, K., Kobayashi, R., & Nakagaki, T. (2010).** *Rules for Biologically Inspired Adaptive Network Design.* Science, 327(5964), 439–442.
6. **Robinson, E. J. H., Jackson, D. E., Holcombe, M., & Ratnieks, F. L. W. (2005).** *Insect communication: 'No entry' signal in ant foraging.* Nature, 438(7067), 442.
7. **Bradner, S. (1997).** *Key words for use in RFCs to Indicate Requirement Levels.* IETF RFC 2119.

### 引用格式（BibTeX）

```bibtex
@software{hu2026sopmd,
  author       = {Hu, Yuanbo},
  title        = {SOP.md: An Open Plain-Text Specification for Stateful Information Flows, Procedural Memory Graphs, and Stigmergic Trail Routing Across AI Agents},
  version      = {0.3.2},
  year         = {2026},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24857581},
  url          = {https://github.com/hooosberg/SOP.md}
}
```

---

## 生态导航与相关链接

| 入口 | 地址 |
| :--- | :--- |
| **技术白皮书独立页** | https://hooosberg.com/sop/ |
| **工作室产品页与全系项目** | https://hooosberg.com/apps/sop-md/ · https://hooosberg.com/apps/ |
| **参考执行端之一 — 浏览器 MCP（`AgentLimb`）** | https://agentlimb.com/ · https://github.com/hooosberg/AgentLimb |
| **PyPI 零依赖 CLI（`sop-md`）** | https://pypi.org/project/sop-md/ |
| **GitHub Marketplace 官方 Action** | https://github.com/marketplace/actions/sop-md-validator-sanitizer |
| **Agent Skills 注册表（`skills.sh`）** | https://skills.sh/hooosberg/sop.md/sop-runner |
| **权威索引收录（`Awesome-Agent-Memory`）** | https://github.com/TeleAI-UAGI/Awesome-Agent-Memory |
| **学术永久归档（CERN Zenodo Concept DOI）** | https://doi.org/10.5281/zenodo.24857581 |
| **永久源码归档（Software Heritage / UNESCO-INRIA）** | https://archive.softwareheritage.org/browse/origin/directory/?origin_url=https://github.com/hooosberg/SOP.md |

## 开源协议

- **标准规范、Schema、模板与范例**：[CC BY 4.0](./LICENSE-SPEC)（发起人：Yuanbo Hu / [@Hooosberg](https://hooosberg.com)）
- **参考校验 CLI、智能体技能与 GitHub Action（`scripts/`、`skills/`、`action.yml` 及 PyPI `sop-md`）**：[Apache License 2.0](./LICENSE-CODE)
