#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""频道名归一化与缺口检测（P0-5）：用 config/alias.json 把频道名归一到标准名，
检测「同一标准名的多种写法」（潜在重复）与「重点频道缺失」。

不改写配置——只输出报告供人工决策，符合「先隔离不硬删 / 不破坏现有定制」。

用法：
  python tools/normalize_channel.py                       # 检查 output/iptv2_v13.m3u
  python tools/normalize_channel.py <m3u>
产物：
  reports/channel_normalize_YYYYMMDD.md / .json
"""
import datetime
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALIAS = os.path.join(ROOT, 'config', 'alias.json')
M3U = sys.argv[1] if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]) else os.path.join(ROOT, 'output', 'iptv2_v13.m3u')


def load_alias():
    return json.load(open(ALIAS, encoding='utf-8'))


def parse_m3u(path):
    chans = []
    for line in io.open(path, encoding='utf-8', errors='ignore'):
        line = line.strip()
        if line.startswith('#EXTINF'):
            name = line.split(',')[-1].strip()
            chans.append(name)
    return chans


def build_lookup(alias):
    """标准名 -> [别名]。返回别名(lower) -> 标准名 的映射。"""
    lookup = {}
    for canon, names in alias.get('aliases', {}).items():
        for n in [canon] + names:
            lookup[n.lower()] = canon
    return lookup


def normalize(name, lookup):
    n = name.lower().strip()
    if n in lookup:
        return lookup[n]
    # 部分匹配：别名作为「词」出现（如 "cctv-1" in "cctv-1 综合"），
    # 但别名后不能紧跟数字/字母（否则 cctv-1 命中 cctv-10、cctv-1x）。
    for k, canon in sorted(lookup.items(), key=lambda x: -len(x[0])):
        if len(k) < 4 or k not in n:
            continue
        pos = n.find(k)
        tail = n[pos + len(k):]
        # 尾部必须为空、空格、或分隔符；不能是数字/字母
        if not tail or tail[0] in ' -+·(（':
            return canon
    return None


def main():
    alias = load_alias()
    lookup = build_lookup(alias)
    chans = parse_m3u(M3U)
    print(f'=== 频道名归一化 ===\n频道 {len(chans)} 条，来源 {M3U}')

    groups = {}
    unmapped = []
    for c in chans:
        canon = normalize(c, lookup)
        if canon:
            groups.setdefault(canon, []).append(c)
        else:
            unmapped.append(c)

    # 同一标准名多种写法（>=2 种不同写法 → 潜在重复）
    multi = {k: sorted(set(v)) for k, v in groups.items() if len(set(v)) >= 2}
    # 缺口频道
    gaps = alias.get('gap_channels', [])
    present = set(groups.keys())
    missing_gaps = [g for g in gaps if normalize(g, lookup) not in present and g not in present]

    print(f'归一到标准名: {len(groups)} 组，未映射: {len(unmapped)}')
    print(f'多种写法(潜在重复): {len(multi)} 组')
    print(f'重点频道缺口: {len(missing_gaps)} 个')

    stamp = datetime.date.today().strftime('%Y%m%d')
    os.makedirs(os.path.join(ROOT, 'reports'), exist_ok=True)
    md = [f'# 频道名归一化报告 {stamp}', '',
          f'- 频道总数：{len(chans)}', f'- 归一标准名：{len(groups)} 组',
          f'- 潜在重复（同标准名多写法）：**{len(multi)}** 组',
          f'- 重点频道缺口：**{len(missing_gaps)}** 个', '',
          '> 本报告不改写配置。多写法需人工确认是否真重复；缺口频道需人工决定是否补源（不自动补）。', '',
          '## 潜在重复（同一标准名，多种写法）', '', '| 标准名 | 出现的写法 |', '|---|---|']
    for k, v in sorted(multi.items()):
        md.append(f'| {k} | {" / ".join(v)} |')
    md += ['', '## 重点频道缺口', '']
    for g in missing_gaps:
        md.append(f'- {g}')
    if not missing_gaps:
        md.append('- （无）')
    md_path = os.path.join(ROOT, 'reports', f'channel_normalize_{stamp}.md')
    io.open(md_path, 'w', encoding='utf-8', newline='\n').write('\n'.join(md) + '\n')

    data = {'generated': stamp, 'm3u': os.path.relpath(M3U, ROOT),
            'total': len(chans), 'groups': len(groups), 'multi_writing': multi,
            'missing_gap_channels': missing_gaps, 'unmapped_sample': unmapped[:30]}
    json.dump(data, open(os.path.join(ROOT, 'reports', f'channel_normalize_{stamp}.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    print(f'\n报告: {md_path}')


if __name__ == '__main__':
    main()
