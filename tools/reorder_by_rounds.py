# -*- coding: utf-8 -*-
"""按三轮小区宽带实测结果重排直播/点播配置，生成 v13 / v21。

输入：
  output/vod_fongmi_v20.json
  reports/vod_rounds_aggregate_20261202.csv
  output/iptv2_v11.m3u
  live/iptv_cctv_ws.m3u

输出：
  output/vod_fongmi_v21.json / output/vod_tvbox_v21.json
  output/iptv2_v13.m3u
  live/iptv_cctv_ws_v13.m3u
  output/fongmi_live_v13.json / output/tvbox_live_v13.json
  reports/排序优化变更_20261202.md
"""
import csv
import datetime
import io
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'output')
LIVE = os.path.join(ROOT, 'live')
R = os.path.join(ROOT, 'reports')

PINNED_OLD = 'https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@20fccdc65906870ad9c2f97995c566c0e871176f/live/iptv_cctv_ws.m3u'
CATEGORY_ORDER = ['央视', '卫视', '地方', '港澳台', '新闻', '少儿', '游戏', '影视', '国际']

GOOD = [
    '120.40.39.246:352', 'ali-m-l.cztv.com', 'l.cztvcloud.com',
    'stream.hrbtv.net', '74.91.26.218:82', 'live.metshop.top',
    'qpic.cn', 'mgtv.com', 'bestv.com.cn', 'cctvplus', 'ali-m-l.cztv',
]
BAD = [
    ('120.76.248.139/live/bfgd/4200000246', -1000),
    ('223.78.65.165:9901/tsfile/live/0006_1', -1000),
    ('r.jdshipin.com/WtYt3', -150),
    ('63.141.230.178:82/gslb/', -300),
    ('auth=test20251009', -300),
    ('204.12.221.218:8181/3m1080p/', -300),
    ('198.204.228.26/live/', -300),
    ('auth=testpub', -120),
]
DEAD_NAMES = ['CCTV5+', 'CCTV-3 (720p)', '天津卫视']
JITTER_NAMES = ['福建海峡卫视']


