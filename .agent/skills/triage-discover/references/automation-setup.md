# 定时触发配置（Qoder / GitHub Actions）

把 `triage-discover` 挂成定时/事件循环有三种方式，按"团队级 vs 个人级 vs 事件级"选择。

## 方式一：GitHub Actions cron（团队级推荐）

最贴近 Loop Engineering 的"Automations that go off on a schedule and do discovery and triage by themselves"。通过 GitHub Actions 的 `schedule` 触发器，定时拉起 AI agent 会话执行 triage-discover + loop-runner。

### 创建 workflow

在 `.github/workflows/loop-triage.yml` 中配置（已有 `loop-autofix.yml` 处理事件级，本文件处理定时级）：

```yaml
name: Loop Triage (Daily)

on:
  schedule:
    - cron: '0 1 * * 1-5'   # 每工作日 09:00 CST (UTC+8)
  workflow_dispatch:           # 允许手动触发

jobs:
  triage:
    runs-on: ubuntu-latest
    permissions:
      contents: write
      issues: write
      pull-requests: write
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - name: Setup AI Agent
        uses: anthropics/claude-code-action@beta
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
      - name: Run Triage Discover
        uses: anthropics/claude-code-action@beta
        with:
          prompt: |
            执行 triage-discover 技能：扫描开放 issue / CI 失败 / 开放 PR / 当前迭代 LOOP-STATE，
            按优先级决策本轮要做的任务，写入 LOOP-STATE backlog，再调度 loop-runner 执行就绪批次。
            遵守 /goal 硬闸与人工合并闸口（auto_merge=false），超出 max_parallel 的候选只入 backlog 不派活。
            结束时在相关 issue/PR 评论本轮动作，并输出巡检报告。
```

### 配置要点

| 项 | 值 | 说明 |
|----|---|------|
| cron 表达式 | `0 1 * * 1-5` | 工作日早晨，按需调整 |
| Secret | `ANTHROPIC_API_KEY` | 或你使用的 AI 服务 key |
| permissions | contents + issues + PRs | agent 需要读写仓库、评论 issue/PR |
| 手动触发 | `workflow_dispatch` | 随时在 GitHub Actions 页手动跑一次 |

> **与 IDE 无关**：这种方式不依赖 Cursor / Qoder / 任何本地 IDE，纯服务端运行。团队成员无需保持 IDE 会话开放。

## 方式二：IDE 会话内手动触发（个人/本地）

在 Qoder 会话中直接调用 triage-discover 技能：

```
执行 triage-discover 技能
```

或带参数：

```
执行 triage-discover，ITER_DIR=ai-docs/iter-001-backend-feature-dev，DRY_RUN=true
```

- 适合个人在本地做一次巡检预览（`DRY_RUN=true` 只看不派活）
- 或随时手动触发一轮完整 triage + loop-runner 执行
- Qoder 的 Rules（`loop-engineering.mdc`）会自动注入红线约束，无需手动指定

> **与 /loop 的差异**：Qoder 目前没有内置的 `/loop` 定时循环命令。如需定时自动巡检，请使用方式一（GitHub Actions cron）。方式二仅用于即时手动触发。

## 方式三：GitHub Actions 事件触发（已规划，互补）

事件触发的 `loop-autofix.yml`（CI 失败 / 新 bug issue → draft PR）与方式一的定时全量巡检互补：

- **事件级**（loop-autofix）：实时响应单点失败/新问题，快但局部
- **定时级**（loop-triage）：每天全量盘点、排优先级、续跑积压、提醒人工合并，慢但全局

两者通过 `LOOP-STATE.json` 与"同 issue/分支去重"协同，不重复派发。

> **注意**：`loop-autofix.yml` 需另行创建（见 [loop-runner/references/web-domain-pipeline.md](../../loop-runner/references/web-domain-pipeline.md) 中的 CI 集成说明）。

## 三者关系

```
                 ┌──────────── 同一记忆脊柱 LOOP-STATE.json ────────────┐
                 │                                                      │
事件级:  CI失败/新issue ──► loop-autofix.yml ──► draft PR ──────────────┤
                 │                                                      │
定时级:  cron ──► triage-discover ──► backlog ──► loop-runner ──► review ──► 人工合并
                 │                                                      │
手动级:  IDE会话 ──► triage-discover(手动) ──► 同上 ◄───────────────────┘
                 │                                                      │
                 └──────────────── 次日读 STATE 续跑 ◄──────────────────┘
```

## 前置条件

- GitHub Actions 中配置 Secret `ANTHROPIC_API_KEY`（或对应 AI 服务的 key）
- `gh` CLI 已认证（本地手动触发时读写 issue/PR 用）
- 当前迭代已 `start-iteration` 且存在 `LOOP-STATE.json`（`loop-state OP=init`）
- 团队就 `config.max_parallel`（review 带宽）达成一致——这是自动化循环唯一的人工旋钮
