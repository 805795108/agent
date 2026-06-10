# Phase 1: Collect

盘点本轮要进入 .pen 的 frame 集合，输出最小化清单 `frame-manifest.json`。

> 本阶段**只列清单**，不做语义分析（让 phase-analyze 干）。  
> 不再保存 entry_from / exit_to / modules 等流转元信息——这些跟"画 .pen 内部图层"无关。

## 输入

| 路径 | 用途 |
|------|------|
| `prd-v3/pages/*.md` | 取 page_id / name / 页面交互摘要（≤ 200 字，作为 phase-analyze 上下文） |
| `prd-v3/designs/extracted/*.md` | 权威 frame 清单 + 已有 elements |
| `prd-v3/designs/raw/{frame_id}.{png,jpg,webp}` | 可选截图参考路径 |
| `ai-docs/{ITER_NAME}/meta.md` | 取 `BASE_REF` 用于增量模式 |

## 步骤

### 1. 列出全部 frame

读 `prd-v3/designs/extracted/*.md` 的 frontmatter，每条产出：

```json
{
  "frame_id": "P003-default",
  "page_id": "P003",
  "page_name": "地图主页",
  "name": "地图主页-主态",
  "description": "三层叠加地图主玩法承载，含任务胶囊与点位标记",
  "state": "default",
  "pending_raw": false,
  "source_elements": [{"id": "P003-default/task-capsule", "type": "frame"}],
  "raw_path": "prd-v3/designs/raw/P003-default.png" | null,
  "page_interaction": "三层叠加渲染：底层微信地图 + 中间手绘贴图...（≤ 200 字摘要）",
  "state_note": "完整功能态，GPS + 网络 + 授权全部正常"
}
```

> `source_elements` 是 `extracted/{frame_id}.md` 已写入的 elements 字段，仅作 phase-analyze 的输入提示，不直接进 .pen。  
> `page_interaction` 是 `pages/P***.md` `## 页面交互` 段落的截短摘要，给 phase-analyze 子代理做语义分析的语料。

### 2. 计算处理范围

| MODE | 选取规则 |
|------|----------|
| `full` | 全部 frame |
| `incremental` | 与 `BASE_REF` 比较：`extracted/*.md` 或 `raw/{frame_id}.*` 有变更的 frame |
| `auto` | `BASE_REF` 存在且 git diff 非空 → incremental；否则 full |

`SCOPE` 参数（如 `P001,P003`）进一步过滤。

### 3. 写出 manifest

输出文件：`{ROUND_DIR}/frame-manifest.json`

```json
{
  "iter": "iter-002-initial-requirements",
  "mode_resolved": "full",
  "scope": null,
  "pen_path": "prd-v3/designs/design.pen",
  "frames": [
    {
      "frame_id": "P003-default",
      "page_id": "P003",
      "page_name": "地图主页",
      "name": "地图主页-主态",
      "description": "三层叠加地图主玩法承载，含任务胶囊与点位标记",
      "state": "default",
      "raw_path": "prd-v3/designs/raw/P003-default.png",
      "pending_raw": false,
      "source_elements": [...],
      "page_interaction": "三层叠加渲染：底层微信地图...",
      "state_note": "完整功能态，GPS + 网络 + 授权全部正常"
    }
  ],
  "stats": {
    "total": 24,
    "with_raw": 8,
    "pending": 16,
    "selected": 24
  }
}
```

## 不做的事

- ❌ 不分析 part / state（这是 phase-analyze 的事）
- ❌ 不读 .pen 当前内容
- ❌ 不下载或处理截图二进制（仅记录路径）
- ❌ 不保存 entry_from / exit_to / modules 等与生成 pen 无关的流转元信息
