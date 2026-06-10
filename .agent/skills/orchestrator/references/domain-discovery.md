# Step 1: 域选择与技能发现

> **编排器子协议:** 由用户输入 `start` 后首先加载。
> 完成后须获得用户对域选择的明确确认，方可继续 Step 2。

---

## 1.1 触发方式

当用户输入 `start` 时启动编排器。

## 1.2 全量扫描

扫描 `.agent/skills/**/SKILL.md`（排除 `orchestrator/` 自身），对每个 SKILL.md 读取 frontmatter：

| 字段 | 说明 | 取值路径（按顺序回退） |
|------|------|---------|
| 技能 ID | 技能唯一标识 | `skill.name` → `name` |
| 描述 | 技能用途 | `skill.description` → `description` |
| 域标识 | 所属域（可选） | `skill.domain` → `domain` → `metadata.domain` |
| 输入参数 | 参数定义（required/default） | `inputs` → `metadata.inputs` |
| 产出物 | 输出文件路径 | `outputs` → `metadata.outputs` |
| 依赖关系 | required + optional 依赖 | `dependencies` → `metadata.dependencies` |
| React 声明 | 迭代校验循环定义 | `react` → `metadata.react`（target / pass_signal / max_iterations） |
| 标签 | 关键词标签 | `tags` → `metadata.tags` |

> **两种 frontmatter 约定均支持**：字段可写在**顶层**（如 `domain:` / `dependencies:`，backend 域采用），也可嵌在 **`metadata:`** 块下（如 `metadata.domain` / `metadata.dependencies`，web 域采用）。扫描时按上表顺序回退取值。

> **依赖条目两种写法均支持**：`dependencies.required` / `dependencies.optional` 的每个条目可以是**纯字符串**（如 `- prd`，取其本身为技能名），也可以是**对象**（如 `- skill: web-tech-design-validate-skill` + `reason: ...`，取 `.skill` 为技能名，`reason` 仅作说明）。构建依赖图时统一解析出技能名；指向**不存在**技能的 optional 依赖直接忽略，不报错。

同时提取正文中的「触发场景」和「联动编排」章节（如有）。

## 1.3 域归属规则

域标识（`skill.domain` / `domain` / `metadata.domain`，按 1.2 顺序回退）为**必选字段**。三处均未声明域标识的 SKILL.md **直接跳过，不纳入发现**。

| 条件 | 处理 | 示例 |
|------|------|------|
| 有域标识（任一位置） | 以字段值作为域名，纳入发现 | `domain: backend` 或 `metadata.domain: web` → 对应域 |
| 无域标识 | **跳过**，不参与编排 | 如 `web-shared-skill`（仅作共享 reference） |

## 1.4 构建域图谱

将所有 skill 按域分组，为每个域构建：

- **技能清单**：`| Skill ID | 描述 | 标签 | 必须输入 |`
- **依赖图**：从各 skill 的 `dependencies.required` 和 `dependencies.optional` 构建有向无环图
- **React 对**：识别声明了 `react` 字段的 skill，标记 target ↔ validator 迭代关系

## 1.5 执行动作

1. 展示所有发现的域及其技能数量；如该域在 [domain-profiles.md](domain-profiles.md) 有档案，附 1-2 行"覆盖范围"摘要
2. 使用 `AskQuestion` 让用户选择域（单选）
3. 输出所选域的完整图谱：

```
✅ 域已确认：{DOMAIN}（{N} 个技能）

主入口（来自 domain-profiles.md，如有）：
- {主入口 skill 1}：{何时使用}
- {主入口 skill 2}：{何时使用}

典型工作流（来自 domain-profiles.md，如有）：
{1-2 条端到端编排链}

可用技能：
| # | Skill ID | 描述 | 依赖 |
|---|----------|------|------|
| 1 | xxx      | ...  | 无   |
| 2 | yyy      | ...  | → xxx |
| … | …        | ...  | … |

依赖关系：
{ASCII 依赖图，从各 SKILL.md 的 dependencies 自动构建}

跨域协作（来自 domain-profiles.md，如有）：
- 与 {另一域} 的衔接点：{描述}
```

> 域档案文件不存在或某域未登记时，跳过摘要 / 主入口 / 工作流 / 跨域行，只展示自动扫描的图谱。
