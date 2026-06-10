# 知识库 UI 改造计划 — 参考 FastGPT 支持新建知识库

## 背景

当前 agent-demo 的知识库页面 (`/workspace/knowledge`) 是一个只读的仪表板，展示缺陷知识库的统计数据、检索测试和治理信息。无法新建、编辑或删除知识库。

本次改造目标：参考 FastGPT 的知识库 UI，让知识库页面支持新建两种类型的知识库：
- **通用知识库** — 创建后的管理 UI 完全参考 FastGPT（数据管理、搜索测试、配置）
- **缺陷知识库** — 保持现有行为不变（预置单例，不可用户创建/删除）

---

## 一、数据模型设计

### 1.1 知识库实例元数据（JSONL 存储）

文件: `services/kb/defect-kb-data/knowledge_bases.jsonl`

```json
{
  "id": "kb-<uuid8>",
  "type": "general | defect",
  "name": "我的文档知识库",
  "avatar": "",
  "description": "...",
  "created_at": "2026-06-09T...",
  "updated_at": "2026-06-09T...",
  "config": {
    "chunk_size": 1000,
    "overlap": 120,
    "embedding_model": "default"
  }
}
```

缺陷知识库为预置单例（`id: kb-defect-default`），服务启动时自动创建。

### 1.2 前端类型定义扩展

文件: `frontend/src/core/knowledge/type.ts`

新增类型：`KBType`、`KnowledgeBase`、`CreateKBRequest`、`UpdateKBRequest`

---

## 二、后端 API 改造

### 2.1 KB Service 层 — 新增 CRUD 端点

文件: `services/kb/server/kb_service.py`

| 方法 | 路径 | 用途 |
|------|------|------|
| GET | `/api/v1/kb/list` | 列出所有知识库 |
| POST | `/api/v1/kb/create` | 创建知识库 |
| POST | `/api/v1/kb/{kb_id}/update` | 更新知识库元数据 |
| POST | `/api/v1/kb/{kb_id}/delete` | 删除知识库 |
| GET | `/api/v1/kb/{kb_id}/detail` | 获取知识库详情 + 统计 |
| POST | `/api/v1/kb/{kb_id}/docs/ingest` | 向通用知识库导入文档 |
| GET | `/api/v1/kb/{kb_id}/collections` | 列出知识库内的文件集合 |

### 2.2 Knowledge Client — 新增方法

文件: `backend/packages/harness/agent_demo/knowledge/client.py`

新增: `kb_list`, `kb_create`, `kb_update`, `kb_delete`, `kb_detail`, `kb_ingest_doc`, `kb_collections`

### 2.3 Gateway 路由 — 新增代理端点

文件: `backend/app/gateway/routers/knowledge.py`

新增 Pydantic 模型: `CreateKBRequest`, `UpdateKBRequest`

新增 7 个端点代理到 KB Service，沿用现有 `_to_gateway_error()` 错误处理。

---

## 三、前端页面结构改造

### 3.1 路由结构

```
当前:
  /workspace/knowledge           → knowledge-workspace.tsx（单页面仪表板）

目标:
  /workspace/knowledge           → 知识库列表页（卡片网格）
  /workspace/knowledge/[kbId]    → 知识库详情页（Tab 切换）
```

### 3.2 组件树

```
src/app/workspace/knowledge/
  page.tsx                              (修改: 渲染 KnowledgeListPage)
  [kbId]/
    page.tsx                            (新建: 渲染 KnowledgeDetailLayout)

src/components/workspace/knowledge/
  knowledge-list-page.tsx               (新建: 列表页主组件)
  knowledge-card.tsx                    (新建: 知识库卡片)
  create-kb-modal.tsx                   (新建: 创建知识库弹窗)
  delete-kb-confirm.tsx                 (新建: 删除确认弹窗)
  kb-type-badge.tsx                     (新建: 类型标签)

  detail/
    knowledge-detail-layout.tsx         (新建: 详情页 Tab 容器)
    kb-data-management.tsx              (新建: 数据管理 Tab)
    kb-search-test.tsx                  (新建: 搜索测试 Tab)
    kb-config-panel.tsx                 (新建: 配置面板 Tab)

  defect-kb/
    defect-kb-dashboard.tsx             (新建: 现有 knowledge-workspace.tsx 内容原样迁移)
```

