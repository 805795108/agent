---
name: create-bug-issue
description: 从一句话 Bug 描述自动分类归属端和 PRD 模块，组装标准格式 Bug 报告，并提交 GitHub Issue。当用户要求报 Bug、创建 Issue、提交缺陷、记录问题时使用。支持代码级诊断定位、截图/视频上传、GitHub Label 自动创建。
domain: qa
---

# 从 Bug 描述到 GitHub Issue

> `{TEST_DATA_ROOT}` = config.yaml 中 `paths.test_data_root` 的值，首次接入新项目时必须确认该配置。

交互式引导，从一句话 Bug 描述出发，自动识别所属 PRD 模块、通过代码级追踪判定问题归属端（客户端/服务端/前端，支持多端），组装标准格式的 Bug 报告文案，附带截图/视频后提交为 GitHub Issue，自动创建缺失的 Label。

## 使用方法

在 Cursor 中直接对 AI 说以下任一触发语：

- "报个 Bug：首页推荐流上滑后出现重复内容"
- "提交一个 Issue：播放页选集弹窗打不开"
- "创建缺陷：登录后收藏数据丢失"

AI 会自动激活本 Skill，进入交互式工作流。你只需：

1. **给出一句话描述**（必须）
2. **确认或修改 AI 的分类结果**（模块、归属端、优先级）
3. **确认生成的 Bug 报告文案**
4. **可选提供截图/视频本地路径**
5. **确认提交到 GitHub**

全程通过 AskQuestion 交互，不会静默提交。

## 前置条件

- GitHub MCP 已配置且可访问 `kkmh-org/Sway` 仓库
- PRD 文件目录可访问：`prd/specs/`（具体文件由工作流第一步询问用户确定）
- API 文档可访问：`contracts/openapi.yaml` + `docs/api-business-rules.md`
- 分类配置可访问：[module-classifier.yaml](module-classifier.yaml)

## 工作流程

### 第一步：接收 Bug 描述

用户给出一句话 Bug 描述。示例：

- "首页推荐流上滑后偶尔出现重复内容"
- "剧场页分类标签显示为空"
- "未登录状态点击收藏没有弹出登录页"

### 第 1.5 步：确认 PRD 文件路径

使用 AskQuestion 询问用户：

```
请输入本次 Bug 关联的 PRD 文件路径：
（输入框，如 prd/specs/product-requirement.md）
```

记录用户输入的 PRD 路径，后续步骤中使用该路径读取需求文档。

### 第二步：模块识别与语义初判

1. 读取 [module-classifier.yaml](module-classifier.yaml) 中的 `modules` 和 `shared_components`
2. 用 Bug 描述中的关键词匹配模块的 `keywords` 列表
3. 交叉参考用户指定的 PRD 文件中该模块的功能描述确认匹配
4. 交叉参考 `docs/api-business-rules.md` 初判问题属于数据侧还是展示侧
5. 从匹配模块的 `features` 列表中定位最相关的功能点
6. 输出初步分类：
   - 模块：如 `P001-首页`
   - 功能点：如 `全屏推荐流加载与展示`
   - 关联 API：如 `GET /api/v1/home/feed`
   - 初判归属端：基于下方语义规则

**语义初判规则**：

| 现象类别 | 初判归属 |
|---------|---------|
| UI 显示错乱/布局异常/动画卡顿/手势失效 | 客户端 |
| 数据缺失/数据错误/排序异常/业务规则不符 | 服务端 |
| Web/H5 页面渲染问题 | 前端 |
| 同时涉及展示和数据（如"显示重复内容"） | 待定，进入第三步代码诊断 |

### 第三步：代码级诊断（可选）

对初判为"待定"或用户希望精确定位的场景，执行代码级追踪。

1. 从 `module-classifier.yaml` 获取该模块的 `code_paths`
2. **Backend 追踪**：搜索 Controller → ServiceImpl，检查业务逻辑（过滤、去重、缓存、权限）
3. **Recommend 追踪**（推荐相关）：搜索 ApplicationService，检查算法逻辑
4. **Client 追踪**：搜索 ViewModel → View，检查数据处理（分页拼接、本地缓存、状态同步）
5. 记录代码线索：文件路径 + 关键代码行 + 逻辑描述

**追踪链路**：

```
Bug 描述 → 匹配 API 端点(openapi.yaml)

Backend:  Controller → ServiceImpl → Mapper/Repository
Recommend: FeignClient → Controller → ApplicationService → DomainService
Client:   ViewModel(数据处理) → View(渲染)
```

**输出格式**：

```
诊断结果:
  归属端: 服务端（主要）+ 客户端（次要）
  判定依据:
    - [服务端] FeedServiceImpl.java L45: 未对推荐结果做跨页去重
    - [客户端] HomeViewModel.swift L120: appendItems 未检查重复 ID
```

### 第四步：确认分类（AskQuestion）

向用户展示诊断结果，使用 AskQuestion 确认。支持多端归属：

```
分类结果:
  模块: P001-首页 > 全屏推荐流加载与展示
  归属端: 服务端（主要），客户端（次要）
  关联 API: GET /api/v1/home/feed

○ 确认
○ 修改归属端
○ 修改模块
○ 跳过代码诊断，手动指定
```

### 第五步：生成前提条件和步骤

从以下来源自动填充：

- **已有测试用例**：搜索 `{TEST_DATA_ROOT}/testcases/` 中匹配模块的 YAML 文件，提取 preconditions 和 steps 作为模板
- **PRD**：提取该功能点的用户操作流程描述
- **API 业务规则**：补充数据侧的前置条件（如"用户已登录"、"作品为上架状态"）

展示给用户确认或修改。

