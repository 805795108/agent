# web-issue-fix-skill

Web 前端 Issue 修复工作流。支持从 Jira 链接、口头描述、截图或其他 skill 输入 Bug 信息，完成问题分析、本地修复与测试验证。

## Installation

### 使用 install.sh（推荐）

```bash
git clone git@codeup.aliyun.com:61c1c178fa282c88e103c790/web/common/skill-market.git /tmp/skill-market
/tmp/skill-market/web-issue-fix-skill/install.sh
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

从仓库中将 `web-issue-fix-skill/` 目录拷贝到对应平台的 skill 路径：

**用户全局（所有项目生效）：**

| 平台 | 安装路径 |
|------|---------|
| Claude Code | `~/.claude/skills/web-issue-fix-skill/` |
| Cursor | `~/.cursor/rules/web-issue-fix-skill/` |
| Codex CLI | `~/.agents/skills/web-issue-fix-skill/` |
| Gemini CLI | `~/.gemini/skills/web-issue-fix-skill/` |
| Windsurf | `~/.codeium/windsurf/skills/web-issue-fix-skill/` |
| Goose | `~/.config/goose/skills/web-issue-fix-skill/` |
| OpenCode | `~/.config/opencode/skills/web-issue-fix-skill/` |
| Universal | `~/.agents/skills/web-issue-fix-skill/` |

**项目级（仅当前项目生效，路径相对于项目根目录）：**

| 平台 | 安装路径 |
|------|---------|
| Cursor | `.cursor/rules/web-issue-fix-skill/` |
| GitHub Copilot | `.github/skills/web-issue-fix-skill/` |
| Windsurf | `.windsurf/rules/web-issue-fix-skill/` |
| Cline | `.clinerules/web-issue-fix-skill/` |
| Kiro | `.kiro/skills/web-issue-fix-skill/` |
| Trae | `.trae/rules/web-issue-fix-skill/` |
| Roo Code | `.roo/rules/web-issue-fix-skill/` |

## Prerequisites

- 当前工作区必须是一个前端项目（含 `package.json` 或类似配置文件）
- Agent 需要具备文件读取、代码搜索、命令执行能力
- 依赖 `web-shared-skill` 已安装（提供共享边界引用）

## Usage Examples

### Example 1: 通过 Jira 链接修复 Issue

```
修复这个 Jira Issue：https://jira.example.com/browse/PROJ-123
```

### Example 2: 通过 Jira Key 修复

```
修复 PROJ-456 的前端 Bug
```

### Example 3: 口头描述修复

```
首页轮播图在移动端不显示，帮我排查修复
```

### Example 4: 截图输入修复

```
按这个截图修复 Bug [附截图]
```

## Dependencies

本 skill 在工作流中会与以下 skill 协同使用：

- `web-fix-bug-ui-skill` — 诊断并修复 Bug 与 UI 异常
- `web-rd-testing-skill` — 结构化研发测试
- `web-ui-fidelity-test-skill` — UI 与设计稿保真度验证
- `web-shared-skill` — 共享边界引用

## File Structure

```
web-issue-fix-skill/
├── SKILL.md        # Skill definition and workflow
├── install.sh      # Cross-platform installer
└── README.md       # This file
```

## License

MIT
