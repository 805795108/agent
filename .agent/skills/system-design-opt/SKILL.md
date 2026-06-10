---
name: system-design-opt
description: |
  系统设计优化（SOP 第四步）：检查问题 → 分类决策 → 修复问题三步闭环。4 个 Inspector 全并行校验
  系统设计文档（SD / API / DB / 业务规则）与 PRD 对齐性、架构合规与安全。
  触发词："优化系统设计"、"系统设计优化"、"优化技术方案"、"校验系统设计"、"system design review"。
domain: backend
dependencies:
  required: [prd-opt]
  optional: [backend-system-design]
inputs:
  - name: PRD
    required: true
  - name: SYSTEM_DESIGN
    required: true
  - name: DB_SCHEMA
    required: true
  - name: BUSINESS_RULES
    required: true
outputs:
  - "{WORK_DIR}/checkResult.md"
  - "{WORK_DIR}/change-summary.md"
tags: [系统设计, 优化, 校验, SOP, 服务端]
---

# 系统设计优化

检查问题 → 分类决策 → 修复问题，三步闭环。

## 路径约定

`{SKILL_DIR}` = 本 SKILL.md 所在目录的绝对路径。编排者在首次读取 SKILL.md 时即可确定该值，后续传递给子代理时必须替换为实际绝对路径。

## 编排者文件读取边界

编排者（本 Skill）**只读取**以下文件：
- `SKILL.md` 自身
- 迭代元信息文件（`meta.md` / `.active-iteration`）— 用于解析参数
- `decisions.md` — Step 2b 验证 UD 填写状态

以下文件**仅传路径给子代理**，编排者不读取内容：
- `phase-validate.md` / `phase-decide-fix.md` / `confidence-rubric.md` — 子代理执行指令
- `tpl-system-design.md` / `doc-rules.md` / `tpl-ops-checklist.md` — 子代理参考模板
- 所有 `checklist/*.md` — 各 Inspector 检查标准
- PRD / SD / API / DB / BR 等业务文档 — 各子代理按需读取

## 参与者

| 角色 | 职责 |
|------|------|
| 编排者（本 Skill） | 参数解析、门控判断、流程控制、用户交互 |
| Step 0c 子代理（generalPurpose / fast） | 提取 PRD 变更（隔离 diff 上下文） |
| Step 1a 子代理 x4（claude-inspector） | 按分组全并行校验，各自输出全量校验报告 |
| Step 1b 子代理（generalPurpose） | 合并全量报告、校验完整性、交叉检查、输出精简报告 |
| Step 2-3 子代理（software-architect） | 首次调用生成决策，resume 后执行修复（同一实例） |
| 用户 | Step 0 确认参数 / Step 2 确认决策 |

## 输入

| 参数 | 必选 | 说明 |
|------|------|------|
| `PRD` | 是 | 产品需求文档路径 |
| `SYSTEM_DESIGN` | 是 | 系统设计文档路径 |
| `API_CONTRACT` | 否 | API 合约路径，默认 `agent-demo/backend/app/gateway/routers/`；不存在时须显式传入 |
| `DB_SCHEMA` | 是 | 数据库 DDL 路径（默认 `agent-demo/backend/`） |
| `BUSINESS_RULES` | 是 | 业务规则文档路径 |
| `CODING_CONV` | 否 | 后端编码规范路径，默认 `.qoder/rules/backend-fastapi.mdc` |
| `API_CONV` | 否 | API 编写规范路径。本项目无独立 API 规范文件（FastAPI 路由即合约，见 `.qoder/rules/backend-fastapi.mdc` §2.4 / §3.3），该项弱化为可选 |
| `OPS_CHECKLIST` | 否 | 人工操作清单路径，不存在时 Step 3 可从模板创建 |
| `BASE_SHA` | 否 | PRD 基线版本 Git SHA（提供时启用 PRD 变更追踪） |
| `WORK_DIR` | 否 | 工作目录路径（不提供时自动生成） |

缺少必选文档时询问用户。

## 参考文档