### 第六步：判定优先级

根据功能分类判定优先级建议：

- **P0**：核心闭环功能阻断（页面加载失败、核心导航不可用、用户数据写入丢失）
- **P1**：重要功能体验下降但不阻断核心流程（数据展示不完整、跨页面状态不同步）
- **P2**：次要功能、外观细节、边界场景

使用 AskQuestion 让用户确认或覆盖。

### 第七步：收集截图/视频（可选）

使用 AskQuestion 询问：

```
是否需要添加截图或视频？
○ 添加（请提供本地文件路径，支持多个，用逗号分隔）
○ 跳过
```

如用户提供文件路径：

1. 验证文件存在且格式支持（png/jpg/gif/mp4/mov）
2. 复制到 `screenshots/issues/{YYYYMMDD}_{简短标题}/` 目录
3. `git add` + `git commit -m "attach: bug screenshots for {标题}"` + `git push`
4. 构造 GitHub raw URL：`https://raw.githubusercontent.com/kkmh-org/Sway/{branch}/screenshots/issues/...`
5. 在 Issue body 中嵌入图片或视频链接

### 第八步：组装预览

按以下**严格字段顺序**组装 Issue body，展示给用户最终确认：

```markdown
**问题简单描述：** {用户输入的一句话描述}

**关联需求功能点：** {模块编号}-{模块名} > {功能点名称}
  - PRD 描述：{从 PRD 中提取的该功能点核心描述，1-2 句话}
  - 关联 API：{API 端点路径}

**前提条件：**
- {条件1}
- {条件2}

**详细步骤：**
  Step1: {步骤1}
  Step2: {步骤2}
  Step3: {步骤3}

**预期结果：** {预期行为描述}

**实际结果：** {实际异常行为描述}

**问题所属端：** {客户端/服务端/前端，支持多端用逗号分隔}

**优先级：** {P0/P1/P2}

**代码定位：**
- `{文件路径}` L{行号}: {问题描述}

---
**附件：**
![screenshot]({GitHub raw URL})
```

**字段说明**：
- `问题简单描述`：直接使用用户输入的一句话，同时作为 Issue title
- `关联需求功能点`：从第二步识别的模块 + features 自动填充，附带 PRD 原文摘要和关联 API
- `前提条件` 和 `详细步骤`：从第五步生成
- `预期结果`：从 PRD/测试用例中推断的正确行为
- `实际结果`：从 Bug 描述推断，用户可修改补充
- `问题所属端` 和 `优先级`：从第四步和第六步确认，同时映射为 GitHub Label
- `代码定位`：从第三步诊断（可选，无诊断时省略此段）
- `附件`：从第七步上传（可选，无截图时省略此段）

### 第九步：确保 Labels 存在 + 提交 Issue

**9a. 自动创建缺失 Labels**：

1. 收集本次 Issue 需要的所有标签：
   - `bug`（固定）
   - `side:{端}`（从"问题所属端"映射，多端时多个）
   - `priority:{级别}`（从"优先级"映射）
   - `module:{模块}`（从模块编号映射，查 `module-classifier.yaml` 的 `label` 字段）
   - `platform:{平台}`（可选，代码诊断定位到具体平台时附加）
2. 对每个标签，使用 GitHub MCP `get_label` 检查是否存在于 `kkmh-org/Sway`
3. 对不存在的标签，通过 GitHub REST API 创建：
   ```
   POST /repos/kkmh-org/Sway/labels
   { "name": "{标签名}", "color": "{颜色}", "description": "{描述}" }
   ```
   颜色从 `module-classifier.yaml` 的 `labels.label_colors` 中读取
4. 标签全部就绪后进入 9b

**9b. 提交 Issue**：

使用 GitHub MCP `issue_write` 工具：
- **method**: `create`
- **owner**: `kkmh-org`（从 `module-classifier.yaml` 的 `github` 配置读取）
- **repo**: `Sway`
- **title**: 用户输入的一句话描述（即"问题简单描述"）
- **body**: 第八步组装的格式化文案
- **labels**: 收集的所有标签名列表

提交成功后，向用户展示 Issue URL。

## Label 映射规则

| Issue 字段 | Label 格式 | 示例 |
|-----------|-----------|------|
| 问题所属端=客户端 | `side:client` | `side:client` |
| 问题所属端=服务端 | `side:server` | `side:server` |
| 问题所属端=前端 | `side:frontend` | `side:frontend` |
| 优先级=P0 | `priority:P0` | `priority:P0` |
| 优先级=P1 | `priority:P1` | `priority:P1` |
| 优先级=P2 | `priority:P2` | `priority:P2` |
| 模块=P001-首页 | `module:home` | 查 classifier 的 label 字段 |
| 平台=iOS(可选) | `platform:ios` | 代码诊断定位时附加 |

多端归属时同时打多个 `side:` 标签。Label 颜色：

| 类别 | 颜色 |
|------|------|
| bug | #d73a4a（红） |
| side:* | #c5def5（蓝） |
| priority:P0 | #b60205（深红） |
| priority:P1 | #fbca04（黄） |
| priority:P2 | #0e8a16（绿） |
| module:* | #e4e669（浅黄） |
| platform:* | #d4c5f9（紫） |

## 参考文档

- 分类配置：[module-classifier.yaml](module-classifier.yaml)
- PRD 目录：`prd/specs/`（具体文件由工作流询问用户确定）
- API 合约：`contracts/openapi.yaml`
- API 业务规则：`docs/api-business-rules.md`
- 测试用例：`{TEST_DATA_ROOT}/testcases/`
- GitHub Issue SOP：`playbooks/github-issue-to-pr-workflow.md`
