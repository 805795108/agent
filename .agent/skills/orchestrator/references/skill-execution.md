# Step 4: 逐步执行

> **编排器子协议:** 由 orchestrator 在 Step 3 执行计划确认后加载。
> 按计划表中的技能序列逐个执行，支持 React 迭代循环和异常恢复。

---

## 4.1 单 Skill 执行协议

对计划中每个 `pending` 的 skill 按顺序执行：

```
加载 SKILL.md 完整内容
    │
    ▼
检查 metadata.execution_mode
├── execution_mode: subagent
│   → 通过 Task tool 启动独立 agent 执行
│   → 仅传入该 skill 声明的 inputs 参数和必要的文件路径上下文
│   → agent 执行完毕后从返回结果中提取 outputs 供后续 skill 使用
│   → 好处：上下文隔离（测试编写不受实现细节影响）、减少 token 消耗
└── execution_mode: inline 或未声明（默认）
    → 在当前对话上下文中直接执行
    │
    ▼
参数校验
├── required 参数缺失 → 暂停，向用户逐一询问
├── 有 default 且用户未提供 → 使用默认值
└── 全部就绪 → 继续
    │
    ▼
上下文准备：读取 context_files 中声明的文件
    │
    ▼
执行：按 SKILL.md 定义的步骤逐步执行
    │
    ▼
产出检查：验证 outputs 声明的文件已生成
    │
    ▼
状态更新：标记为 completed
```

### subagent 执行说明

当 `execution_mode: subagent` 时，编排器使用 Task tool 启动独立 agent：
- **传入内容**：skill 的 SKILL.md 完整内容 + 已解析的 inputs 参数值 + 工作目录路径
- **不传入内容**：前序 skill 的执行上下文、对话历史、中间思考过程
- **返回内容**：skill 声明的 outputs 路径下的产出物 + 执行结论文本
- **典型 subagent skill**：测试编写（应基于接口契约而非实现细节）、纯机械执行（不需要开发上下文）、视觉比对（与开发无关）

## 4.2 参数自动传递

前序 skill 的 outputs 自动绑定到后序 skill 的 inputs：
- 展开 output 路径中的 `${变量}`，与后序 skill 的 input default 路径模式匹配时自动绑定
- 绑定结果对用户可见，执行前列出传递关系

## 4.3 React 循环协议

当执行计划中存在声明了 `react` 字段的校验 skill 时，编排器自动启用迭代修正循环。

### React 字段识别

校验 skill 的 frontmatter 中声明：
```yaml
react:
  target: {被校验的 skill ID}
  pass_signal: "{校验通过时报告中出现的标记文本}"
  max_iterations: {最大迭代次数}
```

### 循环执行流程

```
执行 target skill（如 tech-design）→ 产出物
    │
    ▼
执行 validator skill（如 tech-design-validate）→ 校验报告
    │
    ▼
检查报告中是否包含 pass_signal
├── 包含 → ✅ 校验通过，两者均标记 completed，继续下一阶段
└── 不包含
    ├── 迭代次数 < max_iterations
    │   → 将校验报告作为输入，执行 target skill 的修正步骤
    │   → 重新执行 validator skill
    │   → 回到"检查 pass_signal"
    └── 迭代次数 = max_iterations
        → 暂停，向用户展示仍存在的问题
        → 用户选择：继续迭代 / 接受当前结果 / 人工介入
```

### 每轮迭代输出

```
🔄 React 迭代 {N}/{max}：
- 校验结果: ❌ 未通过（高: X, 中: Y）
- 修正动作: {修正记录摘要}
- 进入下一轮校验...
```

### 迭代完成输出

```
✅ React 循环完成：
- 总迭代次数: {N}
- 最终结果: 校验通过 / 用户接受当前结果
```

## 4.4 阶段转换

每个 skill 完成后：
1. 输出该 skill 的产出物清单
2. 更新计划表中的状态列
3. 询问用户是否继续下一阶段
4. 用户确认后执行下一个 `pending` skill

## 4.5 异常处理

| 情况 | 处理方式 |
|------|---------|
| 执行遇到歧义/缺失信息 | 暂停，向用户列出问题并等待确认 |
| 产出不完整 | 报告缺失项，询问重试或跳过 |
| 用户要求跳过某 skill | 标记 `skipped`，继续下一个 |
| 用户要求插入额外 skill | 从可用技能中选择并插入当前位置 |
