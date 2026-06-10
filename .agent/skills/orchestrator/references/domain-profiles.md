# Domain Profiles — 域档案

> **编排器子协议**：在 orchestrator Step 1 域选择展示时加载，为用户提供每个域的「主入口 / 典型工作流 / 跨域协作」说明，辅助用户选择正确的域。
>
> 本文档**不替代**自动发现机制——技能清单与依赖图仍由 [domain-discovery.md](domain-discovery.md) 实时扫描生成，本文件只为已发现的域追加"性格档案"。新增域时按本文档模板追加一节即可。

---

## 通用约定

每个域档案包含：

- **完整名称**（中英文）
- **覆盖范围**（一句话说明）
- **主入口 skill**（用户从哪个 skill 开始最自然）
- **典型工作流**（一条至两条的端到端编排链）
- **关键 React 对**（迭代校验循环）
- **共享 reference**（不可单独执行的 shared 包，如有）
- **跨域协作**（与其他域如何衔接）
- **最小输入**（启动该域工作流时用户至少要提供什么）

---

## 域 0：`backend` — 服务端需求开发 SOP（Python + FastAPI + LangGraph）

### 覆盖范围

服务端（`agent-demo/backend/`，Python 3.12 · FastAPI · LangGraph · deerflow-harness）需求的端到端 SOP：开启迭代 → 生成 PRD → PRD 优化 → 系统设计优化 → 任务拆分 → 按计划开发（TDD + 场景测试 + Check 审查）。全程围绕单一活跃迭代目录 `ai-docs/iter-NNN-*/` 沉淀产物。

### 主入口 skill

| 用户意图关键词 | 主入口 |
|--------------|--------|
| 开启迭代 / 新需求 | `start-iteration` |
| 写 PRD / 生成需求文档 | `prd` |
| PRD 优化 / 校验 PRD | `prd-opt` |
| 出系统设计 / 技术方案 | `backend-system-design`（可选，生成 SD） |
| 系统设计优化 / 校验设计 | `system-design-opt` |
| 拆分任务 / 生成开发任务 | `split-task` |
| 按计划开发 / 批量执行任务 | `planned-development` |

### 典型工作流

```
start-iteration              开启并激活迭代（ai-docs/iter-NNN-*/）
   ↓
prd                          生成高质量 PRD → docs/prd/prd-{feature}.md
   ↓
prd-opt                      检查 → 决策 → 修复（内置三步闭环）
   ↓
system-design-opt            4 Inspector 全并行校验设计（可选前置 backend-system-design 生成 SD）
   ↓
split-task                   检测变更 → 拆分任务 → 校验覆盖 → 自动修复
   ↓
planned-development          逐任务 TDD → 场景测试 → Check 审查 + 即时回归
```

### 关键 React 对

| 内置闭环 | 说明 |
|---------|------|
| `prd-opt` | 自身即 检查→决策→修复 闭环（claude-inspector + prd-pm），非编排器级 target↔validator 对 |
| `system-design-opt` | 自身即 4 Inspector 并行校验 + software-architect 决策修复闭环 |

### 共享 reference（不参与编排）

- `shared/project-config.md` — 子代理名 / 测试命令 / 文档与规范路径占位符
- `shared/interaction-protocol.md` — 交互纪律（决策点必须 `AskQuestion` 暂停）

### 跨域协作

| 与 … | 协作方式 |
|------|---------|
| **`qa` 域** | `split-task` 产出的任务与 `system-design-opt` 校验过的 API 合约，可交由 `qa` 域生成 UAT 自动化测试 |
| **`web` 域** | 同一 PRD 既驱动服务端 SOP，也驱动 `web` 域前端方案 |

### 最小输入

| 入口 | 最小输入 |
|------|---------|
| `start-iteration` | 迭代简述（kebab-case 英文） |
| `prd` | 功能/需求描述（发现阶段会追问） |
| `system-design-opt` | PRD + 系统设计 + DB Schema + 业务规则文档路径 |

---

## 域 1：`web` — Web 前端（Next.js + React）

