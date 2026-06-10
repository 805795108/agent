---
name: prd-opt
description: |
  PRD 检查-决策-修复三步闭环。检查问题 → 分类决策 → 修复问题。
  触发词："优化 PRD"、"PRD 优化"、"PRD 改进"、"PRD 检查"、"校验 PRD"、"PRD 审查"、"PRD review"、
  "optimize PRD"、"improve PRD"、"validate PRD"、"PRD 质量检查"
domain: backend
dependencies:
  required: [prd]
  optional: []
inputs:
  - name: PRD_DOC
    required: true
  - name: DESIGN_FILES
    required: false
  - name: ITER_DIR
    required: false
outputs:
  - "{ITER_DIR}/prd-opt/round-{ts}/change-summary.md"
tags: [PRD, 优化, 校验, SOP, 服务端]
---

# PRD 优化

> **交互纪律**：本技能受 [`../shared/interaction-protocol.md`](../shared/interaction-protocol.md) 约束。所有需要用户决策的环节（参数确认、低置信度问题处置、修复范围选择等）必须用 `AskQuestion` 询问并暂停执行，禁止使用隐含默认值。

检查问题 → 分类决策 → 修复问题，三步闭环。

## 参与者

| 角色 | 职责 |
|------|------|
| 编排者（本 Skill） | 参数解析、门控判断、流程控制、用户交互 |
| Step 1 子代理（claude-inspector） | 按校验清单逐项检查 PRD，输出校验报告 |
| Step 2-3 子代理（prd-pm） | 首次调用生成决策，resume 后执行修复（同一实例） |
| 用户 | Step 2 确认决策 |

## 输入

| 参数 | 必选 | 说明 |
|------|------|------|
| `PRD_DOC` | 是 | PRD 文档路径 |
| `DESIGN_FILES` | 否 | 设计稿路径（缺失则跳过设计对齐） |
| `ITER_DIR` | 否 | 迭代目录路径（未传则从 `ai-docs/.active-iteration` 自动解析） |

缺少 `PRD_DOC` 时询问用户。

## 参考文档

| 文档 | 路径 | 用途 |
|------|------|------|
| Step 1 指令 | `.agent/skills/prd-opt/phase-validate.md` | claude-inspector 校验增强要求 |
| Step 2-3 指令 | `.agent/skills/prd-opt/phase-decide-fix.md` | prd-pm 决策 + 修复两轮指令 |

## 迭代上下文解析（前置）

工作目录基于当前活跃迭代目录 `ITER_DIR`。解析规则：

1. 若用户显式传入 `ITER_DIR` → 使用该值
2. 否则读取 `ai-docs/.active-iteration` 文件内容 → 拼接为 `ai-docs/{内容}`
3. 若文件不存在或为空 → 提示用户先运行 `start-iteration` 技能

解析成功后，从 `{ITER_DIR}/meta.md` 读取迭代元信息备用。

## 工作目录

```
{ITER_DIR}/prd-opt/round-{yyyyMMddHHmm}/
├── validate-result.md   # Step 1 输出
├── decisions.md         # Step 2 输出
├── opt-plan.md          # Step 3 输出（计划）
└── change-summary.md    # Step 3 输出（执行摘要）
```

时间戳通过 `date +%Y%m%d%H%M` 获取，禁止手写。**文件名固定不可变更**。

---

## Step 1: 检查问题

### 1a. 启动子代理（阻塞等待）

```
Task subagent_type="claude-inspector"

请按以下参数执行检查：

- 检查标准：.agent/skills/prd-opt/checklist.md
- 检查目标：{PRD_DOC}
- 报告路径：{工作目录}/validate-result.md

增强要求（检查前先读取）：.agent/skills/prd-opt/phase-validate.md
{附加上下文：{DESIGN_FILES}  # 如有，用于设计稿对齐检查}

返回：裁决（PASS/FAIL）+ P0/P1/P2 计数。
```

### 1b. 故障处理

子代理返回后：
- **成功** → 读取 `validate-result.md`，进入 1c 门控
- **失败/超时** → 检查 `validate-result.md` 是否已部分生成：
  - 已有内容 → 询问用户是否使用部分结果或重试（最多重试 1 次）
  - 无内容 → **终止流程**，告知用户排查后重试

