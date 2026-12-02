# -*- coding: utf-8 -*-
"""生成点播 v21：清理名称/图标、快车按权重参与排序、可指定壁纸地址。

输入：
  output/vod_fongmi_v20.json
  reports/vod_rounds_aggregate_20261202.csv

输出：
  output/vod_fongmi_v21.json
  output/vod_tvbox_v21.json
  reports/名称清理与快车重排_v21.md
"""
import csv
import datetime
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'output')
R = os.path.join(ROOT, 'reports')
WALLPAPER = sys.argv[1] if len(sys.argv) > 1 else None

# 豆瓣永久第一；其余平台源仍按既定加权置顶，快车资源取消特殊加权，按实测权重参与排序。
FIXED_KEYS = ['豆瓣', 'plat_360zy', 'plat_cnflix', 'plat_bili', 'plat_huya', 'plat_kpl', 'plat_bililive']
ICON_SEARCH = '🔍'
ICON_PLATFORM = '🏆'
ICON_CMS = '⚡'
ICON_JS = '🌀'
ICON_CSP = '📦'


def load_agg():
    d = {}
    with io.open(os.path.join(R, 'vod_rounds_aggregate_20261202.csv'), encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            d[r['key']] = r
    return d


def clean_text(name):
    # 先去掉旧图标前缀，避免双重图标
    s = re.sub(r'^(?:[\U0001F300-\U0001FAFF\u2600-\u27BF]\s*)+', '', name)
    s = re.sub(r'\[\d+\s*ms\]', '', s, flags=re.I)
    s = re.sub(r'[（(][^）)]*[）)]', '', s)
    s = re.sub(r'\[[^\]]*\]', '', s)
    s = re.sub(r'\s+', '', s)
    if s.endswith('切'):
        s = s[:-1] + '备用'
    return s


def icon_for(site):
    k = site['key']
    if k == '豆瓣':
        return ICON_SEARCH
    if k.startswith('plat_'):
        return ICON_PLATFORM
    t = site.get('type')
    api = str(site.get('api', ''))
    if t in (1, 4):
        return ICON_CMS
    if api.startswith('csp_'):
        return ICON_CSP
    return ICON_JS


def sort_key(site, agg, idx):
    k = site['key']
    if k in FIXED_KEYS:
        return (-10**8 + FIXED_KEYS.index(k), idx)
    try:
        score = float(agg.get(k, {}).get('score', -300))
    except Exception:
        score = -300.0
    return (-score, idx)


def main():
    cfg = json.load(io.open(os.path.join(OUT, 'vod_fongmi_v20.json'), encoding='utf-8'))
    agg = load_agg()
    old = cfg['sites']
    order = sorted(enumerate(old), key=lambda p: sort_key(p[1], agg, p[0]))
    sites = []
    renames = []
    for _, site in order:
        site = dict(site)
        old_name = site['name']
        new_name = f'{icon_for(site)} {clean_text(old_name)}'
        if old_name != new_name:
            renames.append((site['key'], old_name, new_name))
        site['name'] = new_name
        sites.append(site)
    cfg['sites'] = sites
    cfg['name'] = 'maoTV 点播 v21（名称统一 + 图标分区 + 三轮权重排序）'
    if WALLPAPER:
        cfg['wallpaper'] = WALLPAPER

    text = json.dumps(cfg, ensure_ascii=False, indent=1)
    p1 = os.path.join(OUT, 'vod_fongmi_v21.json')
    p2 = os.path.join(OUT, 'vod_tvbox_v21.json')
    io.open(p1, 'w', encoding='utf-8', newline='\n').write(text + '\n')
    io.open(p2, 'w', encoding='utf-8', newline='\n').write(text + '\n')

    kuaiche = next(i for i, s in enumerate(sites, 1) if s['key'] == 'plat_kuaiche')
    top = [s['key'] for s in sites[:15]]
    md = [
        '# 点播 v21 名称清理与快车重排（2026-12-02）',
        '',
        f'生成时间：{datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}',
        '',
        '- 清理内容：括号内说明、`[NNNNms]` 时延标记、多余空格；队列图标统一为 🔍搜索 / 🏆平台 / ⚡采集 / 🌀外链 / 📦内置。',
        '- 豆瓣保持 `sites[0]`；其余平台源保持既定加权置顶；`plat_kuaiche` 取消特殊加权，按三轮实测权重参与排序。',
        f'- 快车资源新位置：第 **{kuaiche}** 位（三轮综合分 {agg["plat_kuaiche"]["score"]}）。',
        f'- 更名数量：{len(renames)} / {len(sites)}。',
        f'- 壁纸地址：{cfg["wallpaper"]}',
        '',
        '新前 15：' + ' → '.join(f'`{k}`' for k in top),
        '',
        '## 更名样例（前 40）',
        '',
        '| key | 旧名称 | 新名称 |',
        '|---|---|---|',
    ]
    for k, a, b in renames[:40]:
        md.append(f'| `{k}` | {a} | {b} |')
    io.open(os.path.join(R, '名称清理与快车重排_v21.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md) + '\n')
    print('v21 written:', p1, p2)
    print('sites', len(sites), 'renames', len(renames), 'kuaiche_pos', kuaiche)
    print('top15', ' → '.join(top))


if __name__ == '__main__':
    main()