| 文档 | 路径 | 用途 |
|------|------|------|
| Step 1 指令 | `{SKILL_DIR}/phase-validate.md` | claude-inspector 校验增强要求 |
| Step 2-3 指令 | `{SKILL_DIR}/phase-decide-fix.md` | software-architect 决策 + 修复两轮指令 |
| 校验清单（按 Inspector 拆分） | `{SKILL_DIR}/checklist/inspector-{B,C,D,E}.md` | 各 Inspector 的独立检查标准 |
| 结构模板 | `{SKILL_DIR}/tpl-system-design.md` | Inspector-B 结构校验基准 |
| 编写规则 | `{SKILL_DIR}/doc-rules.md` | 反模式 X1-X9、交叉引用、职责边界、深度边界规则 |
| 置信度标准 | `{SKILL_DIR}/confidence-rubric.md` | 5 维度评分 + 分流阈值 |
| ops-checklist 模板 | `{SKILL_DIR}/tpl-ops-checklist.md` | 人工操作清单初始模板 |

## 工作目录

### 解析规则

按以下优先级确定 `WORK_DIR`：

1. 用户显式传入 `WORK_DIR` → 直接使用
2. 用户传入 `ITER_DIR`（迭代目录）→ `{ITER_DIR}/system-opt/round-{yyyyMMddHHmm}`
3. 项目中存在 `ai-docs/.active-iteration` 文件 → 读取内容拼接为 `ai-docs/{内容}/system-opt/round-{yyyyMMddHHmm}`
4. 以上均不满足 → `.ai-work/system-opt/round-{yyyyMMddHHmm}`（项目根目录下）

### 目录结构

```
{WORK_DIR}/
├── fullReport-B.md         # Step 1a Inspector-B 全量报告（留档）
├── fullReport-C.md         # Step 1a Inspector-C 全量报告（留档）
├── fullReport-D.md         # Step 1a Inspector-D 全量报告（留档）
├── fullReport-E.md         # Step 1a Inspector-E 全量报告（留档）
├── checkResult.md          # Step 1b 汇总代理产出（精简版）
├── decisions.md            # Step 2 产出
└── change-summary.md       # Step 3 产出
```

可选产出物：
- `prd-changes.md`（Step 0c 产出，仅启用 PRD 变更追踪时）
- `to-clean.md`（Step 3 产出，记录需要代码清理的设计变更）

时间戳通过 `date +%Y%m%d%H%M` 获取，禁止手写。**文件名固定不可变更**。

---

## Step 0: 初始化

### 0a. 解析参数与工作目录

1. 按「工作目录 > 解析规则」确定 `WORK_DIR`。如需读取迭代元信息（`meta.md`），从中提取 `BASE_SHA`。
2. 未传入 `API_CONTRACT` 时取默认路径 `agent-demo/backend/app/gateway/routers/`。若该路径不存在，提示用户显式传入。
3. 未传入 `CODING_CONV` 时取默认路径 `.qoder/rules/backend-fastapi.mdc`。
4. `API_CONV` 在本项目无独立规范文件（FastAPI 路由即合约，参 `.qoder/rules/backend-fastapi.mdc` §2.4 / §3.3），该项弱化为可选，缺省即跳过。

### 0b. 展示参数并创建工作目录

展示解析后的参数值表（含默认值和 `WORK_DIR`）。**仅在必选参数缺失时暂停询问**，否则直接创建工作目录继续：

```bash
WORK_DIR="{解析后的路径}"
mkdir -p "$WORK_DIR"
```

### 0c. 提取 PRD 变更（可选，委派子 agent）

> **前置条件**：`BASE_SHA` 已提供。若未提供则跳过此步。

PRD 变更输出路径 `PRD_CHANGES_PATH`：
- 若 `ITER_DIR` 可用 → `{ITER_DIR}/prd-changes.md`
- 否则 → `{WORK_DIR}/prd-changes.md`

