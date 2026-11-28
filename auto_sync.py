#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自动源发现 / 自愈辅助脚本。

在 GitHub Actions 中运行：
  python auto_sync.py --all

功能：
  1. 从 GitHub 搜索近期活跃的 IPTV / TVBox 配置仓库，并读取固定索引页；
  2. 从 README 中提取 m3u/m3u8（直播）和 json/txt（点播）订阅地址；
  3. 实际拉取并验证内容合法、频道/站点数达标；
  4. 把验证通过的新源自动写回 sources.json / vod/vod_sources.json；
  5. 已有源的健康启停由 merge_iptv.py / merge_vod.py 的 --write-health 完成。

令牌只用于 GitHub 搜索 API，从 GITHUB_TOKEN / GITHUB_PAT / 本地 .pat 读取。
纯标准库，Python 3.8+。
"""

import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AutoSourceSync/1.0"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

DEFAULT_LIVE_INDEX = [
    "https://raw.githubusercontent.com/suxuang/myIPTV/main/README.md",
    "https://raw.githubusercontent.com/Guovin/iptv-api/gd/README.md",
    "https://raw.githubusercontent.com/Kimentanm/aptv/master/README.md",
    "https://raw.githubusercontent.com/YueChan/Live/main/README.md",
    "https://raw.githubusercontent.com/iptv-org/iptv/master/README.md",
]
DEFAULT_VOD_INDEX = [
    "https://raw.githubusercontent.com/jifeng250/tvbox-sources/main/README.md",
    "https://raw.githubusercontent.com/jiji262/awesome-tvbox/main/README.md",
]
URL_RE = re.compile(r'https?://[^\s<>"\')\]]+')


def log(msg):
    print("[%s] %s" % (datetime.now(CST).strftime("%H:%M:%S"), msg), flush=True)


def normalize_url(raw):
    """去掉尾随标点，并把中文域名转 punycode。"""
    u = (raw or "").strip().rstrip(".,;:!?)]}>'\"")
    try:
        p = urllib.parse.urlsplit(u)
        if p.scheme not in ("http", "https") or not p.netloc:
            return ""
        host = (p.hostname or "").encode("idna").decode("ascii")
        if not host:
            return ""
        port = ":%d" % p.port if p.port else ""
        path = urllib.parse.quote(urllib.parse.unquote(p.path), safe="/%:@&=+$,;~()*!")
        return urllib.parse.urlunsplit((p.scheme, host + port, path, p.query, ""))
    except Exception:
        return ""


def http_get(url, timeout=20, max_bytes=8 * 1024 * 1024):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with OPENER.open(req, timeout=timeout) as resp:
        return resp.read(max_bytes)


def fetch_text(url, timeout=20, max_bytes=4 * 1024 * 1024):
    return http_get(url, timeout=timeout, max_bytes=max_bytes).decode("utf-8", errors="replace")


def strip_comments(text):
    return "\n".join(line for line in text.splitlines()
                     if not line.lstrip().startswith("//"))


def extract_urls(text, kind):
    out = []
    for m in URL_RE.findall(text or ""):
        u = normalize_url(m)
        if not u:
            continue
        low = urllib.parse.urlsplit(u).path.lower()
        if kind == "live":
            if low.endswith(".m3u") or low.endswith(".m3u8") or ".m3u" in low or "iptv" in low:
                out.append(u)
        else:
            if (low.endswith(".json") or low.endswith(".txt") or "tvbox" in low
                    or "config" in low or low.endswith("/dc") or low.endswith("/tv")):
                out.append(u)
    # 保序去重
    seen, result = set(), []
    for u in out:
        if u not in seen:
            seen.add(u)
            result.append(u)
    return result


def validate_live(url, min_channels, max_channels=800, min_cn_ratio=0.25):
    """验证直播源：需含中文频道且规模适中，拒绝外语大源拖慢低配电视。"""
    try:
        text = fetch_text(url, timeout=15, max_bytes=2 * 1024 * 1024).lstrip("\ufeff")
        if "#EXTM3U" not in text[:256]:
            return False
        lines = [l for l in text.splitlines() if l.startswith("#EXTINF")]
        if len(lines) < min_channels:
            return False
        # 频道过多（如 3000+ 外语台）会让 2GB 电视卡顿，直接拒绝
        if len(lines) > max_channels:
            return False
        # 中文频道占比过低（纯外语/国际源）价值低，拒绝
        cn = sum(1 for l in lines if re.search(r"[\u4e00-\u9fa5]", l))
        if cn / max(1, len(lines)) < min_cn_ratio:
            return False
        return True
    except Exception:
        return False


def validate_vod(url):
    try:
        text = strip_comments(fetch_text(url, timeout=18, max_bytes=6 * 1024 * 1024))
        obj = json.loads(text, strict=False)
        if not isinstance(obj, dict):
            return False
        return bool(obj.get("sites") or obj.get("urls"))
    except Exception:
        return False


def get_token():
    tok = (os.environ.get("GITHUB_TOKEN") or os.environ.get("GITHUB_PAT")
           or "").strip()
    if tok:
        return tok
    pat_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".pat")
    if os.path.exists(pat_file):
        with open(pat_file, encoding="utf-8") as f:
            return f.read().strip()
    return ""


def gh_api(path, token, timeout=30):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": UA,
    }
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request("https://api.github.com" + path, headers=headers)
    with OPENER.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def search_readmes(query, token, limit=12):
    """搜索近期活跃仓库，返回其 README 文本列表。"""
    if not token:
        return []
    try:
        q = urllib.parse.quote_plus(query)
        d = gh_api("/search/repositories?q=%s&sort=updated&order=desc&per_page=%d"
                   % (q, limit), token)
        items = [it for it in d.get("items", [])
                 if it.get("stargazers_count", 0) >= 3
                 and not it.get("archived", False)]
    except Exception as e:
        log("GitHub 搜索失败（%s），只用固定索引页" % type(e).__name__)
        return []
    out = []
    for it in items[:limit]:
        full = it.get("full_name")
        try:
            info = gh_api("/repos/" + full, token, timeout=20)
            branch = info.get("default_branch", "main")
            text = fetch_text("https://raw.githubusercontent.com/%s/%s/README.md"
                              % (full, branch), timeout=20, max_bytes=2 * 1024 * 1024)
            if text:
                out.append(text)
        except Exception:
            continue
    log("GitHub 搜索命中 %d 个仓库，可读取 README %d 个" % (len(items), len(out)))
    return out


def save_json(path, obj):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def short_name(url, prefix):
    p = urllib.parse.urlsplit(url)
    tail = p.path.rstrip("/").split("/")[-1] or p.hostname or "src"
    tail = re.sub(r"\.(m3u8?|json|txt)$", "", tail, flags=re.I)
    tail = re.sub(r"[^0-9A-Za-z\u4e00-\u9fa5_-]", "", tail)[:20]
    if tail.lower() in ("live", "iptv", "index", "list", "tv", "result", "new", ""):
        host = (p.hostname or "src").split(".")[0]
        tail = re.sub(r"[^0-9A-Za-z\u4e00-\u9fa5_-]", "", host)[:16]
    # 追加 URL 短哈希，避免不同源同名（如两个 playlist.m3u 都叫"自动-playlist"）
    # 同名会导致报告无法区分、按名 remove 时一对多误删
    suffix = hashlib.md5(url.encode("utf-8")).hexdigest()[:4]
    return (prefix + tail + "-" + suffix) or (prefix + "src")


def discover_live(path, token, max_new, max_candidates):
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    auto = cfg.setdefault("auto", {})
    if not auto.get("enabled", True):
        log("直播自动发现已关闭")
        return 0
    index = list(auto.get("index_urls", DEFAULT_LIVE_INDEX))
    index.extend(search_readmes(auto.get("search_query", "iptv m3u"), token,
                                auto.get("search_limit", 10)))
    candidates = []
    for page in index:
        try:
            candidates.extend(extract_urls(page, "live"))
        except Exception:
            continue
    existing = {normalize_url(s.get("url", "")) for s in cfg.get("sources", [])}
    candidates = [u for u in candidates if u not in existing]
    candidates = candidates[:max_candidates]
    log("直播候选新源 %d 个，开始验证..." % len(candidates))
    if not candidates:
        return 0

    min_channels = auto.get("min_channels", 3)
    good = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(10, len(candidates))) as ex:
        futures = {ex.submit(validate_live, u, min_channels): u for u in candidates}
        for fut in concurrent.futures.as_completed(futures):
            u = futures[fut]
            if fut.result():
                good.append(u)
    log("直播新源验证通过 %d 个" % len(good))

    auto_count = sum(1 for s in cfg.get("sources", []) if s.get("auto"))
    room = max(0, auto.get("max_auto_sources", 12) - auto_count)
    limit = min(max_new, int(auto.get("max_new_per_run", max_new)))
    added = 0
    today = datetime.now(CST).strftime("%Y-%m-%d")
    for url in good:
        if added >= min(limit, room):
            break
        cfg.setdefault("sources", []).append({
            "name": short_name(url, "自动-"),
            "url": url,
            "enabled": True,
            "auto": True,
            "added_at": today,
            "fail_count": 0,
            "note": "自动发现并验证通过",
        })
        added += 1
    if added:
        save_json(path, cfg)
    log("直播清单新增 %d 个源" % added)
    return added


def discover_vod(path, token, max_new, max_candidates):
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    auto = cfg.setdefault("auto", {})
    if not auto.get("enabled", True):
        log("点播自动发现已关闭")
        return 0
    index = list(auto.get("index_urls", DEFAULT_VOD_INDEX))
    index.extend(search_readmes(auto.get("search_query", "tvbox 配置源"), token,
                                auto.get("search_limit", 10)))
    candidates = []
    for page in index:
        try:
            candidates.extend(extract_urls(page, "vod"))
        except Exception:
            continue
    existing = set()
    for s in cfg.get("sources", []):
        for u in s.get("urls", []):
            existing.add(normalize_url(u))
    candidates = [u for u in candidates if u not in existing]
    candidates = candidates[:max_candidates]
    log("点播候选新源 %d 个，开始验证..." % len(candidates))
    if not candidates:
        return 0

    good = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(candidates))) as ex:
        futures = {ex.submit(validate_vod, u): u for u in candidates}
        for fut in concurrent.futures.as_completed(futures):
            u = futures[fut]
            if fut.result():
                good.append(u)
    log("点播新源验证通过 %d 个" % len(good))

    auto_count = sum(1 for s in cfg.get("sources", []) if s.get("auto"))
    room = max(0, auto.get("max_auto_sources", 8) - auto_count)
    limit = min(max_new, int(auto.get("max_new_per_run", max_new)))
    added = 0
    today = datetime.now(CST).strftime("%Y-%m-%d")
    for url in good:
        if added >= min(limit, room):
            break
        sid = "auto_" + hashlib.md5(url.encode("utf-8")).hexdigest()[:8]
        cfg.setdefault("sources", []).append({
            "id": sid,
            "name": short_name(url, "自动-"),
            "enabled": True,
            "auto": True,
            "added_at": today,
            "fail_count": 0,
            "urls": [url],
            "note": "自动发现并验证通过",
        })
        added += 1
    if added:
        save_json(path, cfg)
    log("点播清单新增 %d 个源" % added)
    return added


def main():
    ap = argparse.ArgumentParser(description="自动发现直播/点播新源")
    ap.add_argument("--live", action="store_true", help="只处理直播源")
    ap.add_argument("--vod", action="store_true", help="只处理点播源")
    ap.add_argument("--all", action="store_true", help="同时处理直播和点播源")
    ap.add_argument("--live-config", default="sources.json")
    ap.add_argument("--vod-config", default="vod/vod_sources.json")
    ap.add_argument("--max-new", type=int, default=3, help="单次每类最多新增几个源")
    ap.add_argument("--max-candidates", type=int, default=40, help="单次最多验证几个候选")
    args = ap.parse_args()

    do_live = args.all or args.live or not args.vod
    do_vod = args.all or args.vod or not args.live
    token = get_token()
    if not token:
        log("未找到 GITHUB_TOKEN/GITHUB_PAT，只用固定索引页发现新源")

    if do_live and os.path.exists(args.live_config):
        discover_live(args.live_config, token, args.max_new, args.max_candidates)
    if do_vod and os.path.exists(args.vod_config):
        discover_vod(args.vod_config, token, args.max_new, args.max_candidates)
    return 0


if __name__ == "__main__":
    sys.exit(main())
