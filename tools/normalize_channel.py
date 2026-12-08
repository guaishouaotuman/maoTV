#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""当前版本兼容版频道名归一化：同时支持 m3u 与 TVBox 合并 txt。"""
import datetime
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALIAS = os.path.join(ROOT, 'config', 'alias.json')


def default_source():
    try:
        cur = json.load(open(os.path.join(ROOT, 'config', 'current.json'), encoding='utf-8'))
        return os.path.join(ROOT, cur['live']['merged_txt'])
    except Exception:
        return os.path.join(ROOT, 'output', 'iptv2_v13.m3u')


SOURCE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]) else default_source()


def load_alias():
    return json.load(open(ALIAS, encoding='utf-8'))


def parse_m3u(path):
    chans = []
    for line in io.open(path, encoding='utf-8', errors='ignore'):
        line = line.strip()
        if line.startswith('#EXTINF'):
            chans.append(line.split(',')[-1].strip())
    return chans


def parse_txt(path):
    chans = []
    seen = set()
    for line in io.open(path, encoding='utf-8', errors='ignore'):
        line = line.strip()
        if not line or ',' not in line or '#genre#' in line:
            continue
        name, _, url = line.partition(',')
        name, url = name.strip(), url.strip()
        if name and url.lower().startswith(('http://', 'https://')) and name not in seen:
            seen.add(name)
            chans.append(name)
    return chans


def parse_source(path):
    return parse_txt(path) if path.lower().endswith('.txt') else parse_m3u(path)


def build_lookup(alias):
    lookup = {}
    for canon, names in alias.get('aliases', {}).items():
        for n in [canon] + names:
            lookup[n.lower()] = canon
    return lookup


def normalize(name, lookup):
    n = name.lower().strip()
    if n in lookup:
        return lookup[n]
    for k, canon in sorted(lookup.items(), key=lambda x: -len(x[0])):
        if len(k) < 4 or k not in n:
            continue
        pos = n.find(k)
        tail = n[pos + len(k):]
        if not tail or tail[0] in ' -+·(（':
            return canon
    return None


def main():
    alias = load_alias()
    lookup = build_lookup(alias)
    chans = parse_source(SOURCE)
    print(f'=== 频道名归一化（当前版本兼容版） ===\n频道 {len(chans)} 条，来源 {SOURCE}')
    groups, unmapped = {}, []
    for c in chans:
        canon = normalize(c, lookup)
        if canon:
            groups.setdefault(canon, []).append(c)
        else:
            unmapped.append(c)
    multi = {k: sorted(set(v)) for k, v in groups.items() if len(set(v)) >= 2}
    gaps = alias.get('gap_channels', [])
    present = set(groups.keys())
    missing_gaps = [g for g in gaps if normalize(g, lookup) not in present and g not in present]
    print(f'归一到标准名: {len(groups)} 组，未映射: {len(unmapped)}')
    print(f'多种写法(潜在重复): {len(multi)} 组')
    print(f'重点频道缺口: {len(missing_gaps)} 个')

    stamp = datetime.date.today().strftime('%Y%m%d')
    os.makedirs(os.path.join(ROOT, 'reports'), exist_ok=True)
    md = [f'# 频道名归一化报告（当前版本兼容版）{stamp}', '',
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
    md_path = os.path.join(ROOT, 'reports', f'channel_normalize_local_{stamp}.md')
    io.open(md_path, 'w', encoding='utf-8', newline='\n').write('\n'.join(md) + '\n')
    data = {'generated': stamp, 'source': os.path.relpath(SOURCE, ROOT),
            'total': len(chans), 'groups': len(groups), 'multi_writing': multi,
            'missing_gap_channels': missing_gaps, 'unmapped_sample': unmapped[:30]}
    json.dump(data, open(os.path.join(ROOT, 'reports', f'channel_normalize_local_{stamp}.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    print(f'\n报告: {md_path}')


if __name__ == '__main__':
    main()
