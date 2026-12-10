#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把点播单文件内嵌的 lives 从 v25 同步到 v27。

背景（2026-12-11 用户反馈）：用户长期只用单文件地址 output/vod_tvbox_v39.json，
该文件顶层含 lives 字段（TVBox 的「点播+直播合一」用法）。v40 重建时我只替换了
sites（点播 158 站），lives 仍是 v39 时代的 v25，导致直播改动（CCTV-1 提档、
凤凰移除、删 3 条 mp4/flv 伪装直播）在用户端完全不生效。

本脚本以 output/tvbox_live_v32.json（v27，已钉 gcore sha）为准，覆写
vod_fongmi_v40.json 与 vod_tvbox_v40.json 的 lives 字段。
"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    live = json.load(open(os.path.join(ROOT, 'output', 'tvbox_live_v32.json'), encoding='utf-8'))
    new_lives = live['lives']
    print('取自 tvbox_live_v32.json：%d 条 lives' % len(new_lives))
    for l in new_lives:
        print('  -', l['name'])

    for f in ('output/vod_fongmi_v40.json', 'output/vod_tvbox_v40.json'):
        p = os.path.join(ROOT, f)
        d = json.load(open(p, encoding='utf-8'))
        before = [l['name'] for l in d.get('lives', [])]
        d['lives'] = json.loads(json.dumps(new_lives, ensure_ascii=False))
        out = json.dumps(d, ensure_ascii=False, separators=(',', ':'))
        io.open(p, 'w', encoding='utf-8', newline='').write(out)
        print(f'{f}: lives {before} -> {[l["name"] for l in d["lives"]]}')

    # 双端必须字节一致（S7）
    import hashlib
    h = {}
    for f in ('output/vod_fongmi_v40.json', 'output/vod_tvbox_v40.json'):
        b = open(os.path.join(ROOT, f), 'rb').read()
        h[f] = (len(b), hashlib.md5(b).hexdigest())
        print(f'  {f}  {h[f][0]}B  md5={h[f][1]}')
    vals = list(h.values())
    print('双端一致:', vals[0] == vals[1])


if __name__ == '__main__':
    main()
