# web-arch-doc-skill

基于现有项目代码和历史文档，梳理并生成前端项目架构文档体系。产出包括：系统架构文档、数据流文档、路由表、各模块功能文档。

## Installation

### 使用 install.sh（推荐）

```bash
git clone git@codeup.aliyun.com:61c1c178fa282c88e103c790/web/common/skill-market.git /tmp/skill-market
/tmp/skill-market/web-arch-doc-skill/install.sh
rm -rf /tmp/skill-market
```

更多选项参考 `install.sh --help`（支持 `--platform`、`--project`、`--dry-run`、`--all` 等）。

## Prerequisites

- 当前工作区必须是一个前端项目（含 `package.json` 或类似配置文件）
- Agent 需要具备文件读取和代码搜索能力
- 依赖 `web-shared-skill` 已安装（提供共享边界引用和目录变量定义）

## Usage Examples

### 全量梳理项目架构

```
梳理一下项目架构，生成架构文档
```

### 指定模块文档

```
帮我整理 Home 模块的功能文档
```

### 输出路由表

```
整理一下项目的路由表
```

## Dependencies

- `web-shared-skill` — 共享边界引用与目录变量定义

## File Structure

```
web-arch-doc-skill/
├── SKILL.md
├── references/
│   └── large-frontend-repo.md   # 超大仓 / mono-repo / 遗留后台分阶段策略
├── install.sh
└── README.md
```

## License

MIT
