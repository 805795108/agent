#!/usr/bin/env python3
"""一次性把两个项目 dev_context 里的踩坑沉淀为 Experience Card 写入 KB。

来源：
  - Sway/dev_context/evolution/pitfalls.md
  - cultural-tourism-game/dev_context/architecture/iter-011-area-to-tourism-rename.md
走引擎 govern --json + --quality-json（Agent 预评估快速路径，过质量门禁、自动编号、回写 INDEX.md）。
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = str(ROOT / ".venv/bin/python")
ENGINE = ROOT / "engine"
CLI = str(ENGINE / "cli.py")


def q(*, sc, rc, fp, pd, vp, infosec=5):
    """构造 6 维质量分。"""
    avg = round((sc + rc + fp + pd + vp + infosec) / 6, 2)
    return {
        "scores": {
            "signal_clarity": sc, "root_cause_depth": rc, "fix_portability": fp,
            "patch_digest_quality": pd, "verification_plan": vp, "infosec": infosec,
        },
        "average": avg, "issues": [], "pass": avg >= 3.5,
    }


# (card_json, quality_json, platform, module)
CARDS = [
    # 1. iOS 契约字段命名风格漂移
    (
        {
            "index_layer": {
                "problem_summary": "接口字段命名风格（驼峰/下划线）变更后，客户端 Codable/CodingKeys 未同步，导致整个模型解码失败、UI 报“数据解析失败”，但 curl 看 raw JSON 正常",
                "signals": ["contract-drift", "json-decode-fail", "codingkeys", "camelCase", "snake_case", "decodable", "ios"],
            },
            "resolution_layer": {
                "root_cause": "服务端把字段统一为驼峰后，客户端仍保留 snake 的 CodingKeys 映射（如 case pageSize = \"page_size\"），键名对不上导致 Decodable 整体失败",
                "fix_strategy": "合约变更后三处同步：openapi/typespec 契约、后端序列化、客户端 CodingKeys（或全局 keyDecodingStrategy）；全工程统一一种键名风格，改风格用全局搜索替换 + 抓真实响应做 fixture 测试",
                "patch_digest": "对齐各模型 CodingKeys 到 OpenAPI 示例；关键列表接口加 DecodingError 路径日志便于排障",
                "verification_plan": "用真实响应 JSON 做解码 fixture 单测；构造改名后的响应应能成功解码而非抛 keyNotFound",
                "abandoned_approaches": ["仅改主模型而漏改嵌套模型的 CodingKeys —— 嵌套层仍解码失败"],
            },
            "metadata": {"severity": "P1", "defect_category": "framework-pitfall", "layer": "team", "sop_stage": ["development"]},
        },
        q(sc=5, rc=5, fp=5, pd=4, vp=4),
        "ios", "network-decode",
    ),
    # 2. SwiftUI fullScreenCover 内联 ViewModel
    (
        {
            "index_layer": {
                "problem_summary": ".sheet/.fullScreenCover 闭包中内联 init 创建 ObservableObject，父视图每次 body 求值都新建实例，导致 TextField 输入逐字符丢失",
                "signals": ["swiftui", "observableobject", "stateobject", "textfield-input-lost", "fullscreencover", "sheet", "viewmodel-lifecycle"],
            },
            "resolution_layer": {
                "root_cause": "子视图用 @ObservedObject 不持有生命周期；闭包内联 init 使每次输入触发 objectWillChange → 父视图重建 → 新 ViewModel（字段清空）→ 输入丢失",
                "fix_strategy": ".sheet/.fullScreenCover 闭包中的 ObservableObject 必须由子视图 @StateObject 持有，绝不能在闭包里内联 init；子视图通过 init(deps:) 内部创建并用 @StateObject 包裹",
                "patch_digest": "子视图改 @StateObject private var viewModel；父视图调用从传入实例改为传依赖（如 init(appState:)）",
                "verification_plan": "在弹层里连续输入多个字符，断言输入框保留全部字符；ViewModel 实例在弹层生命周期内不重建",
                "abandoned_approaches": ["把 ViewModel 提到父视图持有再传入 —— 可行但耦合大；优先子视图 @StateObject 自持"],
            },
            "metadata": {"severity": "P1", "defect_category": "framework-pitfall", "layer": "tech-wiki", "sop_stage": ["development"]},
        },
        q(sc=5, rc=5, fp=5, pd=4, vp=4),
        "ios", "auth-ui",
    ),
    # 3. 应用源文件误勾进测试 target
    (
        {
            "index_layer": {
                "problem_summary": "应用主 target 源文件被误勾选进单元测试 target 的 Compile Sources，xcodebuild test 时用测试模块上下文编译，报 Cannot find type in scope",
                "signals": ["xcode", "target-membership", "cannot-find-type-in-scope", "pbxproj", "unit-test", "compile-sources", "ios"],
            },
            "resolution_layer": {
                "root_cause": "主模块类型对测试 target 不可见/依赖倒置；文件同时属于 app target 与 Tests target 造成编译上下文错乱",
                "fix_strategy": "新增文件只勾选 app target，不要勾测试 target；AI 批量改 pbxproj 后用 Target Membership 面板复核；测试需要数据时通过公开 API/mock 设值，勿给 private(set) @Published 直接赋值",
                "patch_digest": "从 Tests 的 PBXSourcesBuildPhase 移除非测试文件引用；测试用 loadXxx() 公开入口 + mock client 构造数据",
                "verification_plan": "xcodebuild test 能编译通过、无 Cannot find type 错误；检查每个新文件的 Target Membership 仅勾 app target",
                "abandoned_approaches": ["把缺失类型也加进测试 target 编译 —— 治标不治本，会引入重复符号"],
            },
            "metadata": {"severity": "P2", "defect_category": "framework-pitfall", "layer": "team", "sop_stage": ["development"]},
        },
        q(sc=4, rc=4, fp=4, pd=4, vp=4),
        "ios", "build-config",
    ),
    # 4. Git Hook 递归 commit
    (
        {
            "index_layer": {
                "problem_summary": "post-commit Hook 修改文件并 git add + commit，触发 Hook 再次执行形成死循环",
                "signals": ["git-hook", "post-commit", "infinite-loop", "recursion", "auto-commit", "tooling"],
            },
            "resolution_layer": {
                "root_cause": "Hook 在 commit 完成后又产生新 commit，新 commit 再次触发同一 Hook，无终止条件",
                "fix_strategy": "Hook 中修改文件并提交必须加防递归机制（环境变量标记 / 跳过标志 / 检测是否由 Hook 触发）；或改用文件监听器方案绕开 Git Hook",
                "patch_digest": "引入环境变量哨兵（如 SKIP_HOOK=1）包裹 Hook 内的二次 commit；或迁移到 watcher",
                "verification_plan": "触发一次 commit，确认 Hook 仅执行一次、不产生连环 commit",
                "abandoned_approaches": ["在 Hook 里直接 commit 不加守卫 —— 必然死循环"],
            },
            "metadata": {"severity": "P1", "defect_category": "team-pattern", "layer": "tech-wiki", "sop_stage": ["development"]},
        },
        q(sc=5, rc=5, fp=5, pd=4, vp=4),
        "tooling", "git-hooks",
    ),
    # 5. 全局策略变更跨文件残留
    (
        {
            "index_layer": {
                "problem_summary": "全局策略变更（如改为全免费）后，旧策略描述分散在多文件 10+ 处残留，只改主文件会遗漏，造成文档自相矛盾",
                "signals": ["global-change", "cross-file-search", "residual-text", "doc-consistency", "policy-change", "process"],
            },
            "resolution_layer": {
                "root_cause": "全局策略涉及多处文案/配置，单点修改无法覆盖全部引用面",
                "fix_strategy": "涉及全局策略变更时，先跨文件全文搜索关键词（如“付费/解锁/广告”）建立清单，再逐文件清理；变更后跨关联文档交叉审计",
                "patch_digest": "关键词全文搜索 + 逐文件清理 + 关联文档审计流程",
                "verification_plan": "全文搜索旧关键词应为 0 命中；关联文档（路线图/技术文档）无矛盾描述",
                "abandoned_approaches": ["只改主 PRD 文件 —— 其余文件残留导致后续引用错误版本"],
            },
            "metadata": {"severity": "P2", "defect_category": "team-pattern", "layer": "team", "sop_stage": ["prd", "review"]},
        },
        q(sc=4, rc=4, fp=4, pd=3, vp=4),
        "process", "doc-governance",
    ),
    # 6. 跨栈重命名 Flyway 先行
    (
        {
            "index_layer": {
                "problem_summary": "跨栈字段重命名时若先改后端 mapper 再改 DB 列，跑测时 DB schema 与代码列名不一致直接 5xx",
                "signals": ["db-rename", "flyway", "schema-mismatch", "5xx", "migration-order", "field-rename", "backend"],
            },
            "resolution_layer": {
                "root_cause": "迁移顺序颠倒：代码引用新列名但 DB 仍是旧列名，查询/映射失败",
                "fix_strategy": "跨栈重命名按序：① DB 列重命名 + Flyway 迁移作为独立 checkpoint commit 先行；② 再按 BC 改后端代码 mapper；每步一个可回滚锚点；最后同步契约与客户端",
                "patch_digest": "Task-001 单独提交 DDL+Flyway 列重命名；Task-002+ 才改 mapper/DTO/VO",
                "verification_plan": "迁移后跑后端集成测试无 5xx；DB 列名与 mapper 列名一致；checkpoint commit 可单独回滚",
                "abandoned_approaches": ["渐进按 BC 分批重命名 —— 跨 BC 外键导致中间态列名不一致，更难 debug"],
            },
            "metadata": {"severity": "P1", "defect_category": "team-pattern", "layer": "team", "sop_stage": ["development"]},
        },
        q(sc=5, rc=5, fp=5, pd=4, vp=4),
        "backend", "db-migration",
    ),
    # 7. 兼容层删除窗口 24h
    (
        {
            "index_layer": {
                "problem_summary": "字段重命名后旧别名兼容层延期删除，期间新写代码继续引用旧字段，造成“修过的代码又退化”",
                "signals": ["compat-layer", "legacy-alias", "code-regression", "field-rename", "tech-debt", "backend"],
            },
            "resolution_layer": {
                "root_cause": "兼容层与重命名不在同一 PR、删除拖延超 24h，给新代码留了继续用旧字段的窗口",
                "fix_strategy": "兼容层/旧别名删除应与重命名同 PR 内完成、拖延不超过 24h；删除前用 grep 确认旧字段无引用",
                "patch_digest": "重命名 PR 末尾即删别名层；grep 旧字段名确认 0 引用后合入",
                "verification_plan": "grep 旧字段名全仓 0 命中；CI 通过；后续提交不再出现旧字段",
                "abandoned_approaches": ["永久保留兼容层 —— 维护成本随字段数线性增长，序列化体积冗余"],
            },
            "metadata": {"severity": "P2", "defect_category": "team-pattern", "layer": "team", "sop_stage": ["development", "review"]},
        },
        q(sc=4, rc=4, fp=4, pd=4, vp=4),
        "backend", "tech-debt",
    ),
    # 8. 前端 mapper 优先直读 VO
    (
        {
            "index_layer": {
                "problem_summary": "前端 mapper 层对后端 VO 做二次转换（拼接/改名），字段重命名时这类 mapper 易残留旧字段名且改不彻底，导致多次 revert",
                "signals": ["frontend-mapper", "vo-transform", "field-rename", "rename-revert", "maintainability", "frontend"],
            },
            "resolution_layer": {
                "root_cause": "mapper 二次转换把字段名硬编码进前端，重命名时需多处同步，漏改即退化、回滚成本翻倍",
                "fix_strategy": "前端 mapper 优先直读 VO 字段，能不做二次转换就不做；确需派生字段时集中一处并随契约同步",
                "patch_digest": "去除前端 mapper 中的无谓二次转换，直读 VO；派生逻辑集中收敛",
                "verification_plan": "重命名一个字段后，前端仅需改契约/类型定义即可生效，无需多处 mapper 改动；无 revert",
                "abandoned_approaches": ["在 admin/mini/e2e 各自做翻译层 —— 三处不一致，重命名时三处都要改"],
            },
            "metadata": {"severity": "P2", "defect_category": "framework-pitfall", "layer": "team", "sop_stage": ["development"]},
        },
        q(sc=4, rc=4, fp=4, pd=4, vp=4),
        "frontend", "vo-mapping",
    ),
]


def main():
    ok, fail = [], []
    for i, (card, quality, platform, module) in enumerate(CARDS, 1):
        cmd = [
            PY, CLI, "--project-root", str(ROOT), "govern",
            "--json", json.dumps(card, ensure_ascii=False),
            "--quality-json", json.dumps(quality, ensure_ascii=False),
            "--platform", platform, "--module", module,
            "--source", "pitfalls",
            "--output-format", "json",
        ]
        r = subprocess.run(cmd, cwd=str(ENGINE), capture_output=True, text=True)
        tag = f"[{i}/{len(CARDS)}] {platform}/{module}"
        if r.returncode == 0:
            try:
                out = json.loads(r.stdout.strip().splitlines()[-1])
                cid = out.get("id") or out.get("card", {}).get("metadata", {}).get("id") or "?"
            except Exception:
                cid = "(written)"
            print(f"OK  {tag} -> {cid}")
            ok.append(tag)
        else:
            print(f"ERR {tag}\n    stdout={r.stdout[-300:]}\n    stderr={r.stderr[-300:]}")
            fail.append(tag)
    print(f"\nDONE: {len(ok)} written, {len(fail)} failed")
    if fail:
        sys.exit(1)


if __name__ == "__main__":
    main()