### 3.3 关键组件说明

#### 知识库列表页 (`knowledge-list-page.tsx`)
参考 FastGPT `dataset/list/index.tsx`:
- 顶部: 标题 + 搜索框 + 「新建」下拉按钮（DropdownMenu）
- 下拉菜单: "通用知识库"（可创建）/ "缺陷知识库"（预置，灰色不可选）
- 主体: CSS Grid 卡片列表（响应式 2-4 列）
- 空状态提示

#### 知识库卡片 (`knowledge-card.tsx`)
参考 FastGPT `List.tsx` `renderDatasetCard()`:
- 头像 + 名称 + 描述（2行截断）
- 类型标签（通用=蓝色，缺陷=琥珀色）
- 统计信息: chunk 数 / 集合数
- 悬浮: 边框高亮 + "..." 更多菜单（编辑信息 / 删除）
- 点击: 通用→跳转详情页，缺陷→跳转缺陷仪表板

#### 创建知识库弹窗 (`create-kb-modal.tsx`)
参考 FastGPT `CreateModal.tsx`:
- 名称（必填，≤50字）+ 头像（简单 emoji/颜色选择）
- 描述（可选）
- MVP 阶段不含向量模型/Agent 模型选择器（使用全局默认配置）
- 提交后跳转到详情页

#### 知识库详情页 (`knowledge-detail-layout.tsx`)
参考 FastGPT 详情页 Tab 结构:
- 顶部: 面包屑 + 名称 + 类型标签
- Tab 导航（使用 shadcn/ui Tabs）:
  - **数据管理**（默认）: 文件集合列表 + "添加文件"按钮 + 文本粘贴导入
  - **搜索测试**: 从现有 workspace 搜索区域提取，范围限定到当前 KB
  - **配置**: 名称/描述/分片配置编辑 + 删除按钮

#### 缺陷知识库仪表板 (`defect-kb-dashboard.tsx`)
**现有 `knowledge-workspace.tsx` 内容原样迁移，不做任何修改。**

---

## 四、前端 API / Hooks 层

### 4.1 API 函数 (`api.ts` 新增)

```typescript
loadKnowledgeBases()        → GET  /api/knowledge/kb/list
createKnowledgeBase(req)    → POST /api/knowledge/kb/create
updateKnowledgeBase(id,req) → POST /api/knowledge/kb/{id}/update
deleteKnowledgeBase(id)     → DELETE /api/knowledge/kb/{id}
loadKnowledgeBaseDetail(id) → GET  /api/knowledge/kb/{id}
ingestKBDocument(id, doc)   → POST /api/knowledge/kb/{id}/docs/ingest
loadKBCollections(id)       → GET  /api/knowledge/kb/{id}/collections
```

### 4.2 React Query Hooks (`hooks.ts` 新增)

`useKnowledgeBases()`, `useKnowledgeBaseDetail(id)`, `useCreateKB()`, `useUpdateKB()`, `useDeleteKB()`, `useIngestKBDocument()`, `useKBCollections(id)`

---

## 五、任务分解与执行顺序

### Phase 1: 后端基础（优先，前端依赖它）

| 任务 | 文件 | 描述 |
|------|------|------|
| B1 | `services/kb/server/kb_service.py` | KB 注册表 CRUD 函数 + JSONL 读写 + 缺陷 KB 单例自动种子 |
| B2 | `services/kb/server/kb_service.py` | KB Service HTTP 路由 (`/api/v1/kb/*`) |
| B3 | `backend/.../knowledge/client.py` | KnowledgeClient 新增 7 个方法 |
| B4 | `backend/.../routers/knowledge.py` | Gateway 新增 7 个代理端点 + Pydantic 模型 |

### Phase 2: 前端 API 层

| 任务 | 文件 | 描述 |
|------|------|------|
| F1 | `frontend/src/core/knowledge/type.ts` | 新增类型定义 |
| F2 | `frontend/src/core/knowledge/api.ts` | 新增 7 个 API 函数 |
| F3 | `frontend/src/core/knowledge/hooks.ts` | 新增 7 个 React Query Hooks |

### Phase 3: 前端列表页

