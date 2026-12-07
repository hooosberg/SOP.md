# SOP.md (`v0.3.2`)

[![PyPI](https://img.shields.io/pypi/v/sop-md.svg)](https://pypi.org/project/sop-md/) [![Spec Validation CI](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml/badge.svg)](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml) [![GitHub Marketplace](https://img.shields.io/badge/Marketplace-SOP.md%20Validator-blue.svg)](https://github.com/marketplace/actions/sop-md-validator-sanitizer) [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24857581.svg)](https://doi.org/10.5281/zenodo.24857581) [![SWH](https://archive.softwareheritage.org/badge/origin/https://github.com/hooosberg/SOP.md/)](https://archive.softwareheritage.org/browse/origin/directory/?origin_url=https://github.com/hooosberg/SOP.md) [![Spec: CC BY 4.0](https://img.shields.io/badge/Spec-CC%20BY%204.0-555555.svg)](./LICENSE-SPEC) [![Code: Apache 2.0](https://img.shields.io/badge/Code-Apache%202.0-555555.svg)](./LICENSE-CODE)

**面向多步 AI 智能体作业的纯文本工作流契约与有界路由规范**

[**English**](./README.md) · [**简体中文**](./README.zh-CN.md) · [**完整规范 (RFC 2119)**](./SPEC.md) · [**Frontmatter Schema**](./schema/sop-frontmatter.schema.json) · [**Workspace Schema**](./schema/sop-workspace.schema.json) · [**治理与安全宪章**](./SAFETY_AND_COMPLIANCE.md) · [**Agent 索引 (`llms.txt`)**](./llms.txt) · [**变更日志**](./CHANGELOG.md)

---

## 为什么需要 `SOP.md`？

当前 AI 智能体工具链已经对**工具调用接口**（`MCP`）、**无状态单步技能**（`SKILL.md`）以及**单代码仓静态规则**（`AGENTS.md` / `CLAUDE.md`）形成了清晰约定。

但在个人开发者或小团队日常跑**跨天、跨会话、跨项目的长链路流程**（如软件发版治理、财务三方对账、合规核验、多渠道内容分发）时，真正容易出事故的往往是这些层级之间的连接处：
- 散落在多个 Markdown 文档中的上下游输入输出产物名悄悄漂移、断链；
- 涉及发版、资金或外部发布的不可逆动作缺少明确的人工签字停机位（`human_signoff`）；
- 隔天续跑或切换不同客户端时，丢失中间产物验收进度与阻塞原因；
- 外部接口遇到限流、维护窗口或永久废弃时，无状态智能体要么盲目重试报错端点，要么直接涂改静态流程文档导致 Git 历史混乱。

`SOP.md`（`v0.3.2`）采用 **Git 原生纯文本（Markdown + 严格受限的 YAML 子集）** 配合一个 **零第三方依赖的 Python 3.8+ 标准库 CLI（`sop-md`）**，将上述问题拆解为干净的两层：

1. **可静态校验的工作流契约与断点状态**：通过 `master` 主流程编排可复用 `sub` 子节点，显式声明 `inputs -> gate -> outputs` 数据流契约（支持 `bind:` 槽位映射）、工作区共享常量与逻辑目录挂载（`sop-workspace.yaml`），以及跨会话断点文件（`runs/<run_id>/run.yaml`）。无需消耗任何大模型 Token，即可在本地或 CI 中完成静态契约验图。
2. **仅追加的时间衰减路由日志（`trails.log`）**：将外部端点的真实执行结果按单行 5 符号格式（`+`、`-`、`x`、`~`、`!`）追加记录，在读取时按预设指数半衰期计算路由状态——既能保留高优先级硬否决记录（`x`）和冷却期/前置条件门控（`~ until:` / `req:`），又无需改动任何静态 `.sop.md` 契约文件。

```mermaid
flowchart LR
    WS["sop-workspace.yaml<br/>env · @mounts · registry · extends"] --> M["Master SOP (*.sop.md)<br/>有序 units + bind: 槽位映射"]
    M --> S["共享 / 本地 Sub-SOP<br/>inputs -> gate -> outputs"]
    S <--> RUN["runs/&lt;run_id&gt;/run.yaml<br/>断点续跑阶段 · 产物 · 阻塞项"]
    TR["trails.log（仅追加）<br/>+ / - / x / ~ / ! 半衰期衰减路由"] -. "读取时核查端点状态" .-> S
```

---

## 1. 在智能体工具栈中的定位与边界

`SOP.md` **不是**后台常驻调度引擎（无守护进程、无数据库，不替代 Airflow 或 Temporal），也**不取代** `MCP`、`SKILL.md` 或 `AGENTS.md`。它位于这些工具之上，是一套任何具备文件读写能力的智能体或 CI 流水线都能直接读取与校验的纯文本契约约定。

| 层级 / 机制 | 作用范围 | 状态与路由模型 | 与 `SOP.md` 的协作关系 |
| :--- | :--- | :--- | :--- |
| **`MCP`** / Function Calling | 工具、API 与 GUI 连接协议 | 无状态请求/响应 | 解决“如何调用工具”；Sub-SOP 执行体按需调用 MCP 工具 |
| **`SKILL.md`**（Agent Skills） | 单一可复用原子技能包 | 无状态渐进指令 + 附属脚本 | `SOP.md` 通过单个桥接技能（[`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md)）运行，将原子技能串联进带门控的多步流程 |
| **`AGENTS.md` / `CLAUDE.md`** | 单代码仓规则与约定 | 仓库常驻上下文 + 扁平备忘 | `SOP.md` 补充了跨项目 `@mounts`/`extends:`、上下游产物验图与结构化 `run.yaml` 交接 |
| **会话内并发编排器**（如子代理 `parallel`/`pipeline` 脚本） | 单次对话内的多代理并发扇出 | 瞬态运行状态，会话结束即销毁 | 适合单轮高并发任务；`SOP.md` 负责**跨天**断点恢复与 `human_signoff` 人工签批暂停 |
| **CI 事件工作流**（如 GitHub Actions / `gh-aw`） | 云端仓库基于 Git/Cron 触发的自动化 | 绑定云端 Runner 执行周期 | `SOP.md` 面向本地跨 CLI/人工/GUI 混合流程，同时可在 CI 中调用 `sop-md` 执行确定性契约校验 |
| **`SOP.md`（`v0.3.2`）** | **跨会话、多项目的带门控作业流程** | **三文件职责分离**：静态 `.sop.md` 契约 + 活跃 `run.yaml` 状态 + 时间衰减 `trails.log` | **建立在纯文本文件上的轻量流程契约与路由状态层** |

---

## 2. 快速上手与最小示例

### 安装方式

```bash
# 方式 A — 直接通过 uvx 从 PyPI 零安装运行校验 CLI（或执行 `pip install sop-md`）
uvx sop-md validate-graph examples/multi-project-network/sop-workspace.yaml

# 方式 B — 通过开放的 skills.sh CLI 将桥接技能安装至主流编码客户端
npx skills add hooosberg/SOP.md --skill sop-runner

# 方式 C — 零包管理器手动复制
# 将 skills/sop-runner/SKILL.md 复制至客户端技能目录（如 .claude/skills/sop-runner/ 或 .agents/skills/sop-runner/）
# 可选：将 scripts/sop_cli.py 放到任意脚本路径（仅需 Python 3.8+ 标准库）
```

### 最小工作区与流程契约

```yaml
# sop-workspace.yaml
workspace_version: "0.3"
name: "ops-workspace-demo"
# 可选：继承上级共享工作区中枢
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

### 参考 CLI 命令（`sop-md` / `scripts/sop_cli.py`）

以下命令均可通过 `uvx sop-md <命令>`、`sop-md <命令>` 或 `python3 scripts/sop_cli.py <命令>` 等价运行：

```bash
# 1. 检查 Frontmatter 必填字段、子节点链接完整性与 RFC 2119 约束关键词
sop-md validate examples/

# 2. 静态图校验：环路检测、bind: 输入输出契约衔接、@mounts 目录与 env 硬编码漂移提醒
sop-md validate-graph examples/multi-project-network/sop-workspace.yaml

# 3. 按自然语言意图匹配 Master 流程，自动提取未完结 run.yaml 与当前端点路由状态
sop-md activate examples/multi-project-network/sop-workspace.yaml --query "software release"

# 4. 查看时间衰减后的端点路由状态，或原子追加单行 5 符号记录
sop-md smell examples/multi-project-network/sop-workspace.yaml
sop-md trail examples/multi-project-network/sop-workspace.yaml + release-mirror-a "Canary verified"
sop-md trail examples/multi-project-network/sop-workspace.yaml "~" registry-x "Rate limit" --until 2026-06-01 --req "age>=30d"

# 5. 查询共享子节点影响的 Master 流程范围，或导出 Mermaid 拓扑图
sop-md impact examples/multi-project-network/sop-workspace.yaml shared/privacy-sanitize
sop-md graph examples/multi-project-network/sop-workspace.yaml

# 6. 轻量提交前泄漏防呆扫描（常见本机个人目录、主流密钥前缀与非示例私人邮箱）
sop-md sanitize .
```

### 接入 GitHub Actions CI（`action.yml`）

在 Pull Request 流水线中确定性校验流程契约、数据流连线与基础信息防泄漏：

```yaml
- uses: hooosberg/SOP.md@v0.3.2
  with:
    path: "."
    workspace: "sop-workspace.yaml" # 可选
    sanitize: "true"
```

### 参考范例（`examples/`）
- [`examples/multi-project-network/`](./examples/multi-project-network/) — 跨领域多项目共享子节点网络（含 `bind:`、`@mounts`、`run.yaml` 与 `trails.log`）。
- [`examples/financial-reconciliation/`](./examples/financial-reconciliation/) — 三方账目核对与 `human_signoff` 财务负责人签批门控。
- [`examples/release-governance/`](./examples/release-governance/) — 构建核验、灰度检查、回滚约束与发版审批。
- [`examples/information-syndication/`](./examples/information-syndication/) — 多端点暂存分发、回执核销与共享资源互斥声明。

---

## 3. 核心机制说明

### 3.1 工作流契约与断点状态（第一层）

- **工作区索引（`sop-workspace.yaml`）**：集中声明非机密环境常量（`env`）、将逻辑别名 `@alias/...` 映射到硬盘现有目录而无需搬迁历史文件夹（`mounts`）、注册跨项目复用的子节点（`registry` / `sop://...`），并支持按需继承上级共享工作区（`extends:`，内置环路检测）。
- **主从契约（`.sop.md`）**：
  - `kind: sub` 声明必填 `inputs`、`outputs`、`gate`（`auto` | `checkpoint` | `human_signoff`）、基于 RFC 2119 关键词的正文规则，以及有界 `## Field Notes` 实战备忘区（标注 `[verified: YYYY-MM]`，软上限 `<= 12` 条），使某一项目踩出的共性边界条件可被挂载该节点的所有主流程复用。
  - `kind: master` 定义有序 `units:` 流水线；当不同项目的上游产物命名不一致时，通过 `bind:` 映射槽位而无需修改共享 Sub-SOP。
  - `sop-md validate-graph` 静态核验每个子节点的 `inputs` 是否均由 Master 初始输入或前序节点 `outputs` 提供、Master 承诺的最终 `outputs` 是否均被产出、是否存在循环依赖，以及较长的 `env` 常量（`>= 8` 字符）是否被重复硬编码在子节点正文中。
- **跨会话断点总线（`runs/<run_id>/run.yaml`）**：结构化记录当前 `sop_id`、`stage`、`status`、已验收 `artifacts` 与 `blockers`。已完结或废弃批次移入 `runs/archive/YYYY-QN/`（构建活跃恢复上下文时自动跳过归档批次，避免历史记录撑大模型上下文）。

### 3.2 时间衰减端点路由日志（`trails.log`，第二层）

为避免智能体频繁打开静态 `.sop.md` 文件手动改写浮点权重，运行期的外部端点反馈通过 `sop-md trail` 向 `trails.log` 原子追加单行记录（`YYYY-MM-DD | <符号> | <目标> | <说明>`）。

*（注：CLI 子命令 `trail` 与 `smell` 借用了“路径足迹随时间挥发”的直观工程隐喻；在底层实现上，`evaluate_trails()` 是基于仅追加日志的确定性指数半衰期信誉计分器。）*

读取时，每条记录按 `s_i * 2^(-(t - t_i) / H_i)` 计算贡献值，参考 CLI 采用以下经验启发式默认参数：

| 符号 | 含义 | 默认权重 (`s_i`) | 半衰期 (`H_i`) | 读取期路由判定行为（`sop-md smell`） |
| :---: | :--- | :---: | :---: | :--- |
| **`+`** | 顺畅执行 | `+1.0` | `30 天` | 增强活跃目标权重；若连续闲置 `>= 90` 天且 `\|score\| < 0.15`，归入淡化待确认状态（`regrown grass`） |
| **`-`** | 轻度操作摩擦 | `-0.6` | `45 天` | 当 `score <= -0.15` 时暂时抑制；随时间衰减越过阈值后自然恢复 |
| **`x`** | 硬抑制（长期否决） | `-2.5` | `150 天` | 最高优先级：阻止自动路由，直至出现更新日期的已验证 `+` 记录覆盖；满 150 天后提示人工复核 |
| **`~`** | 冷却期 / 前置条件（`until:YYYY-MM-DD`，`req:<cond>`） | `0.0`（门控） | 日期 / 条件触发 | 在 `today <= until` 期间暂停路由而不抹除历史 `+` 积累；到期后若含未核验 `req:` 条件，输出 `[PRECONDITION GATE]` 提醒 |
| **`!`** | 瞬时环境抖动（如单次 502/超时） | `0.0` | 仅作审计留痕 | 记录故障发生时间，不扣减目标路由权重 |

状态判定遵循严格的确定性优先级：**`x`（硬抑制）> `~`（活跃冷却期）> `req:`（未核验前置条件）> 近期摩擦（`score <= -0.15`）> 长期闲置淡化（`|score| < 0.15` 且闲置 `>= 90` 天）> 活跃 / 中性**。

### 3.3 三级渐进采用与防膨胀治理

无需一开始就搭建完整工作区，可随复杂度按需升级：
- **Level 0（单流程起步）**：仅需 1 份 `SOP.md` + 1 份 `run.yaml`，无需工作区配置与 `trails.log`。
- **Level 1（多项目共享）**：当多个目录需要共用护栏节点或环境常量时，引入 `sop-workspace.yaml`（及可选 `extends:`）。
- **Level 2（动态端点路由）**：当外部渠道或接口出现限流、维护或封禁差异时，按需启用 `trails.log`。

长期运行中的文件体积控制（无后台守护进程）：
- **按信息寿命分流**：稳定流程规则留 `.sop.md` 正文；长期可复用踩坑点留 `## Field Notes`（`<= 12` 条/节点）；单批次进度留 `run.yaml`（完结归档至 `runs/archive/`）；易变的外部目标状态留 `trails.log`。
- **只读压缩提醒**：`trails.log` 文件头声明了 `150` 条软上限压缩策略。超限（或热目录 `runs/` 堆积 `>= 10` 个已完结批次）时，`sop-md` 仅输出无副作用的 `[Compaction Hint]` 提醒归档旧记录，并强制保留生效中的 `x` 硬否决项。

---

## 4. 客户端接入：提示词软引导 vs. 确定性硬门禁

`SOP.md` 仅依赖 UTF-8 Markdown/YAML 与 Python 3.8+ 标准库，不锁定特定厂商 SDK。在实际工程落地中，建议明确区分**提示词软引导**与**确定性硬校验**：

1. **确定性硬门禁（推荐用于团队协作与 CI）**：
   - 在 **GitHub Actions**（`action.yml`）、**Git pre-commit 钩子**或客户端**生命周期 Hooks**（如 Claude Code 的 `PreToolUse` / `Stop` hooks）中执行 `sop-md validate`、`validate-graph` 与 `sanitize`，不依赖大模型自觉即可强制保证契约完整性与 `trails.log` 格式规范。
   - 在自研 Agent 循环中，可将 `sop-md activate --query "..."` 作为确定性前置步骤，直接将未完结 `run.yaml` 与 `smell` 路由状态拼入上下文。
2. **提示词软引导（日常单轮问答零开销）**：
   - 对于支持 `SKILL.md` 目录约定的本地编码客户端（如 **Google Antigravity**、**Claude Code**、**OpenAI Codex CLI**、**Gemini CLI**、**Cursor**、**OpenCode**、**Zed**、**Windsurf**、**Cline** 等），挂载 [`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md) 并在 `AGENTS.md` / `CLAUDE.md` 中加入简短的条件触发提示，使模型仅在多步流程或断点续跑时加载 SOP（注：提示词引导属于非确定性软约束，关键门禁应结合上述 CI / Hooks）：

```markdown
<!-- 可选：放入 AGENTS.md / CLAUDE.md 的条件触发提示 -->
- 仅在执行多步骤流程（发版、对账、审计、多渠道分发）、恢复 `runs/*/run.yaml` 未完结进度，
  或操作 `trails.log` 记录在案的受限外部端点时，加载 `sop-runner` 技能。
- 普通单轮问答或单文件小修改跳过 SOP 检索。
```

> **实测验证范围**：端到端智能体执行与自动化 CI 校验已在 **Google Antigravity** 与 **GitHub Actions（无头 Python 3）** 中持续实测；其余支持 `SKILL.md` 与本地文件读写的编码客户端为纯文本协议与 CLI 层面的兼容。

---

## 5. 验证现状与进行中的评测

`SOP.md`（`v0.3.2`）目前在作者日常的多项目发版治理、内容分发与合规核查工作流中持续实战使用（Dogfooding）；早期的内部沙盒对照测试直接推动了 `bind:` 槽位解耦以及 `-`（临时摩擦）与 `x`（长期硬否决）的拆分设计。

**关于可复现量化基准（持续构建与统计中）**：面向公开复现的标准化评测套件——包括脱敏开源任务集、针对 `AGENTS.md + Skills` 公平基线的跨模型重复采样对比脚本以及长周期真实运行遥测统计——**目前正在整理构建与持续统计更新中**。在完整的评测脚本与原始数据集随仓开源前，本仓库不宣称通用的百分比性能节省指标。

---

## 6. 适用边界、安全威胁模型与已知限制

- **适用甜蜜点与项目成熟度**：`SOP.md` 专为个人开发者与中小型团队协调“跨天、跨本地仓库、夹杂人工签字确认与外部端点波动”的流程而设计。本项目目前是由**单一作者发起的早期开放规范草案与单一 Python 参考实现（`v0.3.x`）**，尚非多厂商联盟标准；欢迎社区贡献独立语言实现（如 TypeScript / Rust）与一致性测试套件。
- **严格受限的 YAML 子集解析器**：为确保在 Python 3.8+ 标准库下 100% 零外部依赖，`scripts/sop_cli.py` 内置了针对规范字段定制的轻量缩进式 YAML 子集解析器——**不支持**完整的 YAML 1.2 特性（如锚点引用、任意深层嵌套字典、复杂多行块标量或多文档流），且 CLI 本身不直接加载执行 JSON Schema 校验。需要严格 JSON Schema Draft 2020-12 校验的场景，请配合 `check-jsonschema` 等标准校验工具使用仓库内的 [`schema/sop-frontmatter.schema.json`](./schema/sop-frontmatter.schema.json) 与 [`schema/sop-workspace.schema.json`](./schema/sop-workspace.schema.json)。
- **本地信任边界与 `trails.log` 记忆投毒防护**：`trails.log` 与 `Field Notes` 默认运行在受 Git 版本控制与人工审查的本地受信任工作区。当智能体处理**不可信的外部输入**（例如抓取第三方网页或处理外部 PR）时，恶意提示词注入可能试图诱导代理向合法端点写入 `x` 硬否决，或向不可信目标写入 `+` 权重。因此，永久性 `x` 硬否决必须经过 `human_signoff` 人工确认，且团队流水线应像审查代码一样在 Git diff 中审查 `trails.log` 变更。
- **轻量泄漏防呆（`sanitize` 并非专业密钥防火墙）**：`sop-md sanitize` 基于精选正则表达式拦截常见本机个人路径（`/Users/...`、`/home/...`、`C:\Users\...`）、主流密钥前缀（`sk-`、`ghp_`、`AKIA`、私钥头）与非示例私人邮箱，定位是**防止顺手将本机环境信息写进公开 SOP 的提交前卫生检查**，**不能替代** `gitleaks` 或 `trufflehog` 等专业密钥扫描工具。
- **两层数据流静态校验边界**：当前 `validate-graph` 支持对任意深度的 `extends:` 继承链与 `Master -> Master` 引用执行环路检测，但顺序 `bind:` 输入输出数据流校验与 `activate` 上下文展开主要面向标准的两层 `Master -> Sub-SOP` 组合拓扑。

---

## 7. 参考标准、引用格式与开源协议

### 参考规范与互补生态
- **IETF RFC 2119** — Bradner, S. (1997). *Key words for use in RFCs to Indicate Requirement Levels.*
- **JSON Schema Draft 2020-12** — Wright, A., Andrews, H., Hutton, B., & Dennis, G. (2022).
- **Model Context Protocol (`MCP`)** 与 **Agent Skills (`SKILL.md` / `AGENTS.md`)** — 互补的工具连接与原子技能层约定。

### 引用格式（BibTeX）

```bibtex
@software{hooosberg2026sopmd,
  author       = {Hooosberg},
  title        = {SOP.md: A Plain-Text Workflow Contract and Bounded Routing Specification for Multi-Step AI Agent Operations},
  version      = {0.3.2},
  year         = {2026},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24857581},
  url          = {https://github.com/hooosberg/SOP.md}
}
```

### 相关链接
- **PyPI 软件包（`sop-md`）**：https://pypi.org/project/sop-md/
- **GitHub Marketplace Action**：https://github.com/marketplace/actions/sop-md-validator-sanitizer
- **Agent Skills 注册表（`skills.sh`）**：https://skills.sh/hooosberg/sop.md/sop-runner
- **项目文档与概览页**：https://hooosberg.com/sop/
- **永久归档 DOI（Zenodo Concept DOI）**：https://doi.org/10.5281/zenodo.24857581
- **源码永久归档（Software Heritage）**：https://archive.softwareheritage.org/browse/origin/directory/?origin_url=https://github.com/hooosberg/SOP.md
- **精选索引收录**：收录于 [`TeleAI-UAGI/Awesome-Agent-Memory`](https://github.com/TeleAI-UAGI/Awesome-Agent-Memory)
- **浏览器执行端参考搭配**：[`AgentLimb`](https://github.com/hooosberg/AgentLimb)（本地 Chrome MCP 桥接器）

### 开源协议
- **规范文档、Schema、模板与范例**：[CC BY 4.0](./LICENSE-SPEC)（发起人：`Hooosberg` / `湖森堡`，[@hooosberg](https://hooosberg.com)）。
- **参考 CLI、智能体技能与 GitHub Action（`scripts/`、`skills/`、`action.yml` 及 PyPI `sop-md`）**：[Apache License 2.0](./LICENSE-CODE)。
