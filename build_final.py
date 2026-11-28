#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成电视端 4 个分离配置（直播 / 点播严格分开，绝不合集）：

  TVBox:
    output/tvbox_live.json  纯直播（TVBoxOSC proxy 经典格式，lives 引用远程 m3u）
    output/vod_tvbox.json   纯点播（只有 sites；新文件名绕 jsDelivr 对旧名的顽固缓存）
  FongMi:
    output/fongmi_live.json 纯直播（lives[i].url = http m3u 直链，FongMi 专用）
    output/vod_fongmi.json  纯点播（只有 sites；新文件名绕缓存）

设计要点：
  - 直播配置只有 lives，点播配置只有 sites，互不夹杂，避免直播软件识别异常。
  - 点播源已由 vod/merge_vod.py 过滤掉网盘/磁力/工具站，只留可直播的高清采集站。
纯标准库，Python 3.8+。
"""
import argparse
import json
import os
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))

# 直播线路：3 条 CDN 备份，指向同一份无台标 m3u
LIVE_LINES = [
    ("主线路-jsDelivr", "https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2.m3u"),
    ("备用-Fastly", "https://fastly.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2.m3u"),
    ("源站-Raw", "https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/iptv2.m3u"),
]


def log(msg):
    print("[%s] %s" % (datetime.now(CST).strftime("%H:%M:%S"), msg), flush=True)


def fongmi_lives():
    return [{"name": n, "url": u} for n, u in LIVE_LINES]


def tvbox_lives():
    lives = []
    for name, url in LIVE_LINES:
        lives.append({
            "name": name,
            "group": "redirect",
            "channels": [{
                "name": "redirect",
                "urls": ["proxy://do=live&type=txt&ext=" + url],
            }],
        })
    return lives


def dump(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    log("%s (%d 字节)" % (path, os.path.getsize(path)))


def main():
    ap = argparse.ArgumentParser(description="生成 TVBox/FongMi 直播+点播 4 个分离配置")
    ap.add_argument("--vod", default="vod/output/单仓聚合.json", help="点播单仓配置")
    ap.add_argument("--outdir", default="output", help="输出目录")
    args = ap.parse_args()

    # 点播主体：取单仓聚合，补齐必要字段，剥离任何 lives（确保纯点播）
    vod_cfg = {}
    if os.path.exists(args.vod):
        with open(args.vod, encoding="utf-8") as f:
            vod_cfg = json.load(f)
    else:
        log("错误: 未找到点播源 %s" % args.vod)
        return 1
    for k, d in [("name", "maoTV"), ("sites", []), ("parses", []), ("flags", [])]:
        vod_cfg.setdefault(k, d)
    vod_cfg.pop("lives", None)
    n_sites = len(vod_cfg.get("sites", []))
    if n_sites < 50:
        log("错误: 点播站点过少 (%d)，终止" % n_sites)
        return 1

    # 4 个分离配置
    dump(os.path.join(args.outdir, "fongmi_live.json"),
         {"lives": fongmi_lives()})
    dump(os.path.join(args.outdir, "tvbox_live.json"),
         {"lives": tvbox_lives()})
    # 新文件名 vod_*.json：jsDelivr 对旧 fongmi_vod/tvbox_vod 缓存顽固(purge 无效)，
    # 换新名让用户立刻拿到排序后的新内容；旧名保留镜像兼容。
    dump(os.path.join(args.outdir, "vod_fongmi.json"), vod_cfg)
    dump(os.path.join(args.outdir, "vod_tvbox.json"), vod_cfg)
    dump(os.path.join(args.outdir, "fongmi_vod.json"), vod_cfg)
    dump(os.path.join(args.outdir, "tvbox_vod.json"), vod_cfg)

    log("完成: 2 套直播(各 %d 线路) + 2 套点播(各 %d 站点)，直播/点播严格分离" % (
        len(LIVE_LINES), n_sites))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
