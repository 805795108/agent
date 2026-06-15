# Web技术设计技能

<cite>
**本文引用的文件**
- [web-tech-design-skill/SKILL.md](file://.agent/skills/web-tech-design-skill/SKILL.md)
- [web-tech-design-validate-skill/SKILL.md](file://.agent/skills/web-tech-design-validate-skill/SKILL.md)
- [web-tech-design-skill/references/tech-doc-structure.md](file://.agent/skills/web-tech-design-skill/references/tech-doc-structure.md)
- [web-tech-design-skill/references/prd-input-and-analysis.md](file://.agent/skills/web-tech-design-skill/references/prd-input-and-analysis.md)
- [web-tech-design-skill/references/implementation-and-estimation.md](file://.agent/skills/web-tech-design-skill/references/implementation-and-estimation.md)
- [web-tech-design-validate-skill/references/expected-doc-quality.md](file://.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md)
- [web-shared-skill/references/orchestration-boundary.md](file://.agent/skills/web-shared-skill/references/orchestration-boundary.md)
- [web-shared-skill/references/project-dirs.md](file://.agent/skills/web-shared-skill/references/project-dirs.md)
- [web-arch-doc-skill/SKILL.md](file://.agent/skills/web-arch-doc-skill/SKILL.md)
- [web-design-guidelines/SKILL.md](file://agent-demo/skills/public/web-design-guidelines/SKILL.md)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构总览](#架构总览)
5. [详细组件分析](#详细组件分析)
6. [依赖分析](#依赖分析)
7. [性能考虑](#性能考虑)
8. [故障排查指南](#故障排查指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介
本文件面向Web技术设计与验证技能，系统阐述从PRD生成前端技术设计方案的完整流程，涵盖架构设计、组件划分、实现策略与质量门禁。文档基于仓库内“web-tech-design-skill”“web-tech-design-validate-skill”“web-arch-doc-skill”等技能与参考文件，给出可落地的执行步骤、检查要点与评估方法，并提供最佳实践、设计模式与性能优化建议。

## 项目结构
围绕Web技术设计与验证，仓库内形成“架构梳理—需求分析—技术方案—自校验—人工评审—增量写入”的闭环。关键目录与变量由项目目录约定统一管理，确保不同技能在相同边界内协作。

```mermaid
graph TB
subgraph "项目目录约定默认/覆盖"
ORB["orchestration-boundary.md<br/>默认变量与基线"]
PRJ["project-dirs.md<br/>项目覆盖值"]
end
subgraph "技能与参考"
WADS["web-tech-design-skill/SKILL.md"]
WADV["web-tech-design-validate-skill/SKILL.md"]
ARCH["web-arch-doc-skill/SKILL.md"]
TDS["tech-doc-structure.md"]
PIA["prd-input-and-analysis.md"]
IAE["implementation-and-estimation.md"]
EDQ["expected-doc-quality.md"]
WDGL["web-design-guidelines/SKILL.md"]
end
ORB --> PRJ
PRJ --> WADS
PRJ --> WADV
PRJ --> ARCH
WADS --> TDS
WADS --> PIA
WADS --> IAE
WADS --> WADV
WADV --> EDQ
WADV --> TDS
ARCH --> WADS
WDGL -. 设计合规参考 .-> WADS
```

**图表来源**
- [.agent/skills/web-shared-skill/references/orchestration-boundary.md:16-38](file://.agent/skills/web-shared-skill/references/orchestration-boundary.md#L16-L38)
- [.agent/skills/web-shared-skill/references/project-dirs.md:8-42](file://.agent/skills/web-shared-skill/references/project-dirs.md#L8-L42)
- [.agent/skills/web-tech-design-skill/SKILL.md:54-215](file://.agent/skills/web-tech-design-skill/SKILL.md#L54-L215)
- [.agent/skills/web-tech-design-validate-skill/SKILL.md:71-162](file://.agent/skills/web-tech-design-validate-skill/SKILL.md#L71-L162)
- [.agent/skills/web-arch-doc-skill/SKILL.md:45-154](file://.agent/skills/web-arch-doc-skill/SKILL.md#L45-L154)

**章节来源**
- [.agent/skills/web-shared-skill/references/orchestration-boundary.md:16-38](file://.agent/skills/web-shared-skill/references/orchestration-boundary.md#L16-L38)
- [.agent/skills/web-shared-skill/references/project-dirs.md:8-42](file://.agent/skills/web-shared-skill/references/project-dirs.md#L8-L42)

## 核心组件
- web-tech-design-skill：面向新增需求，结合架构与代码库生成可落地的前端技术方案；强调“仅AI编码估时”，并严格限制Draft阶段写入范围。
- web-tech-design-validate-skill：对技术方案进行门禁式校验，确保与PRD、架构、设计稿一致，结构完整，估时口径正确。
- web-arch-doc-skill：在架构缺失时生成系统架构、数据流、路由表与模块文档，为技术方案设计提供基线。
- 参考文件：tech-doc-structure、prd-input-and-analysis、implementation-and-estimation、expected-doc-quality等，构成设计与校验的统一标准。

**章节来源**
- [.agent/skills/web-tech-design-skill/SKILL.md:54-215](file://.agent/skills/web-tech-design-skill/SKILL.md#L54-L215)
- [.agent/skills/web-tech-design-validate-skill/SKILL.md:71-162](file://.agent/skills/web-tech-design-validate-skill/SKILL.md#L71-L162)
- [.agent/skills/web-arch-doc-skill/SKILL.md:45-154](file://.agent/skills/web-arch-doc-skill/SKILL.md#L45-L154)
- [.agent/skills/web-tech-design-skill/references/tech-doc-structure.md:1-108](file://.agent/skills/web-tech-design-skill/references/tech-doc-structure.md#L1-L108)
- [.agent/skills/web-tech-design-skill/references/prd-input-and-analysis.md:1-99](file://.agent/skills/web-tech-design-skill/references/prd-input-and-analysis.md#L1-L99)
- [.agent/skills/web-tech-design-skill/references/implementation-and-estimation.md:1-74](file://.agent/skills/web-tech-design-skill/references/implementation-and-estimation.md#L1-L74)
- [.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md:1-42](file://.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md#L1-L42)

## 架构总览
Web技术设计与验证的执行路径如下：

```mermaid
sequenceDiagram
participant U as "用户"
participant WADS as "web-tech-design-skill"
participant WADV as "web-tech-design-validate-skill"
participant ARCH as "web-arch-doc-skill"
participant DOCS as "文档体系"
U->>WADS : 提交PRD/设计稿/范围
WADS->>ARCH : 架构缺失时生成基线
ARCH-->>WADS : 返回system-architecture/dataflow/routes
WADS->>WADS : 需求读取与代码分析
WADS->>DOCS : 生成draft技术方案仅$DOCS_DIR/designs
WADS->>WADV : 触发自校验MODULE_TECH_DESIGN_PATH
WADV-->>WADS : 报告与严重等级含通过信号
alt 未通过
WADS->>DOCS : 修订draft并重跑校验
else 通过
U-->>WADS : Review通过并授权合并
WADS->>DOCS : 增量写入routes/dataflow/模块文档
end
```

**图表来源**
- [.agent/skills/web-tech-design-skill/SKILL.md:105-215](file://.agent/skills/web-tech-design-skill/SKILL.md#L105-L215)
- [.agent/skills/web-tech-design-validate-skill/SKILL.md:89-162](file://.agent/skills/web-tech-design-validate-skill/SKILL.md#L89-L162)
- [.agent/skills/web-arch-doc-skill/SKILL.md:64-154](file://.agent/skills/web-arch-doc-skill/SKILL.md#L64-L154)

## 详细组件分析

### 组件A：web-tech-design-skill（技术方案设计）
职责与边界
- 仅在架构文档齐全后执行；Draft阶段仅写入$DOCS_DIR/designs/**，禁止修改$DOCS_ARCH_DIR/**与$DOCS_PAGES_DIR/**。
- 产出必须遵循tech-doc-structure，且仅以AI编码估时为主表。
- 必须先通过web-tech-design-validate-skill自校验，获得“✅ Web 技术方案校验通过”后方可进入人工Review与合并。

关键执行步骤
- Step 1：收集PRD/设计稿/作者/评审时间/分支/关联需求/特殊约束。
- Step 2：读取并理解需求（文件用Read；URL用WebFetch；不可编造）。
- Step 3：架构门禁+代码分析（读取system-architecture/dataflow/routes与模块文档；大型项目限缩范围）。
- Step 4：架构兼容性评估（兼容/需调整）。
- Step 5：生成技术方案（遵循tech-doc-structure；落地清单与估时写入；方案设计原则：路径/签名具体、复用优先、满足对比条件时做对比）。
- Step 6：自校验门禁（执行web-tech-design-validate-skill；未通过必须回环修订；通过后报告末行输出通过信号）。
- Step 7：团队Review确认（仅在通过自校验后；需明确“Review通过+合并授权”）。
- Step 8：增量写入（仅在授权后，追加至routes/dataflow/模块文档，标注来源，冲突时停止）。

```mermaid
flowchart TD
Start(["开始"]) --> CheckArch["检查架构文档<br/>system-architecture/dataflow/routes/module"]
CheckArch --> ArchOK{"齐全？"}
ArchOK --> |否| StopOrGen["停止或执行web-arch-doc-skill生成基线"]
StopOrGen --> CheckArch
ArchOK --> |是| Collect["收集PRD/设计稿/范围"]
Collect --> ReadReq["读取并理解需求<br/>文件/URL；不可编造"]
ReadReq --> AnalyzeCode["架构门禁+代码分析"]
AnalyzeCode --> EvalCompat["架构兼容性评估"]
EvalCompat --> GenDoc["生成技术方案<br/>tech-doc-structure；仅AI编码估时"]
GenDoc --> Validate["执行web-tech-design-validate-skill自校验"]
Validate --> Pass{"通过？"}
Pass --> |否| Revise["修订draft并重跑校验"]
Revise --> Validate
Pass --> |是| Review["人工Review确认需授权合并"]
Review --> Merge{"授权合并？"}
Merge --> |否| KeepDraft["保留draft"]
Merge --> |是| AppendDocs["增量写入routes/dataflow/模块文档"]
AppendDocs --> End(["结束"])
KeepDraft --> End
```

**图表来源**
- [.agent/skills/web-tech-design-skill/SKILL.md:111-215](file://.agent/skills/web-tech-design-skill/SKILL.md#L111-L215)

**章节来源**
- [.agent/skills/web-tech-design-skill/SKILL.md:56-215](file://.agent/skills/web-tech-design-skill/SKILL.md#L56-L215)

### 组件B：web-tech-design-validate-skill（技术方案校验）
职责与边界
- 以只读校验为主，仅写入校验报告与$DOCS_VALIDATE_DIR/**。
- 对模块技术方案与系统架构、PRD、设计稿进行交叉检查；P0项必须通过。
- 当提供client/test/server方案或额外参考文档时，执行P1多方交叉校验。

P0门禁（必须通过）
- 与系统架构一致（路由/渲染策略、数据层、组件分层、样式与主题不得矛盾；架构强制条目不得缺失）。
- 完整性（对照TECH_DESIGN_RULES与架构文档必含章节，检查是否缺块；PRD中模块条目须映射）。
- 与PRD、设计稿不冲突（冲突→Blocker/Major；设计稿未定义处标“待确认”）。
- 需求覆盖（逐项覆盖/部分/未覆盖/明确排除；未覆盖且无正当排除→P0不通过）。
- 文档结构与可执行性（对照expected-doc-quality：缺整块或§3/§4无路径级修改说明→Major；方案对比未触发却无对比表→Major）。
- AI编码估时（仅AI编码主表；完全无估时章节→Blocker；仅有传统人力开发→Major）。

P1多方校验（可选）
- 测试方案一致性（用例与主/异常路径一致；Maestro范围与关键路由一致；Mock与接口假设一致）。
- 服务端方案一致性（接口形态、错误与分页、鉴权与前端数据流描述一致）。
- 其他文档一致性（可比对断言→一致/矛盾/无法判定）。

```mermaid
flowchart TD
VStart(["开始校验"]) --> CollectBase["收集基线<br/>PRD/架构/设计稿/范围"]
CollectBase --> P0["P0逐项核对"]
P0 --> ArchConsistent{"与架构一致？"}
ArchConsistent --> |否| Block["Blocker/Major并记录证据"]
ArchConsistent --> |是| Complete{"完整性？"}
Complete --> |否| Block
Complete --> |是| Align{"与PRD/设计稿一致？"}
Align --> |否| Block
Align --> |是| Coverage{"需求覆盖？"}
Coverage --> |否| Block
Coverage --> |是| Structure{"文档结构与可执行性？"}
Structure --> |否| Major["Major并记录证据"]
Structure --> |是| Est["AI编码估时检查"]
Est --> EstOK{"仅AI编码主表？"}
EstOK --> |否| Major
EstOK --> |是| P1Check{"提供多方输入？"}
P1Check --> |是| Cross["P1交叉矩阵"]
P1Check --> |否| Report["产出报告"]
Cross --> Report
Block --> Report
Major --> Report
Report --> React["输出通过信号或建议修订"]
React --> VEnd(["结束"])
```

**图表来源**
- [.agent/skills/web-tech-design-validate-skill/SKILL.md:95-162](file://.agent/skills/web-tech-design-validate-skill/SKILL.md#L95-L162)
- [.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md:7-42](file://.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md#L7-L42)

**章节来源**
- [.agent/skills/web-tech-design-validate-skill/SKILL.md:71-162](file://.agent/skills/web-tech-design-validate-skill/SKILL.md#L71-L162)
- [.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md:1-42](file://.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md#L1-L42)

### 组件C：web-arch-doc-skill（架构文档梳理）
职责与边界
- 在架构缺失或不完整时生成系统架构、数据流、路由表与模块文档。
- 仅写入文档，不修改业务代码；大型/历史遗留仓库需分阶段、入口驱动梳理。

关键产出
- system-architecture.md：整体分层、技术栈、核心基础设施。
- dataflow.md：状态管理、API请求链路、缓存策略。
- routes.md：路由结构、守卫/中间件、动态路由、布局嵌套。
- 模块功能文档：每个模块的职责、组件、状态、接口、交互。

```mermaid
flowchart TD
AStart(["开始"]) --> Scope{"SCOPE=full/module？"}
Scope --> |full| ScanFull["全量扫描与识别技术栈"]
Scope --> |module| ScanMod["按模块入口驱动扫描"]
ScanFull --> Arch["产出system-architecture.md"]
ScanMod --> Arch
Arch --> Dataflow["产出dataflow.md"]
Dataflow --> Routes["产出routes.md"]
Routes --> Modules["产出模块功能文档"]
Modules --> Consistency["交叉引用一致性校验"]
Consistency --> AEnd(["结束"])
```

**图表来源**
- [.agent/skills/web-arch-doc-skill/SKILL.md:84-154](file://.agent/skills/web-arch-doc-skill/SKILL.md#L84-L154)

**章节来源**
- [.agent/skills/web-arch-doc-skill/SKILL.md:45-154](file://.agent/skills/web-arch-doc-skill/SKILL.md#L45-L154)

### 组件D：参考文件与标准
- tech-doc-structure：技术方案必须遵循的章节大纲，确保文档信息、需求整理、技术方案、相关代码位置、具体代码修改、注意事项、AI编码估时、方案评估与落地清单完整。
- prd-input-and-analysis：需求读取与代码分析的执行协议，包含收集信息、读取与降级策略、结构化提炼、可选理解确认、代码库分析与设计原则。
- implementation-and-estimation：落地清单与AI编码估时的唯一工时口径，要求任务级拆分与三点估算，禁止以传统人力开发作为主表。
- expected-doc-quality：校验对照标准，明确P0结构完整性与估时口径，以及P1可执行性要求。

**章节来源**
- [.agent/skills/web-tech-design-skill/references/tech-doc-structure.md:1-108](file://.agent/skills/web-tech-design-skill/references/tech-doc-structure.md#L1-L108)
- [.agent/skills/web-tech-design-skill/references/prd-input-and-analysis.md:1-99](file://.agent/skills/web-tech-design-skill/references/prd-input-and-analysis.md#L1-L99)
- [.agent/skills/web-tech-design-skill/references/implementation-and-estimation.md:1-74](file://.agent/skills/web-tech-design-skill/references/implementation-and-estimation.md#L1-L74)
- [.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md:1-42](file://.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md#L1-L42)

## 依赖分析
技能间依赖与协作关系如下：

```mermaid
graph LR
PIA["prd-input-and-analysis.md"] --> WADS["web-tech-design-skill"]
TDS["tech-doc-structure.md"] --> WADS
IAE["implementation-and-estimation.md"] --> WADS
EDQ["expected-doc-quality.md"] --> WADV["web-tech-design-validate-skill"]
TDS --> WADV
ORB["orchestration-boundary.md"] --> WADS
ORB --> WADV
ORB --> ARCH["web-arch-doc-skill"]
PRJ["project-dirs.md"] --> WADS
PRJ --> WADV
PRJ --> ARCH
ARCH --> WADS
WADS --> WADV
```

**图表来源**
- [.agent/skills/web-tech-design-skill/SKILL.md:24-35](file://.agent/skills/web-tech-design-skill/SKILL.md#L24-L35)
- [.agent/skills/web-tech-design-validate-skill/SKILL.md:26-31](file://.agent/skills/web-tech-design-validate-skill/SKILL.md#L26-L31)
- [.agent/skills/web-arch-doc-skill/SKILL.md:23-26](file://.agent/skills/web-arch-doc-skill/SKILL.md#L23-L26)

**章节来源**
- [.agent/skills/web-tech-design-skill/SKILL.md:24-35](file://.agent/skills/web-tech-design-skill/SKILL.md#L24-L35)
- [.agent/skills/web-tech-design-validate-skill/SKILL.md:26-31](file://.agent/skills/web-tech-design-validate-skill/SKILL.md#L26-L31)
- [.agent/skills/web-arch-doc-skill/SKILL.md:23-26](file://.agent/skills/web-arch-doc-skill/SKILL.md#L23-L26)

## 性能考虑
- 估时口径统一：仅使用AI编码估时（任务级+三点估算），避免传统人力开发主表导致的偏差与主观性。
- 落地清单驱动：通过PRD→实现映射表、变更面清单、数据与请求序列、契约与类型、验收与测试对齐，确保方案可执行、可追踪。
- 大型项目限缩范围：在代码库分析阶段优先与需求相关的目录，再扩展到公共模块，减少扫描成本。
- 增量写入与标注来源：合并时仅追加内容并标注来源，降低冲突概率，提升可维护性。

## 故障排查指南
常见问题与处理
- 架构文档缺失：在执行前检查system-architecture/dataflow/routes/module文档是否存在；缺失时先执行web-arch-doc-skill生成基线。
- 需求不可获取：URL不可访问或内容为空时，不得编造需求；需用户导出PDF/Markdown或解决登录问题后继续。
- 估时不合规：仅AI编码主表且含任务级拆分与三点估算；传统人力开发主表或仅写“共计X天”属于Major/Blocker。
- 结构不完整：缺少文档信息、需求整理、技术方案、相关代码位置、具体代码修改、注意事项、AI编码估时等整块内容。
- 设计稿冲突：与截图/Figma关键UI区块/主路径冲突需标注并处理；未定义处标“待确认”。

**章节来源**
- [.agent/skills/web-tech-design-skill/SKILL.md:75-104](file://.agent/skills/web-tech-design-skill/SKILL.md#L75-L104)
- [.agent/skills/web-tech-design-validate-skill/SKILL.md:95-134](file://.agent/skills/web-tech-design-validate-skill/SKILL.md#L95-L134)
- [.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md:7-42](file://.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md#L7-L42)

## 结论
通过“架构基线—需求分析—技术方案—自校验—人工评审—增量写入”的闭环，Web技术设计与验证技能确保方案可落地、可追溯、可评估。统一的文档结构、严格的估时口径与门禁式校验，显著提升设计质量与交付效率。建议在实践中持续完善参考文件与项目目录约定，保障跨技能协作的一致性与稳定性。

## 附录
- 技术文档标准结构与质量要求
  - 必备章节：文档信息、需求整理、技术方案、相关代码位置、具体代码修改、注意事项、AI编码估时、方案评估（可选）、落地清单。
  - 质量标准：结构完整性（P0）、估时口径（仅AI编码主表）、可执行性（路径级、可复用资源、方案对比触发条件时的对比表）。
- 最佳实践与设计模式
  - 复用优先：优先使用现有组件/Hook/工具/已引入第三方库。
  - 路由与数据流对齐：新需求应在既有分层与路由/数据流内实现，避免新增基础设施或依赖。
  - 设计合规：参考Web Interface Guidelines，关注可访问性、可用性与设计一致性。
- 性能优化建议
  - 估时精细化：任务级拆分与三点估算，结合风险缓冲。
  - 落地清单可视化：通过映射表、变更面、数据序列与契约类型，确保实现路径清晰。
  - 增量更新策略：仅追加、标注来源、冲突即停，减少回溯成本。

**章节来源**
- [.agent/skills/web-tech-design-skill/references/tech-doc-structure.md:9-108](file://.agent/skills/web-tech-design-skill/references/tech-doc-structure.md#L9-L108)
- [.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md:7-42](file://.agent/skills/web-tech-design-validate-skill/references/expected-doc-quality.md#L7-L42)
- [.agent/skills/web-tech-design-skill/references/implementation-and-estimation.md:34-74](file://.agent/skills/web-tech-design-skill/references/implementation-and-estimation.md#L34-L74)
- [agent-demo/skills/public/web-design-guidelines/SKILL.md:1-40](file://agent-demo/skills/public/web-design-guidelines/SKILL.md#L1-L40)