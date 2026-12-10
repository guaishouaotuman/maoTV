#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_live_v32.py — 生成直播 v32 双端配置（指向 live/iptv_merged_v27.txt）

v32 相对 v31 的唯一变化：合并层 v26 → v27（删 3 条 mp4/flv 伪装直播）。
用法: python tools/build_live_v32.py <gcore钉版commit sha>
"""
import base64
import io
import json
import sys

RAW = "https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/live/iptv_merged_v27.txt"
GCORE = "https://gcore.jsdelivr.net/gh/guaishouaotuman/maoTV@%s/live/iptv_merged_v27.txt"


def wrap(url):
    return "proxy://do=live&type=txt&ext=" + base64.b64encode(url.encode()).decode()


def build(ref):
    return {
        "lives": [
            {"name": "合并v27(raw·默认)", "group": "redirect",
             "channels": [{"name": "redirect", "urls": [wrap(RAW)]}]},
            {"name": "合并v27(gcore·备用)", "group": "redirect",
             "channels": [{"name": "redirect", "urls": [wrap(GCORE % ref)]}]},
        ]
    }


def main():
    ref = sys.argv[1] if len(sys.argv) > 1 else "PENDING_SHA"
    text = json.dumps(build(ref), ensure_ascii=False, indent=1)
    for f in ("output/fongmi_live_v32.json", "output/tvbox_live_v32.json"):
        io.open(f, "w", encoding="utf-8", newline="").write(text)
    print("写入 v32 双端，gcore 钉版 %s" % ref)


if __name__ == "__main__":
    main()
