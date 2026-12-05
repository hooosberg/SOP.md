# SOP.md

面向 **结构化信息流动（Information Flow）**、**松耦合主从流程契约** 与 **本地隐性知识沉淀** 的跨领域纯文本开源规范。

[**English**](./README.md) · [**简体中文**](./README.zh-CN.md) · [**标准规范 (SPEC)**](./SPEC.md) · [**JSON Schema**](./schema/sop-frontmatter.schema.json) · [**治理与安全宪章**](./SAFETY_AND_COMPLIANCE.md) · [**参与贡献**](./CONTRIBUTING.md) · [**变更日志**](./CHANGELOG.md)

> **`MCP` 连接外部接口，`SKILL.md` 封装原子能力，`SOP.md` 定义信息如何在流程节点间受控流动。**

---

## 为什么在 `SKILL.md` 之外还需要 `SOP.md`？

目前主流的 AI 智能体规范主要解决 **“点（能力封装）”** 的问题——教模型怎么调用一个接口（`MCP`），或怎么完成一项孤立的技术动作（`SKILL.md`）。

但在真实世界的各行各业——无论是**银行授信风控、会计师月度结账、软件研发发版治理、法务合同联审，还是日常行政与业务协同**——复杂工作的核心从来不是某个孤立动作，而是 **`Skill` 之外的“信息流动结构与耦合契约”**：

1. **原子技能是公共的，但信息流向是高度本地化的实践知识**：AI 公司可以训练模型掌握写代码、算表格、读文档等公共技能；但再强大的大模型厂商也永远无法预知**你所在组织或个人独有的业务流向**——上游什么单据流向下游哪个环节、遇到跨期异常怎么处理、哪道关口必须由人工签字放行。
2. **高鲁棒性来自“榫卯式”松耦合契约**：一套健壮的流程框架不应绑死在某一种操作介质上（无论是纯本地文件、命令行代码、内网数据库还是图形界面）。只要总流程（`master`）与分流程（`sub`）之间通过标准的 **`inputs`（入参）→ `gate`（权责闸门）→ `outputs`（交付物）** 接口咬合，任意替换某个子环节的底层工具都不会破坏全局结构。
3. **长链路协作依赖持久化状态与“活体维基”记忆**：真实业务流往往跨会话、跨工具、跨审批周期，需要共享状态总线（`run.yaml`）实时留痕；而长期实践中踩出来的边界异常（`Field Notes`），则需要像维护**本地维基百科**一样原地持续演进。

`SOP.md` 采用与 `AGENTS.md`、`SKILL.md` 一脉相承的极简 Markdown + YAML 纯文本设计，补齐了从“单一技能”到“全场景可组合信息流”的关键一环。

---

## 关注点分离：点、口、流的正交协同

| 标准协议 | 抽象粒度 | 核心解决的问题 | 知识归属权 | 状态模型 |
| :--- | :--- | :--- | :--- | :--- |
| **`MCP`** | 接口（Port） | 外部工具与数据源通信连接 | 协议与连接层 | 请求—响应 |
| **`SKILL.md`** | **节点（Action）** | **单一原子能力怎么执行** | 公共可复用技术能力 | 无状态（按需唤醒） |
| **`SOP.md`** | **拓扑（Flow）** | **信息、状态与权责如何在多节点间流转耦合** | **组织/个体私有的本地实践智慧** | **有状态（`run.yaml`）+ 维基式持续修订** |

---

## 通用“榫卯”耦合模型

```mermaid
flowchart LR
    BUS[("共享状态总线<br/>run.yaml")]
    M["总控 SOP (kind: master)<br/>信息流拓扑 · 因果时序 · 全局治理"]
    U1["分 SOP A (kind: sub)<br/>例：纯本地文件/报表核验"]
    U2["分 SOP B (kind: sub)<br/>例：代码构建/数据库审计"]
    U3["分 SOP C (kind: sub)<br/>例：内控系统/GUI 交互"]

    M == "派发 inputs 契约" ==> U1
    M == "派发 inputs 契约" ==> U2
    M == "派发 inputs 契约" ==> U3
    U1 -. "写回 outputs + gate" .-> BUS
    U2 -. "写回 outputs + gate" .-> BUS
    U3 -. "写回 outputs + gate" .-> BUS
    BUS == "驱动阶段跃迁" ==> M
```

