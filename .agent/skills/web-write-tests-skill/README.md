# web-write-tests-skill

编写前端测试代码（TDD RED 阶段）：单元测试、组件交互测试、集成测试、Maestro E2E flow。本 skill 只编写测试，不编写生产代码。

## Installation

```bash
git clone git@codeup.aliyun.com:61c1c178fa282c88e103c790/web/common/skill-market.git /tmp/skill-market
/tmp/skill-market/web-write-tests-skill/install.sh
rm -rf /tmp/skill-market
```

更多选项参考 `install.sh --help`。

## Prerequisites

- 前端项目（含 `package.json`）
- Jest / Vitest 已配置
- 依赖 `web-shared-skill` 已安装

## Usage Examples

```
帮我写单元测试，目标模块是 Home
```

```
补充 E2E 测试 flow，覆盖首页到详情页的核心路径
```

```
为这个 Bug 写回归测试：用户点击收藏按钮无反应
```

## Dependencies

- `web-rd-testing-skill` — 编写后委托执行验证 RED 状态
- `web-test-validate-skill` — 编写后校验覆盖完整性
- `web-shared-skill` — 共享边界引用

## File Structure

```
web-write-tests-skill/
├── SKILL.md
├── install.sh
└── README.md
```

## License

MIT