```
Task subagent_type="generalPurpose" model="fast"

提取 PRD 在基线版本到当前 HEAD 之间的需求级变更，并识别需求退出项生成术语追踪集。

步骤：
1. git diff ${BASE_SHA}..HEAD -- ${PRD_PATH}（若为空则写"PRD 无变更"并返回 0）
2. 从 diff 中逐条提取需求级变更（新增/修改/删除功能、验收标准、交互、业务规则），忽略纯格式调整
3. 识别三类需求退出模式（宁多勿漏）：
   A. 显式移除 — diff 中有内容被删除且无等价替代
   B. 范围收缩 — PRD 通过限定性表述排除某概念
   C. 概念替换 — 旧概念被新概念取代（先删后加）
4. 对 A/B 类提取被移除/被排除概念的术语；对 C 类仅提取旧概念术语。每条同时提取中文名和代码级变体（camelCase/snake_case/PascalCase/UPPER_CASE）
5. 按格式写入 OUTPUT_PATH

参数：BASE_SHA={值}  PRD_PATH={PRD}  OUTPUT_PATH={PRD_CHANGES_PATH}

仅返回：变更条数 + 术语追踪条数 + 输出文件路径。
```

若变更条数 = 0，告知用户。校验仍继续（检查存量设计质量），但 Step 1 不额外检查变更覆盖。

---

## Step 1: 检查问题

### 1a. 启动 4 个 Inspector 全并行校验

| Inspector | 检查标准文件 | 必需文档 | 输出 |
|-----------|------------|---------|------|
| B: SD 内部自洽 + 结构校验 | `checklist/inspector-B.md` | **SD + TPL** | fullReport-B.md |
| C: PRD 对齐 | `checklist/inspector-C.md` | PRD + API + DB + SD + BR + PRD_CHG + OPS | fullReport-C.md |
| D: 跨文档引用 + API + DB | `checklist/inspector-D.md` | SD + API + DB + BR + TPL + DOC | fullReport-D.md |
| E: 架构对齐 + 安全 | `checklist/inspector-E.md` | SD + API + DB + PRD | fullReport-E.md |

每个 Inspector 的 prompt 模板：

```
Task subagent_type="claude-inspector"

请按以下参数执行检查：

- 检查标准：{SKILL_DIR}/checklist/inspector-{X}.md
- 报告路径：{WORK_DIR}/fullReport-{X}.md
- 报告模式：full（全量输出，每项必须有证据）

输入文档：{该 Inspector 的必需文档路径列表}

增强要求（检查前先读取）：{SKILL_DIR}/phase-validate.md
人设（检查前先读取）：.qoder/rules/backend-architect.mdc

返回：该组 P0/P1/P2 计数。
```

### 1b. 汇总代理（合并 + 校验 + 精简）

4 个 Inspector 全部返回后，启动汇总代理：

```
Task subagent_type="generalPurpose"

你是校验报告汇总代理。

**输入**:
  - 4 份全量校验报告：{WORK_DIR}/fullReport-{B,C,D,E}.md

**任务**:
1. 完整性校验：确认全部检查项有结论（✅/❌/⚠️/⚪）
2. 交叉一致性检查：执行 inspector-E.md 末尾的 FC.2
3. 生成精简报告 checkResult.md：Phase 汇总表 + 仅保留 FAIL/PARTIAL 项完整 Finding（PASS 项直接过滤不保留）+ 末尾优先修复清单

**输出**: {WORK_DIR}/checkResult.md

返回: 裁决(PASS/PARTIAL/FAIL) + P0/P1/P2 计数
```

### 1c. 门控

| 条件 | 动作 |
|------|------|
| P0=0 且 P1=0 且 P2=0 | 告知用户设计质量良好，**流程结束** |
| P0=0 且 P1=0 且 P2>0 | 告知用户仅有 P2 轻微问题，**询问**是否继续优化 |
| P1>0 或 P0>0 | 继续 Step 2 |

---

## Step 2: 分类决策 ⏸️

> **暂停点**。决策未确认前不生成计划、不执行修改。

### 2a. 启动子代理（首次调用）

