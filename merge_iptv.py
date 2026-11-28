#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IPTV 源聚合器：拉取多个 m3u 源 -> 按频道名去重分组 -> 并发测活 -> 输出合并 m3u + 报告。

用法:
    python merge_iptv.py
    python merge_iptv.py --config sources.json --out output/iptv.m3u --workers 40 --timeout 8

设计要点:
    - 同一频道名在多个源中的 URL 会合并为「多源频道」，HTV/TiviMate 可自动换源。
    - 测活采用 HTTP GET 流式读取前若干字节，兼容 m3u8 / ts / flv 直播流。
    - 测活失败仅剔除该条 URL，不影响同名频道的其他源。
    - 无第三方依赖，仅用标准库，Python 3.8+ 可运行。
"""

import argparse
import concurrent.futures
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta
from urllib.parse import urlparse

CST = timezone(timedelta(hours=8))

# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------

def log(msg):
    print("[%s] %s" % (datetime.now(CST).strftime("%H:%M:%S"), msg), flush=True)


def http_get(url, timeout=15, max_bytes=2 * 1024 * 1024, headers=None):
    """GET 取回内容（最多 max_bytes 字节），返回 (状态码, bytes)。"""
    req_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) IPTV-Aggregator/1.0",
        "Accept": "*/*",
    }
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read(max_bytes)
        return resp.status, data


def probe_stream(url, timeout=8, sample=512):
    """
    测活：尝试建立连接并读取少量数据。
    返回 (alive: bool, note: str)。
    兼容 m3u8 文本流和二进制 ts/flv 流：
      - 能读到任意数据即视为存活（HTTP 200/206/3xx 后的最终响应）。
      - 读到的数据若像 m3u8 (#EXTM3U/#EXT-X) 则记为 m3u8。
    """
    try:
        status, data = http_get(url, timeout=timeout, max_bytes=sample,
                                headers={"Range": "bytes=0-%d" % (sample - 1)})
        if status >= 400:
            return False, "HTTP %d" % status
        if not data:
            return False, "空响应"
        head = data[:128].decode("utf-8", errors="ignore").lstrip("\ufeff \r\n")
        if head.startswith("#EXTM3U") or "#EXT-X-" in head:
            return True, "m3u8"
        return True, "stream"
    except urllib.error.HTTPError as e:
        return False, "HTTP %d" % e.code
    except urllib.error.URLError as e:
        return False, str(getattr(e, "reason", e))[:40]
    except Exception as e:
        return False, type(e).__name__ + ": " + str(e)[:30]


# ---------------------------------------------------------------------------
# m3u 解析
# ---------------------------------------------------------------------------

ATTR_RE = re.compile(r'(\w[\w-]*)="([^"]*)"')


def parse_m3u(text, source_name=""):
    """解析 m3u 文本，返回频道列表 [{'name','id','logo','group','url','source'}]。"""
    channels = []
    pending = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            info = line[len("#EXTINF:"):]
            attrs = dict(ATTR_RE.findall(info))
            # 逗号后面部分是显示名（可能含逗号，取最后一个逗号后的内容作为兜底）
            display = info.split(",", 1)[1].strip() if "," in info else ""
            name = attrs.get("tvg-name") or attrs.get("name") or display
            pending = {
                "name": name or "未命名",
                "display": display or name or "未命名",
                "id": attrs.get("tvg-id", ""),
                "logo": attrs.get("tvg-logo", ""),
                "group": attrs.get("group-title", ""),
                "source": source_name,
            }
        elif line.startswith("#"):
            continue
        elif pending:
            if line.startswith("http://") or line.startswith("https://"):
                ch = dict(pending)
                ch["url"] = line
                channels.append(ch)
            pending = None
    return channels


def fetch_source(src, timeout=25):
    """拉取单个源，返回 (src配置, channels, err)。"""
    name = src.get("name", src["url"])
    url = src["url"]
    try:
        status, data = http_get(url, timeout=timeout, max_bytes=8 * 1024 * 1024)
        text = data.decode("utf-8", errors="replace")
        # 兼容 UTF-8 BOM
        text = text.lstrip("\ufeff")
        chans = parse_m3u(text, source_name=name)
        return src, chans, None
    except Exception as e:
        return src, [], "%s: %s" % (type(e).__name__, str(e)[:80])


# ---------------------------------------------------------------------------
# 去重与测活
# ---------------------------------------------------------------------------

def normalize_name(s):
    """频道名归一化：去空白、统一大小写、去常见画质后缀，用于去重键。"""
    s = re.sub(r"\s+", "", s or "")
    s = re.sub(r"[（(](4K|8K|高清|标清|HD|SD)[）)]", "", s, flags=re.I)
    return s.upper()


def group_channels(all_channels, max_urls_per_channel, exclude_groups=None):
    """按归一化频道名分组，同频道保留多个源的 URL（去重 URL）。"""
    exclude_groups = exclude_groups or []
    groups = {}
    for ch in all_channels:
        # 过滤点播类分组（如春晚、电影），避免把点播内容当直播塞进低配电视
        if exclude_groups and any(kw in (ch.get("group") or "") for kw in exclude_groups):
            continue
        key = normalize_name(ch["name"])
        if not key:
            continue
        g = groups.setdefault(key, {
            "name": ch["name"],
            "display": ch["display"],
            "id": ch["id"],
            "logo": ch["logo"],
            "groups": [],
            "urls": [],
        })
        # 补充元数据（用信息更全的那条）
        if ch.get("logo") and not g["logo"]:
            g["logo"] = ch["logo"]
        if ch.get("id") and not g["id"]:
            g["id"] = ch["id"]
        if ch.get("group") and ch["group"] not in g["groups"]:
            g["groups"].append(ch["group"])
        if ch["url"] not in g["urls"]:
            g["urls"].append(ch["url"])
    # 限制单频道 URL 数量，避免 m3u 过大拖慢低配电视
    for g in groups.values():
        g["urls"] = g["urls"][:max_urls_per_channel]
    return groups


def probe_all(groups, workers, timeout, enabled=True):
    """并发测活所有频道的所有 URL，就地标记 g['alive_urls']。"""
    tasks = []
    for key, g in groups.items():
        for url in g["urls"]:
            tasks.append((key, url))

    if not tasks:
        return

    if not enabled:
        for g in groups.values():
            g["alive_urls"] = list(g["urls"])
        return

    log("开始测活: %d 个 URL, 并发 %d, 超时 %ds" % (len(tasks), workers, timeout))
    results = {key: [] for key in groups}
    done = [0]

    def worker(item):
        key, url = item
        alive, note = probe_stream(url, timeout=timeout)
        return key, url, alive, note

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(worker, t) for t in tasks]
        for fut in concurrent.futures.as_completed(futures):
            key, url, alive, note = fut.result()
            done[0] += 1
            if done[0] % 200 == 0:
                log("测活进度 %d/%d" % (done[0], len(tasks)))
            if alive:
                results[key].append((url, note))

    for key, g in groups.items():
        g["alive_urls"] = [u for u, _ in results.get(key, [])]
        g["notes"] = {u: n for u, n in results.get(key, [])}


# ---------------------------------------------------------------------------
# 输出
# ---------------------------------------------------------------------------

def write_m3u(groups, out_path, epg_url=""):
    """输出合并 m3u（仅保留存活 URL 的频道）。"""
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    header = "#EXTM3U"
    if epg_url:
        header += ' x-tvg-url="%s"' % epg_url
    lines = [header, "# 自动生成 by iptv-aggregator，请勿手工编辑",
             "# 生成时间: %s" % datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S CST")]
    kept = 0
    for g in sorted(groups.values(), key=lambda x: x["name"]):
        urls = g.get("alive_urls", [])
        if not urls:
            continue
        attrs = ['tvg-name="%s"' % g["name"].replace('"', '')]
        if g["id"]:
            attrs.append('tvg-id="%s"' % g["id"].replace('"', ''))
        if g["logo"]:
            attrs.append('tvg-logo="%s"' % g["logo"].replace('"', ''))
        group_title = ",".join(g["groups"][:2]) or "IPTV"
        attrs.append('group-title="%s"' % group_title.replace('"', ''))
        for url in urls:
            lines.append("#EXTINF:-1 %s,%s" % (" ".join(attrs), g["display"]))
            lines.append(url)
            kept += 1
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return kept


def write_report(groups, sources, src_stats, out_path):
    now = datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S CST")
    total_urls = sum(len(g["urls"]) for g in groups.values())
    total_alive = sum(len(g.get("alive_urls", [])) for g in groups.values())
    alive_channels = sum(1 for g in groups.values() if g.get("alive_urls"))
    lines = [
        "# IPTV 聚合报告",
        "",
        "- 生成时间: %s" % now,
        "- 源配置数: %d" % len(sources),
        "- 去重后频道数: %d" % len(groups),
        "- 有效频道数: %d" % alive_channels,
        "- URL 总数: %d，存活 %d，存活率 %.1f%%" % (
            total_urls, total_alive, (100.0 * total_alive / total_urls) if total_urls else 0),
        "",
        "## 各源拉取情况",
        "",
        "| 源 | 解析频道数 | 状态 |",
        "|---|---:|---|",
    ]
    for name, cnt, err in src_stats:
        lines.append("| %s | %d | %s |" % (name, cnt, "OK" if not err else err))
    lines += [
        "",
        "## 频道分组分布",
        "",
        "| 分组 | 有效频道数 |",
        "|---|---:|",
    ]
    group_count = {}
    for g in groups.values():
        if g.get("alive_urls"):
            gt = g["groups"][0] if g["groups"] else "未分组"
            group_count[gt] = group_count.get(gt, 0) + 1
    for gt, cnt in sorted(group_count.items(), key=lambda x: -x[1])[:30]:
        lines.append("| %s | %d |" % (gt, cnt))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="sources.json")
    ap.add_argument("--out", default="output/iptv.m3u")
    ap.add_argument("--report", default="output/report.md")
    ap.add_argument("--workers", type=int, default=40)
    ap.add_argument("--timeout", type=int, default=8)
    ap.add_argument("--source-timeout", type=int, default=25)
    ap.add_argument("--max-urls", type=int, default=3,
                    help="每个频道最多保留几个源 URL")
    ap.add_argument("--no-probe", action="store_true", help="跳过测活，仅合并")
    ap.add_argument("--exclude-groups", default="春晚,电影,电视剧,综艺,动漫,纪录片点播",
                    help="要排除的点播类分组关键词，逗号分隔；设为空字符串则不排除")
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = json.load(f)

    sources = [s for s in cfg.get("sources", []) if s.get("enabled", True)]
    disabled = [s.get("name", s.get("url", "?")) for s in cfg.get("sources", [])
                if not s.get("enabled", True)]
    epg_url = cfg.get("epg_url", "")
    exclude_groups = [k.strip() for k in args.exclude_groups.split(",") if k.strip()]
    if disabled:
        log("已停用源: %s" % ", ".join(disabled))
    if not sources:
        log("错误: sources.json 中没有启用的源")
        return 1

    log("源配置 %d 个，开始拉取..." % len(sources))
    all_channels = []
    src_stats = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(sources))) as ex:
        futures = [ex.submit(fetch_source, s, args.source_timeout) for s in sources]
        for fut in concurrent.futures.as_completed(futures):
            src, chans, err = fut.result()
            name = src.get("name", src["url"])
            src_stats.append((name, len(chans), err))
            log("  %s -> %d 频道 %s" % (name, len(chans), ("失败:" + err) if err else ""))
            all_channels.extend(chans)

    if not all_channels:
        log("错误: 未解析到任何频道")
        write_report({}, sources, src_stats, args.report)
        return 1

    channels_before = len(all_channels)
    groups = group_channels(all_channels, args.max_urls, exclude_groups)
    log("去重后 %d 个频道，%d 个 URL（原始 %d 条，排除点播分组: %s）" % (
        len(groups), sum(len(g["urls"]) for g in groups.values()),
        channels_before, ",".join(exclude_groups) or "无"))

    probe_all(groups, args.workers, args.timeout, enabled=not args.no_probe)

    kept = write_m3u(groups, args.out, epg_url)
    write_report(groups, sources, src_stats, args.report)

    alive_urls = sum(len(g.get("alive_urls", [])) for g in groups.values())
    alive_ch = sum(1 for g in groups.values() if g.get("alive_urls"))
    log("完成: 有效频道 %d / %d，输出 %s (%d 条 URL)" % (
        alive_ch, len(groups), args.out, kept))
    return 0


if __name__ == "__main__":
    sys.exit(main())
