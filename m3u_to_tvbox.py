#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 iptv.m3u 转换成 TVBox / TVBoxOSC 可直接订阅的 lives 格式 JSON。

TVBox 直播配置（lives）结构：
{
  "lives": [
    {
      "group": "央视",
      "channels": [
        {"name": "CCTV-1", "tvg_name": "CCTV-1", "urls": ["线路1", "线路2"]}
      ]
    }
  ]
}

设计要点：
- 分组优先取 m3u 里的 "# ---------- 分组 ----------" 标记（与 HTV 版顺序完全一致）；
  若源 m3u 没有该标记，则回退到 group-title。
- 同名频道的多条线路合并进 urls 数组，供 TVBox 自动换线路容灾。
- 剔除时间戳冒充的显示名，用 tvg-name 作为频道名。
- 纯标准库，Python 3.8+。
"""
import argparse
import json
import os
import re
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))
MARKER = re.compile(r"^#\s*-{2,}\s*(.+?)\s*-{2,}\s*$")
ATTR = re.compile(r'(\w[\w-]*)=["\']([^"\']*)["\']')
URL_RE = re.compile(r"^(https?|rtsp|rtmp)://", re.I)
TS_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def log(msg):
    print("[%s] %s" % (datetime.now(CST).strftime("%H:%M:%S"), msg), flush=True)


def clean_display(display, tvg_name):
    """过滤时间戳等无效显示名，返回干净的频道名。"""
    if not display or TS_RE.search(display):
        return tvg_name or display or "未命名"
    return display


def pick_group(raw_group_title):
    """从 group-title 中挑一个可用的分组名，过滤掉「更新时间」类标签。"""
    parts = [p.strip() for p in (raw_group_title or "").split(",") if p.strip()]
    for p in parts:
        if not any(k in p for k in ("更新时间", "时间", "update", "Update")):
            return p
    return parts[0] if parts else "其他"


def parse_m3u(path):
    """返回 (分组顺序列表, {分组: {频道键: 频道对象}})"""
    order = []
    groups = {}
    current_group = None
    pending = None

    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue

            m = MARKER.match(line)
            if m:
                current_group = m.group(1).strip()
                if current_group not in groups:
                    groups[current_group] = {}
                    order.append(current_group)
                continue

            if line.startswith("#EXTINF"):
                info = line.split(":", 1)[1] if ":" in line else line[8:]
                attrs = dict(ATTR.findall(info))
                display = info.split(",", 1)[1].strip() if "," in info else ""
                tvg_name = attrs.get("tvg-name") or attrs.get("name") or ""
                pending = {
                    "key": tvg_name or display or "未命名",
                    "name": clean_display(display, tvg_name),
                    "tvg_name": tvg_name or clean_display(display, ""),
                    "logo": attrs.get("tvg-logo", ""),
                    "group_title": attrs.get("group-title", ""),
                }
                continue

            if pending and URL_RE.match(line):
                gname = current_group or pick_group(pending["group_title"])
                if gname not in groups:
                    groups[gname] = {}
                    order.append(gname)
                key = pending["key"]
                ch = groups[gname].setdefault(key, {
                    "name": pending["name"],
                    "tvg_name": pending["tvg_name"],
                    "logo": pending["logo"],
                    "urls": [],
                })
                if pending["logo"] and not ch["logo"]:
                    ch["logo"] = pending["logo"]
                if line not in ch["urls"]:
                    ch["urls"].append(line)
                pending = None

    return order, groups


def convert(m3u_path, out_path, max_urls=3):
    order, groups = parse_m3u(m3u_path)
    lives = []
    total_ch = 0
    total_urls = 0

    for gname in order:
        channels = []
        for ch in groups[gname].values():
            urls = ch["urls"][:max_urls]
            if not urls:
                continue
            item = {"name": ch["name"], "tvg_name": ch["tvg_name"]}
            if ch["logo"]:
                item["logo"] = ch["logo"]
            item["urls"] = urls
            channels.append(item)
        if channels:
            lives.append({"group": gname, "channels": channels})
            total_ch += len(channels)
            total_urls += sum(len(c["urls"]) for c in channels)
            log("  %-12s %4d 频道" % (gname, len(channels)))

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"lives": lives}, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")

    log("完成: %d 个分组 / %d 个频道 / %d 条线路 -> %s (%d 字节)" % (
        len(lives), total_ch, total_urls, out_path,
        os.path.getsize(out_path)))
    return len(lives), total_ch, total_urls


def main():
    ap = argparse.ArgumentParser(description="m3u -> TVBoxOSC lives JSON")
    ap.add_argument("--m3u", default="output/iptv.m3u", help="输入 m3u 路径")
    ap.add_argument("--out", default="output/tvbox_live.json", help="输出 JSON 路径")
    ap.add_argument("--max-urls", type=int, default=3, help="每个频道最多保留几条备用线路")
    args = ap.parse_args()

    if not os.path.exists(args.m3u):
        log("错误: 找不到 %s" % args.m3u)
        return 1
    convert(args.m3u, args.out, args.max_urls)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
