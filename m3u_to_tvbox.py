#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 TVBoxOSC / TVBox 可用的直播配置。

关键（依据 TVBoxOSC 官方源码 q215613905/TVBoxOS 的 ApiConfig.java）：
  parseLiveJson() 只取 lives 数组的一个元素作为「线路」，交给 loadLiveApi()；
  loadLiveApi() 读该元素的 url / api，让本地代理去拉取该地址的 txt/m3u 内容，
  再由 TxtSubscribe.parseToJsonArray() 按 #EXTINF + group-title 解析成分组频道。
所以 lives 元素必须是 {"name", "type":0, "url":"<m3u地址>"} 这种远程引用，
而不是 {"group","channels"} 内嵌结构——后者会让 App 拿到空 url，直播列表为空。

默认输出远程引用格式（主线路 + 备用镜像，App 内可切线路）。
--embed 可输出旧版内嵌 group/channels 结构，供 pharaoh2012「看电视」等精简版使用。
纯标准库，Python 3.8+。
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

REPO = "guaishouaotuman/maoTV"
M3U_PATH = "output/iptv.m3u"

# 多条线路：App 的「线路选择」里可切换，主线路为国内最快的 jsDelivr
LIVE_LINES = [
    ("主线路-jsDelivr", "https://cdn.jsdelivr.net/gh/%s@main/%s" % (REPO, M3U_PATH)),
    ("备用-Fastly", "https://fastly.jsdelivr.net/gh/%s@main/%s" % (REPO, M3U_PATH)),
    ("源站-Raw", "https://raw.githubusercontent.com/%s/main/%s" % (REPO, M3U_PATH)),
]


def log(msg):
    print("[%s] %s" % (datetime.now(CST).strftime("%H:%M:%S"), msg), flush=True)


def clean_display(display, tvg_name):
    if not display or TS_RE.search(display):
        return tvg_name or display or "未命名"
    return display


def pick_group(raw_group_title):
    parts = [p.strip() for p in (raw_group_title or "").split(",") if p.strip()]
    for p in parts:
        if not any(k in p for k in ("更新时间", "时间", "update", "Update")):
            return p
    return parts[0] if parts else "其他"


def parse_m3u(path):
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


def build_proxy_lives():
    """TVBox 经典通用直播格式。

    依据 q215613905/TVBoxOS ApiConfig.loadLiveApi()：在整个 lives 元素里搜
    "proxy://"，命中后取 ext 参数（支持 http 直链）交给内置代理
    http://127.0.0.1:9978/proxy?do=live&type=txt&ext=<b64> 拉取并解析。
    这是所有 TVBox 系版本（官方原版与绝大多数魔改版）都保留的经典写法，
    兼容面远大于 {"name","type","url"} 远程引用格式。
    注意：proxy:// URL 必须是元素 JSON 里最后一个引号前的内容，
    所以 urls 数组要放在元素的末尾（源码用 lastIndexOf("\"") 截取）。
    """
    lives = []
    for name, url in LIVE_LINES:
        assert '"' not in url, "线路地址不能包含引号: %s" % url
        lives.append({
            "name": name,
            "group": "redirect",
            "channels": [{
                "name": "redirect",
                "urls": ["proxy://do=live&type=txt&ext=" + url],
            }],
        })
    return lives


def build_reference_lives():
    """TVBoxOSC 新版可识别的 lives：每条是一个远程 m3u/txt 源引用。"""
    return [
        {"name": name, "type": 0, "url": url}
        for name, url in LIVE_LINES
    ]


def convert(m3u_path, out_path, max_urls=3, mode="proxy"):
    if mode == "embed":
        order, groups = parse_m3u(m3u_path)
        lives = []
        total_ch = 0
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
        log("内嵌格式: %d 组 / %d 频道" % (len(lives), total_ch))
    elif mode == "url":
        lives = build_reference_lives()
        log("远程引用格式: %d 条线路" % len(lives))
    else:
        # proxy 格式仍要校验 m3u 存在且非空，避免生成空直播配置
        order, groups = parse_m3u(m3u_path)
        total = sum(len(g) for g in groups.values())
        if total == 0:
            log("错误: %s 中没有解析到任何频道，终止" % m3u_path)
            raise SystemExit(1)
        lives = build_proxy_lives()
        log("proxy 经典格式: %d 条线路 (m3u 校验通过 %d 组 / %d 频道)" % (
            len(lives), len(order), total))

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"lives": lives}, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    log("输出 %s (%d 字节)" % (out_path, os.path.getsize(out_path)))
    return lives


def main():
    ap = argparse.ArgumentParser(description="生成 TVBoxOSC 直播配置")
    ap.add_argument("--m3u", default="output/iptv.m3u", help="输入 m3u 路径")
    ap.add_argument("--out", default="output/tvbox_live.json", help="输出 JSON 路径")
    ap.add_argument("--max-urls", type=int, default=3, help="内嵌模式下每频道备用线路数")
    ap.add_argument("--mode", default="proxy", choices=["proxy", "url", "embed"],
                    help="proxy=经典通用格式(默认) url=远程引用 embed=内嵌(精简版用)")
    args = ap.parse_args()

    if not os.path.exists(args.m3u):
        log("错误: 找不到 %s" % args.m3u)
        return 1
    convert(args.m3u, args.out, args.max_urls, args.mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
