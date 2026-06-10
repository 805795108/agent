# web-feature-dev-sop-skill

Web 前端页面/功能端到端交付 SOP。

## Installation

### 使用 install.sh（推荐）

```bash
git clone git@codeup.aliyun.com:61c1c178fa282c88e103c790/web/common/skill-market.git /tmp/skill-market
/tmp/skill-market/web-feature-dev-sop-skill/install.sh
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

从仓库中将 `web-feature-dev-sop-skill/` 目录拷贝到对应平台的 skill 路径：

**用户全局（所有项目生效）：**

| 平台 | 安装路径 |
|------|---------|
| Claude Code | `~/.claude/skills/web-feature-dev-sop-skill/` |
| Cursor | `~/.cursor/rules/web-feature-dev-sop-skill/` |
| Codex CLI | `~/.agents/skills/web-feature-dev-sop-skill/` |
| Gemini CLI | `~/.gemini/skills/web-feature-dev-sop-skill/` |
| Windsurf | `~/.codeium/windsurf/skills/web-feature-dev-sop-skill/` |
| Goose | `~/.config/goose/skills/web-feature-dev-sop-skill/` |
| OpenCode | `~/.config/opencode/skills/web-feature-dev-sop-skill/` |
| Universal | `~/.agents/skills/web-feature-dev-sop-skill/` |

**项目级（仅当前项目生效，路径相对于项目根目录）：**

| 平台 | 安装路径 |
|------|---------|
| Cursor | `.cursor/rules/web-feature-dev-sop-skill/` |
| GitHub Copilot | `.github/skills/web-feature-dev-sop-skill/` |
| Windsurf | `.windsurf/rules/web-feature-dev-sop-skill/` |
| Cline | `.clinerules/web-feature-dev-sop-skill/` |
| Kiro | `.kiro/skills/web-feature-dev-sop-skill/` |
| Trae | `.trae/rules/web-feature-dev-sop-skill/` |
| Roo Code | `.roo/rules/web-feature-dev-sop-skill/` |

## Prerequisites

- 当前工作区必须是一个前端项目（含 `package.json` 或类似配置文件）
- Agent 需要具备文件读取、代码搜索、命令执行能力
- 依赖 `web-shared-skill` 已安装（提供共享边界引用）

## Usage Examples

### Example 1: 实现技术方案中的页面

```
按技术方案实现页面
```

### Example 2: 补全前端代码结构

```
补全 hooks/组件/状态
```

### Example 3: 按 SOP 驱动完整开发流程

```
按 SOP 完成前端开发
```

## Dependencies

本 skill 在工作流中会与以下 skill 协同使用：

- `web-tech-design-skill` — 从 PRD + 截图/Figma 生成技术方案
- `web-tech-design-validate-skill` — 校验技术方案与 PRD/架构一致性
- `web-rd-testing-skill` — 结构化研发测试
- `web-ui-fidelity-test-skill` — UI 与设计稿保真度验证
- `web-shared-skill` — 共享边界引用

## File Structure

```
web-feature-dev-sop-skill/
├── SKILL.md        # Skill definition and workflow
├── install.sh      # Cross-platform installer
└── README.md       # This file
```

## License

MIT