> ✅ **已落地**：11 个 `web-*` skill（10 个参与编排 + `web-shared-skill` 共享 reference）已从 `cultural-tourism-game` 移植到 `.agent/skills/` 并适配本项目。路径变量在 [`web-shared-skill/references/project-dirs.md`](../../web-shared-skill/references/project-dirs.md) 覆盖为 agent-demo 目录；测试框架改为 Vitest + Playwright；内网 skill-market 自动更新已禁用。前端编码规范见 `.qoder/rules/frontend-app.mdc`。

### 覆盖范围

Web 前端（`agent-demo/frontend/`，Next.js 16 App Router · React 19 · TypeScript · Tailwind 4 · TanStack Query · LangGraph SDK）的全生命周期：架构梳理 → 技术方案 → 端到端实现 → 测试（Vitest 单元/组件 + Playwright E2E）→ UI 还原度 → bug / issue 修复。**本项目前端是 LangGraph 对话 UI，无 Prisma / 无数据库 Server Actions 层**（涉及数据/状态层时用 TanStack Query + LangGraph SDK）。

### 主入口 skill

| 用户意图关键词 | 主入口 |
|--------------|--------|
| 梳理 / 架构文档 | `web-arch-doc-skill` |
| PRD 转方案 / AI 估时 | `web-tech-design-skill` |
| 端到端实现 | `web-feature-dev-sop-skill` |
| 写测试 / TDD | `web-write-tests-skill` |
| 跑测试 | `web-rd-testing-skill` |
| 修 bug / 修 UI | `web-fix-bug-ui-skill` |
| 修 Issue / Jira | `web-issue-fix-skill` |
| 对齐设计稿 | `web-ui-fidelity-test-skill` |

### 典型工作流

```
（上游，复用 backend 域）start-iteration → prd → prd-opt  ⇒ 产出 PRD 到 docs/prd/
   ↓ web 链以该 PRD 为输入（PRD_DEFAULT=docs/prd/prd.md）
web-arch-doc-skill           （架构缺失时）
   ↓
web-tech-design-skill        PRD → 技术方案
   ↺ React: web-tech-design-validate-skill（≤3 轮，pass: ✅ Web 技术方案校验通过）
   ↓ Review 通过
web-feature-dev-sop-skill    端到端（TDD）
   ├─→ web-write-tests-skill   ↺ React: web-test-validate-skill（≤3 轮，pass: ✅ 测试覆盖校验通过）
   ├─→ web-rd-testing-skill    （pnpm test / test:e2e / lint / typecheck）
   └─→ web-ui-fidelity-test-skill（可选）
Bug 支线：web-issue-fix-skill → web-fix-bug-ui-skill
```

### 关键 React 对

| Target | Validator | pass_signal |
|--------|-----------|-------------|
| `web-tech-design-skill` | `web-tech-design-validate-skill` | `✅ Web 技术方案校验通过` |
| `web-write-tests-skill` | `web-test-validate-skill` | `✅ 测试覆盖校验通过` |

### 共享 reference（不参与编排）

- `web-shared-skill/` — 提供 `orchestration-boundary.md`（边界 + 目录变量）/ `project-dirs.md`（本项目目录覆盖）。`skill-update-strategy.md` 为原内网更新流程，本项目已禁用、仅留档。

### 跨域协作

| 与 … | 协作方式 |
|------|---------|
| **`backend` 域** | 复用 `start-iteration` 开启迭代、`prd` / `prd-opt` 产出的 PRD（`docs/prd/`）作为 web 链 `PRD_PATH` 输入；前后端共享同一份 PRD 与迭代 |
| **`qa` 域** | 研发自测交给 `web-rd-testing-skill`；后续 UAT 自动化可由 `qa` 域接管（落地后） |

### 最小输入

| 入口 | 最小输入 |
|------|---------|
| `web-tech-design-skill` | PRD 路径 + 设计稿（截图 / Figma 链接） |
| `web-feature-dev-sop-skill` | 页面 / 路由 + 已通过校验的技术方案 |

---

## 域 2：`qa` — QA 自动化（Test Generation & Execution）