claude-inspector 是必须流程，**不可降级**为编排者自行校验。

### 1c. 门控

| 条件 | 动作 |
|------|------|
| P0=0 且 P1=0 且 P2=0 | 告知用户质量良好，**流程结束** |
| P0=0 且 P1=0 且 P2>0 | 告知用户仅有 P2 轻微问题，**询问**是否继续优化；用户拒绝则结束 |
| P1>0 或 P0>0 | 继续 Step 2 |

---

## Step 2: 分类决策 ⏸️

> **暂停点**。决策未确认前不生成计划、不执行修改。

### 2a. 启动子代理（首次调用）

```
Task subagent_type="prd-pm"

请读取 .agent/skills/prd-opt/phase-decide-fix.md，执行「第一轮：生成决策」。

参数：
- PRD_DOC: {PRD_DOC}
- VALIDATE_REPORT: {工作目录}/validate-result.md
- DECISIONS_OUTPUT: {工作目录}/decisions.md

返回：UD/AD 数量。
```

**保存返回的 agent_id，后续 resume 使用。**

**故障处理：** prd-pm 超时/崩溃时，检查 decisions.md 是否已部分生成：有内容 → 向用户说明缺失部分，询问是否重试；空或未生成 → **终止流程**，告知用户排查后重试。

### 2b. 等待用户确认

告知用户决策文件路径并暂停：

> 已生成决策方案 → `{工作目录}/decisions.md`
>
> 请打开文件完成决策后回复我继续。

用户回复后：
1. 重新读取 `decisions.md`
2. 检查「一、用户决策」：若有 UD 项「选择」仍为 `____` → 提示补全，**不继续**
3. 检查「二、AI 自决」：若有 AD 项「覆盖选择」已填写 → 记录覆盖项
4. 全部 UD 已填写 → **进入 Step 3**

---

## Step 3: 修复问题

### 3a. Resume 子代理

```
Task resume={agent_id}

用户已确认决策。请执行 phase-decide-fix.md 中的「第二轮：执行修复」。

参数：
- PLAN_OUTPUT: {工作目录}/opt-plan.md
- SUMMARY_OUTPUT: {工作目录}/change-summary.md

返回：计划路径 + 摘要路径。
```

**故障处理：**

| 故障 | 恢复动作 |
|------|---------|
| 子代理超时/崩溃 | 检查 change-summary.md 已完成数量，向用户汇报，建议续修或手动完成 |
| 单条编辑失败 | 记录失败原因，跳过继续下一条 |

### 3b. 结果展示

子代理返回后，向用户展示执行结果：

> PRD 修改已全部完成。
> - 计划：`{工作目录}/opt-plan.md`
> - 摘要：`{工作目录}/change-summary.md`

如有失败项，逐条展示并建议处理方式。

**流程结束。**

---

## 约束

| # | 约束 | 说明 |
|---|------|------|
| 1 | 先检查再改 | 必须 Step 1 完成后才能分类决策，不可凭经验直接改 |
| 2 | 决策门控 | UD 项「选择」未全部填写前不执行修改 |
| 3 | 精确编辑 | 计划中每个 Step 必须包含锚点 + 新内容，不可模糊描述 |
| 4 | 可追溯 | 每个 Task 关联决策编号（AD/UD），每条编辑关联 PRD 位置 |
| 5 | 不主动删内容 | 除非 Finding 明确指出冗余 |
| 6 | 新增/删除必须人工决策 | 涉及功能新增或删除，无论置信度，一律归入用户决策 |
| 7 | 置信度评分标准 | 按 phase-decide-fix.md 中的 5 维度评分标准和分级阈值执行分流 |
| 8 | 跳过无问题项 | 校验通过项不产出决策条目 |
| 9 | 文件名锁定 | 工作目录下四个文件名固定不可变更，不加前缀/后缀 |
| 10 | 上下文策略 | Step 1 独立子代理；Step 2-3 同一子代理 resume，共享上下文 |
| 11 | claude-inspector 不可降级 | 阻塞等待子代理返回，校验失败时重试而非编排者接管 |
