#!/usr/bin/env python3
"""
Jira Issue 拉取脚本
支持：项目 Bug 列表、我的待办、单个 Issue 详情、自定义 JQL 查询
认证：Basic Auth（自建 Jira REST API v2）
Jira 地址：https://jira.quickcan.com（公司统一）
"""

import argparse
import base64
import json
import ssl
import sys
import urllib.request
import urllib.error
import urllib.parse


JIRA_BASE_URL = "https://jira.quickcan.com"

# 自建 Jira 使用自签名证书，关闭证书校验
SSL_CONTEXT = ssl.create_default_context()
SSL_CONTEXT.check_hostname = False
SSL_CONTEXT.verify_mode = ssl.CERT_NONE

# 公司 Jira 使用中文状态名，排除已完结的状态
# （定义保留为下方使用）

# 标准研发流转的语义别名 → transition name（区分大小写匹配 transition.name）
# 完整状态机（KKQA 工作流）：
#   等待修复 ─(start 71 处理中)─▶ 修复中 ─(done 231 自测)─▶ 自测中
#                                  │                       │
#                                  ├─(defer 111 延期处理)─▶ 延期修复
#                                  └─(reject 161 不是bug)─▶ 待确认
#                                                          │
#                                                          ▼
#   待确认 ◀─(reject 221 不是bug)─ 等待修复          自测中 ─(resolve 241 已修复)─▶ 已解决
#                                                                                  │
#                                                            已确认 ◀─(confirm 91 确认修复)─┤
#                                                                                  │
#                                                                                  └─(reopen 121 Reopen)─▶ 等待修复
TRANSITION_ALIASES = {
    "start": ["处理中", "开始处理", "开始修复"],          # 等待修复 → 修复中（研发领取）
    "done": ["自测", "完成", "提交自测"],                  # 修复中 → 自测中（提交自测）
    "resolve": ["已修复"],                                 # 自测中 → 已解决（研发自测通过；备注必填）
    "confirm": ["确认修复", "确认"],                       # 已解决 → 已确认（QA 验证通过）
    "reopen": ["Reopen", "重开", "复发"],                  # 已解决 → 等待修复（QA 不通过）
    "reject": ["不是bug", "不是 bug", "拒绝"],             # → 待确认
    "defer": ["延期处理", "延期修复"],                     # 修复中 → 延期修复
}

# 强制必填备注的别名（Jira 工作流配置了「转屏要求」时需要）
ALIASES_REQUIRE_COMMENT = {"resolve"}

# 公司 Jira 使用中文状态名，排除已完结的状态
CLOSED_STATUSES = "Done, Closed, 已关闭, 已完成, 已解决"