> 🚧 **部分规划中**：当前实际落地的 `qa` skill 仅 `jira-bug` 与 `create-bug-issue`（含 `claude-create-bug-issue` 变体）。本节描述的 `generate-testcases` / `validate-testcases` / `generate-api-tests` / `validate-api-tests` / `generate-miniprogram-tests` / `execute-tests` / `miniprogram-mcp` 等**在当前项目 `.agent/skills/` 下不存在**，为规划蓝图，尚未落地。

### 覆盖范围

QA 域聚焦"YAML 测试用例 → 自动化代码 → 校验 → 执行"的端到端链路，覆盖 API 测试（pytest）、Web UI 测试（Maestro / Cypress）、小程序 UI 测试（Minium Python）。**与 `web-write-tests-skill` 的研发自测链路独立**。

### 主入口 skill

| 用户意图关键词 | 主入口 |
|--------------|--------|
| 生成测试用例 / YAML 用例 / 写用例 | `generate-testcases` |
| 校验测试用例 | `validate-testcases` |
| 生成 API 测试代码 / pytest | `generate-api-tests` |
| 校验 API 测试 | `validate-api-tests` |
| 生成小程序 UI 测试 / Minium | `generate-miniprogram-tests` |
| 校验小程序 UI 测试 | `validate-miniprogram-tests` |
| 跑测试 / 执行所有测试 | `execute-tests` |
| 创建 Bug Issue | `create-bug-issue` |
| 小程序 MCP / 元素树 | `miniprogram-mcp`（基础设施，不直接触发） |

### 典型工作流

#### 工作流 A：从需求到 UAT 自动化测试

```
generate-testcases           PRD → YAML 用例
   ↺ React: validate-testcases（≤3 轮）
   ↓
generate-api-tests           YAML → pytest 代码
   ↺ React: validate-api-tests
   或
generate-miniprogram-tests   YAML → Minium Python flow（调用 miniprogram-mcp）
   ↺ React: validate-miniprogram-tests
   ↓
execute-tests                统一执行入口
   ↓ 失败时
create-bug-issue             从失败用例创建 Issue
```

### 关键 React 对

| Target | Validator | pass_signal（参各 SKILL.md） |
|--------|-----------|------|
| `generate-testcases` | `validate-testcases` | `最终裁决: PASS` |
| `generate-api-tests` | `validate-api-tests` | `最终裁决: PASS` |
| `generate-miniprogram-tests` | `validate-miniprogram-tests` | `最终裁决: PASS` |

### 跨域协作

| 与 … | 协作方式 |
|------|---------|
| **`web` 域** | 共用 `frontend-admin/` 代码库与契约；UAT 链路独立于 `web-write-tests-skill` |

### 最小输入

| 入口 | 最小输入 |
|------|---------|
| `generate-testcases` | PRD 路径 |
| `execute-tests` | 测试目录或全量套件标记 |

---

## 域选择决策树

```
用户描述任务
    │
    ├─ 关键词含 "需求开发 / 开启迭代 / 写 PRD / 系统设计 / 拆分任务 / 按计划开发 /
    │            FastAPI / LangGraph / 后端 / 服务端 / deerflow"
    │   → 进入 backend 域
    │
    ├─ 关键词含 "Web / Next.js / React / 后台 / Server Action / Prisma / 管理系统"
    │   → 进入 web 域
    │
    ├─ 关键词含 "测试用例 / YAML / pytest / Maestro / Cypress / UAT 自动化 / 接口测试 / 跑测试"
    │   → 进入 qa 域
    │
    └─ 无明确关键词
        → 询问用户"这次是 backend、web 还是 qa？"
```

---

## 维护

**新增域时**：

1. 至少 1 个 SKILL.md 声明新 `domain` 值
2. 在本文档追加一节，遵循"覆盖范围 / 主入口 / 典型工作流 / React 对 / 共享 reference / 跨域协作 / 最小输入" 7 字段模板
3. 在「域选择决策树」追加关键词规则

**移除 / 重命名域时**：

1. 同步更新本文档对应章节
2. 检查跨域协作引用，避免死链

> **回归红线**：本文档与实际 SKILL.md 的 frontmatter 不一致时，**以 SKILL.md 为准**；orchestrator Step 1 仍按 [domain-discovery.md](domain-discovery.md) 实时扫描结果展示，本文件仅辅助理解。
