#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 HTV 专用的纯净 m3u。

HTV 的自定义直播源只接受标准 m3u/txt。主产物 output/iptv.m3u 里带有
若干以 '#' 开头的自定义标记行（分组顺序说明、生成时间、# ---------- 分组 ----------
分隔符），这些是给 m3u_to_tvbox.py 用的，对某些严格解析的播放器不友好。

本脚本读取主 m3u，只保留：
  - #EXTM3U
  - #EXTINF...
  - 播放地址行（http/https/rtsp/rtmp）
其余注释行全部去掉，输出 output/htv.m3u，供 HTV「设置 → 自定义直播源」订阅。
频道顺序、分组(group-title)、线路与主线完全一致，只是去掉自定义注释。
"""
import argparse
import os
import re
import sys
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))
URL_RE = re.compile(r"^(https?|rtsp|rtmp)://", re.I)


def log(msg):
    print("[%s] %s" % (datetime.now(CST).strftime("%H:%M:%S"), msg), flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description="生成 HTV 专用纯净 m3u")
    ap.add_argument("--input", default="output/iptv.m3u")
    ap.add_argument("--out", default="output/htv.m3u")
    args = ap.parse_args(argv)

    if not os.path.exists(args.input):
        log("输入文件不存在: %s" % args.input)
        return 2

    with open(args.input, encoding="utf-8") as f:
        lines = f.read().splitlines()

    out = ["#EXTM3U"]
    pending = None
    kept = 0
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            pending = line
        elif pending and URL_RE.match(line):
            out.append(pending)
            out.append(line)
            pending = None
            kept += 1
        # 其他 # 注释行（含自定义分组标记）一律丢弃

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")

    log("完成: %s -> %d 条线路, %d 字节" % (
        args.out, kept, os.path.getsize(args.out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
