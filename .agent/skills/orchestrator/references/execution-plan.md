# Step 3: 执行计划确认

> **编排器子协议:** 由 orchestrator 在 Step 2 路由结果确认后加载。
> 完成后须获得用户对执行计划的明确确认，方可继续 Step 4。

---

## 3.1 计划生成

完全基于 Step 2 的意图路由结果动态生成，不依赖预置模板。

### 生成步骤

| # | 内容 | 数据来源 |
|---|------|---------|
| 1 | **技能序列** | 直接消费 Step 2 第三步的拓扑排序结果，**不重新生成** |
| 2 | **阶段划分** | 每个 skill = 一个阶段，按拓扑序编号 |
| 3 | **参数表** | 汇总所有 skill 的 required inputs，按 §3.2 规则绑定值 |
| 4 | **产出链** | 标注每个阶段的预期产出（`outputs`），当 output 路径模式匹配后序 skill 的 input `default` 时显式标注绑定关系 |
| 5 | **可选 skill** | 依赖链中的 `optional` 依赖标记为 `skip`，展示 `reason`，用户可按需启用 |

> **产出链绑定规则**：前序 skill 的 `outputs[].path` 展开 `${变量}` 后，与后序 skill 的 `inputs[].default` 路径做模式匹配。匹配成功时在计划表中标注 `← {前序 skill}.output`。

---

## 3.2 参数绑定规则

| 优先级 | 来源 | 说明 |
|--------|------|------|
| 1 | 用户显式提供 | 用户输入中提取或询问得到的值 |
| 2 | 前序 skill 产出 | output path 与后序 skill 的 input default 路径模式匹配时自动绑定 |
| 3 | skill 默认值 | frontmatter 中声明的 `default` |
| 4 | 待用户提供 | 标记 ⚠️，执行到该 skill 时再向用户询问 |

### 冲突解决

当优先级 1（用户显式提供）与优先级 2（前序产出）冲突时：
- **优先级 1 胜出** — 用户显式指定的值始终优先
- 在参数表中标注冲突：`{值}（用户指定，覆盖前序产出 {path}）`
- 提示用户确认是否故意覆盖

---

## 3.3 计划展示格式

### 标准格式（多技能链路）

```markdown
# 执行计划：{描述}

## 参数
| 参数 | 值 | 来源 |
|------|------|------|
| REQ_FILE | recommend/docs/prd-item/recommend-v2.md | 用户提供 |
| REQ_ID | M009 | 用户提供 |
| DESIGN_DIR | recommend/docs/design | 默认值 |
| DESIGN_FILE | recommend/docs/design/M009.md | 前序产出 ← tech-design.output |

## 技能编排
| 阶段 | Skill | 必须/可选 | 预期产出 | 状态 |
|------|-------|---------|---------|------|
| 1 | tech-design | 必须 | ${DESIGN_DIR}/${REQ_ID}.md | pending |
| 2 | tech-design-validate | 可选 | ${REPORT_DIR}/${REQ_ID}-report.md | skip |
| 3 | code-gen | 必须 | ${SRC_ROOT}/, ${TEST_ROOT}/ | pending |

## 产出链
tech-design.output → code-gen.DESIGN_FILE
tech-design.output → tech-design-validate.DESIGN_FILE（若启用）
```

### 简化格式（单技能，无依赖链路）

```markdown
# 执行计划：{描述}

## 参数
| 参数 | 值 | 来源 |
|------|------|------|
| xxx | ... | 用户提供 / 默认值 |

## 执行技能
- **{skill name}**: {description}
- 预期产出: {outputs}
- 状态: pending
```

> 当技能序列仅包含 1 个 skill 且无可选 skill 时，使用简化格式。

---

## 3.4 用户确认

展示计划后等待用户响应，支持三种操作：

### 确认

用户明确同意 → 进入 Step 4 逐步执行。

### 调整

用户要求修改时，按修改类型执行最小范围的重算：

| 修改类型 | 执行动作 | 重算范围 |
|---------|---------|---------|
| 增删 skill | 修改技能序列，重新拓扑排序 | 重跑 3.1 全部 |
| 修改参数 | 更新参数表中的绑定值 | 仅更新参数表 |
| 变更执行顺序 | 校验新顺序是否满足依赖约束 | 满足 → 更新；不满足 → 解释冲突，保持原序 |
| 启用可选 skill | 将状态从 `skip` 翻转为 `pending` | 重算产出链（新 skill 的 output 可能绑定到后序 input） |
| 禁用已启用 skill | 将状态从 `pending` 翻转为 `skip` | 重算产出链（移除该 skill 的产出绑定） |

调整完成后重新展示计划表，再次等待用户确认。

### 取消

用户取消编排 → 输出「编排已取消」，不保留任何中间状态，流程终止。
