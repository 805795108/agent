# web-test-validate-skill

校验前端测试代码的覆盖完整性：检查是否遗漏功能分支、边界条件、异常路径和关键用户场景。与 `web-write-tests-skill` 形成 React 迭代循环（最多 3 轮）。

## Installation

```bash
git clone git@codeup.aliyun.com:61c1c178fa282c88e103c790/web/common/skill-market.git /tmp/skill-market
/tmp/skill-market/web-test-validate-skill/install.sh
rm -rf /tmp/skill-market
```

更多选项参考 `install.sh --help`。

## Prerequisites

- 前端项目（含 `package.json`）
- 已有测试代码（由 `web-write-tests-skill` 或手动编写）
- 依赖 `web-shared-skill` 已安装

## Usage Examples

```
校验一下当前测试覆盖是否完整
```

```
检查 Home 模块的测试用例有没有遗漏
```

```
测试用例 review，看看边界条件和异常路径有没有覆盖
```

## Dependencies

- `web-write-tests-skill` — 校验未通过时回切补充测试（React 循环）
- `web-shared-skill` — 共享边界引用

## File Structure

```
web-test-validate-skill/
├── SKILL.md
├── install.sh
└── README.md
```

## License

MIT
