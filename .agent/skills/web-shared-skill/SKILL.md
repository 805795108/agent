---
name: web-shared-skill
description: >-
  Web 域共享编排边界规则与项目目录配置。定义所有 web-* skill 的 allowed_paths、
  read_paths、forbidden_actions、回报约定以及项目目录变量（PRD、技术文档、设计稿、
  契约等存放路径）；含 skill-market **统一更新策略**（references/skill-update-strategy）。
  各项目可通过 project-dirs.md 自定义覆盖默认目录。本 skill 不可单独当作任务执行，
  须与其他 web-* skill 一并安装。
license: MIT
metadata:
  author: kker
  version: "1.2"
  created: 2026-04-15
  last_reviewed: 2026-04-15
  review_interval_days: 90
---

# Web Skills — 共享编排边界

本包提供 `references/orchestration-boundary.md`，供所有 `web-*` skill 引用。

安装后，其他 web skill 通过相对路径 `../web-shared-skill/references/orchestration-boundary.md` 读取共用规则。

## 包含内容

- **orchestration-boundary.md**：角色与编排对齐、项目目录约定（变量与默认值）、read_paths 基线、通用 forbidden_actions、回报约定
- **project-dirs.md**：项目目录自定义模板（各项目可取消注释并修改对应值来覆盖默认目录）
- **skill-update-strategy.md**：从 skill-market 仓库 **统一更新** 已安装 web-* / 编排器 的流程（默认自动更新 + 批量重装兜底）

## 本 skill 的作用（小结）

| 作用 | 说明 |
|------|------|
| **共用契约** | 所有 web-* skill 通过相对路径引用同一套边界，避免各 skill 各写一套路径与禁止项 |
| **目录变量** | `$PRD_DEFAULT`、`$DOCS_ARCH_DIR` 等默认值与 `project-dirs.md` 覆盖规则一致 |
| **更新策略锚点** | 约定默认启用 `skill-auto-updater-skill`，并提供统一升级/回滚/冻结流程 |
| **不可单独执行** | 无独立业务工作流；安装后由其他 skill 在运行时加载上述 Markdown |

升级 skill 时：**不要只更新单个 web-* 而长期不更新本包**，否则 `orchestration-boundary.md` 与其它 skill 正文可能脱节；请按 [skill-update-strategy.md](references/skill-update-strategy.md) 批量重装或至少同时更新 `web-shared-skill`。
