# web-ui-fidelity-test-skill

验证并修复 Web 前端 UI 与截图/Figma 设计的保真度。

## Installation

### 使用 install.sh（推荐）

```bash
git clone git@codeup.aliyun.com:61c1c178fa282c88e103c790/web/common/skill-market.git /tmp/skill-market
/tmp/skill-market/web-ui-fidelity-test-skill/install.sh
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

从仓库中将 `web-ui-fidelity-test-skill/` 目录拷贝到对应平台的 skill 路径：

**用户全局（所有项目生效）：**

| 平台 | 安装路径 |
|------|---------|
| Claude Code | `~/.claude/skills/web-ui-fidelity-test-skill/` |
| Cursor | `~/.cursor/rules/web-ui-fidelity-test-skill/` |
| Codex CLI | `~/.agents/skills/web-ui-fidelity-test-skill/` |
| Gemini CLI | `~/.gemini/skills/web-ui-fidelity-test-skill/` |
| Windsurf | `~/.codeium/windsurf/skills/web-ui-fidelity-test-skill/` |
| Goose | `~/.config/goose/skills/web-ui-fidelity-test-skill/` |
| OpenCode | `~/.config/opencode/skills/web-ui-fidelity-test-skill/` |
| Universal | `~/.agents/skills/web-ui-fidelity-test-skill/` |

**项目级（仅当前项目生效，路径相对于项目根目录）：**

| 平台 | 安装路径 |
|------|---------|
| Cursor | `.cursor/rules/web-ui-fidelity-test-skill/` |
| GitHub Copilot | `.github/skills/web-ui-fidelity-test-skill/` |
| Windsurf | `.windsurf/rules/web-ui-fidelity-test-skill/` |
| Cline | `.clinerules/web-ui-fidelity-test-skill/` |
| Kiro | `.kiro/skills/web-ui-fidelity-test-skill/` |
| Trae | `.trae/rules/web-ui-fidelity-test-skill/` |
| Roo Code | `.roo/rules/web-ui-fidelity-test-skill/` |

## Prerequisites

- 当前工作区必须是一个前端项目（含 `package.json` 或类似配置文件）
- Agent 需要具备文件读取、代码搜索、浏览器截图能力
- **设计输入**：支持截图文件或 Figma 链接作为设计输入，用于像素级保真度对比
- 依赖 `web-shared-skill` 已安装（提供共享边界引用）

## Usage Examples

### Example 1: UI 保真度检测

```
UI 保真
```

### Example 2: 还原度分析

```
还原度
```

### Example 3: 对齐设计稿

```
对齐设计稿
```

### Example 4: 生成保真度报告

```
保真度报告
```

## Dependencies

本 skill 在工作流中会与以下 skill 协同使用：

- `web-fix-bug-ui-skill` — 诊断并修复 Bug 与 UI 异常
- `web-shared-skill` — 共享边界引用

## File Structure

```
web-ui-fidelity-test-skill/
├── SKILL.md        # Skill definition and workflow
├── install.sh      # Cross-platform installer
└── README.md       # This file
```

## License

MIT
