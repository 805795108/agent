# Web 域单 Task 流水线（Loop / worktree 模式）

> backend 域的单 Task 流水线复用 `planned-development`（Loop/worktree 基底）。web 域没有等价的内层执行器，本文件定义 web 域在 worktree 内的 maker/checker 流水线，与 backend 的 ①②③④ 对称。`loop-runner` 处理 `domain == web` 的 Task 时按此执行。

## 前置

- Task 已开好独立 worktree `${WT_DIR}`（loop-runner Step 2a 完成），分支 `task/${ITER_NAME}/${NNN}`
- 所有读写、命令均相对 `${WT_DIR}/agent-demo/frontend` 解析
- 命令占位符见 [`../../shared/project-config.md`](../../shared/project-config.md)：`${WEB_UNIT_TEST_CMD}`=`pnpm test`、`${WEB_E2E_TEST_CMD}`=`pnpm test:e2e`、`${WEB_CHECK_CMD}`=`pnpm check`

## ① maker：实现（web-feature-dev-sop-skill）

通过 Task 工具调 `generalPurpose` 子代理执行 `web-feature-dev-sop-skill`，prompt 仅给出 worktree 内的 task 文件路径与页面/路由，**不预消化**：

```
按 web-feature-dev-sop-skill 实现 {WT_DIR 内 task 文件路径}

注意：
- 工作目录限定 {WT_DIR}/agent-demo/frontend，不要触碰 worktree 外文件
- 不要自行 git commit，只负责实现并确保测试通过
完成后返回：修改文件清单 + 是否发现权威源矛盾（无则说"无"）
```

maker 内部遵守 web SOP：步骤 0 技术方案门禁（未通过则中断并回报，loop-runner 据此置 blocked）→ TDD RED→GREEN→REFACTOR 实现数据层/组件/页面 → 集成。

## ② checker：独立验证（maker≠checker）

**强制不同子代理**，上下文隔离，独立判断：

1. 测试覆盖完整性 — Task 工具调 `web-test-validate-skill`（react loop ≤ 3 轮）
2. 视觉保真（仅当 task 有 Figma 链接 / 设计截图引用）— Task 工具调 `web-ui-fidelity-test-skill` 逐项对比修复
3. checker 在 worktree 内运行并收集证据：
   ```bash
   cd ${WT_DIR}/agent-demo/frontend
   ${WEB_CHECK_CMD}        # eslint + tsc --noEmit
   ${WEB_UNIT_TEST_CMD}    # vitest
   ${WEB_E2E_TEST_CMD}     # playwright（纯视觉改动无 E2E 覆盖时可标注豁免）
   ```

## ③ /goal 门禁（goal_ref = web）

逐条核对 `project-config.md` 的 web 完成判据：lint+类型检查通过、单元测试通过、E2E 通过（或豁免）、web-test-validate 通过、UI 实现清单全交付（有设计稿时 ui-fidelity 通过）。每条把命令+结果摘要写入 LOOP-STATE 的 `evidence`。

- 全通过 → 进入 ④
- 不通过（质量缺陷）→ 回调 ① 的 web-feature-dev-sop 子代理修复，最多 2 轮
- 权威源矛盾（PRD/技术方案/接口）→ 写 conflict.md → blocked

## ④ 收尾：合并 + 沉淀（与 backend 一致）

```bash
cd ${WT_DIR}
git add -A && git commit -m "Task-${NNN} 完成 — [Task 描述]"

# 合并回集成分支并跑前端全量回归
cd <主工作树根>
git merge --no-ff "task/${ITER_NAME}/${NNN}" -m "merge: Task-${NNN}"
cd agent-demo/frontend && ${WEB_UNIT_TEST_CMD} && ${WEB_CHECK_CMD}

git worktree remove "${WT_DIR}"
```

随后 `write-dev-context`（强制）、命中坑 `defect-kb` 落卡（强制），`loop-state transition to=review evidence=...`。

## 与 backend 的对称关系

| 阶段 | backend（planned-development） | web（本流水线） |
|------|------------------------------|----------------|
| maker 实现 | `tdd-developer`（TDD）+ `write-deliver-test`（场景测试） | `web-feature-dev-sop-skill`（含内部 TDD + 组件/页面集成） |
| checker 验证 | `check-reviewer`（合规+lint+pytest+冒烟） | `web-test-validate-skill` + `web-ui-fidelity-test-skill` |
| /goal | `goal_ref=backend`（ruff+pytest+覆盖+合约+零Critical） | `goal_ref=web`（check+vitest+playwright+覆盖+UI清单） |
| 收尾 | worktree commit→merge→回归→remove | 同左（命令换前端） |
| 沉淀 | write-dev-context + defect-kb | write-dev-context + defect-kb |