### 五大通用核心原语
1. **可递归组合的主从层级（`master` ↔ `sub`）**：`master` 负责编排信息路由与依赖顺序，`sub` 负责高内聚的单点信息加工；`master` 下游既可挂载叶子 `sub`，也可嵌套子级 `master`，从小微个人团队到大型集团内控均无需修改底层语法。
2. **显式输入输出数据契约（`inputs` -> `outputs`）**：强制声明每个节点的上游前置条件与下游交付产物，杜绝隐式副作用与大模型幻觉漂移。
3. **跨客户端共享状态总线（`run.yaml`）**：用纯文本 YAML 记录当前阶段、产物路径与阻塞项，支持跨时间、跨不同 AI 宿主无缝接力续跑。
4. **三级权责治理闸门（`gate`）**：原生支持 `auto`（核验通过自动流转）、`checkpoint`（留存审计快照）与 `human_signoff`（涉及资金、生产环境变更、法务签署、对外生效前的强制人工签批硬锁）。
5. **实践备忘维基（`Field Notes`）**：在每个分 SOP 内沉淀长期实操发现的边界情况、业务特例与防错经验，随日常使用原地迭代。

---

## 极简通用示例（不绑定任何特定介质）

### 1. 总控 SOP（`SOP.md`）

```markdown
---
sop_version: "0.1"
id: monthly-financial-close
kind: master
title: 月度账务三单核对与结账签批总流
gate: human_signoff
state_file: runs/{run_id}/run.yaml
inputs: [bank_statement_csv, invoice_register_csv]
outputs: [reconciled_ledger_json, discrepancy_report_md]
units:
  - units/normalize-records.sop.md
  - units/three-way-match.sop.md
---

# 月度账务三单核对与结账签批总流

## 信息流拓扑
1. `01_normalize`: 执行 `units/normalize-records.sop.md` (`gate: auto`) -> 产出标准化流水 `normalized_entries`。
2. `02_reconcile`: 执行 `units/three-way-match.sop.md` (`gate: human_signoff`) -> 产出对账汇总与差异报告 `discrepancy_report_md`。
3. `03_close`: 经财务负责人签批确认后，归档锁定本期 `run.yaml`。
```

### 2. 分支单元 SOP（`units/three-way-match.sop.md`）

```markdown
---
sop_version: "0.1"
id: three-way-match
kind: sub
title: 银行流水与发票台账三单匹配单元
inputs: [normalized_entries, invoice_register_csv]
outputs: [reconciliation_summary, discrepancy_report_md]
gate: human_signoff
---

# 银行流水与发票台账三单匹配单元

## 业务不变量（Invariants）
- 所有金额比对 `MUST` 采用精确十进制定点运算，`MUST NOT` 使用二进制浮点数四舍五入。
- 任何大于 `0.00` 的差额 `MUST` 单独隔离列入 `discrepancy_report_md`，严禁自动抹平调账。

## 实践备忘录（Field Notes · 本地维基）
- **跨月清算顺延边界**：每月第 1 个工作日入账的通道结算款通常对应上月末开票记录；标记缺失前须先核查 `T+2` 跨月清算窗口。
```

---

## 快速上手

### 1. 零修改挂载至主流编程与办公 AI 工具
将 [`skills/sop-runner/SKILL.md`](./skills/sop-runner/SKILL.md) 复制到项目的 `.agents/skills/sop-runner/SKILL.md`（或 `.claude/skills/sop-runner/SKILL.md`），即可在 Claude Code、OpenAI Codex、Google Antigravity、Cursor、腾讯 WorkBuddy 等任何兼容 `SKILL.md` 的客户端中直接运行与维护 `SOP.md` 流程。

### 2. 跨领域参考蓝图（`examples/`）
同一套极简耦合规范可直接覆盖截然不同的专业场景：
- [`examples/financial-reconciliation/`](./examples/financial-reconciliation/) — **财税与金融内控场景**：纯本地凭证清洗、定点精度三单对账与主管签批流。
- [`examples/release-governance/`](./examples/release-governance/) — **软件工程与研发治理场景**：构建制品验证、灰度指标核查、回滚红线与生产放行签批流。
- [`examples/information-syndication/`](./examples/information-syndication/) — **跨系统信息协同场景**：多终端异步组装、后置回执回填与排他资源互斥锁示范。

### 3. 本地契约校验与隐私脱敏扫描（零第三方依赖，仅需 Python 3 标准库）

```bash
# 校验 SOP 元数据契约、主从单元引用、RFC 2119 约束及治理闸门
python3 scripts/sop_cli.py validate examples/

# 提交或共享前扫描，防止误带入本地个人路径、密钥或私密信息
python3 scripts/sop_cli.py sanitize .

# 基于任意总控 SOP 初始化新一期有状态运行总线 run.yaml
python3 scripts/sop_cli.py init-run examples/financial-reconciliation/SOP.md --name "2026-11-close"
```

---

## 开源许可

- **标准规范、JSON Schema、空白模板与参考框架示例**：采用 [CC BY 4.0](./LICENSE-SPEC) 署名协议开源（发起人：湖森堡 / Yuanbo Hu [@Hooosberg](https://hooosberg.com)）。
- **校验脚本与桥接配置代码（`scripts/`、`skills/`）**：采用 [Apache License 2.0](./LICENSE-CODE) 开源。
