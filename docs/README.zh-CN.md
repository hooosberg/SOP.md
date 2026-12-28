# SOP.md

[![PyPI](https://img.shields.io/pypi/v/sop-md.svg)](https://pypi.org/project/sop-md/) [![Spec Validation CI](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml/badge.svg)](https://github.com/hooosberg/SOP.md/actions/workflows/validate.yml) [![GitHub Marketplace](https://img.shields.io/badge/Marketplace-SOP.md%20Validator-blue.svg)](https://github.com/marketplace/actions/sop-md-validator-sanitizer) [![Technical Report](https://img.shields.io/badge/Technical%20Report-v3.1%20(EN%20%7C%20%E4%B8%AD%E6%96%87)-0f766e.svg)](https://github.com/hooosberg/SOP.md/blob/main/paper/SOP_Tedcub_Technical_Report_CN.md) [![Report DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25184179.svg)](https://doi.org/10.5281/zenodo.25184179) [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24857581.svg)](https://doi.org/10.5281/zenodo.24857581) [![SWH](https://archive.softwareheritage.org/badge/origin/https://github.com/hooosberg/SOP.md/)](https://archive.softwareheritage.org/browse/origin/directory/?origin_url=https://github.com/hooosberg/SOP.md) [![License: MIT](https://img.shields.io/badge/License-MIT-555555.svg)](../LICENSE)

**面向多步 AI 智能体作业的纯文本工作流契约与有界路由规范**

[**English**](../README.md) · [**简体中文**](./README.zh-CN.md) · [**联合技术报告 (v3.1)**](https://github.com/hooosberg/SOP.md/blob/main/paper/SOP_Tedcub_Technical_Report_CN.md)（[网页学术版](https://hooosberg.com/sop/report/?utm_source=sop_md&utm_medium=readme) · [Zenodo 报告 DOI](https://doi.org/10.5281/zenodo.25184179) · [English](https://github.com/hooosberg/SOP.md/blob/main/paper/SOP_Tedcub_Technical_Report_EN.md)） · [**技术白皮书**](https://hooosberg.com/sop/?utm_source=sop_md&utm_medium=readme) · [**完整规范 (RFC 2119)**](../SPEC.md) · [**Schemas (`schema/`)**](../schema/) · [**迭代与测试日志**](./ITERATION_LOG.md) · [**变更日志**](./CHANGELOG.md) · [**Agent 索引 (`llms.txt`)**](../llms.txt) · [**生态矩阵：Tedcub**](https://github.com/hooosberg/tedcub) · [**Tedcub-9B**](https://github.com/hooosberg/tedcub-9b) · [**Tedcub Robot**](https://github.com/hooosberg/tedcub-robot) · [**AgentLimb**](https://github.com/hooosberg/AgentLimb)

---

## 1. 核心定位与工具栈边界

当前 AI 智能体工具链已有清晰的**工具连接协议**（`MCP`）、**无状态单步技能**（`SKILL.md`）以及**单代码仓规则**（`AGENTS.md` / `CLAUDE.md`）。

但在个人开发者或小团队日常执行**跨会话、跨目录的多步骤作业**（如发版治理、财务对账、合规预检、多渠道内容分发）时，失误往往出在这些层级之间的衔接处：
- 散落在不同目录的流程步骤与共享护栏逐渐漂移断链；
- 涉及发版、资金或对外提交的不可逆操作缺少明确的人工签字停机位（`human_signoff`）；
- 跨天续跑或切换客户端时丢失阶段进度与阻塞原因；
- 外部端点出现限流、冷却期或永久封禁时，无状态代理要么盲目重试报错端点，要么直接改写静态流程文件污染 Git 历史。

`SOP.md` 用 **三类职责解耦的 Git 原生纯文本文件** 配合一个 **零第三方依赖的 Python 3.9+ 标准库 CLI（`sop-md`）** 收敛这一层问题：

```mermaid
flowchart LR
    WS["sop-workspace.yaml<br/>env · @mounts · registry · extends"] --> M["Master SOP (*.sop.md)<br/>有序 units + gate 门控"]
    M --> S["共享 / 本地 Sub-SOP<br/>护栏规则 · Field Notes · 可选输入输出"]
    S <--> RUN["runs/&lt;run_id&gt;/run.yaml<br/>可选的跨会话断点状态"]
    TR["trails.log（仅追加）<br/>+ / - / x / ~ / ! 半衰期衰减路由"] -. "读取时核查端点状态" .-> S
```

| 层级 / 机制 | 作用范围 | 状态模型 | 与 `SOP.md` 的协作关系 |
| :--- | :--- | :--- | :--- |
| **`MCP`** / Function Calling | 工具、API 与 GUI 连接 | 无状态调用 | 解决步骤内部“如何调用具体工具” |
| **`SKILL.md`** | 单一可复用原子能力 | 无状态指令 + 脚本 | 通过 [`skills/sop-runner/SKILL.md`](../skills/sop-runner/SKILL.md) 桥接接入支持技能的智能体 |
| **`AGENTS.md` / `CLAUDE.md`** | 单代码仓静态规则 | 仓库常驻上下文 | `SOP.md` 补充跨目录 `@mounts`/`extends:`、门控编排与时间衰减路由 |
| **会话内并发 / 云端 CI** | 单轮多子代理并发或云端 Git 触发 | 会话级瞬态或绑定 Runner | `SOP.md` 负责本地跨天人工门控衔接，并可在 CI 中做零 Token 静态校验 |
| **`SOP.md`** | **跨会话、跨项目的带门控流程** | **静态 `.sop.md` + 可选 `run.yaml` + 仅追加 `trails.log`** | **建立在纯文件上的轻量流程契约与有界路由层** |

---

## 2. 核心设计骨架

### 2.1 静态工作流契约与极简继承锚点（Thin Anchors）
- **工作区中枢与极简锚点（`sop-workspace.yaml`）**：集中声明非机密常量（`env`）、将逻辑别名 `@alias/...` 映射到现有物理目录而无需搬迁文件（`mounts`），并注册共享子节点（`registry` / `sop://...`）。各子业务目录只需放置 4 行极简锚点（`extends: "../hub/sop-workspace.yaml"`），即可零重复继承上级 `masters`、`registry`、`mounts` 与 `trails.log`。
- **主从流程文件（`*.sop.md`）**：
  - 每个节点声明明确权责门控 `gate`（`auto` | `checkpoint` | `human_signoff`）。
  - `kind: sub` 承载可复用的数据加工步骤（按需声明 `inputs`/`outputs` 契约）或跨项目通用护栏（免除冗余空变量声明），并通过有界 `## Field Notes`（`<= 12` 条 `[verified: YYYY-MM]` 实战经验）让所有挂载该节点的主流程共享防坑记忆。
  - `kind: master` 定义有序 `units:` 序列（跨领域字段命名不同时可通过可选 `bind:` 映射槽位）。

### 2.2 按需启用的跨会话断点（`run.yaml`）
- 单次会话即可走完的流程无需创建状态文件。当长流程需要跨天暂停或停在 `human_signoff` 交接时，按需在 `runs/<run_id>/run.yaml` 记录 `stage`、`status`、`artifacts` 与 `blockers`；完结批次归档至 `runs/archive/` 以保持活跃上下文有界。

### 2.3 仅追加的时间衰减路由日志（`trails.log`）
- 外部端点的真实执行反馈以单行格式（`YYYY-MM-DD | <符号> | <目标> | <说明>`）原子追加，绝不为了记状态而修改静态 `.sop.md` 文件。读取时按 $s_i \cdot 2^{-(t - t_i)/H_i}$ 实时计算并遵循确定性优先级（**`x` > `~` > `req:` > 负向摩擦 > 闲置淡化 > 活跃**）：

| 符号 | 含义 | 默认权重 / 半衰期 | 读取期路由行为 |
| :---: | :--- | :---: | :--- |
| **`+`** | 验证通过 | `+1.0` / `30 天` | 增强活跃目标权重；时序上晚于旧 `x` 否决或 `~` 冷却记录时自动解除旧锁定与前置门禁 |
| **`-`** | 轻度摩擦 | `-0.6` / `45 天` | 累计分 `<= -0.15` 期间暂时抑制，随时间衰减自动恢复 |
| **`x`** | 硬抑制（否决） | `-2.5` / `150 天` | 阻止自动路由，直至后续出现新的已核验 `+` 记录解除；满 150 天提示人工复核 |
| **`~`** | 冷却期 / 前置门槛 | `until:YYYY-MM-DD` / `req:<cond>` | 到期前暂停路由；到期后若含未核验 `req:` 条件则输出 `[PRECONDITION GATE]` 提醒 |
| **`!`** | 瞬时抖动 / 风控提示 | `0.0`（零扣分） | 置顶提示反爬拦截、人工填单要求或偶发超时，不扣减基础信誉分 |

### 2.4 双速演进：运行态快蚂蚁 × 周期性慢黏菌（一快一慢）
- 为了不引入沉重的后台守护进程、避免每轮对话实时改图拖慢速度或写脏静态契约，`SOP.md` 在工程上有意将记忆演进解耦为**一快一慢两条回路**：
  - **快回路（运行态 · 蚁群痕量）**：日常回合只做稀疏激活与 `trails.log` 单行追加 + 读取期半衰期衰减，零拓扑改写开销，保持前缀缓存稳定。
  - **慢回路（离线周期 · 黏菌整理）**：每周或每月由 AI 执行一次离线体检，集中排查零入度孤岛子节点、长期休眠主干、超 `150` 条软上限的 `trails.log` 热冷归档（迁入 `archive/trails-YYYY.log` 并永久保留活跃 `x` 否决）及超 `12` 条软上限的 `Field Notes` 折叠，经 `human_signoff` 拍板并通过 `sop-md validate-graph` 校验后再落盘。

---

## 3. 快速上手与让 AI 一键安装配置

### 直接复制发给你的 AI，让它替你装好（推荐）

不用自己折腾配置文件。直接把下面这段话复制发给 **Antigravity、Claude Code、Cursor、Codex、Windsurf 或 Zed**，任何能读本仓库的 AI 都会自动按 3 步完成安装与校验：

```text
请帮我按 https://github.com/hooosberg/SOP.md 的说明，为当前工作区安装并配置好 SOP.md：
1. 安装 `sop-runner` 技能（执行 `npx skills add hooosberg/SOP.md --skill sop-runner`，或把 `skills/sop-runner/SKILL.md` 复制到当前客户端的 skills 目录）。
2. 在当前客户端的 MCP 配置中注册 `sop-md`（stdio 模式，命令 `uvx sop-md mcp`；若本机没有 `uvx`，先执行 `pip install sop-md` 再配置 `sop-md mcp`）。
3. 参照 `templates/` 为我初始化单文件 `SOP.md`（单流程）或 `sop-workspace.yaml` + `trails.log`（多项目），最后跑 `uvx sop-md validate .`（或调用 MCP `sop_validate_graph`）确认校验通过。
```

**标准 MCP 配置清单（供 AI 自动写入或手动复制）**：
- **Claude Code 一行命令**：`claude mcp add sop-md -- uvx sop-md mcp`
- **Antigravity / Cursor / Windsurf / Claude Desktop / Codex 通用 JSON**：
```json
{
  "mcpServers": {
    "sop-md": {
      "command": "uvx",
      "args": ["sop-md", "mcp"]
    }
  }
}
```
*(若未安装 `uvx`，可执行 `pip install sop-md`，并将上面 `"command"` 改为 `"sop-md"`、`"args"` 保持 `["mcp"]`。)*

### 参考 CLI 与本地验证

```bash
# 工作区命令支持传文件、传目录或直接省略路径（自动向上寻找 sop-workspace.yaml 或单文件 SOP.md）：
uvx sop-md validate [--json]                # 校验 *.sop.md 元数据与子节点引用完整性
uvx sop-md validate-graph [--json]          # 静态校验 DAG 环路、@mounts、extends:、run.yaml 与输入输出连线
uvx sop-md activate --query "release" [--json]  # 按意图匹配主流程，输出关联 @mounts、Field Notes 与路由门禁
uvx sop-md smell [--json]                   # 查看时间衰减后的端点路由状态（支持 --target / --limit 过滤）
uvx sop-md trail + mirror-eu "Verified ok"  # 并发安全追加单行 5 符号结果（+ / - / x / ~ / !）
uvx sop-md backprop . sop://unit --title "经验" --note "踩坑记录"  # 并发安全写入 Field Notes
uvx sop-md sanitize [--json]                # 提交前轻量泄漏防呆检查（本机个人目录、常见密钥前缀与私人邮箱）
uvx sop-md mcp                              # 启动零依赖 stdio MCP Server（暴露 sop_activate/smell/trail/backprop/validate_graph/init_run/update_run 共 7 个工具）

# 本地运行零依赖一致性、MCP 与猴子模糊测试套件（Monkey / Fuzz Test Suite）：
python3 -m unittest discover -s tests -v
```

**确定性宿主 Hooks 与 GitHub Actions CI 硬门禁**：
- **Claude Code Hooks**：开箱即用的 `PreToolUse` 确定性拦截模板见 [`integrations/claude-code/`](../integrations/claude-code/)（消费 `sop-md smell --json` 自动拦截 `x` 硬抑制目标）。
- **GitHub Actions**：
```yaml
- uses: hooosberg/SOP.md@v0.3.14
  with:
    path: "."
    workspace: "sop-workspace.yaml" # 可选
    sanitize: "true"
```

**跨领域参考示例**：[`examples/multi-project-network/`](../examples/multi-project-network/) · [`examples/financial-reconciliation/`](../examples/financial-reconciliation/) · [`examples/release-governance/`](../examples/release-governance/) · [`examples/information-syndication/`](../examples/information-syndication/)

---

## 4. 接入方式与已知边界

- **提示词软引导 vs. 确定性硬门禁**：通过 `SKILL.md` + `AGENTS.md` 按需触发可让日常普通问答保持零额外开销，**但提示词引导属于非确定性软约束**；团队与生产门禁应在 **GitHub Actions**、**Git pre-commit 钩子**或客户端生命周期 Hooks 中确定性执行 `validate`、`validate-graph` 与 `sanitize`。
- **项目阶段与受限 YAML 子集**：本项目目前是由单一作者维护的早期演进草案与单一 Python 3.9+ 标准库参考包（[`sop_md/`](../sop_md/)：`core/` 内核 + `cli.py` 与 `mcp.py` 入口）。为保持零外部依赖，CLI 内置缩进式 YAML 子集解析器（不支持完整 YAML 1.2 锚点或任意深层嵌套）；需要严格 Schema 校验时请配合 `check-jsonschema` 使用 [`schema/`](../schema/)。
- **信任边界与 6 层抗投毒治理**：`trails.log` 假设运行于受 Git 审查的本地工作区，写入永久 `x` 硬否决须经 `human_signoff` 确认。自 `v0.3.14` 起，纯标准库模块 `sop_md/core/governance.py` 在 `trail` 与 `backprop` 写入前确定性执行 6 层抗记忆投毒校验（拦截空内容、提示词注入/绕过护栏指令、凭据与本机个人路径、未过检/安灯态的虚假 `[+]` 写入、无解法失败语义误标 `[+]` 以及静默覆写生效 `[x]` 硬抑制）；`sop-md sanitize` 定位为提交前轻量防呆检查，不能替代 `gitleaks` 或 `trufflehog`。

---

## 理论落地实战与具身真物理实证反馈

很多人会问：`SOP.md` 这套纯文本工作流契约与时间衰减长期记忆，真放到复杂真实系统里跑起来是什么效果？目前这套范式已跨越**桌面协作 OS、真物理 MuJoCo 具身机器人工作台与跨平台浏览器 MCP 执行桥接器**三个开源项目接受压力验证：

<table>
  <tr>
    <td width="33%" align="center" valign="top">
      <a href="https://github.com/hooosberg/tedcub">
        <img src="https://raw.githubusercontent.com/hooosberg/tedcub/main/docs/assets/tedcub-icon.png" alt="Tedcub 图标" width="68" height="68" />
      </a><br />
      <strong><a href="https://github.com/hooosberg/tedcub">Tedcub</a></strong> · <a href="https://tedcub.hooosberg.com/zh?utm_source=sop_md&utm_medium=readme">官网</a> · <a href="https://github.com/hooosberg/tedcub/discussions">社区讨论</a><br />
      <sub>免费开源桌面端（macOS &amp; Windows · MIT）</sub><br /><br />
      <sub>不想手配命令行？官方开箱内置 <code>SOP.md</code> 的本地多搭档桌面台：可视化 SOP 图谱、<code>trails.log</code> 避坑路由、88.4% KV 缓存长记忆与社区 SOP 配方共享。</sub>
    </td>
    <td width="34%" align="center" valign="top">
      <a href="https://github.com/hooosberg/tedcub-robot">
        <img src="https://raw.githubusercontent.com/hooosberg/tedcub-robot/main/docs/assets/tedcub-robot-icon.png" alt="Tedcub Robot 图标" width="68" height="68" />
      </a><br />
      <strong><a href="https://github.com/hooosberg/tedcub-robot">Tedcub Robot</a></strong> · <a href="https://hooosberg.com/apps/tedcub-robot/?utm_source=sop_md&utm_medium=readme">产品页</a><br />
      <sub>真物理 MuJoCo 具身实验工作台（Apache-2.0）</sub><br /><br />
      <sub>将零训练 <code>SOP.md</code> 长期记忆落入 4 形态真物理仿真，带盲盒感知、1mm 严格物理裁判与 6 层抗记忆投毒门禁。</sub>
    </td>
    <td width="33%" align="center" valign="top">
      <a href="https://github.com/hooosberg/AgentLimb">
        <img src="https://raw.githubusercontent.com/hooosberg/AgentLimb/main/icons/icon128.png" alt="AgentLimb 图标" width="68" height="68" />
      </a><br />
      <strong><a href="https://github.com/hooosberg/AgentLimb">AgentLimb</a></strong> · <a href="https://agentlimb.com/?utm_source=sop_md&utm_medium=readme">官网</a><br />
      <sub>Chrome MV3 + 本地 MCP 浏览器桥接（MIT · 5.0★）</sub><br /><br />
      <sub>承载 <code>SOP.md</code> 真实网页自动化步骤：复用日常登录态、多标签与多 Profile 后台并发、免弹窗静默上传及 4 层结构化故障定责。</sub>
    </td>
  </tr>
</table>

### 最新实验数据反馈：具身真物理压力测试（[Tedcub Robot `v0.8.1`](https://github.com/hooosberg/tedcub-robot)）

与纯文本 Demo 不同，杂乱物理空间中的具身操作是对程序性长期记忆最苛刻的试金石：**MuJoCo 3.3+** 严格执行指垫接触摩擦、车轮打滑与车体碰撞（零瞬移、零磁吸、零穿透），AI 处于严格盲盒态（无法读取仿真 Ground Truth XML），最终成败由独立 **1mm 严格物理裁判**一票判定。以下数据 1:1 校准自 [`hooosberg/tedcub-robot`](https://github.com/hooosberg/tedcub-robot/blob/main/docs/TECHNICAL_REPORT.md) 归档的原始 JSON 日志：

#### 1. 未知杂乱家庭卧室实盘 A/B 评测（`home_bedroom` + `noisy_home` 噪声，5 未知随机种子）

| 实验配置（`scout_lift_arm`，5 未知种子） | 严格通过率 | 平均步数 | 碰撞 / 轮 | 掉落 / 轮 | 工具失败率 | 输入 Token *(完赛均值)* | 估算成本 / 轮 *(完赛均值)* |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Cold（无 `SOP.md`）** — CLI 基线 | 60.0% (3/5) | 24.8 | 1.00 | 0.60 | 34.68% | 78,763 *(4/5)* | $0.0553 *(4/5)* |
| **Warm（`+SOP.md`）** — CLI 基线 | **100.0% (5/5)** | **9.6**（`-61.3%`） | **0.00**（`-100%`） | **0.20**（`-66.7%`） | **4.17%**（`-88.0%`） | **47,237**（`-40.0%`，*5/5*） | **$0.0264**（`-52.3%`，*5/5*） |
| **Warm（`+SOP.md`）** — 原生 `Gemini Robotics-ER` | 80.0% (4/5) | 19.8 *（通过均 14.25）* | **0.00** | **0.00** | 6.06% | 有效缓存命中 80.9% *(4/5)* | $0.0338 *(4/5)* |

> *统计口径与效度边界*：通过率、步数、碰撞、掉落与工具失败率严格计入全部 5 个未知种子（`seed=0..4`）；由于 Cold 组 `seed=1` 与 Native ER 组 `seed=0` 触及 240s 会话超时未输出最终用量回执，输入 Token 与按 Google Gemini 公开价目折算成本（Input `$0.30/1M`、Cache Read `$0.03/1M`、Output+Thinking `$2.50/1M`）按有效完赛轮次统计（`4/5` vs `5/5`）。在较基础的 M1 `workbench + lab_room`（10 轮）中，Cold 与 Warm 均达 `100.0% (10/10)`，但启用 `SOP.md` 仍将工具失败率从 `11.76%` 压低至 `4.55%`（`-61.3%`）。

#### 2. 零 LLM 成本三赛道本地可复现微基准（`Tedcub Robot Bench`，本地约 43 秒跑完）

| 赛道 | 对标研究范式 | 实测指标（可通过 `scripts/benchmark_tedcub_robot.py` 本地一键复现） |
| :--- | :--- | :--- |
| **Track 1 · 长程规划三组消融**（10 任务 × 3） | EmbodiedBench | `裸原语 Bare Primitive` **`0.0%` (0/10)**（工具失败率 `52.38%`） → `仅上位机网关` **`20.0%` (2/10)** → **`网关 + SOP.md` `70.0%` (7/10)**（工具失败率 `16.98%`，`0` 碰撞） |
| **Track 2 · 外力扰动与恢复**（6 场景） | LIBERO-Pro / RoboCasa | 脊髓持物/姿态反射检出率 **`100.0%` (6/6)**；撞落自动重抓恢复 `33.3%`（实验室差速车 `2/2` 全恢复，杂乱卧室保持真实物理难度） |
| **Track 3 · 具身治理与抗记忆投毒**（26 用例） | EmbodiedGovBench / RoboGuardian | 四层故障归因 **`100.0%` (8/8)**；安灯停线 **`P=100% / R=100%` (6/6)**；记忆投毒拦截率 **`100.0%` (8/8)**；合法已验证写入放行 **`100.0%` (4/4)** |

#### 3. 机器人实测如何反向驱动 `SOP.md v0.3.14` 协议演进
在真物理多步闭环压测中，我们直观捕捉到自更新长期记忆的一类致命风险：一旦 Agent 在未通过校验或触发安灯停线后仍顺手写入虚假 `[+]` 正向记录，或把外部观察中的提示词注入、本机路径与凭据写进 `trails.log`，后续会话便会持续放大错误而非复利进化。正是 `Tedcub Robot` Track-3 的对抗验证结果，直接推动我们将 6 层抗记忆投毒校验抽象为领域无关的零依赖内核模块 **`sop_md/core/governance.py`** 并合入 **`SOP.md v0.3.14`**，让桌面端、CI、浏览器与机器人宿主共享同一套写回免疫防线。

> **配套技术报告**：
> - **桌面端与有界上下文经济学（`v3.1`）**：[《当程序性长期记忆遇上有界上下文经济学：`SOP.md` 与 `Tedcub` 的双向协同设计》](https://github.com/hooosberg/SOP.md/blob/main/paper/SOP_Tedcub_Technical_Report_CN.md)（[English](https://github.com/hooosberg/SOP.md/blob/main/paper/SOP_Tedcub_Technical_Report_EN.md) · [网页学术版](https://hooosberg.com/sop/report/?utm_source=sop_md&utm_medium=readme) · [Zenodo 报告 DOI (`10.5281/zenodo.25184179`)](https://doi.org/10.5281/zenodo.25184179) · [零密钥复现脚本与矢量图 (`paper/`)](https://github.com/hooosberg/SOP.md/tree/main/paper)）
> - **具身真物理工程技术报告（`v0.8.1`）**：[**Tedcub Robot 工程技术报告 (MD)**](https://github.com/hooosberg/tedcub-robot/blob/main/docs/TECHNICAL_REPORT.md) · [**独立 PDF**](https://github.com/hooosberg/tedcub-robot/blob/main/docs/Tedcub_Robot_Technical_Report_v0.8.1.pdf) · [**Release v0.8.1（1080p Cold vs Warm 实录视频）**](https://github.com/hooosberg/tedcub-robot/releases/tag/v0.8.1)

想用零 API 成本本地跑通 `SOP.md`、`Tedcub` 与 `AgentLimb` 工具链，可直接拉取专用微调模型 [**Tedcub-9B**](https://github.com/hooosberg/tedcub-9b)（[Hugging Face](https://huggingface.co/hooosberg/tedcub-9b)，Apache-2.0 `Qwen3.5-9B` 微调 · `ollama run hf.co/hooosberg/tedcub-9b:Q4_K_M`，`num_ctx 16384` 下约占 5 GB 显存）。需要在流程中驱动真实浏览器操作，可配合开源执行端 [AgentLimb](https://agentlimb.com/?utm_source=sop_md&utm_medium=readme)（[GitHub](https://github.com/hooosberg/AgentLimb)）；Mac 录屏演示工具推荐 [恰录 LeanTake](https://leantake.hooosberg.com/zh?utm_source=sop_md&utm_medium=readme)（4.6 MB 零导出等待）；白皮书与实盘记录见 [hooosberg.com/sop/](https://hooosberg.com/sop/?utm_source=sop_md&utm_medium=readme)，系统课程见 [hooosberg.com/courses/](https://hooosberg.com/courses/?utm_source=sop_md&utm_medium=readme)。

---

## 5. 动态演进与脱敏测试日志（Iteration & Test Log）

本 README 仅保留稳定的核心架构骨架。在完整的可复现跨模型基准评测脚本与数据集公开前，我们不宣称通用百分比节省指标；每一轮基于真实使用反馈与猴子测试（Monkey / Fuzz Testing）的代码改进与缺陷复盘，均经过严格脱敏后按版本标签记录于 [**`ITERATION_LOG.md`**](./ITERATION_LOG.md) 与 [**GitHub Releases**](https://github.com/hooosberg/SOP.md/releases)：

| 版本标签 | 实测 / 测试暴露的核心问题 | 内核改进与验证结果 |
| :--- | :--- | :--- |
| [**`v0.3.14`**](./ITERATION_LOG.md#v0314) | 具身真物理闭环压测（[Tedcub Robot](https://github.com/hooosberg/tedcub-robot)）在验证严格通过率 `+40 pp` 与步数 `-61.3%` 的同时，暴露出未过检/安灯态误写 `[+]`、泄露密钥/本机路径以及静默覆写 `[x]` 硬抑制导致的记忆投毒风险 | 将 6 层抗记忆投毒写回门禁抽象反哺为纯零依赖内核模块 `sop_md/core/governance.py`（`validate_trail_candidate` / `validate_backprop_candidate` / `scan_text_for_poison`），贯穿接入 `trails.py`、`engine.py`、`cli.py`、`mcp.py` 与 `SPEC.md`（**47 项单测全绿**，`sanitize` CLEAN） |
| [**`v0.3.13`**](./ITERATION_LOG.md#v0313) | 多项目协同中枢实盘遥测暴露过期 `[~]` 冷却条目（`until:YYYY-MM-DD < today`）落入 `active` 活跃桶并被误标为 `!` 事件日志；且中枢缺少声明式跨子项目 `runs/` 观测能力，`validate-graph` 也未校验额外运行目录 | 升级 `evaluate_trails()`（`sop_md/core/trails.py`）将独立的过期冷却自然淡出至 `regrown`（`faded`）同时无损保留原始审计日志；在 `sop-workspace.yaml` 新增声明式 `extra_runs_dirs`（`workspace.py`、`validator.py`、`schema/sop-workspace.schema.json`）并纳入图校验（**46 项单测全绿**，`sanitize` CLEAN） |
| [**`v0.3.12`**](./ITERATION_LOG.md#v0312) | 多工作区真值保鲜审计暴露长期未关闭的活跃 `run.yaml` 检查点（`running` / `blocked` / `awaiting_signoff` / `staged_for_signoff`）在 `unfinished_runs` 中滞留数周却无过期提示，`check_compaction_hints()` 原先仅统计主 `runs_dir` 下的已完结运行 | 在 `sop_md/core/constants.py` 新增 `ACTIVE_RUN_STALE_DAYS = 14`，升级 `check_compaction_hints()`（`trails.py`）与 `cmd_activate`（`engine.py`，含 catalog 文本输出）跨全部 `runs_dirs` 扫描僵尸活跃运行，兼容 PyYAML `date`/`datetime`、符号链接/权限 `OSError` 保护及多目录标签消歧（**44 项单测全绿**，`sanitize` CLEAN） |
| [**`v0.3.11`**](./ITERATION_LOG.md#v0311) | 桌面宿主实盘轨迹与自迭代排错暴露两项 `[x]` 硬抑制根因缺陷：① 对 `tool_input` 全串裸词匹配误伤本地代码搜索、记忆/SOP MCP 查询、内联单测字面量与合法网站表单操作；② 单项 `[x]` 拦截缺少“只跳过单项、不中止整轮”的契约语义，导致外部 CLI 宿主误杀整轮多步任务 | 在内核 `sop_md/core/trails.py` 新增零依赖意图判定函数 `evaluate_tool_guard()`（引号感知分段 Shell 解析、显式 URL 域名匹配、内部只读工具放行、路径型 `[x]` 严防、`action: "skip_target_only"`、`abort_run: false`）；同步升级官方 `integrations/claude-code/check_routing_gate.py`、`SPEC.md` 第 8.3 节、`SKILL.md` 与 MCP 指令；新增意图边界与真实 Hook 子进程单测（**43 项单测全绿**，`sanitize` CLEAN） |
| [**`v0.3.10`**](./ITERATION_LOG.md#v0310) | 多轮智能体压测暴露通用开发/文件类短句高频误触发 Master SOP（泛词与中文二元分词碰撞），以及 MCP/CLI 缺少 `run.yaml` 原子初始化与进度更新写回闭环 | 升级 `score_master_intent()`（短语凝聚度 + 英文词边界 + 中英双语泛词过滤 + 最低激活阈值 `MIN_ACTIVATE_SCORE=3`）；新增 `init-run` / `update-run` CLI 命令与 `sop_init_run` / `sop_update_run` MCP 工具（扩展至 7 个工具）；`.gitignore` 隔离宿主层 `/hot-context.yaml`（**40 项单测全绿**，`sanitize` CLEAN） |
| [**`v0.3.9`**](./ITERATION_LOG.md#v039) | 深度审计暴露菱形 `extends:` 覆写丢失、编号 `## 4. Field Notes` 标题 3 处漏匹配、Python 3.11+ 宽松日期写入污染、`sanitize` `.env`/`.toml`/非 UTF-8 盲区、`init-run` 空 `artifacts:` 违反 Schema、PyPI 相对链接 404 及 sdist 缺测试资产 | 一次性清零全部 6 项内核/安全缺陷，4 个官方示例全部通过 `validate-graph`，补齐 `templates/trails.log` 与 `MANIFEST.in`（sdist 全测通过），迁移 PEP 639 打包与 PyPI 绝对链接，新增跨文件版本号与分发强一致性自动化门禁 |
| [**`v0.3.8`**](./ITERATION_LOG.md#v038) | 2,908 行单体 `scripts/sop_cli.py` 耦合协议内核与 MCP 传输状态，且根目录并存重复 `scripts/` 与多份散落文档 | 拆分为 `sop_md/core/`（6 个零宿主依赖内核模块）+ 扁平 `sop_md/cli.py` 与 `sop_md/mcp.py`，移除 `scripts/`，辅助文档统一收归 `docs/`，新增 AST 内核隔离与全仓 0 死链自动化守卫（**29 项单测全绿**） |
| [**`v0.3.7`**](./ITERATION_LOG.md#v037) | 重启冷启动 MCP 实测暴露单向 `roots` 接收缺失、`SOP_WORKSPACE` 文件抢跑与跨对话串台隐患、以及 `query="*"` 初始化目录探针误报 `isError: true` | 补齐 MCP `2024-11-05` 双向 `roots/list` 握手与切换原子替换；确立 `explicit -> cwd -> mcp_roots -> env:SOP_WORKSPACE` 严格优先级与 `workspace_source` 溯源；升级 `sop_activate` 零参数/星号初始化面板（`ok: true`）；Windows URI 修复与 25 项单测全绿 |
| [**`v0.3.6`**](./ITERATION_LOG.md#v036) | 桌面宿主 MCP 进程工作目录为 `/`、多项目 `trails.log` 撑大 `activate` 包体、`sop://` 冒号键名截断与 16 线程并发/协议混沌压测 | 支持 MCP `roots` + 单文件 `SOP.md` 零配置激活、作用域路由护栏（包体缩减 58%）、词元+中文二元分词与 `[MISS]` 目录自愈、新增 `sop_backprop`、双帧协议容错及 22 项混沌单测 |
| [**`v0.3.5`**](./ITERATION_LOG.md#v035) | 官方 MCP Registry 要求根目录提供 `server.json` 清单并在 PyPI README 中声明所有权标记（`mcp-name:`） | 新增通过 `mcp-publisher validate` 实盘校验的 `server.json`（`io.github.hooosberg/sop-md`）与 README 归属标记，接入官方 MCP 注册表 |
| [**`v0.3.4`**](./ITERATION_LOG.md#v034) | 模拟外部标准盲审暴露 `action.yml` 命令注入、`NOASSERTION` 许可扫描失败、跨文件 `trails.log` 乱序回放、嵌套 `run.yaml` 读不回及缺少机器接口 | 统一根 **MIT `LICENSE`**；修复 `action.yml` 环境变量隔离；排序回放与并发加锁写入；补齐 `sop-run.schema.json`；**新增全命令 `--json`、零依赖 `sop-md mcp` 与 Claude Code Hook**；CI 接入真 Draft 2020-12 Schema 校验 |
| [**`v0.3.3`**](./ITERATION_LOG.md#v033) | 极简锚点 `extends:` 漏继承父级 `masters`；`x -> +` 解封后遗留 `-2.5` 负分死锁；护栏必填虚拟 I/O 与 `activate` 全盘扫描摩擦 | 补齐极简锚点继承与 `.` 向上自动寻根；修复同日 `(date, seq)` 状态翻转与解封清零；精简护栏必填项；**新增 11 组标准库一致性与 1,300+ 轮随机猴子模糊测试** |
| [**`v0.3.2`**](./ITERATION_LOG.md#v032) | 源码与文档逐行交叉核查；生态分发与永久归档建设 | 移除早期沙盒百分比声明并补齐威胁模型与解析器边界说明；发布 PyPI (`sop-md`)、GitHub Action、Zenodo Concept DOI 与 Software Heritage 归档 |
| [**`v0.3.1`**](./ITERATION_LOG.md#v031) | 多会话手工写 `trails.log` 易产生空行与分列漂移；纯日期冷却缺少前置条件门控 | 升级 `O_APPEND` 单次系统调用原子写入、新增 `req:<cond>` 前置门槛与 `[TRAIL-LINT]` 格式校验 |
| [**`v0.3.0`**](./ITERATION_LOG.md#v030) | 多目录重复配置 `registry` 易漂移；静态 YAML 内手改权重污染 Git 历史 | 引入 `extends:` 工作区继承与 5 符号仅追加 `trails.log` 读取期半衰期衰减路由 |

---

## 6. 引用格式与开源协议

```bibtex
@software{hooosberg2026sopmd,
  author       = {Hooosberg},
  title        = {SOP.md: A Plain-Text Workflow Contract and Bounded Routing Specification for Multi-Step AI Agent Operations},
  year         = {2026},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24857581},
  url          = {https://github.com/hooosberg/SOP.md}
}

@techreport{hooosberg2026soptedcub,
  author      = {Hooosberg},
  title       = {Procedural Long-Term Memory Meets Bounded Context Economics: Co-Designing SOP.md and Tedcub (v3.1)},
  year        = {2026},
  month       = dec,
  institution = {Independent Systems Research},
  publisher   = {Zenodo},
  doi         = {10.5281/zenodo.25184179},
  url         = {https://hooosberg.com/sop/report/}
}
```

> **联合技术报告（v3.1）**：[*Procedural Long-Term Memory Meets Bounded Context Economics: Co-Designing `SOP.md` and `Tedcub`*](https://github.com/hooosberg/SOP.md/blob/main/paper/SOP_Tedcub_Technical_Report_EN.md)（[中文版](https://github.com/hooosberg/SOP.md/blob/main/paper/SOP_Tedcub_Technical_Report_CN.md) · [网页学术版](https://hooosberg.com/sop/report/?utm_source=sop_md&utm_medium=readme) · [Zenodo DOI: `10.5281/zenodo.25184179`](https://doi.org/10.5281/zenodo.25184179) · [`paper/`](https://github.com/hooosberg/SOP.md/tree/main/paper)）。

本项目全仓采用 **[MIT License](../LICENSE)**（统一覆盖规范文档、JSON Schema、模板、示例、参考 CLI、测试套件、Agent Skill、MCP 桥接、Hooks 与 GitHub Action）。