| 任务 | 文件 | 描述 |
|------|------|------|
| F5 | `kb-type-badge.tsx` | 类型标签组件 |
| F6 | `knowledge-card.tsx` | 知识库卡片组件 |
| F7 | `create-kb-modal.tsx` | 创建弹窗 |
| F8 | `delete-kb-confirm.tsx` | 删除确认弹窗 |
| F9 | `knowledge-list-page.tsx` | 列表页主组件 |
| F10 | `knowledge/page.tsx` | 修改路由入口 |

### Phase 4: 前端详情页

| 任务 | 文件 | 描述 |
|------|------|------|
| F11 | `defect-kb-dashboard.tsx` | 现有内容原样迁移 |
| F12 | `kb-data-management.tsx` | 数据管理 Tab |
| F13 | `kb-search-test.tsx` | 搜索测试 Tab |
| F14 | `kb-config-panel.tsx` | 配置面板 Tab |
| F15 | `knowledge-detail-layout.tsx` | 详情页 Tab 容器 |
| F16 | `[kbId]/page.tsx` | 新建详情路由 |

### Phase 5: 清理

| 任务 | 文件 | 描述 |
|------|------|------|
| F17 | `knowledge-workspace.tsx` | 删除旧组件 |

---

## 六、关键设计决策

1. **缺陷 KB 为预置单例** — 服务启动自动创建，用户不可创建/删除，保持所有现有 Agent 工作流兼容
2. **JSONL 存储 KB 元数据** — 与项目 "JSONL is truth" 原则一致，无需额外数据库
3. **MVP 不含模型选择器** — 向量/Agent/VLM 模型选择延后，使用 `config.yaml` 全局默认配置
4. **Tailwind CSS + shadcn/ui** — 所有新组件使用现有 UI 原语（Dialog, DropdownMenu, Tabs, Card, Badge 等）
5. **缺陷 KB 仪表板零修改** — 原样迁移到子路由，所有治理/检索功能保持不变

---

## 七、涉及文件汇总

**后端修改（3 个文件）:**
- `services/kb/server/kb_service.py`
- `backend/packages/harness/agent_demo/knowledge/client.py`
- `backend/app/gateway/routers/knowledge.py`

**前端修改（4 个文件）:**
- `frontend/src/core/knowledge/type.ts`
- `frontend/src/core/knowledge/api.ts`
- `frontend/src/core/knowledge/hooks.ts`
- `frontend/src/app/workspace/knowledge/page.tsx`

**前端新建（11 个文件）:**
- `frontend/src/app/workspace/knowledge/[kbId]/page.tsx`
- `frontend/src/components/workspace/knowledge/knowledge-list-page.tsx`
- `frontend/src/components/workspace/knowledge/knowledge-card.tsx`
- `frontend/src/components/workspace/knowledge/create-kb-modal.tsx`
- `frontend/src/components/workspace/knowledge/delete-kb-confirm.tsx`
- `frontend/src/components/workspace/knowledge/kb-type-badge.tsx`
- `frontend/src/components/workspace/knowledge/defect-kb/defect-kb-dashboard.tsx`
- `frontend/src/components/workspace/knowledge/detail/knowledge-detail-layout.tsx`
- `frontend/src/components/workspace/knowledge/detail/kb-data-management.tsx`
- `frontend/src/components/workspace/knowledge/detail/kb-search-test.tsx`
- `frontend/src/components/workspace/knowledge/detail/kb-config-panel.tsx`

**前端删除（1 个文件）:**
- `frontend/src/components/workspace/knowledge/knowledge-workspace.tsx`

---

## 八、验证方案

1. **后端验证**: 启动 KB Service + Gateway，用 curl 测试 `/api/knowledge/kb/*` 全部 CRUD 端点
2. **列表页验证**: 访问 `/workspace/knowledge`，确认卡片网格展示、新建按钮、搜索过滤正常
3. **创建流程验证**: 点击新建→选择通用知识库→填写名称→创建→自动跳转详情页
4. **详情页验证**: 确认数据管理/搜索测试/配置三个 Tab 正常切换，数据可编辑保存
5. **缺陷 KB 验证**: 确认缺陷 KB 卡片始终存在，点击后展示原有仪表板，功能不受影响
6. **删除流程验证**: 通用 KB 可删除，缺陷 KB 不可删除