def load_config(config_path):
    """加载认证配置"""
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
    except FileNotFoundError:
        print(f"错误: 配置文件不存在: {config_path}", file=sys.stderr)
        print("请创建配置文件，格式如下：", file=sys.stderr)
        print(json.dumps({"username": "your-username", "password": "your-password"}, indent=2, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"错误: 配置文件 JSON 格式有误: {e}", file=sys.stderr)
        sys.exit(1)

    for key in ("username", "password"):
        if key not in config:
            print(f"错误: 配置文件缺少字段 '{key}'", file=sys.stderr)
            sys.exit(1)

    return config


def make_auth_header(username, password):
    """生成 Basic Auth 请求头"""
    credentials = f"{username}:{password}"
    encoded = base64.b64encode(credentials.encode("utf-8")).decode("utf-8")
    return f"Basic {encoded}"


def jira_request(config, path, params=None, method="GET", body=None):
    """发送 Jira API 请求

    method: GET / POST / PUT
    body: dict，会被 JSON 序列化作为 request body
    """
    url = f"{JIRA_BASE_URL}{path}"
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"

    auth = make_auth_header(config["username"], config["password"])
    headers = {
        "Authorization": auth,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    data_bytes = None
    if body is not None:
        data_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")

    req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=30, context=SSL_CONTEXT) as resp:
            raw = resp.read()
            if not raw:
                # 204 No Content（transition / comment 写操作常见）
                return {}
            return json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as e:
        body_text = e.read().decode("utf-8", errors="replace") if e.fp else ""
        print(f"错误: HTTP {e.code} - {e.reason}", file=sys.stderr)
        if body_text:
            print(f"响应: {body_text[:800]}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as e:
        print(f"错误: 无法连接 Jira ({JIRA_BASE_URL}) - {e.reason}", file=sys.stderr)
        sys.exit(1)


def jira_search(config, jql, fields, max_results):
    """JQL 搜索"""
    return jira_request(config, "/rest/api/2/search", {
        "jql": jql,
        "maxResults": max_results,
        "fields": ",".join(fields),
    })


def jira_get_issue(config, issue_key, fields):
    """获取单个 Issue"""
    return jira_request(config, f"/rest/api/2/issue/{issue_key}", {
        "fields": ",".join(fields),
    })


def jira_get_transitions(config, issue_key):
    """获取 Issue 当前可用的 transitions"""
    data = jira_request(config, f"/rest/api/2/issue/{issue_key}/transitions")
    return data.get("transitions", [])


def jira_get_attachments(config, issue_key):
    """获取 Issue 的附件元数据列表（filename / content URL / mimeType / size）"""
    data = jira_request(config, f"/rest/api/2/issue/{issue_key}", {
        "fields": "attachment",
    })
    return (data.get("fields", {}) or {}).get("attachment", []) or []


def jira_download_binary(config, url, dest_path):
    """带 Basic Auth 下载二进制附件到本地（自签名证书已关闭校验）。返回写入字节数。"""
    import os
    auth = make_auth_header(config["username"], config["password"])
    req = urllib.request.Request(url, headers={"Authorization": auth})
    try:
        with urllib.request.urlopen(req, timeout=60, context=SSL_CONTEXT) as resp:
            data = resp.read()
    except urllib.error.HTTPError as e:
        print(f"错误: 下载附件 HTTP {e.code} - {e.reason}（{url}）", file=sys.stderr)
        return 0
    except urllib.error.URLError as e:
        print(f"错误: 下载附件失败 - {e.reason}（{url}）", file=sys.stderr)
        return 0
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    with open(dest_path, "wb") as f:
        f.write(data)
    return len(data)


def _is_video(att):
    """根据 mimeType / 扩展名判定附件是否视频"""
    mime = (att.get("mimeType") or "").lower()
    if mime.startswith("video/"):
        return True
    name = (att.get("filename") or "").lower()
    return name.rsplit(".", 1)[-1] in ("mp4", "mov", "m4v", "avi", "mkv", "webm", "flv", "3gp")


def _is_image(att):
    mime = (att.get("mimeType") or "").lower()
    if mime.startswith("image/"):
        return True
    name = (att.get("filename") or "").lower()
    return name.rsplit(".", 1)[-1] in ("jpg", "jpeg", "png", "gif", "webp", "bmp")


def extract_video_frames(video_path, out_dir, n_frames=4):
    """用 ffmpeg 从视频抽取 n_frames 张均匀分布的关键帧到 out_dir。

    返回生成的帧文件路径列表。ffmpeg 不可用 / 失败时返回 []（不抛错）。
    """
    import os
    import shutil
    import subprocess

    if not shutil.which("ffmpeg"):
        print("提示: 未检测到 ffmpeg，跳过视频抽帧（仅保留视频文件）", file=sys.stderr)
        return []

    os.makedirs(out_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(video_path))[0]

    # 1) 取时长（ffprobe）；失败则退化为单帧 thumbnail
    duration = None
    if shutil.which("ffprobe"):
        try:
            out = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", video_path],
                capture_output=True, text=True, timeout=30,
            )
            duration = float(out.stdout.strip())
        except Exception:
            duration = None

    frames = []
    if duration and duration > 0:
        # 均匀取 n 个时间点（各段中点），各抽 1 帧
        for i in range(n_frames):
            ts = duration * (i + 0.5) / n_frames
            dest = os.path.join(out_dir, f"{base}.frame{i + 1}.jpg")
            try:
                r = subprocess.run(
                    ["ffmpeg", "-y", "-ss", f"{ts:.3f}", "-i", video_path,
                     "-frames:v", "1", "-q:v", "2", dest],
                    capture_output=True, text=True, timeout=60,
                )
                if r.returncode == 0 and os.path.exists(dest):
                    frames.append(dest)
            except Exception as e:
                print(f"提示: 抽帧失败 @ {ts:.1f}s - {e}", file=sys.stderr)
    else:
        # 时长未知：用 thumbnail 滤镜取一张代表帧
        dest = os.path.join(out_dir, f"{base}.frame1.jpg")
        try:
            r = subprocess.run(
                ["ffmpeg", "-y", "-i", video_path, "-vf", "thumbnail",
                 "-frames:v", "1", "-q:v", "2", dest],
                capture_output=True, text=True, timeout=60,
            )
            if r.returncode == 0 and os.path.exists(dest):
                frames.append(dest)
        except Exception as e:
            print(f"提示: thumbnail 抽帧失败 - {e}", file=sys.stderr)

    return frames


def jira_do_transition(config, issue_key, transition_id, comment=None):
    """执行一个 transition；可选附带评论（同一次请求里发送）"""
    body = {"transition": {"id": str(transition_id)}}
    if comment:
        body["update"] = {"comment": [{"add": {"body": comment}}]}
    return jira_request(
        config,
        f"/rest/api/2/issue/{issue_key}/transitions",
        method="POST",
        body=body,
    )


def jira_add_comment(config, issue_key, comment):
    """单独追加一条评论"""
    return jira_request(
        config,
        f"/rest/api/2/issue/{issue_key}/comment",
        method="POST",
        body={"body": comment},
    )


def resolve_transition(transitions, *, by_id=None, by_name=None, by_alias=None):
    """根据 id / name / alias 在可用 transitions 中找一个匹配项

    返回 dict 或 None。匹配规则：
    - by_id: 精确匹配 transition.id（字符串/数字均可）
    - by_name: 精确匹配 transition.name 或 transition.to.name
    - by_alias: 别名（start/done/reject/defer）→ TRANSITION_ALIASES 候选 name 列表
    """
    if by_id is not None:
        target = str(by_id)
        for t in transitions:
            if str(t.get("id")) == target:
                return t
        return None

    if by_name:
        # 同时匹配 transition 的动作名 和 目标状态名
        for t in transitions:
            if t.get("name") == by_name:
                return t
            to_name = (t.get("to") or {}).get("name", "")
            if to_name == by_name:
                return t
        return None

    if by_alias:
        candidates = TRANSITION_ALIASES.get(by_alias, [])
        for cand in candidates:
            for t in transitions:
                if t.get("name") == cand:
                    return t
        return None

    return None


def print_transitions_table(issue_key, transitions):
    """打印一个 Issue 的可用 transitions"""
    if not transitions:
        print(f"{issue_key}: 当前状态没有可用的 transition")
        return
    print(f"{issue_key} 可用 transition:")
    for t in transitions:
        to_name = (t.get("to") or {}).get("name", "")
        print(f"  id={t.get('id'):>4}  name={t.get('name'):<14}  ->  {to_name}")


def extract_issue_fields(issue, fields):
    """从 Issue 数据中提取指定字段"""
    result = {"key": issue["key"]}
    f = issue.get("fields", {})

    field_extractors = {
        "summary": lambda: f.get("summary", ""),
        "status": lambda: (f.get("status") or {}).get("name", ""),
        "assignee": lambda: (f.get("assignee") or {}).get("displayName", "未指派"),
        "priority": lambda: (f.get("priority") or {}).get("name", ""),
        "issuetype": lambda: (f.get("issuetype") or {}).get("name", ""),
        "created": lambda: (f.get("created") or "")[:10],
        "updated": lambda: (f.get("updated") or "")[:10],
        "description": lambda: f.get("description", "") or "",
        "reporter": lambda: (f.get("reporter") or {}).get("displayName", ""),
        "labels": lambda: ",".join(f.get("labels", [])),
        "components": lambda: ",".join(c.get("name", "") for c in (f.get("components") or [])),
        "fixVersions": lambda: ",".join(v.get("name", "") for v in (f.get("fixVersions") or [])),
    }

    for field in fields:
        if field in field_extractors:
            result[field] = field_extractors[field]()
        else:
            val = f.get(field, "")
            result[field] = str(val) if val else ""

    return result


def format_table(issues, fields):
    """格式化为可读表格"""
    display_fields = ["key"] + fields
    widths = {col: len(col) for col in display_fields}
    rows = []
    for issue in issues:
        row = {}
        for col in display_fields:
            val = str(issue.get(col, ""))
            # description 在 table 模式不截断（issue 详情需要完整展示）
            if col != "description" and len(val) > 60:
                val = val[:57] + "..."
            row[col] = val.replace("\r\n", "\n").replace("\r", "\n")
            widths[col] = max(widths[col], len(val.split("\n")[0]))
        rows.append(row)

    # 如果只有一条且包含 description，用详情模式
    if len(issues) == 1 and "description" in fields:
        issue = issues[0]
        for col in display_fields:
            if col == "description":
                continue
            print(f"{col}: {issue.get(col, '')}")
        print(f"\n--- description ---\n{issue.get('description', '(空)')}")
        return

    # 列表模式 — description 列截断
    header = " | ".join(col.ljust(widths[col]) for col in display_fields)
    separator = "-|-".join("-" * widths[col] for col in display_fields)
    print(header)
    print(separator)
    for row in rows:
        parts = []
        for col in display_fields:
            val = row.get(col, "")
            # 列表模式下 description 截断
            if col == "description":
                val = val.split("\n")[0][:80]
            parts.append(val.ljust(widths[col]))
        print(" | ".join(parts))

    print(f"\n共 {len(rows)} 条结果")


def format_json(issues):
    """格式化为 JSON"""
    print(json.dumps(issues, indent=2, ensure_ascii=False))


def _handle_write_command(config, args):
    """处理 transitions / transition / comment / start / done 等写入类命令"""
    cmd = args.command
    key = args.key
    output = getattr(args, "output", "table")

    if cmd == "transitions":
        transitions = jira_get_transitions(config, key)
        if output == "json":
            print(json.dumps(transitions, indent=2, ensure_ascii=False))
        else:
            print_transitions_table(key, transitions)
        return

    # 以下命令需要先解析目标 transition
    transition = None
    alias = None
    if cmd == "transition":
        transitions = jira_get_transitions(config, key)
        if args.transition_id:
            transition = resolve_transition(transitions, by_id=args.transition_id)
            if not transition:
                print(f"错误: 未找到 id={args.transition_id} 的 transition", file=sys.stderr)
                print_transitions_table(key, transitions)
                sys.exit(1)
        elif args.transition_name:
            transition = resolve_transition(transitions, by_name=args.transition_name)
            if not transition:
                print(f"错误: 未找到名为 '{args.transition_name}' 的 transition", file=sys.stderr)
                print_transitions_table(key, transitions)
                sys.exit(1)
        elif args.alias:
            alias = args.alias
            transition = resolve_transition(transitions, by_alias=alias)
            if not transition:
                print(f"错误: 当前状态下没有别名 '{alias}' 对应的 transition", file=sys.stderr)
                print_transitions_table(key, transitions)
                sys.exit(1)
        message = args.message
        dry_run = args.dry_run

    elif cmd in ("start", "done", "resolve", "confirm", "reopen"):
        # 这些便捷命令统一走 by_alias 路径
        alias = cmd
        transitions = jira_get_transitions(config, key)
        transition = resolve_transition(transitions, by_alias=alias)
        if not transition:
            human_hint = {
                "start":   "当前状态下没有「处理中」可用，可能已经在修复中或已关闭",
                "done":    "当前状态下没有「自测」可用（确认 Issue 是否在「修复中」状态）",
                "resolve": "当前状态下没有「已修复」可用（确认 Issue 是否在「自测中」状态）",
                "confirm": "当前状态下没有「确认修复」可用（确认 Issue 是否在「已解决」状态）",
                "reopen":  "当前状态下没有「Reopen」可用",
            }[alias]
            print(f"错误: {key} {human_hint}", file=sys.stderr)
            print_transitions_table(key, transitions)
            sys.exit(1)

        message = args.message
        dry_run = args.dry_run

        # 强校验：某些 alias（如 resolve）Jira 工作流要求必填备注。
        # argparse 已对 resolve / reopen 强制 -m，这里再做一次兜底。
        if alias in ALIASES_REQUIRE_COMMENT and not (message and message.strip()):
            print(f"错误: '{alias}' 流转要求填写备注（按 Jira 工作流弹窗提示，备注不能为空）", file=sys.stderr)
            sys.exit(1)

    elif cmd == "comment":
        message = args.message
        dry_run = args.dry_run
        if dry_run:
            print(f"[dry-run] 将向 {key} 追加评论：")
            print(message)
            return
        jira_add_comment(config, key, message)
        print(f"✓ 已向 {key} 追加评论")
        return

    # 执行 transition（带可选评论）
    to_name = (transition.get("to") or {}).get("name", "")
    tr_name = transition.get("name", "")
    tr_id = transition.get("id", "")

    if dry_run:
        print(f"[dry-run] {key}: transition id={tr_id} '{tr_name}' -> '{to_name}'")
        if message:
            print("[dry-run] 同时追加评论：")
            print(message)
        return

    jira_do_transition(config, key, tr_id, comment=message)
    suffix = f"（id={tr_id}）"
    print(f"✓ {key} 已流转到「{to_name}」 {suffix}")
    if message:
        print(f"✓ 同时追加了一条评论（{len(message)} 字符）")


def _default_attachment_dir(issue_key):
    """默认下载目录：<skill_dir>/attachments/<KEY>/（已在 .gitignore 中忽略）"""
    import os
    script_dir = os.path.dirname(os.path.abspath(__file__))
    skill_dir = os.path.dirname(script_dir)
    return os.path.join(skill_dir, "attachments", issue_key)


def _handle_attachments_command(config, args):
    """attachments <KEY>：列出附件元数据；--download 下载到本地（视频可选抽关键帧）"""
    import os

    key = args.key
    output = getattr(args, "output", "table")
    attachments = jira_get_attachments(config, key)

    if not args.download:
        # 仅列元数据
        meta = [{
            "id": a.get("id"),
            "filename": a.get("filename"),
            "mimeType": a.get("mimeType"),
            "size": a.get("size"),
            "content": a.get("content"),
            "kind": "video" if _is_video(a) else ("image" if _is_image(a) else "other"),
        } for a in attachments]
        if output == "json":
            print(json.dumps(meta, indent=2, ensure_ascii=False))
        else:
            if not meta:
                print(f"{key}: 无附件")
                return
            print(f"{key} 附件（{len(meta)} 个）：")
            for m in meta:
                size_kb = (m["size"] or 0) / 1024
                print(f"  [{m['kind']:<5}] {m['filename']}  ({size_kb:.0f} KB, {m['mimeType']})")
        return

    # --download：下载到本地
    dest_dir = args.dir or _default_attachment_dir(key)
    if not attachments:
        result = {"issueKey": key, "dir": dest_dir, "files": [], "frames": []}
        print(json.dumps(result, indent=2, ensure_ascii=False) if output == "json"
              else f"{key}: 无附件，未下载")
        return

    saved = []
    frames_all = []
    for a in attachments:
        url = a.get("content")
        fname = os.path.basename(a.get("filename") or (str(a.get("id")) + ".bin"))
        if not url:
            continue
        dest = os.path.join(dest_dir, fname)
        n = jira_download_binary(config, url, dest)
        if n <= 0:
            continue
        saved.append({"filename": fname, "path": dest, "bytes": n,
                      "kind": "video" if _is_video(a) else ("image" if _is_image(a) else "other")})
        if _is_video(a) and args.video_frames > 0:
            frame_dir = os.path.join(dest_dir, os.path.splitext(fname)[0] + ".frames")
            fr = extract_video_frames(dest, frame_dir, args.video_frames)
            frames_all.extend(fr)

    if output == "json":
        print(json.dumps({
            "issueKey": key,
            "dir": dest_dir,
            "files": saved,
            "frames": frames_all,
        }, indent=2, ensure_ascii=False))
    else:
        print(f"✓ {key} 附件已下载到 {dest_dir}（{len(saved)} 个）：")
        for s in saved:
            print(f"  [{s['kind']:<5}] {s['path']}  ({s['bytes'] / 1024:.0f} KB)")
        if frames_all:
            print(f"✓ 视频关键帧（{len(frames_all)} 张，可直接读图）：")
            for fr in frames_all:
                print(f"  {fr}")
    # 给调用方（含 AI）一个明确的「可读图片清单」提示
    readable = [s["path"] for s in saved if s["kind"] == "image"] + frames_all
    if readable and output != "json":
        print("可读图片清单：")
        for p in readable:
            print(f"  {p}")


def main():
    parser = argparse.ArgumentParser(
        description="Jira Issue 拉取工具 (jira.quickcan.com)")

    # 子命令
    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # bugs 命令
    bugs_parser = subparsers.add_parser("bugs", help="拉取项目 Bug 列表")
    bugs_parser.add_argument("--project", "-p", required=True, help="项目 Key")
    bugs_parser.add_argument("--status", default=None, help="筛选状态，逗号分隔")
    bugs_parser.add_argument("--max-results", "-n", type=int, default=50, help="最大条数")
    bugs_parser.add_argument("--fields", default=None, help="返回字段，逗号分隔")
    bugs_parser.add_argument("--output", "-o", choices=["json", "table"], default="table")

    # my-todo 命令
    todo_parser = subparsers.add_parser("my-todo", help="拉取我的待办")
    todo_parser.add_argument("--max-results", "-n", type=int, default=50, help="最大条数")
    todo_parser.add_argument("--fields", default=None, help="返回字段，逗号分隔")
    todo_parser.add_argument("--output", "-o", choices=["json", "table"], default="table")

    # issue 命令
    issue_parser = subparsers.add_parser("issue", help="获取单个 Issue 详情")
    issue_parser.add_argument("key", help="Issue Key (如 KKQA-69063)")
    issue_parser.add_argument("--fields", default=None, help="返回字段，逗号分隔")
    issue_parser.add_argument("--output", "-o", choices=["json", "table"], default="table")

    # jql 命令
    jql_parser = subparsers.add_parser("jql", help="自定义 JQL 查询")
    jql_parser.add_argument("query", help="JQL 查询语句")
    jql_parser.add_argument("--max-results", "-n", type=int, default=50, help="最大条数")
    jql_parser.add_argument("--fields", default=None, help="返回字段，逗号分隔")
    jql_parser.add_argument("--output", "-o", choices=["json", "table"], default="table")

    # transitions 命令：列出某 Issue 当前可用流转
    tr_list_parser = subparsers.add_parser("transitions", help="列出 Issue 当前可用 transitions")
    tr_list_parser.add_argument("key", help="Issue Key (如 KKQA-69110)")
    tr_list_parser.add_argument("--output", "-o", choices=["json", "table"], default="table")

    # attachments 命令：列出 / 下载 Issue 附件（图片可直接读，视频可抽关键帧）
    att_parser = subparsers.add_parser(
        "attachments", help="列出或下载 Issue 附件（图片 / 视频；视频可抽关键帧）")
    att_parser.add_argument("key", help="Issue Key (如 KKQA-69202)")
    att_parser.add_argument("--download", action="store_true",
                            help="下载附件到本地（默认仅列元数据）")
    att_parser.add_argument("--dir", default=None,
                            help="下载目录（默认 <skill_dir>/attachments/<KEY>/，已 gitignore）")
    att_parser.add_argument("--video-frames", type=int, default=4,
                            help="每个视频抽取的关键帧数量（默认 4，0=不抽帧仅存视频）")
    att_parser.add_argument("--output", "-o", choices=["json", "table"], default="table")

    # transition 命令：执行一次 transition
    tr_parser = subparsers.add_parser("transition", help="执行 Issue 状态流转")
    tr_parser.add_argument("key", help="Issue Key")
    group = tr_parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--id", dest="transition_id", help="transition id（推荐，最稳）")
    group.add_argument("--name", dest="transition_name", help="transition name 或目标状态名（如 修复中 / 自测）")
    group.add_argument("--alias", choices=list(TRANSITION_ALIASES.keys()), help="语义别名：start/done/reject/defer")
    tr_parser.add_argument("-m", "--message", default=None, help="同时追加一条评论（可选）")
    tr_parser.add_argument("--dry-run", action="store_true", help="只解析并打印将执行的 transition，不调用 API")

    # comment 命令：单独追加评论
    cm_parser = subparsers.add_parser("comment", help="向 Issue 追加一条评论")
    cm_parser.add_argument("key", help="Issue Key")
    cm_parser.add_argument("-m", "--message", required=True, help="评论内容（支持 Jira wiki 语法）")
    cm_parser.add_argument("--dry-run", action="store_true", help="不调用 API，仅打印将发送的内容")

    # start 便捷命令：等待修复 → 修复中
    start_parser = subparsers.add_parser("start", help="便捷：把 Issue 流转到「修复中」")
    start_parser.add_argument("key", help="Issue Key")
    start_parser.add_argument("-m", "--message", default=None, help="可选评论")
    start_parser.add_argument("--dry-run", action="store_true")

    # done 便捷命令：修复中 → 自测中
    done_parser = subparsers.add_parser("done", help="便捷：把 Issue 流转到「自测中」（修完提交自测）")
    done_parser.add_argument("key", help="Issue Key")
    done_parser.add_argument("-m", "--message", default=None, help="可选评论（强烈建议带 commit / 改动说明）")
    done_parser.add_argument("--dry-run", action="store_true")

    # resolve 便捷命令：自测中 → 已解决（备注必填）
    resolve_parser = subparsers.add_parser(
        "resolve",
        help="便捷：把 Issue 流转到「已解决」（自测通过，移交 QA 验证；备注必填）",
    )
    resolve_parser.add_argument("key", help="Issue Key")
    resolve_parser.add_argument(
        "-m", "--message", required=True,
        help="备注必填，按 Jira 提示说明问题原因/影响范围",
    )
    resolve_parser.add_argument("--dry-run", action="store_true")

    # confirm 便捷命令：已解决 → 已确认（QA 验证通过）
    confirm_parser = subparsers.add_parser(
        "confirm",
        help="便捷：把 Issue 流转到「已确认」（QA 验证通过，关闭 Bug）",
    )
    confirm_parser.add_argument("key", help="Issue Key")
    confirm_parser.add_argument("-m", "--message", default=None, help="可选评论")
    confirm_parser.add_argument("--dry-run", action="store_true")

    # reopen 便捷命令：已解决 → 等待修复（QA 验证不通过）
    reopen_parser = subparsers.add_parser(
        "reopen",
        help="便捷：把 Issue 重新打开（QA 验证不通过 / 复发）",
    )
    reopen_parser.add_argument("key", help="Issue Key")
    reopen_parser.add_argument(
        "-m", "--message", required=True,
        help="备注必填，说明 reopen 原因",
    )
    reopen_parser.add_argument("--dry-run", action="store_true")

    # 全局 --config 参数
    parser.add_argument("--config", default=None, help="配置文件路径（默认自动查找）")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # 自动查找 config.json
    import os
    config_path = args.config
    if not config_path:
        # 优先从脚本所在目录的上级找
        script_dir = os.path.dirname(os.path.abspath(__file__))
        skill_dir = os.path.dirname(script_dir)
        config_path = os.path.join(skill_dir, "config.json")

    config = load_config(config_path)

    # attachments 命令独立 dispatch（读 + 写本地磁盘，不改 Issue）
    if args.command == "attachments":
        _handle_attachments_command(config, args)
        return

    # 写入类命令优先 dispatch（不依赖 fields/output 默认值）
    if args.command in ("transitions", "transition", "comment",
                        "start", "done", "resolve", "confirm", "reopen"):
        _handle_write_command(config, args)
        return

    # 默认字段（read 类命令）
    default_fields = "summary,status,assignee,priority,issuetype,created,updated"
    fields = [f.strip() for f in (args.fields or default_fields).split(",")]
    output = args.output
    max_results = getattr(args, "max_results", 50)

    if args.command == "bugs":
        if args.status:
            jql = f'project = {args.project} AND issuetype = Bug AND status in ({args.status})'
        else:
            jql = f'project = {args.project} AND issuetype = Bug AND status not in ({CLOSED_STATUSES})'
        jql += " ORDER BY priority DESC, updated DESC"

        data = jira_search(config, jql, fields, max_results)
        issues = [extract_issue_fields(i, fields) for i in data.get("issues", [])]

    elif args.command == "my-todo":
        jql = f'assignee = currentUser() AND status not in ({CLOSED_STATUSES}) ORDER BY priority DESC, updated DESC'
        data = jira_search(config, jql, fields, max_results)
        issues = [extract_issue_fields(i, fields) for i in data.get("issues", [])]

    elif args.command == "issue":
        # 详情模式自动加 description
        if "description" not in fields:
            fields.append("description")
        issue_data = jira_get_issue(config, args.key, fields)
        issues = [extract_issue_fields(issue_data, fields)]

    elif args.command == "jql":
        data = jira_search(config, args.query, fields, max_results)
        issues = [extract_issue_fields(i, fields) for i in data.get("issues", [])]

    # 输出
    if output == "json":
        format_json(issues)
    else:
        format_table(issues, fields)


if __name__ == "__main__":
    main()