def load_vod():
    cfg = json.load(io.open(os.path.join(OUT, 'vod_fongmi_v20.json'), encoding='utf-8'))
    agg = {}
    with io.open(os.path.join(R, 'vod_rounds_aggregate_20261202.csv'), encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            agg[r['key']] = r
    return cfg, agg


def site_sort_key(site, agg, idx):
    key = site['key']
    if key == '豆瓣':
        return (-10**9, idx)
    if key.startswith('plat_'):
        return (-10**8, idx)
    a = agg.get(key, {})
    try:
        score = float(a.get('score', -300))
    except Exception:
        score = -300.0
    return (-score, idx)


def write_vod(cfg, agg):
    old = cfg['sites']
    new = sorted(enumerate(old), key=lambda p: site_sort_key(p[1], agg, p[0]))
    sites = [s for _, s in new]
    cfg['sites'] = sites
    cfg['name'] = 'maoTV 点播 v21（三轮实测稳定性排序 + 7个平台源置顶）'
    p1 = os.path.join(OUT, 'vod_fongmi_v21.json')
    p2 = os.path.join(OUT, 'vod_tvbox_v21.json')
    text = json.dumps(cfg, ensure_ascii=False, indent=1)
    io.open(p1, 'w', encoding='utf-8', newline='\n').write(text + '\n')
    io.open(p2, 'w', encoding='utf-8', newline='\n').write(text + '\n')
    return p1, p2, sites


def parse_multi_m3u(path):
    lines = io.open(path, encoding='utf-8', errors='ignore').read().splitlines()
    header, blocks, cur = [], [], None
    for line in lines:
        if line.startswith('#EXTINF'):
            if cur:
                blocks.append(cur)
            cur = {'info': line, 'urls': [], 'other': []}
        elif cur is None:
            header.append(line)
        elif line.startswith('#') or not line:
            cur['other'].append(line)
        else:
            cur['urls'].append(line)
    if cur:
        blocks.append(cur)
    return header, blocks


def url_score(u, info=''):
    s = 0.0
    for g in GOOD:
        if g in u:
            s += 100
    for p, penalty in BAD:
        if p in u:
            s += penalty
    low = (u + ' ' + info).lower()
    if '4k' in low or '8k' in low or 'uhd' in low:
        s += 40
    elif '1080' in low:
        s += 30
    elif '720' in low:
        s += 20
    if '.m3u8' in low:
        s += 5
    return s


def render_multi(path, header, blocks):
    out = list(header)
    for b in blocks:
        out.append(b['info'])
        for x in b['other']:
            if x:
                out.append(x)
        urls = sorted(enumerate(b['urls']), key=lambda p: (-url_score(p[1], b['info']), p[0]))
        out.extend(u for _, u in urls)
    io.open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')


def reorder_backup():
    src = os.path.join(OUT, 'iptv2_v11.m3u')
    dst = os.path.join(OUT, 'iptv2_v13.m3u')
    header, blocks = parse_multi_m3u(src)
    render_multi(dst, header, blocks)
    return dst, len(blocks), sum(len(b['urls']) for b in blocks)


def parse_selected(path):
    lines = io.open(path, encoding='utf-8', errors='ignore').read().splitlines()
    header = []
    blocks = []
    info = None
    for line in lines:
        if line.startswith('#EXTINF'):
            if info:
                blocks.append({'info': info, 'url': ''})
            info = line
        elif line.startswith('#') and info is None:
            header.append(line)
        elif info and not line.startswith('#') and line.strip() and not blocks[-1:]:
            blocks.append({'info': info, 'url': line})
            info = None
        elif info and not line.startswith('#') and line.strip():
            blocks.append({'info': info, 'url': line})
            info = None
    if info:
        blocks.append({'info': info, 'url': ''})
    return header, blocks


def group_of(info):
    m = re.search(r'group-title="([^"]*)"', info)
    return m.group(1) if m else '其他'


def name_of(info):
    return info.split(',')[-1].strip()


def selected_score(b):
    n, u = name_of(b['info']), b.get('url', '')
    s = url_score(u, b['info'])
    if any(x in n for x in DEAD_NAMES):
        s -= 1000
    if any(x in n for x in JITTER_NAMES):
        s -= 150
    return s


def reorder_selected():
    src = os.path.join(LIVE, 'iptv_cctv_ws.m3u')
    dst = os.path.join(LIVE, 'iptv_cctv_ws_v13.m3u')
    header, blocks = parse_selected(src)
    groups = {}
    for i, b in enumerate(blocks):
        groups.setdefault(group_of(b['info']), []).append((i, b))
    out = list(header)
    for g in CATEGORY_ORDER + [x for x in groups if x not in CATEGORY_ORDER]:
        if g not in groups:
            continue
        arr = sorted(groups[g], key=lambda p: (-selected_score(p[1]), p[0]))
        for _, b in arr:
            out.append(b['info'])
            if b.get('url'):
                out.append(b['url'])
    io.open(dst, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
    return dst, len(blocks)


def redirect(url):
    return {
        'name': 'redirect',
        'urls': ['proxy://do=live&type=txt&ext=' + url],
    }


def write_live_json():
    sel = 'https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/live/iptv_cctv_ws_v13.m3u'
    j1 = 'https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2_v13.m3u'
    j2 = 'https://fastly.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2_v13.m3u'
    j3 = 'https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/iptv2_v13.m3u'
    f = {
        'lives': [
            {'name': '央视卫视-三轮实测重排', 'url': sel},
            {'name': '央视卫视-原精选(回滚)', 'url': PINNED_OLD},
            {'name': '主线路-jsDelivr', 'url': j1},
            {'name': '备用-Fastly', 'url': j2},
            {'name': '源站-Raw', 'url': j3},
        ]
    }
    t = {
        'lives': [
            {'name': '央视卫视-三轮实测重排', 'url': sel},
            {'name': '央视卫视-原精选(回滚)', 'url': PINNED_OLD},
            {'name': '主线路-jsDelivr', 'group': 'redirect', 'channels': [redirect(j1)]},
            {'name': '备用-Fastly', 'group': 'redirect', 'channels': [redirect(j2)]},
            {'name': '源站-Raw', 'group': 'redirect', 'channels': [redirect(j3)]},
        ]
    }
    p1 = os.path.join(OUT, 'fongmi_live_v13.json')
    p2 = os.path.join(OUT, 'tvbox_live_v13.json')
    io.open(p1, 'w', encoding='utf-8', newline='\n').write(json.dumps(f, ensure_ascii=False, indent=1) + '\n')
    io.open(p2, 'w', encoding='utf-8', newline='\n').write(json.dumps(t, ensure_ascii=False, indent=1) + '\n')
    return p1, p2


def main():
    cfg, agg = load_vod()
    vp1, vp2, sites = write_vod(cfg, agg)
    lp1, lp2 = write_live_json()
    mp, nch, nurl = reorder_backup()
    sp, nsel = reorder_selected()

    old_order = [s['key'] for s in json.load(io.open(os.path.join(OUT, 'vod_fongmi_v20.json'), encoding='utf-8'))['sites']]
    new_order = [s['key'] for s in sites]
    moved = sum(1 for i, k in enumerate(new_order) if old_order[i] != k)
    top = new_order[:20]
    bottom = new_order[-20:]

    md = [
        '# maoTV 排序优化变更（2026-12-02）',
        '',
        f'生成时间：{datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}',
        '',
        '依据：`reports/三轮综合排序依据_20261202.md` + `reports/vod_rounds_aggregate_20261202.csv`',
        '',
        '## 点播 v21',
        '',
        f'- 源数：{len(sites)}（零丢失）',
        f'- 与 v20 相比位置发生变化：{moved} 个站点',
        '- 固定：豆瓣 `sites[0]`；7 个平台源 `sites[1..7]` 顺序不变。',
        '- CMS 按三轮可达/严格搜索/播放/响应/库容综合分排序；0/3 持续失败沉底保留。',
        '- 外链 JS/PY 按 ext 三轮稳定性排序；硬失败 ≥2/3 沉底，小文件占位轻扣。',
        '- csp 按 jar 类存在性排序，不存在类的沉底保留。',
        '',
        '新前 20：' + ' → '.join(f'`{k}`' for k in top),
        '',
        '新后 20：' + ' → '.join(f'`{k}`' for k in bottom),
        '',
        '## 直播 v13',
        '',
        f'- 后备 m3u：{nch} 频道 / {nurl} 线路，按实测可达域名加权、稳定失败线路沉底。',
        f'- 精选源：{nsel} 条线路，CCTV5+ / CCTV-3 (720p) / 天津卫视沉底；福建海峡卫视仅降权。',
        '- 订阅新增 5 层：三轮实测重排精选 → 原精选(回滚) → jsDelivr → Fastly → Raw。',
        '- 重要：新精选源当前用 `@main` 引用，推送后应取得新 commit SHA 并改为钉版地址。',
        '',
        '## 产物',
        '',
        f'- `{os.path.relpath(vp1, ROOT)}`',
        f'- `{os.path.relpath(vp2, ROOT)}`',
        f'- `{os.path.relpath(lp1, ROOT)}`',
        f'- `{os.path.relpath(lp2, ROOT)}`',
        f'- `{os.path.relpath(mp, ROOT)}`',
        f'- `{os.path.relpath(sp, ROOT)}`',
    ]
    io.open(os.path.join(R, '排序优化变更_20261202.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md) + '\n')
    print('VOD:', vp1, vp2, 'sites', len(sites), 'moved', moved)
    print('LIVE:', lp1, lp2)
    print('M3U:', mp, nch, 'channels', nurl, 'urls')
    print('SELECTED:', sp, nsel, 'blocks')


if __name__ == '__main__':
    main()
