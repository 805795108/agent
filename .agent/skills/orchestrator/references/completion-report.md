# Step 5: 完成汇报

> **编排器子协议:** 由 orchestrator 在所有 skill 执行完毕后加载。
> 输出执行报告、产出物清单和后续建议。

---

## 5.1 报告格式

所有 skill 执行完毕后输出报告：

```markdown
## 执行完成报告

| Skill | 状态 | 产出物 |
|-------|------|--------|
| xxx   | ✅ completed | path/to/output |
| yyy   | ⏭️ skipped | — |

### 产出物清单
1. path/to/output1
2. path/to/output2

### 后续建议
- 可选 skill（xxx-validate）未执行，如需校验请告知
- {其他需要人工确认的事项}
```
