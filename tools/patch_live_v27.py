#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合并层 v26 → v27：按 12-10 A1 断言删除三条 mp4/flv 伪装直播。

删除对象（check_content_assertions.py A1 精确列出）：
  1) 广东卫视   https://txmov2.a.kwimgs.com/upic/...mp4   （抖音点播文件，固定时长，12-03 药品广告事故同类）
  2) 大湾区卫视 http://ali.hlspull.yximgs.com/live/b027460e....flv  （全 403）
  3) 美亚电影   http://ali.hlspull.yximgs.com/live/awei_mydy.flv    （全 403）

不动的：A4 测试卡例外 东莞新闻综合 stream.sun0769.com/dgrtv1/mp4tv1_1500.flv（真直播流）。
保持：CRLF 行尾、分组顺序、其余线路原样。
"""
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'live', 'iptv_merged_v26.txt')
DST = os.path.join(ROOT, 'live', 'iptv_merged_v27.txt')

DROP = [
    'txmov2.a.kwimgs.com/upic/2023/01/26/09/BMjAyMzAxMjYwOTE3NDVfNzM5MzQzNzIyXzk0NjI1OTUwNTA3XzBfMw==_b_B81ddda927d33445d544befd008e60109.mp4',
    'ali.hlspull.yximgs.com/live/b027460e580a463cb7e44eebexcvhnddggdfsdg.flv',
    'ali.hlspull.yximgs.com/live/awei_mydy.flv',
]

lines = io.open(SRC, encoding='utf-8').read().split('\n')
out, removed = [], []
for ln in lines:
    s = ln.strip()
    if s and not s.endswith('#genre#'):
        hit = next((d for d in DROP if d in s), None)
        if hit:
            removed.append(s)
            continue
    out.append(ln)

# 去掉可能产生的连续空行，保留单个空行结构（原文件本就无空行）
clean = [x for x in out if x.strip() != ''] if all(x.strip() for x in lines) else out

io.open(DST, 'w', encoding='utf-8', newline='').write('\r\n'.join(clean) + '\r\n')

# 统计
txt = io.open(DST, encoding='utf-8').read()
rows = [l for l in txt.split('\n') if l.strip()]
groups = [l for l in rows if l.strip().endswith('#genre#')]
chans = set()
for l in rows:
    if '#genre#' in l:
        continue
    if ',' in l:
        chans.add(l.split(',', 1)[0].strip())
print(f'删除 {len(removed)} 条:')
for r in removed:
    print('  -', r[:100])
print(f'\nv27: 分组 {len(groups)} / 频道 {len(chans)} / 线路 {len(rows) - len(groups)}')
print(f'输出: {DST}')
