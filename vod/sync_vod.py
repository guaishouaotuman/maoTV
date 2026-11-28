#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
点播源清单同步工具：加源一条命令，自动同步到 GitHub 并触发点播定时任务。

用法:
    python sync_vod.py add "新源" "https://example.com/config.json" --note "备注"
    python sync_vod.py add-multi "多仓源" "https://example.com/multi.json"
    python sync_vod.py remove "源名字"
    python sync_vod.py list
    python sync_vod.py status
    python sync_vod.py sync

认证: 环境变量 GITHUB_PAT 或同目录 .pat 文件（一行令牌，勿提交）。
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
LOCAL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vod_sources.json")
REMOTE_PATH = "vod/vod_sources.json"
WORKFLOW = "update_vod.yml"
PAT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".pat")

_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_API = "https://api.github.com/repos/%s/%s" % (OWNER, REPO)
_HEADERS = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json"}


def log(m):
    print(m, flush=True)


def load_local():
    with open(LOCAL_PATH, encoding="utf-8") as f:
        return json.load(f)


def save_local(cfg):
    with open(LOCAL_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")


def get_token():
    t = os.environ.get("GITHUB_PAT", "").strip()
    if t:
        return t
    if os.path.exists(PAT_FILE):
        t = open(PAT_FILE, encoding="utf-8").read().strip()
        if t:
            return t
    return ""


def api(method, path, payload=None, token=None):
    h = dict(_HEADERS)
    if token:
        h["Authorization"] = "Bearer " + token
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(_API + path, data=data, method=method, headers=h)
    with _OPENER.open(req, timeout=40) as r:
        b = r.read().decode("utf-8")
        return r.status, (json.loads(b) if b else None)


def remote_get(token):
    try:
        _, d = api("GET", "/contents/" + REMOTE_PATH + "?ref=" + BRANCH, token=token)
        return base64.b64decode(d["content"]).decode("utf-8"), d["sha"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, None
        raise


def cmd_add(args, multi=False):
    cfg = load_local()
    sources = cfg.setdefault("sources", [])
    for s in sources:
        if s.get("id") == args.name:
            log("已存在相同 id 的源: %s（未改动）" % args.name)
            return
    item = {"id": args.name, "name": args.name, "enabled": True, "urls": [args.url]}
    if args.note:
        item["note"] = args.note
    sources.append(item)
    save_local(cfg)
    log("已添加: %s -> %s%s" % (args.name, args.url, "（多仓）" if multi else ""))
    if not args.no_sync:
        do_sync(args)


def cmd_remove(args):
    cfg = load_local()
    src = cfg.get("sources", [])
    keep = [s for s in src if s.get("id") != args.name and s.get("name") != args.name]
    if len(keep) == len(src):
        log("未找到源: %s（用 list 查看）" % args.name)
        return
    cfg["sources"] = keep
    save_local(cfg)
    log("已移除: %s" % args.name)
    if not args.no_sync:
        do_sync(args)


def cmd_list(args):
    cfg = load_local()
    for i, s in enumerate(cfg.get("sources", []), 1):
        flag = "on " if s.get("enabled", True) else "off"
        print("%2d. [%s] %-16s %s" % (i, flag, s.get("name", s.get("id", "?")), s.get("urls", [""])[0]))


def do_sync(args):
    token = get_token()
    if not token:
        log("错误: 未找到令牌，请设置 GITHUB_PAT 或放置 .pat 文件")
        return
    log("同步到 GitHub ...")
    try:
        local = open(LOCAL_PATH, encoding="utf-8").read()
        remote, sha = remote_get(token)
        if remote and remote.strip() == local.strip():
            log("  远端一致，跳过提交")
            return
        payload = {"message": "chore: 更新点播配置源清单", "content": base64.b64encode(local.encode("utf-8")).decode("ascii"), "branch": BRANCH}
        if sha:
            payload["sha"] = sha
        api("PUT", "/contents/" + REMOTE_PATH, payload, token=token)
        log("  已更新 " + REMOTE_PATH)
        if not getattr(args, "no_trigger", False):
            api("POST", "/actions/workflows/%s/dispatches" % WORKFLOW, {"ref": BRANCH}, token=token)
            log("  已触发点播定时任务")
            last = None
            deadline = time.time() + 300
            while time.time() < deadline:
                _, d = api("GET", "/actions/workflows/%s/runs?per_page=1" % WORKFLOW, token=token)
                runs = d.get("workflow_runs", [])
                if runs:
                    r = runs[0]
                    if last is None:
                        last = r["id"]
                        log("  运行已启动 id=%s，等待完成..." % last)
                    if r["status"] == "completed":
                        log("  运行结果: %s" % r["conclusion"])
                        log("  详情: %s" % r["html_url"])
                        break
                time.sleep(15)
    except urllib.error.HTTPError as e:
        log("GitHub API 错误: HTTP %d %s" % (e.code, e.read()[:160].decode("utf-8", "replace")))
    except Exception as e:
        log("同步失败: %s: %s" % (type(e).__name__, str(e)[:120]))


def cmd_status(args):
    token = get_token()
    if not token:
        log("错误: 未找到令牌")
        return
    remote, _ = remote_get(token)
    local = open(LOCAL_PATH, encoding="utf-8").read()
    if remote is None:
        log("仓库中尚无 " + REMOTE_PATH)
    elif remote.strip() == local.strip():
        log("本地与仓库一致")
    else:
        log("本地与仓库不一致，运行 sync 同步")


def main():
    ap = argparse.ArgumentParser(description="点播源清单同步工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("add", help="添加单仓源")
    p1.add_argument("name"); p1.add_argument("url"); p1.add_argument("--note", default="")
    p1.add_argument("--no-sync", action="store_true")
    p1.set_defaults(func=lambda a: cmd_add(a, False))

    p2 = sub.add_parser("add-multi", help="添加多仓订阅源")
    p2.add_argument("name"); p2.add_argument("url"); p2.add_argument("--note", default="")
    p2.add_argument("--no-sync", action="store_true")
    p2.set_defaults(func=lambda a: cmd_add(a, True))

    p3 = sub.add_parser("remove", help="移除源")
    p3.add_argument("name"); p3.add_argument("--no-sync", action="store_true")
    p3.set_defaults(func=cmd_remove)

    p4 = sub.add_parser("list", help="列出源"); p4.set_defaults(func=cmd_list)
    p5 = sub.add_parser("sync", help="同步并触发"); p5.add_argument("--no-trigger", action="store_true"); p5.set_defaults(func=lambda a: do_sync(a))
    p6 = sub.add_parser("status", help="对比一致性"); p6.set_defaults(func=cmd_status)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
