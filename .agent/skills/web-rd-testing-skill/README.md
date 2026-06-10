# web-rd-testing-skill

Web 前端结构化研发测试（Jest/Vitest/Maestro）。

## Installation

### 使用 install.sh（推荐）

```bash
git clone git@codeup.aliyun.com:61c1c178fa282c88e103c790/web/common/skill-market.git /tmp/skill-market
/tmp/skill-market/web-rd-testing-skill/install.sh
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

从仓库中将 `web-rd-testing-skill/` 目录拷贝到对应平台的 skill 路径：

**用户全局（所有项目生效）：**

| 平台 | 安装路径 |
|------|---------|
| Claude Code | `~/.claude/skills/web-rd-testing-skill/` |
| Cursor | `~/.cursor/rules/web-rd-testing-skill/` |
| Codex CLI | `~/.agents/skills/web-rd-testing-skill/` |
| Gemini CLI | `~/.gemini/skills/web-rd-testing-skill/` |
| Windsurf | `~/.codeium/windsurf/skills/web-rd-testing-skill/` |
| Goose | `~/.config/goose/skills/web-rd-testing-skill/` |
| OpenCode | `~/.config/opencode/skills/web-rd-testing-skill/` |
| Universal | `~/.agents/skills/web-rd-testing-skill/` |

**项目级（仅当前项目生效，路径相对于项目根目录）：**

| 平台 | 安装路径 |
|------|---------|
| Cursor | `.cursor/rules/web-rd-testing-skill/` |
| GitHub Copilot | `.github/skills/web-rd-testing-skill/` |
| Windsurf | `.windsurf/rules/web-rd-testing-skill/` |
| Cline | `.clinerules/web-rd-testing-skill/` |
| Kiro | `.kiro/skills/web-rd-testing-skill/` |
| Trae | `.trae/rules/web-rd-testing-skill/` |
| Roo Code | `.roo/rules/web-rd-testing-skill/` |

## Prerequisites

- 当前工作区必须是一个前端项目（含 `package.json` 或类似配置文件）
- 项目中已配置 Jest、Vitest 或 Maestro 测试框架
- Agent 需要具备文件读取、代码搜索、命令执行能力
- 依赖 `web-shared-skill` 已安装（提供共享边界引用）

## Usage Examples

### Example 1: 运行测试

```
跑测试
```

### Example 2: 输出测试结论

```
出测试结论
```

### Example 3: 编写单元测试

```
单测
```

### Example 4: 编写集成测试

```
集成测
```

### Example 5: Maestro E2E 测试

```
Maestro E2E
```

## Dependencies

本 skill 在工作流中会与以下 skill 协同使用：

- `web-ui-fidelity-test-skill` — UI 与设计稿保真度验证
- `web-shared-skill` — 共享边界引用

## File Structure

```
web-rd-testing-skill/
├── SKILL.md        # Skill definition and workflow
├── install.sh      # Cross-platform installer
└── README.md       # This file
```

## License

MIT
