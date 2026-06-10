# web-fix-bug-ui-skill

诊断并修复 Web 前端 Bug 与 UI 异常。

## Installation

### 使用 install.sh（推荐）

```bash
git clone git@codeup.aliyun.com:61c1c178fa282c88e103c790/web/common/skill-market.git /tmp/skill-market
/tmp/skill-market/web-fix-bug-ui-skill/install.sh
rm -rf /tmp/skill-market
```

`install.sh` 会自动检测当前使用的 AI 编码工具并安装到正确位置。支持的选项：

```bash
install.sh --platform cursor   # 指定平台（跳过自动检测）
install.sh --project           # 安装到当前项目（而非用户全局）
install.sh --all               # 安装到所有检测到的平台
install.sh --dry-run           # 预览安装内容，不实际执行
```

### 手动安装

从仓库中将 `web-fix-bug-ui-skill/` 目录拷贝到对应平台的 skill 路径：

**用户全局（所有项目生效）：**

| 平台 | 安装路径 |
|------|---------|
| Claude Code | `~/.claude/skills/web-fix-bug-ui-skill/` |
| Cursor | `~/.cursor/rules/web-fix-bug-ui-skill/` |
| Codex CLI | `~/.agents/skills/web-fix-bug-ui-skill/` |
| Gemini CLI | `~/.gemini/skills/web-fix-bug-ui-skill/` |
| Windsurf | `~/.codeium/windsurf/skills/web-fix-bug-ui-skill/` |
| Goose | `~/.config/goose/skills/web-fix-bug-ui-skill/` |
| OpenCode | `~/.config/opencode/skills/web-fix-bug-ui-skill/` |
| Universal | `~/.agents/skills/web-fix-bug-ui-skill/` |

**项目级（仅当前项目生效，路径相对于项目根目录）：**

| 平台 | 安装路径 |
|------|---------|
| Cursor | `.cursor/rules/web-fix-bug-ui-skill/` |
| GitHub Copilot | `.github/skills/web-fix-bug-ui-skill/` |
| Windsurf | `.windsurf/rules/web-fix-bug-ui-skill/` |
| Cline | `.clinerules/web-fix-bug-ui-skill/` |
| Kiro | `.kiro/skills/web-fix-bug-ui-skill/` |
| Trae | `.trae/rules/web-fix-bug-ui-skill/` |
| Roo Code | `.roo/rules/web-fix-bug-ui-skill/` |

## Prerequisites

- 当前工作区必须是一个前端项目（含 `package.json` 或类似配置文件）
- Agent 需要具备文件读取、代码搜索、命令执行、浏览器截图能力
- 依赖 `web-shared-skill` 已安装（提供共享边界引用）

## Usage Examples

### Example 1: 修复弹窗布局问题

```
修复弹窗错位
```

### Example 2: 排查页面白屏

```
排查白屏
```

### Example 3: 对齐设计稿

```
对齐设计稿
```

### Example 4: 通过 Issue 链接修复

```
https://github.com/org/repo/issues/123 修复
```

## Dependencies

本 skill 在工作流中会与以下 skill 协同使用：

- `web-rd-testing-skill` — 结构化研发测试
- `web-ui-fidelity-test-skill` — UI 与设计稿保真度验证
- `web-issue-fix-skill` — Jira Issue 修复工作流
- `web-shared-skill` — 共享边界引用

## File Structure

```
web-fix-bug-ui-skill/
├── SKILL.md        # Skill definition and workflow
├── install.sh      # Cross-platform installer
└── README.md       # This file
```

## License

MIT
