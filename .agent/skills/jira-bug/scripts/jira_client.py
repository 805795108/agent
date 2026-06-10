#!/usr/bin/env python3
"""Jira CLI — 连接校验 / 提交 Bug / 按条件筛选拉取 Bug。

针对自建 Jira Server / Data Center，使用「用户名 + 密码」Basic Auth，
走 REST API v2（/rest/api/2/）。凭据只从环境变量读取，不落盘。

环境变量：
  JIRA_BASE_URL   Jira 根地址（如 https://jira.your-company.com），可被 config 兜底
  JIRA_USER       登录用户名
  JIRA_PASSWORD   登录密码

子命令：
  whoami   校验连接，打印当前登录用户
  create   创建一个 Bug issue
  search   按筛选条件拉取 issue 列表

用法示例：
  python jira_client.py whoami
  python jira_client.py create --summary "标题" --description-file body.md \
      --label side:client --label side:server --priority High
  python jira_client.py search --status "待修复" --label side:client --limit 20
  python jira_client.py search --jql 'project = ABC AND type = Bug ORDER BY created DESC'
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

try:
    import requests
    from requests.auth import HTTPBasicAuth
except ImportError:
    sys.stderr.write("缺少依赖 requests，请先 pip install requests\n")
    sys.exit(2)

try:
    import yaml
except ImportError:
    yaml = None

SKILL_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = SKILL_DIR / "jira-config.yaml"
# 本地敏感配置（账号密码），已被 .gitignore 忽略，不进版本库
LOCAL_CONFIG_PATH = SKILL_DIR / "jira-config.local.yaml"


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists() or yaml is None:
        return {}
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_config() -> dict[str, Any]:
    return _read_yaml(CONFIG_PATH)


def load_local_config() -> dict[str, Any]:
    return _read_yaml(LOCAL_CONFIG_PATH)


def get_conn(cfg: dict[str, Any]) -> tuple[str, HTTPBasicAuth]:
    # 优先级：环境变量 > jira-config.local.yaml > jira-config.yaml
    local = load_local_config().get("connection", {})
    main = cfg.get("connection", {})

    def pick(env_key: str, conf_key: str) -> str | None:
        return os.environ.get(env_key) or local.get(conf_key) or main.get(conf_key)

    base_url = pick("JIRA_BASE_URL", "base_url")
    user = pick("JIRA_USER", "username")
    password = pick("JIRA_PASSWORD", "password")
    missing = [
        name
        for name, val in (
            ("JIRA_BASE_URL", base_url),
            ("JIRA_USER", user),
            ("JIRA_PASSWORD", password),
        )
        if not val
    ]
    if missing:
        die(
            "缺少连接配置: " + ", ".join(missing) + "\n"
            "请在 jira-config.local.yaml 的 connection 下填写 base_url/username/password，\n"
            "或设置环境变量：export JIRA_BASE_URL=... JIRA_USER=... JIRA_PASSWORD=..."
        )
    return base_url.rstrip("/"), HTTPBasicAuth(user, password)


def die(msg: str, code: int = 1) -> None:
    sys.stderr.write(msg + "\n")
    sys.exit(code)


def resolve_verify_ssl(args: argparse.Namespace, cfg: dict[str, Any]) -> bool:
    # CLI 显式 --verify-ssl/--no-verify-ssl 优先；否则取 config.connection.verify_ssl（默认 True）
    if args.verify_ssl is not None:
        return args.verify_ssl
    return bool(cfg.get("connection", {}).get("verify_ssl", True))


def handle_response(resp: requests.Response) -> dict[str, Any]:
    if resp.status_code == 401:
        die("认证失败 (401)：请检查 JIRA_USER / JIRA_PASSWORD 是否正确，或账号是否被锁定。")
    if resp.status_code == 403:
        die("无权限 (403)：当前账号没有该项目/操作的权限。")
    if resp.status_code == 404:
        die("资源不存在 (404)：请检查 base_url、项目 key 或字段名是否正确。")
    if resp.status_code >= 400:
        detail = resp.text
        try:
            data = resp.json()
            errs = data.get("errorMessages", []) + [
                f"{k}: {v}" for k, v in data.get("errors", {}).items()
            ]
            if errs:
                detail = "; ".join(errs)
        except ValueError:
            pass
        die(f"请求失败 ({resp.status_code}): {detail}")
    if resp.status_code == 204 or not resp.text:
        return {}
    return resp.json()


# --------------------------------------------------------------------------- #
# whoami
# --------------------------------------------------------------------------- #
def cmd_whoami(args: argparse.Namespace, cfg: dict[str, Any]) -> None:
    base_url, auth = get_conn(cfg)
    resp = requests.get(
        f"{base_url}/rest/api/2/myself",
        auth=auth,
        headers={"Accept": "application/json"},
        verify=args.verify_ssl,
        timeout=args.timeout,
    )
    data = handle_response(resp)
    name = data.get("displayName") or data.get("name") or "?"
    login = data.get("name") or data.get("key") or ""
    email = data.get("emailAddress", "")
    print("连接成功 ✓")
    print(f"  Jira:    {base_url}")
    print(f"  用户:    {name} ({login})")
    if email:
        print(f"  邮箱:    {email}")


# --------------------------------------------------------------------------- #
# create
# --------------------------------------------------------------------------- #
def read_description(args: argparse.Namespace) -> str:
    if args.description_file:
        if args.description_file == "-":
            return sys.stdin.read()
        return Path(args.description_file).read_text(encoding="utf-8")
    return args.description or ""


def cmd_create(args: argparse.Namespace, cfg: dict[str, Any]) -> None:
    base_url, auth = get_conn(cfg)
    conn_cfg = cfg.get("connection", {})
    project_key = args.project or conn_cfg.get("project_key")
    if not project_key:
        die("缺少项目 key：请用 --project 指定，或在 jira-config.yaml 配置 connection.project_key。")
    issue_type = args.issuetype or conn_cfg.get("issue_type", "Bug")

    fields: dict[str, Any] = {
        "project": {"key": project_key},
        "issuetype": {"name": issue_type},
        "summary": args.summary,
        "description": read_description(args),
    }
    if args.label:
        fields["labels"] = args.label
    if args.component:
        fields["components"] = [{"name": c} for c in args.component]
    if args.priority:
        fields["priority"] = {"name": args.priority}
    if args.assignee:
        fields["assignee"] = {"name": args.assignee}
    if args.affects_version:
        fields["versions"] = [{"name": v} for v in args.affects_version]
    if args.fix_version:
        fields["fixVersions"] = [{"name": v} for v in args.fix_version]

    # config 中声明的必填/默认自定义字段（如 customfield_10202 缺陷类型），先填入
    if not args.no_required_fields:
        for key, val in (cfg.get("create_required_fields") or {}).items():
            fields.setdefault(key, val)

    # 额外自定义字段：--field customfield_xxxxx=值（值按 JSON 解析，失败则按字符串）。
    # 显式 --field 覆盖 config 默认。
    for raw in args.field or []:
        if "=" not in raw:
            die(f"--field 格式应为 key=value，收到: {raw}")
        key, _, val = raw.partition("=")
        try:
            fields[key] = json.loads(val)
        except json.JSONDecodeError:
            fields[key] = val

    # 下拉选项：--option 字段名=值名（按 config.field_options 解析成 {field: {"id": ...}}）
    field_options = cfg.get("field_options") or {}
    for raw in args.option or []:
        if "=" not in raw:
            die(f"--option 格式应为 字段名=值名，收到: {raw}")
        opt_name, _, opt_val = raw.partition("=")
        spec = field_options.get(opt_name)
        if not spec:
            die(f"未知选项字段 '{opt_name}'，config.field_options 可用: {list(field_options)}")
        options = spec.get("options", {})
        if opt_val not in options:
            die(f"选项 '{opt_name}' 无效值 '{opt_val}'，可用: {list(options)}")
        fields[spec["field"]] = {"id": str(options[opt_val])}

    payload = {"fields": fields}

    if args.dry_run:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    resp = requests.post(
        f"{base_url}/rest/api/2/issue",
        auth=auth,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        data=json.dumps(payload),
        verify=args.verify_ssl,
        timeout=args.timeout,
    )
    data = handle_response(resp)
    key = data.get("key", "?")
    print("Bug 已创建 ✓")
    print(f"  KEY: {key}")
    print(f"  URL: {base_url}/browse/{key}")


# --------------------------------------------------------------------------- #
# search
# --------------------------------------------------------------------------- #
def _jql_quote(value: str) -> str:
    return '"' + value.replace('"', '\\"') + '"'


def build_jql(args: argparse.Namespace, cfg: dict[str, Any]) -> str:
    if args.jql:
        return args.jql

    conn_cfg = cfg.get("connection", {})
    clauses: list[str] = []
    project = args.project or conn_cfg.get("project_key")
    if project:
        clauses.append(f"project = {_jql_quote(project)}")
    # 默认只查 Bug（除非用 --any-type 放开）
    if not args.any_type:
        clauses.append(f"issuetype = {_jql_quote(conn_cfg.get('issue_type', 'Bug'))}")
    if args.status:
        clauses.append(f"status = {_jql_quote(args.status)}")
    if args.assignee:
        clauses.append(f"assignee = {_jql_quote(args.assignee)}")
    if args.reporter:
        clauses.append(f"reporter = {_jql_quote(args.reporter)}")
    if args.priority:
        clauses.append(f"priority = {_jql_quote(args.priority)}")
    for label in args.label or []:
        clauses.append(f"labels = {_jql_quote(label)}")
    for comp in args.component or []:
        clauses.append(f"component = {_jql_quote(comp)}")
    if args.text:
        clauses.append(f"text ~ {_jql_quote(args.text)}")
    if args.created_after:
        clauses.append(f"created >= {_jql_quote(args.created_after)}")
    if args.created_before:
        clauses.append(f"created <= {_jql_quote(args.created_before)}")

    jql = " AND ".join(clauses) if clauses else ""
    order = args.order_by or "created DESC"
    jql = (jql + f" ORDER BY {order}").strip()
    return jql


def cmd_search(args: argparse.Namespace, cfg: dict[str, Any]) -> None:
    base_url, auth = get_conn(cfg)
    jql = build_jql(args, cfg)
    payload = {
        "jql": jql,
        "maxResults": args.limit,
        "fields": ["summary", "status", "priority", "assignee", "created", "labels"],
    }
    resp = requests.post(
        f"{base_url}/rest/api/2/search",
        auth=auth,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        data=json.dumps(payload),
        verify=args.verify_ssl,
        timeout=args.timeout,
    )
    data = handle_response(resp)
    issues = data.get("issues", [])
    total = data.get("total", len(issues))

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return

    print(f"JQL: {jql}")
    print(f"命中 {total} 条，展示 {len(issues)} 条：\n")
    if not issues:
        return

    rows = []
    for it in issues:
        f = it.get("fields", {})
        status = (f.get("status") or {}).get("name", "")
        priority = (f.get("priority") or {}).get("name", "")
        assignee = (f.get("assignee") or {}).get("displayName", "未分配")
        created = (f.get("created") or "")[:10]
        summary = f.get("summary", "")
        rows.append((it.get("key", ""), status, priority, assignee, created, summary))

    headers = ("KEY", "状态", "优先级", "经办人", "创建", "摘要")
    widths = [
        max(len(headers[i]), *(_disp_width(r[i]) for r in rows)) for i in range(5)
    ]
    line = "  ".join(_pad(headers[i], widths[i]) for i in range(5)) + "  " + headers[5]
    print(line)
    print("-" * (sum(widths) + len(widths) * 2 + 10))
    for r in rows:
        front = "  ".join(_pad(r[i], widths[i]) for i in range(5))
        print(f"{front}  {r[5]}")

    print(f"\n打开示例: {base_url}/browse/{rows[0][0]}")


def _disp_width(s: str) -> int:
    """中文字符按 2 列宽估算。"""
    return sum(2 if ord(c) > 0x2E7F else 1 for c in str(s))


def _pad(s: str, width: int) -> str:
    s = str(s)
    pad = width - _disp_width(s)
    return s + " " * max(pad, 0)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Jira Bug CLI (Server/DC, Basic Auth, REST v2)")
    p.add_argument("--timeout", type=int, default=30, help="请求超时秒数（默认 30）")
    ssl_group = p.add_mutually_exclusive_group()
    ssl_group.add_argument(
        "--verify-ssl", dest="verify_ssl", action="store_true", default=None,
        help="校验 SSL 证书（默认取 config.connection.verify_ssl，缺省 True）",
    )
    ssl_group.add_argument(
        "--no-verify-ssl", dest="verify_ssl", action="store_false",
        help="跳过 SSL 校验（自建内网自签证书时使用）",
    )

    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("whoami", help="校验连接并打印当前登录用户")

    c = sub.add_parser("create", help="创建一个 Bug")
    c.add_argument("--project", help="项目 key（缺省取 config）")
    c.add_argument("--issuetype", help="issue 类型名（默认 Bug 或 config）")
    c.add_argument("--summary", required=True, help="标题（即一句话 Bug 描述）")
    desc = c.add_mutually_exclusive_group()
    desc.add_argument("--description", help="正文文本")
    desc.add_argument("--description-file", help="正文文件路径，'-' 表示从 stdin 读")
    c.add_argument("--label", action="append", help="标签，可多次（端映射，如 side:client）")
    c.add_argument("--component", action="append", help="组件名，可多次")
    c.add_argument("--priority", help="优先级名（如 Highest/High/Medium）")
    c.add_argument("--assignee", help="经办人用户名（指定人）")
    c.add_argument("--affects-version", dest="affects_version", action="append",
                   help="影响版本名，可多次（须与 Jira 项目中已有版本名一致）")
    c.add_argument("--fix-version", dest="fix_version", action="append",
                   help="修复版本名，可多次")
    c.add_argument("--field", action="append", help="自定义字段 key=value（value 按 JSON 解析）")
    c.add_argument("--option", action="append",
                   help="下拉选项 字段名=值名（按 config.field_options 解析，如 优先级=重要 / 缺陷类型=原功能问题 / 所属系统=服务端）")
    c.add_argument("--no-required-fields", dest="no_required_fields", action="store_true",
                   help="不自动注入 config.create_required_fields 默认字段")
    c.add_argument("--dry-run", action="store_true", help="只打印将要提交的 payload，不真正创建")

    s = sub.add_parser("search", help="按条件拉取 issue 列表")
    s.add_argument("--jql", help="直接透传 JQL（给定时忽略其它筛选项）")
    s.add_argument("--project", help="项目 key（缺省取 config）")
    s.add_argument("--status", help="状态名")
    s.add_argument("--assignee", help="经办人")
    s.add_argument("--reporter", help="报告人")
    s.add_argument("--priority", help="优先级名")
    s.add_argument("--label", action="append", help="标签，可多次（端筛选）")
    s.add_argument("--component", action="append", help="组件名，可多次")
    s.add_argument("--text", help="summary/description 模糊匹配")
    s.add_argument("--created-after", dest="created_after", help="创建时间下界，如 2026-01-01 或 -7d")
    s.add_argument("--created-before", dest="created_before", help="创建时间上界")
    s.add_argument("--any-type", action="store_true", help="不限定 issuetype=Bug")
    s.add_argument("--order-by", dest="order_by", help="排序，默认 'created DESC'")
    s.add_argument("--limit", type=int, default=20, help="最多返回条数（默认 20）")
    s.add_argument("--json", action="store_true", help="输出原始 JSON")

    return p


def main() -> None:
    args = build_parser().parse_args()
    cfg = load_config()
    args.verify_ssl = resolve_verify_ssl(args, cfg)
    {
        "whoami": cmd_whoami,
        "create": cmd_create,
        "search": cmd_search,
    }[args.command](args, cfg)


if __name__ == "__main__":
    main()
