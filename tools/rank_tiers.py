#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分辨率×速率分档排序（P1-3）。参考 Guovin/iptv-api 的 resolution_speed_map：
  把「单一综合分」升级为「分档硬门槛」——标称 4K/1080p/720p 的线路，
  实测码率必须达到门槛（4K≥1.0 / 1080p≥0.5 / 720p≥0.2 MiB/s），
  否则按实际码率降档，杜绝「标称1080p实际码率不足」。

输入格式（--input，二选一）：
  1) JSON: [{"name":"CCTV-5+","url":"...","label":"1080p","mibps":0.3}, ...]
  2) M3U:  #EXTINF 行带 group-title 与分辨率标签，URL 后注释 #SPEED=0.3

用法:
    python tools/rank_tiers.py --input reports/sample_streams.json
    python tools/rank_tiers.py --selftest        # 内置样例自测
产物:
    reports/tier_rank.json     分档排序结果
    reports/tier_rank.md       决策报告（降档清单）
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEFAULT_TIERS = {"4K": 1.0, "1080p": 0.5, "720p": 0.2, "SD": 0.0}
# 标称分辨率标签归一
LABEL_MAP = {
    '4k': '4K', '2160p': '4K', 'uhd': '4K',
    '1080p': '1080p', '1080': '1080p', 'fhd': '1080p', '蓝光': '1080p',
    '720p': '720p', '720': '720p', 'hd': '720p', '高清': '720p',
    '480p': 'SD', '576i': 'SD', 'sd': 'SD', '标清': 'SD',
}
TIER_ORDER = {'4K': 3, '1080p': 2, '720p': 1, 'SD': 0}


def load_tiers():
    p = os.path.join(ROOT, 'config', 'probe.json')
    if os.path.isfile(p):
        try:
            return json.load(open(p, encoding='utf-8')).get('quality_tiers', DEFAULT_TIERS)
        except Exception:
            pass
    return DEFAULT_TIERS


def norm_label(label):
    if not label:
        return 'SD'
    s = str(label).lower().strip()
    for k, v in LABEL_MAP.items():
        if k in s:
            return v
    return 'SD'


def load_input(path):
    if path.lower().endswith('.json'):
        d = json.load(open(path, encoding='utf-8'))
        if isinstance(d, dict):
            d = d.get('streams', d.get('sites', []))
        out = []
        for x in d:
            out.append({
                'name': x.get('name') or x.get('key') or '?',
                'url': x.get('url') or x.get('api') or '',
                'label': norm_label(x.get('label') or x.get('resolution') or x.get('quality')),
                'mibps': float(x.get('mibps') or x.get('speed') or x.get('rate') or 0),
            })
        return out
    # m3u
    streams = []
    name = label = None
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if line.startswith('#EXTINF'):
            name = line.split(',', 1)[-1]
            m = re.search(r'(4K|2160p|1080p|720p|480p|576i|HD|SD)', line, re.I)
            label = norm_label(m.group(1) if m else None)
        elif line and not line.startswith('#'):
            m = re.search(r'#SPEED=([\d.]+)', line)
            streams.append({'name': name or '?', 'url': line.split('#')[0],
                            'label': label or 'SD', 'mibps': float(m.group(1)) if m else 0})
            name = label = None
    return streams


def effective_tier(label, mibps, tiers):
    """标称档位 + 实测码率 → 实际档位（低于门槛则降档）。"""
    claimed = TIER_ORDER[label]
    # 从高到低找实测码率能满足的最高档
    actual = 'SD'
    for tier in ('4K', '1080p', '720p', 'SD'):
        if mibps >= tiers.get(tier, 0):
            actual = tier
            break
    actual_order = TIER_ORDER[actual]
    demoted = actual_order < claimed
    return actual, demoted


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', help='输入 JSON 或 m3u')
    ap.add_argument('--selftest', action='store_true', help='内置样例自测')
    args = ap.parse_args()

    tiers = load_tiers()
    # 只保留数值门槛键（过滤 _note 等说明字段）
    tiers = {k: v for k, v in tiers.items() if isinstance(v, (int, float))}
    if args.selftest:
        streams = [
            {'name': 'CCTV-5+ 真4K', 'url': 'u1', 'label': '4K', 'mibps': 1.4},
            {'name': 'CCTV-1 假1080p', 'url': 'u2', 'label': '1080p', 'mibps': 0.15},
            {'name': '湖南卫视 真1080p', 'url': 'u3', 'label': '1080p', 'mibps': 0.8},
            {'name': '湖北十堰 真720p', 'url': 'u4', 'label': '720p', 'mibps': 0.35},
            {'name': '某标清', 'url': 'u5', 'label': 'SD', 'mibps': 0.05},
        ]
    elif args.input:
        streams = load_input(args.input)
    else:
        ap.error('需要 --input 或 --selftest')

    results = []
    for s in streams:
        actual, demoted = effective_tier(s['label'], s['mibps'], tiers)
        results.append({**s, 'actual_tier': actual, 'demoted': demoted})

    # 排序：实际档位降序 → 码率降序
    results.sort(key=lambda x: (-TIER_ORDER[x['actual_tier']], -x['mibps']))
    demoted_list = [r for r in results if r['demoted']]

    json.dump({'generated': datetime.now().isoformat(timespec='seconds'),
               'tiers': tiers, 'results': results},
              open(os.path.join(ROOT, 'reports', 'tier_rank.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)

    lines = ['# 分辨率×速率分档排序报告', '',
             f'- 生成时间：{datetime.now().isoformat(timespec="seconds")}',
             f'- 分档门槛(MiB/s)：{tiers}',
             f'- 输入线路：{len(results)} · 降档：{len(demoted_list)}', '',
             '## 分档排序结果', '',
             '| 排名 | 频道 | 标称 | 实测(MiB/s) | 实际档 | 判定 |',
             '|---:|---|---|---:|---|---|']
    for i, r in enumerate(results, 1):
        lines.append(f'| {i} | {r["name"]} | {r["label"]} | {r["mibps"]:.2f} | {r["actual_tier"]} | '
                     f'{"⚠️降档" if r["demoted"] else "✅达标"} |')
    lines += ['', '## 降档清单（需人工确认）', '']
    if demoted_list:
        for r in demoted_list:
            lines.append(f'- ⚠️ `{r["name"]}` 标称 {r["label"]}，实测 {r["mibps"]:.2f} MiB/s '
                         f'< 门槛 {tiers.get(r["label"], 0)} → 实为 {r["actual_tier"]}')
    else:
        lines += ['- ✅ 无降档']
    lines += ['', '> 本报告为候选排序，不改正式配置。降档项需真机确认画质后再决定是否调整。']
    open(os.path.join(ROOT, 'reports', 'tier_rank.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

    print('\n'.join(lines[:20]))


if __name__ == '__main__':
    main()
