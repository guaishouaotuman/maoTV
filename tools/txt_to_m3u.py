#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""txt_to_m3u.py — TVBox 合并 txt（分组,#genre# / 频道,url）转 m3u，供 FongMi 使用。

与 live/iptv_merged_v25.m3u 的既有格式保持一致：每个 URL 一条 #EXTINF，同频道多条 URL 重复 EXTINF。
用法: python tools/txt_to_m3u.py live/iptv_merged_v26.txt live/iptv_merged_v26.m3u
"""
import io
import sys

HEADER = '#EXTM3U x-tvg-url="https://epg.pw/xmltv/epg_CN.xml"'
NL = "\r\n"


def main():
    src, dst = sys.argv[1], sys.argv[2]
    out = [HEADER]
    group = None
    with io.open(src, encoding="utf-8-sig") as f:
        for raw in f:
            line = raw.rstrip("\r\n")
            if not line.strip():
                continue
            if line.strip().endswith(",#genre#"):
                group = line.split(",")[0]
                continue
            if "," not in line:
                continue
            name, url = line.rsplit(",", 1)
            out.append('#EXTINF:-1 tvg-name="%s" group-title="%s",%s' % (name, group, name))
            out.append(url)
    with io.open(dst, "w", encoding="utf-8", newline="") as f:
        f.write(NL.join(out) + NL)
    print("写入 %s：%d 行" % (dst, len(out)))


if __name__ == "__main__":
    main()
