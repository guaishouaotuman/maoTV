#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地源清单同步工具：加源一条命令，自动同步到 GitHub 仓库并触发定时任务。

用法:
    python sync_sources.py add "央视新源" "https://example.com/cctv.m3u"
    python sync_sources.py remove "央视新源"
    python sync_sources.py list
    python sync_sources.py sync              # 手动把本地清单推到仓库
    python sync_sources.py sync --no-trigger # 只同步文件，不触发运行
    python sync_sources.py status            # 对比本地与仓库是否一致

认证:
    从环境变量 GITHUB_PAT 读取令牌；也可在本文件同目录放一个 .pat 文件
    （仅一行令牌）。两种方式任选其一，令牌不要提交到仓库。

设计:
    - 本地 sources.json 是唯一源清单；add/remove 只改本地文件。
    - add/remove 默认紧接着执行 sync（推到仓库 + 触发 workflow），
      加 --no-sync 可只改本地、稍后再统一推送。
    - sync 会先对比远端内容，一致则跳过提交；仅变化时触发工作流。
    - 纯标准库，Python 3.8+；绕过系统代理直连 GitHub API。
"""

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request

OWNER = "guaishouaotuman"
REPO = "maoTV"
BRANCH = "main"
REMOTE_PATH = "sources.json"
WORKFLOW = "update.yml"
HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL_PATH = os.path.join(HERE, "sources.json")
PAT_FILE = os.path.join(HERE, ".pat")

# 绕过沙箱/系统代理，直连 GitHub API
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_API = "https://api.github.com/repos/%s/%s" % (OWNER, REPO)
_HEADERS_BASE = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "Content-Type": "application/json",
}


def log(msg):
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# 本地清单
# ---------------------------------------------------------------------------

def load_local():
    with open(LOCAL_PATH, encoding="utf-8") as f:
        return json.load(f)


def save_local(cfg):
    # newline="\n" 强制 LF，避免 Windows 写成 CRLF 导致整文件 diff
    with open(LOCAL_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")


def get_token():
    tok = os.environ.get("GITHUB_PAT", "").strip()
    if tok:
        return tok
    if os.path.exists(PAT_FILE):
        with open(PAT_FILE, encoding="utf-8") as f:
            tok = f.read().strip()
            if tok:
                return tok
    return ""


# ---------------------------------------------------------------------------
# GitHub API
# ---------------------------------------------------------------------------

def api(method, path, payload=None, token=None):
    headers = dict(_HEADERS_BASE)
    if token:
        headers["Authorization"] = "Bearer " + token
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(_API + path, data=data, method=method, headers=headers)
    with _OPENER.open(req, timeout=40) as resp:
        body = resp.read().decode("utf-8")
        return resp.status, (json.loads(body) if body else None)


def remote_get_sources(token):
    """返回 (远端sources.json文本, blob sha)；不存在则返回 (None, None)。"""
    try:
        _, d = api("GET", "/contents/" + REMOTE_PATH + "?ref=" + BRANCH, token=token)
        content = base64.b64decode(d["content"]).decode("utf-8")
        return content, d["sha"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, None
        raise


def local_text():
    with open(LOCAL_PATH, encoding="utf-8") as f:
        return f.read()


def push_sources(token):
    """把本地 sources.json 推到仓库；内容一致则跳过。返回 (是否发生变化)。"""
    local = local_text()
    remote, sha = remote_get_sources(token)
    if remote is not None and remote.strip() == local.strip():
        log("  远端与本地一致，跳过提交")
        return False
    payload = {
        "message": "chore: 更新直播源清单",
        "content": base64.b64encode(local.encode("utf-8")).decode("ascii"),
        "branch": BRANCH,
    }
    if sha:
        payload["sha"] = sha
    api("PUT", "/contents/" + REMOTE_PATH, payload, token=token)
    log("  已更新仓库 " + REMOTE_PATH)
    return True


def trigger_workflow(token):
    api("POST", "/actions/workflows/%s/dispatches" % WORKFLOW, {"ref": BRANCH}, token=token)
    log("  已触发定时任务运行")


def wait_run(token, max_wait=300):
    """轮询最近一次运行状态，返回 (conclusion, html_url)。"""
    deadline = time.time() + max_wait
    last_id = None
    while time.time() < deadline:
        try:
            _, d = api("GET", "/actions/workflows/%s/runs?per_page=1" % WORKFLOW, token=token)
            runs = d.get("workflow_runs", [])
            if runs:
                r = runs[0]
                if last_id is None:
                    last_id = r["id"]
                    log("  运行已启动 id=%s，等待完成..." % last_id)
                if r["status"] == "completed":
                    return r["conclusion"], r["html_url"]
        except Exception as e:
            log("  查询运行状态出错: %s" % str(e)[:80])
        time.sleep(15)
    return "timeout", ""


# ---------------------------------------------------------------------------
# 命令
# ---------------------------------------------------------------------------

def cmd_add(args):
    cfg = load_local()
    sources = cfg.setdefault("sources", [])
    url_norm = args.url.strip().rstrip("/")
    for s in sources:
        if s.get("url", "").rstrip("/") == url_norm:
            log("已存在同名地址的源: %s（未改动）" % s.get("name", s["url"]))
            return
    item = {
        "name": args.name,
        "url": args.url,
        "enabled": not args.disabled,
    }
    if args.note:
        item["note"] = args.note
    sources.append(item)
    save_local(cfg)
    log("已在本地清单添加: %s -> %s" % (args.name, args.url))
    if not args.no_sync:
        do_sync(args)


def cmd_remove(args):
    cfg = load_local()
    sources = cfg.get("sources", [])
    keep = [s for s in sources if s.get("name") != args.name]
    if len(keep) == len(sources):
        log("未找到名为 [%s] 的源（可用 list 查看）" % args.name)
        return
    cfg["sources"] = keep
    save_local(cfg)
    log("已在本地清单移除: %s" % args.name)
    if not args.no_sync:
        do_sync(args)


def cmd_list(args):
    cfg = load_local()
    for i, s in enumerate(cfg.get("sources", []), 1):
        flag = "on " if s.get("enabled", True) else "off"
        log("%2d. [%s] %-22s %s" % (i, flag, s.get("name", "?"), s.get("url", "?")))


def do_sync(args):
    token = get_token()
    if not token:
        log("错误: 未找到令牌。请设置环境变量 GITHUB_PAT，或在脚本同目录放 .pat 文件。")
        return
    no_trigger = getattr(args, "no_trigger", False)
    log("开始同步到 GitHub ...")
    try:
        changed = push_sources(token)
        if changed and not no_trigger:
            trigger_workflow(token)
            conclusion, url = wait_run(token)
            log("运行结果: %s" % conclusion)
            if url:
                log("详情: %s" % url)
        elif not changed:
            log("清单无变化，未触发运行。")
    except urllib.error.HTTPError as e:
        log("GitHub API 错误: HTTP %d %s" % (e.code, e.read()[:200].decode("utf-8", "replace")))
    except Exception as e:
        log("同步失败: %s: %s" % (type(e).__name__, str(e)[:120]))


def cmd_sync(args):
    do_sync(args)


def cmd_status(args):
    token = get_token()
    if not token:
        log("错误: 未找到令牌。")
        return
    remote, _ = remote_get_sources(token)
    local = local_text()
    if remote is None:
        log("仓库中还没有 " + REMOTE_PATH)
    elif remote.strip() == local.strip():
        log("本地与仓库 sources.json 一致")
    else:
        log("本地与仓库 sources.json 不一致，运行 sync 可同步")


def main():
    ap = argparse.ArgumentParser(description="本地直播源清单同步工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add", help="添加一个新源并同步")
    p_add.add_argument("name", help="源名称")
    p_add.add_argument("url", help="m3u/m3u8 订阅地址")
    p_add.add_argument("--note", default="", help="备注")
    p_add.add_argument("--disabled", action="store_true", help="添加为停用状态")
    p_add.add_argument("--no-sync", action="store_true", help="只改本地，不推送/触发")
    p_add.set_defaults(func=cmd_add)

    p_rm = sub.add_parser("remove", help="移除一个源并同步")
    p_rm.add_argument("name", help="源名称")
    p_rm.add_argument("--no-sync", action="store_true", help="只改本地，不推送/触发")
    p_rm.set_defaults(func=cmd_remove)

    p_ls = sub.add_parser("list", help="列出本地源清单")
    p_ls.set_defaults(func=cmd_list)

    p_sync = sub.add_parser("sync", help="同步本地清单到仓库并触发运行")
    p_sync.add_argument("--no-trigger", action="store_true", help="只同步文件，不触发运行")
    p_sync.set_defaults(func=cmd_sync)

    p_st = sub.add_parser("status", help="对比本地与仓库清单")
    p_st.set_defaults(func=cmd_status)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
