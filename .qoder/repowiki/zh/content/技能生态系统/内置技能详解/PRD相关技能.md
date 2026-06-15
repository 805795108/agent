# PRD相关技能

<cite>
**本文引用的文件**
- [.agent/skills/prd/SKILL.md](file://.agent/skills/prd/SKILL.md)
- [.agent/skills/prd-opt/phase-validate.md](file://.agent/skills/prd-opt/phase-validate.md)
- [.agent/skills/backend-system-design/SKILL.md](file://.agent/skills/backend-system-design/SKILL.md)
- [.agent/skills/system-design-opt/checklist.md](file://.agent/skills/system-design-opt/checklist.md)
- [.agent/skills/shared/project-config.md](file://.agent/skills/shared/project-config.md)
- [.agent/skills/orchestrator/domain-discovery.md](file://.agent/skills/orchestrator/domain-discovery.md)
- [.agent/skills/orchestrator/execution-plan.md](file://.agent/skills/orchestrator/execution-plan.md)
- [.agent/skills/orchestrator/phase-analyze.md](file://.agent/skills/orchestrator/phase-analyze.md)
- [.agent/skills/orchestrator/phase-collect.md](file://.agent/skills/orchestrator/phase-collect.md)
- [.agent/skills/orchestrator/phase-design-spec.md](file://.agent/skills/orchestrator/phase-design-spec.md)
- [.agent/skills/orchestrator/phase-restore.md](file://.agent/skills/orchestrator/phase-restore.md)
- [.agent/skills/orchestrator/phase-verify.md](file://.agent/skills/orchestrator/phase-verify.md)
- [.agent/skills/orchestrator/completion-report.md](file://.agent/skills/orchestrator/completion-report.md)
- [.agent/skills/web-tech-design-skill/references/prd-input-and-analysis.md](file://.agent/skills/web-tech-design-skill/references/prd-input-and-analysis.md)
- [.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md](file://.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构概览](#架构概览)
5. [详细组件分析](#详细组件分析)
6. [依赖分析](#依赖分析)
7. [性能考虑](#性能考虑)
8. [故障排除指南](#故障排除指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介
本文件面向“PRD相关技能”的使用者与维护者，系统化阐述两类能力：
- PRD生成技能：从需求描述出发，生成符合严格结构与质量标准的产品需求文档（PRD），确保可执行、可验证、可追踪。
- PRD优化技能：对已生成的PRD进行结构骨架检查、清单对齐、深度验证、一致性审计与文档质量评估，形成可量化的裁决与改进建议。

文档重点覆盖：
- PRD生成的输入参数、工作流程、输出规范与质量标准
- PRD优化的验证流程、质量检查点与改进建议
- 与上下游技能（如系统设计、拆分任务、计划开发）的协作关系
- 使用示例与最佳实践
- PRD标准模板与格式要求

## 项目结构
PRD相关技能位于“.agent/skills”目录下，围绕PRD生成与优化形成闭环：
- prd：PRD生成技能，负责从迭代上下文与用户输入中提炼需求，输出标准化PRD
- prd-opt：PRD优化技能，负责对PRD进行结构与内容的校验与提升
- backend-system-design：系统设计技能，承接PRD生成结果，输出系统设计文档
- system-design-opt：系统设计优化技能，对PRD与系统设计进行一致性审计
- shared：共享配置与协议，提供项目级PRD路径、交互协议等基础能力
- orchestrator：编排层技能，提供领域发现、执行计划、分析收集、设计规范、恢复与验证等阶段化能力

```mermaid
graph TB
subgraph "PRD生成与优化"
PRD[".agent/skills/prd/SKILL.md<br/>PRD生成技能"]
PRD_OPT[".agent/skills/prd-opt/phase-validate.md<br/>PRD优化技能"]
end
subgraph "系统设计与验证"
SYSDESIGN[".agent/skills/backend-system-design/SKILL.md<br/>系统设计技能"]
SD_OPT[".agent/skills/system-design-opt/checklist.md<br/>系统设计优化技能"]
end
subgraph "编排与共享"
ORCH[".agent/skills/orchestrator/*.md<br/>编排层技能"]
SHARED[".agent/skills/shared/project-config.md<br/>共享配置"]
end
PRD --> PRD_OPT
PRD_OPT --> SYSDESIGN
SYSDESIGN --> SD_OPT
PRD_OPT --> SHARED
ORCH --> PRD
ORCH --> PRD_OPT
```

图表来源
- [.agent/skills/prd/SKILL.md:1-177](file://.agent/skills/prd/SKILL.md#L1-L177)
- [.agent/skills/prd-opt/phase-validate.md:1-47](file://.agent/skills/prd-opt/phase-validate.md#L1-L47)
- [.agent/skills/backend-system-design/SKILL.md:1-33](file://.agent/skills/backend-system-design/SKILL.md#L1-L33)
- [.agent/skills/system-design-opt/checklist.md:78-143](file://.agent/skills/system-design-opt/checklist.md#L78-L143)
- [.agent/skills/shared/project-config.md](file://.agent/skills/shared/project-config.md)
- [.agent/skills/orchestrator/domain-discovery.md](file://.agent/skills/orchestrator/domain-discovery.md)
- [.agent/skills/orchestrator/execution-plan.md](file://.agent/skills/orchestrator/execution-plan.md)
- [.agent/skills/orchestrator/phase-analyze.md](file://.agent/skills/orchestrator/phase-analyze.md)
- [.agent/skills/orchestrator/phase-collect.md](file://.agent/skills/orchestrator/phase-collect.md)
- [.agent/skills/orchestrator/phase-design-spec.md](file://.agent/skills/orchestrator/phase-design-spec.md)
- [.agent/skills/orchestrator/phase-restore.md](file://.agent/skills/orchestrator/phase-restore.md)
- [.agent/skills/orchestrator/phase-verify.md](file://.agent/skills/orchestrator/phase-verify.md)
- [.agent/skills/orchestrator/completion-report.md](file://.agent/skills/orchestrator/completion-report.md)

章节来源
- [.agent/skills/prd/SKILL.md:1-177](file://.agent/skills/prd/SKILL.md#L1-L177)
- [.agent/skills/prd-opt/phase-validate.md:1-47](file://.agent/skills/prd-opt/phase-validate.md#L1-L47)
- [.agent/skills/backend-system-design/SKILL.md:1-33](file://.agent/skills/backend-system-design/SKILL.md#L1-L33)
- [.agent/skills/system-design-opt/checklist.md:78-143](file://.agent/skills/system-design-opt/checklist.md#L78-L143)
- [.agent/skills/shared/project-config.md](file://.agent/skills/shared/project-config.md)
- [.agent/skills/orchestrator/domain-discovery.md](file://.agent/skills/orchestrator/domain-discovery.md)
- [.agent/skills/orchestrator/execution-plan.md](file://.agent/skills/orchestrator/execution-plan.md)
- [.agent/skills/orchestrator/phase-analyze.md](file://.agent/skills/orchestrator/phase-analyze.md)
- [.agent/skills/orchestrator/phase-collect.md](file://.agent/skills/orchestrator/phase-collect.md)
- [.agent/skills/orchestrator/phase-design-spec.md](file://.agent/skills/orchestrator/phase-design-spec.md)
- [.agent/skills/orchestrator/phase-restore.md](file://.agent/skills/orchestrator/phase-restore.md)
- [.agent/skills/orchestrator/phase-verify.md](file://.agent/skills/orchestrator/phase-verify.md)
- [.agent/skills/orchestrator/completion-report.md](file://.agent/skills/orchestrator/completion-report.md)

## 核心组件
- PRD生成技能（prd）
  - 输入：FEATURE（功能主题）、ITER_DIR（迭代目录，可选）
  - 输出：docs/prd/prd-{feature-name}.md（项目级PRD路径）
  - 关键特性：严格的迭代上下文解析、强制“发现阶段”提问、结构化输出、质量标准约束
- PRD优化技能（prd-opt）
  - 输入：PRD文档路径（PRD_DOC）、设计稿路径（可选）
  - 输出：校验报告（含严重等级、阶段汇总、最终裁决）
  - 关键特性：骨架检查、清单对齐、深度验证、一致性审计、文档质量评估
- 系统设计技能（backend-system-design）
  - 输入：PRD（可选经优化）
  - 输出：系统设计相关文档集合
  - 关键特性：以PRD为依据，输出多类设计文档并建立交叉引用
- 系统设计优化技能（system-design-opt）
  - 输入：PRD与系统设计文档集
  - 输出：一致性审计报告与改进建议
  - 关键特性：功能覆盖、业务规则实现、数值约束同步、术语对齐、展示字段语义追溯

章节来源
- [.agent/skills/prd/SKILL.md:1-177](file://.agent/skills/prd/SKILL.md#L1-L177)
- [.agent/skills/prd-opt/phase-validate.md:1-47](file://.agent/skills/prd-opt/phase-validate.md#L1-L47)
- [.agent/skills/backend-system-design/SKILL.md:1-33](file://.agent/skills/backend-system-design/SKILL.md#L1-L33)
- [.agent/skills/system-design-opt/checklist.md:78-143](file://.agent/skills/system-design-opt/checklist.md#L78-L143)

## 架构概览
PRD相关技能在整体SOP中的位置如下：

```mermaid
graph LR
START["start-iteration<br/>开启迭代"] --> PRD["prd<br/>生成PRD"]
PRD --> PRD_OPT["prd-opt<br/>PRD优化"]
PRD_OPT --> SYSDESIGN["backend-system-design<br/>系统设计"]
SYSDESIGN --> SD_OPT["system-design-opt<br/>系统设计优化"]
PRD_OPT --> SPLIT["split-task<br/>拆分任务"]
SPLIT --> PLANNED["planned-development<br/>按计划开发"]
```

图表来源
- [.agent/skills/prd/SKILL.md:27-34](file://.agent/skills/prd/SKILL.md#L27-L34)
- [.agent/skills/backend-system-design/SKILL.md:8-11](file://.agent/skills/backend-system-design/SKILL.md#L8-L11)

章节来源
- [.agent/skills/prd/SKILL.md:27-34](file://.agent/skills/prd/SKILL.md#L27-L34)
- [.agent/skills/backend-system-design/SKILL.md:8-11](file://.agent/skills/backend-system-design/SKILL.md#L8-L11)

## 详细组件分析

### PRD生成技能（prd）
- 输入与上下文解析
  - FEATURE：功能主题，作为PRD标题与内容主线
  - ITER_DIR：可选；若未提供，读取活跃迭代文件以确定迭代目录
  - 解析成功后，从迭代元数据中提取feature-name作为默认来源，最终PRD写入项目级docs/prd/目录
- 工作流程
  - 发现阶段：必须向用户提问以填补知识空白，包括“为什么现在要做”、“成功指标”、“约束条件”
  - 分析与范围界定：梳理用户流程、定义非目标
  - 技术起草：严格遵循PRD结构生成文档
- 输出规范
  - 格式：Markdown
  - 位置：docs/prd/（项目级稳定路径）
  - 文件名：prd-{feature-name}.md（kebab-case）

```mermaid
flowchart TD
Start(["开始"]) --> ResolveIter["解析迭代上下文<br/>读取活跃迭代或使用ITER_DIR"]
ResolveIter --> LoadMeta["读取迭代元数据<br/>提取feature-name"]
LoadMeta --> Discover["发现阶段<br/>提问核心问题"]
Discover --> Analyze["分析与范围界定<br/>梳理流程/定义非目标"]
Analyze --> Draft["技术起草<br/>严格PRD结构"]
Draft --> WriteOut["写入PRD<br/>docs/prd/prd-{feature-name}.md"]
WriteOut --> End(["结束"])
```

图表来源
- [.agent/skills/prd/SKILL.md:36-44](file://.agent/skills/prd/SKILL.md#L36-L44)
- [.agent/skills/prd/SKILL.md:56-77](file://.agent/skills/prd/SKILL.md#L56-L77)
- [.agent/skills/prd/SKILL.md:149-154](file://.agent/skills/prd/SKILL.md#L149-L154)

章节来源
- [.agent/skills/prd/SKILL.md:36-44](file://.agent/skills/prd/SKILL.md#L36-L44)
- [.agent/skills/prd/SKILL.md:56-77](file://.agent/skills/prd/SKILL.md#L56-L77)
- [.agent/skills/prd/SKILL.md:81-148](file://.agent/skills/prd/SKILL.md#L81-L148)
- [.agent/skills/prd/SKILL.md:149-154](file://.agent/skills/prd/SKILL.md#L149-L154)

### PRD优化技能（prd-opt）
- 目标与范围
  - 对PRD进行结构骨架检查、清单对齐、深度验证、一致性审计与文档质量评估
  - 报告需保留严重等级（P0/P1/P2），并输出阶段汇总与最终裁决
- 报告增强要求
  - 保留严重等级
  - 阶段汇总表（按Task分组）
  - 最终裁决：PASS（P0=0且每阶段PASS或PARTIAL）/FAIL（任何P0>0）
- 报告输出规则（精简模式）
  - 始终完整输出汇总表、最终核查清单与改进建议清单
  - 仅输出通过的Task标题与“Verdict: PASS (P0=0, P1=0, P2=0)”
  - 有问题的检查项完整输出（结果、证据、偏差、严重等级）
  - “无法检查”仅一行说明跳过原因

```mermaid
flowchart TD
Start(["开始"]) --> ReadTemplate["读取PRD结构模板<br/>建立章节结构认知基准"]
ReadTemplate --> Skeleton["骨架检查<br/>章节齐全性"]
Skeleton --> Alignment["清单对齐<br/>与模板要素对齐"]
Alignment --> Depth["深度验证<br/>要素完备性"]
Depth --> Audit["一致性审计<br/>跨文档一致性"]
Audit --> Quality["文档质量评估<br/>可读性与完整性"]
Quality --> Report["生成报告<br/>含严重等级/汇总/裁决"]
Report --> End(["结束"])
```

图表来源
- [.agent/skills/prd-opt/phase-validate.md:5-28](file://.agent/skills/prd-opt/phase-validate.md#L5-L28)
- [.agent/skills/prd-opt/phase-validate.md:30-46](file://.agent/skills/prd-opt/phase-validate.md#L30-L46)

章节来源
- [.agent/skills/prd-opt/phase-validate.md:1-47](file://.agent/skills/prd-opt/phase-validate.md#L1-L47)

### 系统设计技能（backend-system-design）
- 输入：PRD（可选经优化）
- 输出：系统设计相关文档集合（system-design、db-schema、api-contract、api-business-rules、ops-checklist等）
- 关键点：以PRD为依据，输出多类设计文档并建立交叉引用

章节来源
- [.agent/skills/backend-system-design/SKILL.md:1-33](file://.agent/skills/backend-system-design/SKILL.md#L1-L33)

### 系统设计优化技能（system-design-opt）
- 输入：PRD与系统设计文档集
- 输出：一致性审计报告与改进建议
- 关键检查点：
  - 功能覆盖（正向+反向）：API、DB、业务规则三支柱对齐
  - 业务规则实现：核心规则与错误处理、降级兜底
  - 数值约束同步：PRD数值参数与schema/字段约束一致性
  - 术语对齐：命名风格与跨文档一致性
  - 展示字段语义追溯：字段级端到端校验

章节来源
- [.agent/skills/system-design-opt/checklist.md:78-143](file://.agent/skills/system-design-opt/checklist.md#L78-L143)

### 编排层技能（orchestrator）
- 提供领域发现、执行计划、分析收集、设计规范、恢复与验证等阶段化能力，贯穿PRD生成与优化过程
- 与PRD生成/优化技能协同，确保流程可控、可追踪

章节来源
- [.agent/skills/orchestrator/domain-discovery.md](file://.agent/skills/orchestrator/domain-discovery.md)
- [.agent/skills/orchestrator/execution-plan.md](file://.agent/skills/orchestrator/execution-plan.md)
- [.agent/skills/orchestrator/phase-analyze.md](file://.agent/skills/orchestrator/phase-analyze.md)
- [.agent/skills/orchestrator/phase-collect.md](file://.agent/skills/orchestrator/phase-collect.md)
- [.agent/skills/orchestrator/phase-design-spec.md](file://.agent/skills/orchestrator/phase-design-spec.md)
- [.agent/skills/orchestrator/phase-restore.md](file://.agent/skills/orchestrator/phase-restore.md)
- [.agent/skills/orchestrator/phase-verify.md](file://.agent/skills/orchestrator/phase-verify.md)
- [.agent/skills/orchestrator/completion-report.md](file://.agent/skills/orchestrator/completion-report.md)

## 依赖分析
- 组件耦合
  - prd依赖start-iteration提供的迭代上下文
  - prd-opt依赖prd生成的PRD文档
  - backend-system-design依赖prd（可选经优化）
  - system-design-opt依赖PRD与系统设计文档集
- 外部依赖
  - 项目级PRD路径由shared配置提供
  - 编排层提供流程与质量保障机制

```mermaid
graph TB
START["start-iteration"] --> PRD["prd"]
PRD --> PRD_OPT["prd-opt"]
PRD_OPT --> SYSDESIGN["backend-system-design"]
SYSDESIGN --> SD_OPT["system-design-opt"]
SHARED[".agent/skills/shared/project-config.md"] --> PRD
ORCH[".agent/skills/orchestrator/*.md"] --> PRD
ORCH --> PRD_OPT
```

图表来源
- [.agent/skills/prd/SKILL.md:7-8](file://.agent/skills/prd/SKILL.md#L7-L8)
- [.agent/skills/prd/SKILL.md:44](file://.agent/skills/prd/SKILL.md#L44)
- [.agent/skills/backend-system-design/SKILL.md:9-10](file://.agent/skills/backend-system-design/SKILL.md#L9-L10)
- [.agent/skills/shared/project-config.md](file://.agent/skills/shared/project-config.md)
- [.agent/skills/orchestrator/domain-discovery.md](file://.agent/skills/orchestrator/domain-discovery.md)
- [.agent/skills/orchestrator/execution-plan.md](file://.agent/skills/orchestrator/execution-plan.md)
- [.agent/skills/orchestrator/phase-analyze.md](file://.agent/skills/orchestrator/phase-analyze.md)
- [.agent/skills/orchestrator/phase-collect.md](file://.agent/skills/orchestrator/phase-collect.md)
- [.agent/skills/orchestrator/phase-design-spec.md](file://.agent/skills/orchestrator/phase-design-spec.md)
- [.agent/skills/orchestrator/phase-restore.md](file://.agent/skills/orchestrator/phase-restore.md)
- [.agent/skills/orchestrator/phase-verify.md](file://.agent/skills/orchestrator/phase-verify.md)
- [.agent/skills/orchestrator/completion-report.md](file://.agent/skills/orchestrator/completion-report.md)

章节来源
- [.agent/skills/prd/SKILL.md:7-8](file://.agent/skills/prd/SKILL.md#L7-L8)
- [.agent/skills/prd/SKILL.md:44](file://.agent/skills/prd/SKILL.md#L44)
- [.agent/skills/backend-system-design/SKILL.md:9-10](file://.agent/skills/backend-system-design/SKILL.md#L9-L10)
- [.agent/skills/shared/project-config.md](file://.agent/skills/shared/project-config.md)
- [.agent/skills/orchestrator/domain-discovery.md](file://.agent/skills/orchestrator/domain-discovery.md)
- [.agent/skills/orchestrator/execution-plan.md](file://.agent/skills/orchestrator/execution-plan.md)
- [.agent/skills/orchestrator/phase-analyze.md](file://.agent/skills/orchestrator/phase-analyze.md)
- [.agent/skills/orchestrator/phase-collect.md](file://.agent/skills/orchestrator/phase-collect.md)
- [.agent/skills/orchestrator/phase-design-spec.md](file://.agent/skills/orchestrator/phase-design-spec.md)
- [.agent/skills/orchestrator/phase-restore.md](file://.agent/skills/orchestrator/phase-restore.md)
- [.agent/skills/orchestrator/phase-verify.md](file://.agent/skills/orchestrator/phase-verify.md)
- [.agent/skills/orchestrator/completion-report.md](file://.agent/skills/orchestrator/completion-report.md)

## 性能考虑
- 生成阶段
  - 优先保证“发现阶段”提问的完整性，避免后续返工
  - 使用项目级PRD路径，便于后续基于git diff追踪变更
- 优化阶段
  - 采用分阶段报告输出，降低一次性处理的复杂度
  - 严格保留严重等级，有助于快速定位关键问题
- 系统设计阶段
  - 以PRD为依据，减少跨文档不一致导致的返工
  - 术语与数值约束同步，降低实现偏差

## 故障排除指南
- 未提供迭代上下文
  - 现象：无法解析迭代目录
  - 处理：先运行start-iteration，再调用prd技能
- 未进行充分的发现阶段提问
  - 现象：PRD内容模糊或缺失关键约束
  - 处理：返回与用户继续提问，直至满足质量标准
- PRD结构不完整
  - 现象：优化阶段报告提示骨架检查未通过
  - 处理：根据报告建议补充缺失章节与要素
- 数值约束不一致
  - 现象：系统设计优化阶段提示数值约束不一致
  - 处理：统一PRD、API契约与数据库字段的约束定义
- 术语不一致
  - 现象：跨文档术语与命名风格不一致
  - 处理：统一命名约定与术语表

章节来源
- [.agent/skills/prd/SKILL.md:36-44](file://.agent/skills/prd/SKILL.md#L36-L44)
- [.agent/skills/prd/SKILL.md:81-96](file://.agent/skills/prd/SKILL.md#L81-L96)
- [.agent/skills/prd-opt/phase-validate.md:16-28](file://.agent/skills/prd-opt/phase-validate.md#L16-L28)
- [.agent/skills/system-design-opt/checklist.md:118-127](file://.agent/skills/system-design-opt/checklist.md#L118-L127)
- [.agent/skills/system-design-opt/checklist.md:129-134](file://.agent/skills/system-design-opt/checklist.md#L129-L134)

## 结论
PRD相关技能通过“生成—优化—设计—验证”的闭环，确保需求从抽象到可执行、从定性到定量、从单一文档到多文档协同的一致性与可追踪性。遵循严格的结构与质量标准、采用分阶段的验证与报告机制，能够显著提升需求交付质量与团队协作效率。

## 附录

### 使用示例与最佳实践
- 配置参数
  - FEATURE：功能主题（如“智能搜索系统”）
  - ITER_DIR：可选，若未提供则自动读取活跃迭代
- 处理流程
  - 先运行start-iteration，再调用prd生成PRD
  - 生成完成后调用prd-opt进行结构与内容校验
  - 基于prd-opt报告进行改进，必要时再次运行prd-opt
  - 以优化后的PRD为输入，进入系统设计与验证阶段
- 获取最佳输出效果
  - 在发现阶段充分收集约束与成功指标
  - 严格遵循PRD结构与质量标准
  - 保持术语与数值约束在各文档间一致

章节来源
- [.agent/skills/prd/SKILL.md:9-16](file://.agent/skills/prd/SKILL.md#L9-L16)
- [.agent/skills/prd/SKILL.md:46-52](file://.agent/skills/prd/SKILL.md#L46-L52)
- [.agent/skills/prd/SKILL.md:135-146](file://.agent/skills/prd/SKILL.md#L135-L146)
- [.agent/skills/prd-opt/phase-validate.md:30-38](file://.agent/skills/prd-opt/phase-validate.md#L30-L38)

### PRD标准模板与格式要求
- 结构要求
  - 执行摘要：问题陈述、解决方案、成功标准
  - 用户体验与功能：用户画像、用户故事、验收标准、非目标
  - AI系统需求（如适用）：工具需求、评估策略
  - 技术规格：架构概述、集成点、安全与隐私
  - 风险与路线图：分阶段发布、技术风险
- 质量标准
  - 需求必须具体、可衡量，避免模糊表述
  - 成功标准应包含3-5个可量化KPI
- 输出格式与位置
  - 格式：Markdown
  - 位置：docs/prd/（项目级稳定路径）
  - 文件名：prd-{feature-name}.md（kebab-case）

章节来源
- [.agent/skills/prd/SKILL.md:100-133](file://.agent/skills/prd/SKILL.md#L100-L133)
- [.agent/skills/prd/SKILL.md:81-96](file://.agent/skills/prd/SKILL.md#L81-L96)
- [.agent/skills/prd/SKILL.md:149-154](file://.agent/skills/prd/SKILL.md#L149-L154)

### 参考资料与扩展阅读
- PRD输入与分析参考
  - [web-tech-design-skill/references/prd-input-and-analysis.md](file://.agent/skills/web-tech-design-skill/references/prd-input-and-analysis.md)
- 期望文档质量参考
  - [web-tech-design-validate-skill/references/expected-doc-quality.md](file://.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md)

章节来源
- [.agent/skills/web-tech-design-skill/references/prd-input-and-analysis.md](file://.agent/skills/web-tech-design-skill/references/prd-input-and-analysis.md)
- [.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md](file://.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md)