# web-shared-skill

Web 域共享编排边界规则。定义所有 `web-*` skill 的 `allowed_paths`、`read_paths`、`forbidden_actions` 和回报约定。

本 skill 不可直接执行，需与其他 `web-*` skill 配合安装，为其提供共享引用文件。

**统一更新到最新版**：见 [`references/skill-update-strategy.md`](references/skill-update-strategy.md)（默认自动更新，跟随 `master`；推荐用仓库根目录 `install-web-stack.sh --project` 做批量兜底）。

## Installation

```bash
git clone git@codeup.aliyun.com:61c1c178fa282c88e103c790/web/common/skill-market.git /tmp/skill-market
/tmp/skill-market/web-shared-skill/install.sh
rm -rf /tmp/skill-market
```

安装到当前项目：

```bash
git clone git@codeup.aliyun.com:61c1c178fa282c88e103c790/web/common/skill-market.git /tmp/skill-market
/tmp/skill-market/web-shared-skill/install.sh --project
rm -rf /tmp/skill-market
```

## Prerequisites

- 需与其他 `web-*-skill` 配合安装使用
- 本 skill 本身不可独立执行

## File Structure

```
web-shared-skill/
├── SKILL.md
├── references/
│   ├── orchestration-boundary.md
│   ├── project-dirs.md
│   └── skill-update-strategy.md   # skill-market 统一升级流程
├── install.sh
└── README.md
```

## License

MIT
