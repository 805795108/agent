# Web开发流程技能

<cite>
**本文引用的文件**
- [web-feature-dev-sop-skill/SKILL.md](file://.agent/skills/web-feature-dev-sop-skill/SKILL.md)
- [web-feature-dev-sop-skill/README.md](file://.agent/skills/web-feature-dev-sop-skill/README.md)
- [web-feature-dev-sop-skill/assets/config.json](file://.agent/skills/web-feature-dev-sop-skill/assets/config.json)
- [web-tech-design-skill/SKILL.md](file://.agent/skills/web-tech-design-skill/SKILL.md)
- [web-tech-design-skill/README.md](file://.agent/skills/web-tech-design-skill/README.md)
- [web-tech-design-validate-skill/README.md](file://.agent/skills/web-tech-design-validate-skill/README.md)
- [web-rd-testing-skill/README.md](file://.agent/skills/web-rd-testing-skill/README.md)
- [web-ui-fidelity-test-skill/README.md](file://.agent/skills/web-ui-fidelity-test-skill/README.md)
- [web-write-tests-skill/SKILL.md](file://.agent/skills/web-write-tests-skill/SKILL.md)
- [web-shared-skill/README.md](file://.agent/skills/web-shared-skill/README.md)
- [web-arch-doc-skill/SKILL.md](file://.agent/skills/web-arch-doc-skill/SKILL.md)
</cite>

## 目录
1. [引言](#引言)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构总览](#架构总览)
5. [详细组件分析](#详细组件分析)
6. [依赖关系分析](#依赖关系分析)
7. [性能考虑](#性能考虑)
8. [故障排查指南](#故障排查指南)
9. [结论](#结论)
10. [附录](#附录)

## 引言
本指南围绕“Web功能开发标准操作流程技能”（web-feature-dev-sop-skill），系统阐述如何以SOP驱动前端页面/功能从“设计评审—实现—测试—验收”的全流程标准化交付。文档重点说明：
- SOP各阶段的职责与门禁条件
- 关键配置文件的作用与参数设置
- 团队协作规范与质量标准
- 实际开发案例与最佳实践
- 与其他技能的协同关系与调用顺序

## 项目结构
该技能位于 .agent/skills/web-feature-dev-sop-skill，主要文件包括：
- SKILL.md：技能定义、元数据、权限与依赖声明
- README.md：安装、前置条件、使用示例与依赖说明
- assets/config.json：更新配置（仓库地址、分支、技能名、是否自动更新）

```mermaid
graph TB
A["web-feature-dev-sop-skill<br/>技能定义与SOP流程"] --> B["assets/config.json<br/>更新配置"]
A --> C["README.md<br/>安装与使用说明"]
A --> D["SKILL.md<br/>元数据/权限/依赖/约束"]
```

图表来源
- [.agent/skills/web-feature-dev-sop-skill/SKILL.md](file://.agent/skills/web-feature-dev-sop-skill/SKILL.md)
- [.agent/skills/web-feature-dev-sop-skill/README.md](file://.agent/skills/web-feature-dev-sop-skill/README.md)
- [.agent/skills/web-feature-dev-sop-skill/assets/config.json](file://.agent/skills/web-feature-dev-sop-skill/assets/config.json)

章节来源
- [.agent/skills/web-feature-dev-sop-skill/README.md:1-101](file://.agent/skills/web-feature-dev-sop-skill/README.md#L1-L101)
- [.agent/skills/web-feature-dev-sop-skill/SKILL.md:1-80](file://.agent/skills/web-feature-dev-sop-skill/SKILL.md#L1-L80)
- [.agent/skills/web-feature-dev-sop-skill/assets/config.json:1-8](file://.agent/skills/web-feature-dev-sop-skill/assets/config.json#L1-L8)

## 核心组件
- web-feature-dev-sop-skill：端到端SOP执行器，负责在技术方案就绪后推进实现、测试与验收。
- web-tech-design-skill：从PRD+截图/Figma生成前端技术方案，是SOP的前置门禁。
- web-tech-design-validate-skill：校验技术方案与PRD/架构/设计稿一致性，形成“通过信号”。
- web-rd-testing-skill：结构化研发测试（单元/集成/E2E、Lint/类型/构建验证）。
- web-ui-fidelity-test-skill：UI保真度验证（视觉校验）。
- web-write-tests-skill：TDD RED阶段委托编写测试用例。
- web-shared-skill：共享边界引用（跨技能协作基础）。
- web-arch-doc-skill：项目架构文档缺失时，先梳理架构文档体系。

章节来源
- [.agent/skills/web-feature-dev-sop-skill/SKILL.md:1-80](file://.agent/skills/web-feature-dev-sop-skill/SKILL.md#L1-L80)
- [.agent/skills/web-tech-design-skill/SKILL.md:1-31](file://.agent/skills/web-tech-design-skill/SKILL.md#L1-L31)
- [.agent/skills/web-tech-design-validate-skill/README.md:1-101](file://.agent/skills/web-tech-design-validate-skill/README.md#L1-L101)
- [.agent/skills/web-rd-testing-skill/README.md](file://.agent/skills/web-rd-testing-skill/README.md)
- [.agent/skills/web-ui-fidelity-test-skill/README.md](file://.agent/skills/web-ui-fidelity-test-skill/README.md)
- [.agent/skills/web-write-tests-skill/SKILL.md:245-260](file://.agent/skills/web-write-tests-skill/SKILL.md#L245-L260)
- [.agent/skills/web-shared-skill/README.md](file://.agent/skills/web-shared-skill/README.md)
- [.agent/skills/web-arch-doc-skill/SKILL.md](file://.agent/skills/web-arch-doc-skill/SKILL.md)

## 架构总览
下图展示SOP技能与上下游技能的协作关系与调用顺序，体现“先设计、后实现、再测试、最后验收”的闭环。

```mermaid
graph TB
subgraph "设计阶段"
PRD["PRD/需求"] --> TDS["web-tech-design-skill<br/>生成技术方案"]
FIG["截图/Figma"] --> TDS
TDS --> TDV["web-tech-design-validate-skill<br/>门禁校验"]
end
subgraph "实现阶段"
TDV --> Sop["web-feature-dev-sop-skill<br/>SOP执行"]
Sop --> WT["web-write-tests-skill<br/>TDD RED"]
Sop --> RT["web-rd-testing-skill<br/>结构化测试"]
Sop --> UIT["web-ui-fidelity-test-skill<br/>UI保真度"]
end
subgraph "支撑"
SH["web-shared-skill<br/>共享边界"]
AD["web-arch-doc-skill<br/>架构文档"]
end
TDS -.-> SH
TDV -.-> SH
Sop -.-> SH
TDS -.-> AD
```

图表来源
- [.agent/skills/web-feature-dev-sop-skill/SKILL.md:26-35](file://.agent/skills/web-feature-dev-sop-skill/SKILL.md#L26-L35)
- [.agent/skills/web-tech-design-skill/SKILL.md:24-31](file://.agent/skills/web-tech-design-skill/SKILL.md#L24-L31)
- [.agent/skills/web-tech-design-validate-skill/README.md:80-86](file://.agent/skills/web-tech-design-validate-skill/README.md#L80-L86)
- [.agent/skills/web-rd-testing-skill/README.md](file://.agent/skills/web-rd-testing-skill/README.md)
- [.agent/skills/web-ui-fidelity-test-skill/README.md](file://.agent/skills/web-ui-fidelity-test-skill/README.md)
- [.agent/skills/web-write-tests-skill/SKILL.md:245-260](file://.agent/skills/web-write-tests-skill/SKILL.md#L245-L260)
- [.agent/skills/web-shared-skill/README.md](file://.agent/skills/web-shared-skill/README.md)
- [.agent/skills/web-arch-doc-skill/SKILL.md](file://.agent/skills/web-arch-doc-skill/SKILL.md)

## 详细组件分析

### 组件一：web-feature-dev-sop-skill（SOP执行器）
- 角色定位：在页面/路由技术方案已就绪的前提下，推动从实现到验证的完整交付。
- 关键约束：
  - 必须先完成技术方案生成与门禁校验（通过信号）。
  - 若技术方案不足或缺失，不得默认“边做边想”，需先补齐设计。
  - 明确的允许路径、读取范围、允许/禁止的协作技能列表。
- 典型用法：
  - 按技术方案实现页面
  - 补全前端代码结构（hooks/组件/状态）
  - 按SOP驱动完整开发流程

```mermaid
flowchart TD
Start(["开始：收到实现请求"]) --> CheckTD["检查技术方案是否已就绪"]
CheckTD --> |否| ToDesign["切换到设计流程<br/>使用 web-tech-design-skill + 截图/Figma"]
ToDesign --> Gate["等待门禁校验通过"]
Gate --> |通过| Proceed["进入SOP实现阶段"]
CheckTD --> |是| Proceed
Proceed --> Implement["实现页面/路由"]
Implement --> Tests["结构化测试单元/集成/E2E"]
Tests --> Fidelity["UI保真度验证"]
Fidelity --> Done(["交付完成"])
```

图表来源
- [.agent/skills/web-feature-dev-sop-skill/SKILL.md:4-11](file://.agent/skills/web-feature-dev-sop-skill/SKILL.md#L4-L11)
- [.agent/skills/web-feature-dev-sop-sop-skill/SKILL.md:72-80](file://.agent/skills/web-feature-dev-sop-skill/SKILL.md#L72-L80)

章节来源
- [.agent/skills/web-feature-dev-sop-skill/SKILL.md:1-80](file://.agent/skills/web-feature-dev-sop-skill/SKILL.md#L1-L80)
- [.agent/skills/web-feature-dev-sop-skill/README.md:59-78](file://.agent/skills/web-feature-dev-sop-skill/README.md#L59-L78)

### 组件二：web-tech-design-skill（技术方案生成）
- 输入：PRD + 截图/Figma
- 输出：可落地的前端技术方案（章节结构、落地清单、AI编码估时）
- 门禁：产出需通过 web-tech-design-validate-skill 校验，获得“通过信号”后方可进入人工Review与后续开发。

章节来源
- [.agent/skills/web-tech-design-skill/SKILL.md:1-31](file://.agent/skills/web-tech-design-skill/SKILL.md#L1-L31)
- [.agent/skills/web-tech-design-skill/README.md:60-78](file://.agent/skills/web-tech-design-skill/README.md#L60-L78)

### 组件三：web-tech-design-validate-skill（技术方案门禁校验）
- 校验维度：与PRD/架构/设计稿一致性
- 产物：通过信号（✅ Web 技术方案校验通过），用于放行至人工Review与开发

章节来源
- [.agent/skills/web-tech-design-validate-skill/README.md:60-78](file://.agent/skills/web-tech-design-validate-skill/README.md#L60-L78)

### 组件四：web-rd-testing-skill（结构化研发测试）
- 覆盖范围：模块单测、功能集成测、可选Maestro E2E、Lint/类型/构建验证
- 输入：diff/手动范围/全量

章节来源
- [.agent/skills/web-rd-testing-skill/README.md](file://.agent/skills/web-rd-testing-skill/README.md)

### 组件五：web-ui-fidelity-test-skill（UI保真度验证）
- 场景：用户要求保真度验收时启用
- 与SOP配合：在实现与测试之后进行视觉校验

章节来源
- [.agent/skills/web-ui-fidelity-test-skill/README.md](file://.agent/skills/web-ui-fidelity-test-skill/README.md)

### 组件六：web-write-tests-skill（TDD RED阶段）
- 作用：在SOP的TDD RED阶段委托编写测试用例，交由 web-rd-testing-skill 执行并验证
- 输出：测试范围、新增/修改文件、桩代码、RED验证结果、覆盖缺口

章节来源
- [.agent/skills/web-write-tests-skill/SKILL.md:245-260](file://.agent/skills/web-write-tests-skill/SKILL.md#L245-L260)

### 组件七：web-shared-skill（共享边界）
- 作用：为上述技能提供统一的边界引用与协作基线

章节来源
- [.agent/skills/web-shared-skill/README.md](file://.agent/skills/web-shared-skill/README.md)

### 组件八：web-arch-doc-skill（架构文档）
- 场景：项目架构文档缺失时，先梳理架构文档体系，再进入设计与实现

章节来源
- [.agent/skills/web-arch-doc-skill/SKILL.md](file://.agent/skills/web-arch-doc-skill/SKILL.md)

## 依赖关系分析
- 必需依赖：
  - web-tech-design-skill：步骤0门禁，技术方案必须已就绪
  - web-tech-design-validate-skill：技术方案必须通过门禁校验
- 可选依赖：
  - web-arch-doc-skill：架构文档缺失时先梳理
  - web-rd-testing-skill：结构化研发测试
- 协作关系：
  - web-write-tests-skill 与 web-rd-testing-skill、web-test-validate-skill 形成测试闭环
  - SOP执行期间可调用 UI 保真度验证

```mermaid
graph LR
Sop["web-feature-dev-sop-skill"] --> TDS["web-tech-design-skill"]
Sop --> TDV["web-tech-design-validate-skill"]
Sop --> RT["web-rd-testing-skill"]
Sop --> UIT["web-ui-fidelity-test-skill"]
Sop --> WT["web-write-tests-skill"]
TDS --> TDV
TDS -.-> AD["web-arch-doc-skill"]
Sop -.-> SH["web-shared-skill"]
```

图表来源
- [.agent/skills/web-feature-dev-sop-skill/SKILL.md:26-35](file://.agent/skills/web-feature-dev-sop-skill/SKILL.md#L26-L35)
- [.agent/skills/web-tech-design-skill/SKILL.md:24-31](file://.agent/skills/web-tech-design-skill/SKILL.md#L24-L31)
- [.agent/skills/web-write-tests-skill/SKILL.md:245-260](file://.agent/skills/web-write-tests-skill/SKILL.md#L245-L260)

章节来源
- [.agent/skills/web-feature-dev-sop-skill/SKILL.md:26-35](file://.agent/skills/web-feature-dev-sop-skill/SKILL.md#L26-L35)
- [.agent/skills/web-tech-design-skill/SKILL.md:24-31](file://.agent/skills/web-tech-design-skill/SKILL.md#L24-L31)
- [.agent/skills/web-write-tests-skill/SKILL.md:245-260](file://.agent/skills/web-write-tests-skill/SKILL.md#L245-L260)

## 性能考虑
- 门禁前置：在实现前完成技术方案与门禁校验，避免返工与无效编码。
- 测试先行：通过 web-write-tests-skill 委托编写测试，缩短反馈回路。
- 分层测试：优先单元/集成测试，必要时补充E2E，平衡覆盖率与执行效率。
- 架构先行：缺失架构文档时先梳理，减少实现过程中的架构漂移与重构成本。

## 故障排查指南
- 症状：SOP执行被阻断
  - 排查点：技术方案是否已生成并通过门禁校验
  - 处理：使用 web-tech-design-skill 生成方案，再用 web-tech-design-validate-skill 获取通过信号
- 症状：测试未覆盖关键场景
  - 排查点：是否使用 web-write-tests-skill 与 web-rd-testing-skill 的组合
  - 处理：补充测试范围与桩代码，必要时引入 web-test-validate-skill 校验覆盖完整性
- 症状：UI与设计稿存在偏差
  - 排查点：是否启用 web-ui-fidelity-test-skill
  - 处理：基于设计稿进行视觉校验与修正

章节来源
- [.agent/skills/web-feature-dev-sop-skill/SKILL.md:72-80](file://.agent/skills/web-feature-dev-sop-skill/SKILL.md#L72-L80)
- [.agent/skills/web-write-tests-skill/SKILL.md:245-260](file://.agent/skills/web-write-tests-skill/SKILL.md#L245-L260)

## 结论
通过将“设计—实现—测试—验收”固化为SOP，并配套明确的技能依赖与协作规范，团队可以显著提升Web功能开发的一致性与交付质量。建议在项目启动即建立以下习惯：
- 先设计后实现，确保技术方案通过门禁
- TDD RED阶段委托编写测试，快速获得反馈
- 分层测试策略，兼顾效率与质量
- 缺失架构文档时优先梳理，避免实现期反复

## 附录

### A. SOP配置文件与参数说明
- 文件：assets/config.json
- 字段说明：
  - update.repo_url：技能市场仓库地址
  - update.branch：同步分支
  - update.skill_name：技能名称
  - update.auto_update：是否自动更新

章节来源
- [.agent/skills/web-feature-dev-sop-skill/assets/config.json:1-8](file://.agent/skills/web-feature-dev-sop-skill/assets/config.json#L1-L8)

### B. 安装与使用要点
- README中提供了安装脚本与多平台安装路径对照，建议根据团队使用的AI编码平台选择合适的安装方式。
- 使用前确保已安装并启用 web-shared-skill，以及满足前置条件（前端项目、Agent能力、设计输入等）。

章节来源
- [.agent/skills/web-feature-dev-sop-skill/README.md:5-58](file://.agent/skills/web-feature-dev-sop-skill/README.md#L5-L58)