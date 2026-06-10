# Skill Market 统一更新策略（默认自动更新）

目标：在业务项目或本机环境中，采用 **默认自动更新**（信任 `master` 合入即可靠）+ **批量重装兜底** 的双轨机制，将 `skill-market` 中 skill 保持在最新可执行版本，并保证 `web-shared-skill` 与依赖它的 web-* skill 同步升级（相对路径 `../web-shared-skill/` 必须共存且版本匹配）。

---

## 0. 默认策略（开启自动更新，跟随 master）

### 0.1 基本原则

- 只要变更已合并到 `master`，默认视为可执行可信版本。
- 默认启用 `skill-auto-updater-skill` 的自动更新能力（`auto_update: true`）。
- 自动更新失败（网络、权限）不得阻塞 skill 正常执行，按当前版本继续。

### 0.2 推荐安装顺序

统一使用根目录脚本（已内置顺序）：

`skill-auto-updater-skill` → `web-shared-skill` → `orchestrator-skill` → 其余 `web-*-skill`

---

## 1. 批量更新兜底：一键安装脚本（项目级）

在**业务仓库根目录**执行（与 README 中 `install-web-stack.sh` 一致）：

```bash
git clone <skill-market-remote> /tmp/skill-market
/tmp/skill-market/install-web-stack.sh --project
rm -rf /tmp/skill-market
```

- **作用**：按顺序安装 `web-shared-skill` → `orchestrator-skill` → 其余 `web-*-skill`，覆盖旧安装目录中的文件。
- **多平台**：若需写入 Cursor 规则目录而非默认检测到的平台，加 `--platform cursor`（或其它 `install.sh --help` 中的平台名）。

**首次预览（不写盘）**：

```bash
/tmp/skill-market/install-web-stack.sh --project --dry-run
```

---

## 2. 用户全局（所有仓库默认生效）

去掉 `--project`，在任意目录执行 `install-web-stack.sh`（或单个 `xxx-skill/install.sh`），安装目标为 `~/.claude/skills/` 等用户级路径（依自动检测或 `--platform`）。

适用：**个人机器**上希望所有项目共用同一套 skill；团队规范若以「项目内 `.claude/skills`」为准，则优先用 §1。

---

## 3. 仅更新某一个 skill

```bash
git clone <skill-market-remote> /tmp/skill-market
/tmp/skill-market/web-tech-design-skill/install.sh --project   # 示例
rm -rf /tmp/skill-market
```

注意：若该 skill 引用了 **`web-shared-skill` 下文件** 且 shared 有破坏性变更，应 **同时重装 `web-shared-skill`**，避免相对路径引用到过旧内容。

---

## 4. 版本与可追溯（可选）

| 做法 | 说明 |
|------|------|
| **拉取指定提交** | 若需临时回归排障，可 `git checkout <tag或commit>` 再安装；默认日常更新仍建议跟随 `master`。 |
| **在项目中记录** | 在 `dev_context/` 或 README 记一行：`skill-market @ <commit>`，便于排查「当时用的哪版 skill」。 |
| **子模块** | 将 `skill-market` 作为 git submodule 固定在业务仓，更新时 `git submodule update --remote` 后再跑安装脚本。 |

---

## 5. 更新后自检

1. 确认 `web-shared-skill/references/orchestration-boundary.md` 与 `project-dirs.md` 存在且可读。
2. 随机打开一个依赖 shared 的 skill（如 `web-tech-design-skill/SKILL.md`），确认 `../web-shared-skill/` 相对路径在**安装目录结构**下仍成立（各 skill 为同级目录）。
3. **新开** Agent 会话，使工具重新加载 skill。

---

## 6. 与 `web-shared-skill` 本体的关系

- `web-shared-skill` 负责提供统一规则与更新策略文档；自动检查与拉取由 `skill-auto-updater-skill` 承担。
- 共享规则变更时，务必通过上述流程重装 `web-shared-skill` 及依赖它的 web-* skill，避免「只更新子 skill、未更新 boundary 文档」导致行为不一致。

---

## 7. 何时临时关闭自动更新（例外）

仅在以下场景临时关闭（`auto_update: false`）：

1. 正在做线上故障复盘，需要冻结环境；
2. 在隔离环境验证大版本升级；
3. 网络策略不允许动态拉取远程。

问题处理完成后应恢复 `auto_update: true`，回到默认策略。