```
Task subagent_type="software-architect"

请读取 {SKILL_DIR}/phase-decide-fix.md，执行「第一轮：生成决策」。

参数：
- CHECK_RESULT: {WORK_DIR}/checkResult.md
- DECISIONS_OUTPUT: {WORK_DIR}/decisions.md
- 全部文档路径：PRD / SYSTEM_DESIGN / API_CONTRACT / DB_SCHEMA / BUSINESS_RULES / CODING_CONV / API_CONV / OPS_CHECKLIST

返回：UD/AD 数量。
```

**保存返回的 agent_id，后续 resume 使用。**

### 2b. 等待用户确认

告知用户决策文件路径并暂停：

> 已生成决策方案 → [{WORK_DIR}/decisions.md]({WORK_DIR}/decisions.md)
> **用户决策 {N} 项 | AI 自决 {M} 项**
> 请打开文件填写后回复继续。UD 项必填，AD 项如需覆盖在「覆盖选择」栏填写。

用户回复后：
1. 重新读取 `decisions.md`
2. 检查 UD 项「选择」是否仍为 `____` → 有则列出未填写编号，**不继续**
3. 检查 AD 项「覆盖选择」→ 有效则替代 AI 选择
4. 全部 UD 已填写 → **进入 Step 3**

---

## Step 3: 修复问题

### 3a. Resume 子代理

修复前记录回滚点：

```bash
ROLLBACK_SHA=$(git rev-parse HEAD)
```

确定 to-clean 输出路径 `TO_CLEAN_PATH`：
- 若 `ITER_DIR` 可用 → `{ITER_DIR}/to-clean.md`
- 否则 → `{WORK_DIR}/to-clean.md`

```
Task resume={agent_id}

用户已确认决策。请执行 phase-decide-fix.md 中的「第二轮：执行修复」。

参数：
- SUMMARY_OUTPUT: {WORK_DIR}/change-summary.md
- ROLLBACK_SHA: {ROLLBACK_SHA}
- TO_CLEAN_PATH: {TO_CLEAN_PATH}

返回：成功数 / 失败数 / 跳过数。
```

### 3b. 结果展示

> 修复完成 — 成功 {N} / 失败 {M} / 跳过 {K}
> - 决策方案：`{WORK_DIR}/decisions.md`
> - 修复摘要：`{WORK_DIR}/change-summary.md`

如有失败项或 `⚠️ 需关注` 项，逐条展示并建议处理方式。**流程结束。**

---

## 约束

| # | 约束 |
|---|------|
| 1 | 先检查再改：Step 1 完成后才能分类决策；UD 项「选择」未全部填写前不执行修改 |
| 2 | 精确编辑：修复使用 StrReplace，不可整文件覆写 |
| 3 | 可追溯：每条修复关联决策编号（AD/UD），摘要标注修改位置 |
| 4 | 不主动删内容：除非 Finding 明确指出冗余 |
| 5 | 强制用户决策：功能增删、修改 `CODING_CONV` 本身 → 无论置信度一律 UD |
| 6 | 置信度标准：按 `confidence-rubric.md` 评分和分级阈值（P0>=90, P1>=80, P2>=70）分流 |
| 7 | 多文档联动：枚举/错误码等三源一致的修复必须一次性修改所有相关文档 |
| 8 | 代码清理协议：设计修复后若现有代码需同步清理，追加到 to-clean.md |

---

## 故障恢复策略

| 步骤 | 故障 | 恢复动作 |
|------|------|---------|
| 0c | 子 agent 超时/崩溃 | 检查 prd-changes.md 是否已生成：有则使用，无则终止 |
| 1a | 单个 Inspector 超时 | 检查对应 fullReport：有内容则使用，无则仅该组重试一次 |
| 1b | 汇总代理崩溃 | 编排者自行从 4 份 fullReport 提取 P0/P1/P2 计数作为降级方案 |
| 2a | software-architect 崩溃 | 检查 decisions.md：有内容→询问重试；空→终止 |
| 3a | 用户要求全量回滚 | `git checkout $ROLLBACK_SHA -- {修改过的文件列表}` |
