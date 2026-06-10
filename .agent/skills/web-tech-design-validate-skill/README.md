# web-tech-design-validate-skill

校验 Web 前端技术方案与 PRD/架构/设计稿一致性。

## Installation

### 使用 install.sh（推荐）

```bash
git clone git@codeup.aliyun.com:61c1c178fa282c88e103c790/web/common/skill-market.git /tmp/skill-market
/tmp/skill-market/web-tech-design-validate-skill/install.sh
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

从仓库中将 `web-tech-design-validate-skill/` 目录拷贝到对应平台的 skill 路径：

**用户全局（所有项目生效）：**

| 平台 | 安装路径 |
|------|---------|
| Claude Code | `~/.claude/skills/web-tech-design-validate-skill/` |
| Cursor | `~/.cursor/rules/web-tech-design-validate-skill/` |
| Codex CLI | `~/.agents/skills/web-tech-design-validate-skill/` |
| Gemini CLI | `~/.gemini/skills/web-tech-design-validate-skill/` |
| Windsurf | `~/.codeium/windsurf/skills/web-tech-design-validate-skill/` |
| Goose | `~/.config/goose/skills/web-tech-design-validate-skill/` |
| OpenCode | `~/.config/opencode/skills/web-tech-design-validate-skill/` |
| Universal | `~/.agents/skills/web-tech-design-validate-skill/` |

**项目级（仅当前项目生效，路径相对于项目根目录）：**

| 平台 | 安装路径 |
|------|---------|
| Cursor | `.cursor/rules/web-tech-design-validate-skill/` |
| GitHub Copilot | `.github/skills/web-tech-design-validate-skill/` |
| Windsurf | `.windsurf/rules/web-tech-design-validate-skill/` |
| Cline | `.clinerules/web-tech-design-validate-skill/` |
| Kiro | `.kiro/skills/web-tech-design-validate-skill/` |
| Trae | `.trae/rules/web-tech-design-validate-skill/` |
| Roo Code | `.roo/rules/web-tech-design-validate-skill/` |

## Prerequisites

- 当前工作区必须是一个前端项目（含 `package.json` 或类似配置文件）
- Agent 需要具备文件读取、代码搜索能力
- **设计输入（可选）**：支持截图文件或 Figma 链接作为设计稿对齐输入
- 依赖 `web-shared-skill` 已安装（提供共享边界引用）

## Usage Examples

### Example 1: 校验技术方案

```
技术方案校验
```

### Example 2: 门禁评审

```
门禁评审
```

### Example 3: 与 PRD 对齐

```
与 PRD 对齐
```

## Dependencies

本 skill 在工作流中会与以下 skill 协同使用：

- `web-tech-design-skill` — 从 PRD + 截图/Figma 生成技术方案
- `web-shared-skill` — 共享边界引用

## File Structure

```
web-tech-design-validate-skill/
├── SKILL.md
├── references/
│   └── expected-doc-quality.md   # 章节完整性 + AI 估时口径（对齐 fe-tech / web-tech-design）
├── install.sh
└── README.md
```

## License

MIT
