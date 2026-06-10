# web-tech-design-skill

从 PRD + 截图/Figma 生成 Web 前端技术方案。

## Installation

### 使用 install.sh（推荐）

```bash
git clone git@codeup.aliyun.com:61c1c178fa282c88e103c790/web/common/skill-market.git /tmp/skill-market
/tmp/skill-market/web-tech-design-skill/install.sh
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

从仓库中将 `web-tech-design-skill/` 目录拷贝到对应平台的 skill 路径：

**用户全局（所有项目生效）：**

| 平台 | 安装路径 |
|------|---------|
| Claude Code | `~/.claude/skills/web-tech-design-skill/` |
| Cursor | `~/.cursor/rules/web-tech-design-skill/` |
| Codex CLI | `~/.agents/skills/web-tech-design-skill/` |
| Gemini CLI | `~/.gemini/skills/web-tech-design-skill/` |
| Windsurf | `~/.codeium/windsurf/skills/web-tech-design-skill/` |
| Goose | `~/.config/goose/skills/web-tech-design-skill/` |
| OpenCode | `~/.config/opencode/skills/web-tech-design-skill/` |
| Universal | `~/.agents/skills/web-tech-design-skill/` |

**项目级（仅当前项目生效，路径相对于项目根目录）：**

| 平台 | 安装路径 |
|------|---------|
| Cursor | `.cursor/rules/web-tech-design-skill/` |
| GitHub Copilot | `.github/skills/web-tech-design-skill/` |
| Windsurf | `.windsurf/rules/web-tech-design-skill/` |
| Cline | `.clinerules/web-tech-design-skill/` |
| Kiro | `.kiro/skills/web-tech-design-skill/` |
| Trae | `.trae/rules/web-tech-design-skill/` |
| Roo Code | `.roo/rules/web-tech-design-skill/` |

## Prerequisites

- 当前工作区必须是一个前端项目（含 `package.json` 或类似配置文件）
- Agent 需要具备文件读取、代码搜索、网页抓取能力
- **设计输入**：支持截图文件或 Figma 链接作为设计输入
- 依赖 `web-shared-skill` 已安装（提供共享边界引用）

## Usage Examples

### Example 1: 生成完整技术方案

```
生成技术方案
```

### Example 2: 前端初始化方案

```
前端 init 方案
```

### Example 3: 模块迭代方案

```
模块迭代方案
```

## Dependencies

本 skill 在工作流中会与以下 skill 协同使用：

- `web-tech-design-validate-skill` — **必经门禁**，先完成自校验并通过，再提交人工 Review
- `web-shared-skill` — 共享边界引用

## File Structure

```
web-tech-design-skill/
├── SKILL.md
├── references/
│   ├── prd-input-and-analysis.md   # 需求读取 + 代码分析（对齐 fe-tech-doc-creator）
│   ├── tech-doc-structure.md         # 正文章节大纲（对齐 tech-doc-template）
│   └── implementation-and-estimation.md  # 落地清单 + 仅 AI 编码估时
├── install.sh
└── README.md
```

## License

MIT
